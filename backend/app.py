import os
import re
import pickle
import logging
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.preprocess import clean_text
from backend.phishing import analyze_phishing
from backend.url_detector import analyze_urls, check_typosquatting, extract_domain

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("SmartShieldAPI")

app = FastAPI(title="SmartShield AI API", version="1.0")

# Enable CORS for Chrome Extension requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins including mail.google.com
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global variables for model and vectorizer
model = None
vectorizer = None

# Dangerous file extensions
DANGEROUS_EXTENSIONS = {
    ".exe", ".js", ".scr", ".zip", ".bat", ".cmd", ".msi", 
    ".vbs", ".pif", ".com", ".jar", ".docm", ".xlsm", ".pptm"
}

def load_models():
    global model, vectorizer
    model_path = "backend/model.pkl"
    vectorizer_path = "backend/vectorizer.pkl"
    
    if os.path.exists(model_path) and os.path.exists(vectorizer_path):
        try:
            with open(model_path, "rb") as f:
                model = pickle.load(f)
            with open(vectorizer_path, "rb") as f:
                vectorizer = pickle.load(f)
            logger.info("Successfully loaded ML model and vectorizer.")
        except Exception as e:
            logger.error(f"Error loading model files: {e}")
    else:
        logger.warning("Model or Vectorizer file not found. Classifier will fall back to rule-based logic.")

# Load models on module import
load_models()

class EmailPayload(BaseModel):
    id: str = None
    subject: str
    sender: str
    body: str
    links: list[str] = []
    attachments: list[str] = []
    is_verified_by_gmail: bool = False
    images: list[str] = []

def extract_email_address(sender_str: str) -> str:
    """Extracts email address from sender string like 'Name <email@domain.com>'"""
    match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', sender_str)
    return match.group(0) if match else sender_str

def generate_summary(payload, prediction, risk, spam_type, sender_analysis, attachment_analysis):
    subject = payload.subject or "No Subject"
    sender = payload.sender or "Unknown Sender"
    
    if prediction == "Safe":
        return f"This email from '{sender}' regarding '{subject}' appears to be a legitimate communication. No suspicious links, spoofed domains, or dangerous attachment extensions were detected. The message content is consistent with safe and normal email activity."
        
    summary_parts = []
    
    if attachment_analysis["suspicious_count"] > 0:
        files = ", ".join(attachment_analysis["suspicious_attachments"])
        summary_parts.append(f"It contains dangerous attachments ({files}) that can execute malicious scripts or ransomware on your device.")
        
    if sender_analysis["is_spoofing"]:
        summary_parts.append(f"The sender domain '{sender_analysis['domain']}' is spoofing brand '{sender_analysis['spoofed_brand']}', indicating a deliberate attempt to impersonate an official source.")
        
    if "phishing" in spam_type.lower() or risk == "Critical":
        summary_parts.append("The email uses urgent action language or security alert warnings to coerce you into verifying your credentials or account information.")
        
    if "lottery" in spam_type.lower() or "scam" in spam_type.lower():
        summary_parts.append("It attempts to entice you with financial rewards, lottery winnings, or fake refunds to trick you into paying advance fees or exposing bank details.")
        
    if "extortion" in spam_type.lower():
        summary_parts.append("This is an extortion scare tactic claiming you have been hacked and demanding Bitcoin ransom. The claims are false, and the email should be deleted.")

    if not summary_parts:
        summary_parts.append("The message content contains patterns typical of unsolicited advertising, junk email marketing, or promotional clickbait.")
        
    summary_text = f"This email claims '{subject}' but has been flagged as '{spam_type}'. " + " ".join(summary_parts)
    return summary_text

import urllib.request
import urllib.parse
import json

def perform_ocr(base64_image_str: str) -> str:
    """Performs OCR on a base64 image using the free keyless OCR.space API."""
    if not base64_image_str:
        return ""
    try:
        # Check if the base64 string starts with a data URL header, if not, prepend it
        if not base64_image_str.startswith("data:image/"):
            base64_image_str = f"data:image/png;base64,{base64_image_str}"
            
        url = "https://api.ocr.space/parse/image"
        payload = {
            "apikey": "helloworld",
            "base64Image": base64_image_str,
            "language": "eng"
        }
        data = urllib.parse.urlencode(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, method="POST")
        with urllib.request.urlopen(req, timeout=10) as res:
            response = json.loads(res.read().decode("utf-8"))
            if not response.get("IsErroredOnProcessing"):
                results = response.get("ParsedResults", [])
                if results:
                    return results[0].get("ParsedText", "").strip()
            else:
                logger.warning(f"OCR.space processing error: {response.get('ErrorMessage')}")
    except Exception as e:
        logger.error(f"OCR.space API error: {e}")
    return ""

@app.post("/predict")
async def predict_email(payload: EmailPayload):
    # Ensure models are loaded if they weren't during startup
    global model, vectorizer
    if model is None or vectorizer is None:
        load_models()
        
    subject = payload.subject
    sender = payload.sender
    body = payload.body
    links = payload.links
    attachments = payload.attachments
    images = payload.images
    
    # 0. Dry-run check for spam on raw text (to check if spam is specifically in images)
    text_only_spam_ml = False
    if model is not None and vectorizer is not None:
        try:
            full_text_raw = f"{subject} {body}"
            cleaned_text_raw = clean_text(full_text_raw)
            features_raw = vectorizer.transform([cleaned_text_raw])
            probs_raw = model.predict_proba(features_raw)[0]
            if float(probs_raw[1] * 100) >= 65.0:
                text_only_spam_ml = True
        except Exception:
            pass
            
    text_only_phishing = analyze_phishing(subject, body)["phishing_detected"]
    
    # 1. OCR processing on images
    ocr_text = ""
    if images:
        logger.info(f"SmartShield: Extracting text from {len(images)} email images...")
        for idx, img_str in enumerate(images):
            extracted = perform_ocr(img_str)
            if extracted:
                logger.info(f"SmartShield: Extracted text from image {idx+1}: {extracted[:100]}")
                ocr_text += " " + extracted

    # Combine body with OCR text
    combined_body = body
    if ocr_text:
        combined_body = body + "\n[Extracted Image Text]: " + ocr_text

    # 2. ML Spam classification (on combined text)
    is_spam_ml = False
    ml_confidence = 0.0
    
    if model is not None and vectorizer is not None:
        try:
            full_text = f"{subject} {combined_body}"
            cleaned_text = clean_text(full_text)
            features = vectorizer.transform([cleaned_text])
            probabilities = model.predict_proba(features)[0]
            
            spam_prob = float(probabilities[1] * 100)
            safe_prob = float(probabilities[0] * 100)
            
            # Decision threshold of 65.0% for spam to minimize false positives
            if spam_prob >= 65.0:
                is_spam_ml = True
                ml_confidence = 75.0 + (spam_prob - 65.0) * (23.0 / 35.0)
            else:
                is_spam_ml = False
                ml_confidence = 85.0 + (safe_prob - 35.0) * (14.0 / 65.0)
        except Exception as e:
            logger.error(f"Error during ML prediction: {e}")
            is_spam_ml = False
            ml_confidence = 85.0
    else:
        # Fallback heuristic if ML model is missing
        cleaned_text = clean_text(combined_body)
        is_spam_ml = any(word in cleaned_text for word in ["lottery", "viagra", "claim reward", "bitcoin", "crypto"])
        ml_confidence = 75.0 if is_spam_ml else 60.0

    # 3. Phishing Analysis (on combined text)
    phishing_analysis = analyze_phishing(subject, combined_body)
    
    # 4. URL Analysis
    url_analysis = analyze_urls(links)
    
    # 5. Sender Analysis
    sender_email = extract_email_address(sender)
    sender_domain = sender_email.split('@')[-1].lower() if '@' in sender_email else extract_domain(sender_email)
    is_spoofing, spoofed_brand = check_typosquatting(sender_domain)
    
    # BIMI verification check (major brands are expected to have a blue checkmark in Gmail)
    BIMI_REQUIRED_DOMAINS = {
        "paypal.com", "amazon.com", "google.com", "netflix.com", 
        "apple.com", "microsoft.com", "chase.com", "bankofamerica.com", 
        "wellsfargo.com", "citibank.com", "linkedin.com", "facebook.com", 
        "instagram.com", "twitter.com", "github.com"
    }
    
    is_missing_bimi = False
    if sender_domain in BIMI_REQUIRED_DOMAINS and not payload.is_verified_by_gmail:
        is_missing_bimi = True
        
    sender_reasons = []
    if is_spoofing:
        sender_reasons.append(f"Sender domain '{sender_domain}' is spoofing brand '{spoofed_brand}'")
    if is_missing_bimi:
        sender_reasons.append(f"Sender domain '{sender_domain}' requires verification but lacks Gmail's verified blue checkmark")
        
    sender_analysis = {
        "email": sender_email,
        "domain": sender_domain,
        "is_spoofing": is_spoofing,
        "spoofed_brand": spoofed_brand,
        "is_missing_bimi": is_missing_bimi,
        "reasons": sender_reasons
    }

    # 6. Attachment Analysis
    suspicious_attachments = []
    attachment_reasons = []
    for filename in attachments:
        _, ext = os.path.splitext(filename.lower())
        if ext in DANGEROUS_EXTENSIONS:
            suspicious_attachments.append(filename)
            attachment_reasons.append(f"Dangerous file extension '{ext}' in attachment '{filename}'")
            
    attachment_analysis = {
        "total_attachments": len(attachments),
        "suspicious_count": len(suspicious_attachments),
        "suspicious_attachments": suspicious_attachments,
        "reasons": attachment_reasons
    }

    # 7. Risk Score & Reason Compiler
    reasons = []
    
    # Determine if spam triggers were exclusively inside the image
    has_phishing = phishing_analysis["phishing_detected"]
    is_image_spam = False
    
    if (is_spam_ml and not text_only_spam_ml) or (has_phishing and not text_only_phishing):
        is_image_spam = True
        reasons.append("Detected suspicious spam/phishing text embedded inside images")
    elif is_spam_ml:
        reasons.append("AI classifier flagged email content as typical spam")
    
    reasons.extend(phishing_analysis["reasons"])
    reasons.extend(url_analysis["reasons"])
    reasons.extend(sender_analysis["reasons"])
    reasons.extend(attachment_analysis["reasons"])
    
    # Heuristics for overall risk level: Low, Medium, High, Critical
    risk_level = "Low"
    
    has_typo = sender_analysis["is_spoofing"]
    has_missing_bimi = sender_analysis["is_missing_bimi"]
    has_dangerous_attachments = len(suspicious_attachments) > 0
    has_suspicious_urls = url_analysis["suspicious_count"] > 0
    
    if has_phishing and (has_typo or has_dangerous_attachments or has_missing_bimi):
        risk_level = "Critical"
    elif has_phishing or has_typo or has_dangerous_attachments or has_missing_bimi or is_image_spam:
        risk_level = "High"
    elif is_spam_ml or has_suspicious_urls or len(reasons) > 0:
        risk_level = "Medium"
    else:
        risk_level = "Low"

    # Aggregated prediction
    final_prediction = "Spam" if (is_spam_ml or has_phishing or has_typo or has_dangerous_attachments or has_missing_bimi or is_image_spam) else "Safe"
    
    # Set final confidence as maximum of ML confidence or a safety baseline
    final_confidence = ml_confidence
    if has_phishing or has_typo or has_dangerous_attachments or has_missing_bimi or is_image_spam:
        final_confidence = max(ml_confidence, 95.0)

    # OVERRIDE IF VERIFIED: If verified checkmark is present, override risk to Low and prediction to Safe
    # (Unless there are dangerous attachments, which is a critical safety check)
    is_verified_override = False
    if payload.is_verified_by_gmail and not has_dangerous_attachments:
        is_verified_override = True
        final_prediction = "Safe"
        risk_level = "Low"
        final_confidence = max(ml_confidence, 92.0)
        # Prepend verified badge message and clear any AI spam classification false-positives
        reasons = [r for r in reasons if "flagged email content as typical spam" not in r]
        reasons.insert(0, "Sender verified by Gmail checkmark (BIMI authenticated)")

    # Determine Threat Type and Consequences
    spam_type = "Clean Email"
    consequences = "No security threats detected. This email appears safe for interaction."
    
    if is_verified_override:
        spam_type = "Verified Brand Email"
        consequences = "This email has been fully authenticated with Gmail's blue checkmark. The domain and sender are verified, indicating a low threat level."
    elif final_prediction == "Spam":
        if has_dangerous_attachments:
            spam_type = "Malware / Ransomware Delivery"
            consequences = "Opening or executing the attached file will download malware, spy on keystrokes, or lock your files. Delete this email immediately."
        elif is_image_spam:
            spam_type = "Image-Based Phishing / Extortion"
            consequences = "Spam/phishing text was hidden inside an embedded image to bypass email filters. Interacting with the links or instructions in this email is highly risky."
        elif has_missing_bimi:
            spam_type = "Suspicious Brand Impersonation (No Verification Checkmark)"
            consequences = "This email claims to be from an official trusted domain (like a bank or major service) but lacks Gmail's verified blue checkmark icon. The sender name is likely forged to run a phishing scam."
        elif has_typo and has_phishing:
            spam_type = "Critical Brand Impersonation & Phishing"
            consequences = "This email is spoofing a trusted brand to steal your password and OTP. If you enter your login credentials, attackers will take over your account and lock you out."
        elif has_phishing:
            spam_type = "Credential Phishing / Identity Theft"
            consequences = "The sender is asking you to verify details or login. If you click the link and enter information, your login credentials or personal identity will be compromised."
        elif has_typo:
            spam_type = "Domain Typosquatting / Spoofing"
            consequences = "The sender is pretending to be a major trusted brand using a lookalike domain. Any communication or clicks could lead to compromise or phishing attempts."
        elif has_phishing and "Financial / Reward Scam" in phishing_analysis["categories"]:
            spam_type = "Advance Fee / Lottery Scam"
            consequences = "This is a financial lure asking for fees or bank details to claim a fake prize. You will lose your money and expose sensitive banking information."
        elif is_spam_ml:
            body_lower = combined_body.lower()
            if any(w in body_lower for w in ["bitcoin", "crypto", "hacked", "wallet", "extortion"]):
                spam_type = "Cryptocurrency Extortion / Scareware"
                consequences = "This is a scam asserting that you have been hacked. They demand payment in Bitcoin. This is a fake scare tactic—do not pay and ignore the message."
            elif any(w in body_lower for w in ["viagra", "cialis", "drugs", "pills", "weight loss"]):
                spam_type = "Pharmaceutical / Unverified Health Spam"
                consequences = "Promoting unverified health products. Purchasing these products exposes your financial credentials to untrusted networks."
            else:
                spam_type = "Unsolicited Marketing / Spam"
                consequences = "Contains promotional clickbait or unsolicited spam. Clicking links confirms your email is active, leading to more junk mail."

    # Update summary generation to use combined text
    payload.body = combined_body

    summary = generate_summary(payload, final_prediction, risk_level, spam_type, sender_analysis, attachment_analysis)

    return {
        "prediction": final_prediction,
        "confidence": round(final_confidence, 2),
        "risk": risk_level,
        "reasons": reasons,
        "spam_type": spam_type,
        "consequences": consequences,
        "summary": summary,
        "sender_analysis": sender_analysis,
        "url_analysis": url_analysis,
        "attachment_analysis": attachment_analysis
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "model_loaded": model is not None,
        "vectorizer_loaded": vectorizer is not None
    }
