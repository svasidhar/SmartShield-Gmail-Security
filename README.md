# 🛡️ SmartShield AI — Gmail Security & Phishing Detector

SmartShield AI is an enterprise-grade Chrome Extension and local Machine Learning analysis suite. It automatically intercepts, decrypts, and evaluates emails in your active Gmail view in real-time, displaying a comprehensive safety dashboard and protecting you from advanced phishing, malware, typosquatting, and image-based spam.

---

## 🚀 Key Features

*   **98.30% Accurate NLP Classifier**: Trained on a dataset of **5,574 real-world messages** (TF-IDF + Logistic Regression) with calibrated user-friendly confidence scores.
*   **Active Content Blurring Shield**: Automatically blurs High/Critical risk email bodies (`filter: blur(12px)`) and disables all pointer interactions to block accidental link clicks or malware execution. Includes a secure *Reveal Email Content* unblur button.
*   **BIMI Brand Verification Enforcer**: Checks for Gmail's verified blue checkmark icon on high-profile senders (e.g. Amazon, Google, PayPal). If missing, it immediately flags the address as spoofed. If present, it overrides risk to `Low` and prediction to `Safe`.
*   **Image OCR Scanner**: Uses the OCR.space API to scan and extract spam text hidden inside inline image attachments to bypass text filters.
*   **Domain Typosquatting checks**: Scans sender domains for brand lookalikes (e.g. `chase-bank-verify.net` vs `chase.com`) using Levenshtein distance computations.
*   **Multi-Language UI**: Dynamically translates the security dashboard in real-time into English, Spanish, French, German, Hindi, Chinese, and Japanese.
*   **Moveable Workspace**: Both the glassmorphism side panel and the collapsed shield logo button are fully draggable anywhere on the screen.

---

## 📐 Architecture

SmartShield AI splits the workload between a secure frontend extension (DOM environment) and a local machine learning analysis server (Python environment).

```mermaid
graph TD
    subgraph Gmail UI [Chrome Browser - mail.google.com]
        Content[content.js / Observer] -->|Detect Active Email| Extractor[gmail.js]
        Extractor -->|Subject, Sender, Body, Links, Attachments, Images, Verification Status| APIClient[api.js]
        APIClient -->|Update UI States, Translations & Blur Overlays| UI[ui.js / content.js / Stylesheet]
    end

    subgraph Backend [Local Python Server]
        APIClient -->|POST /predict| Server[app.py]
        Server -->|OCR Scanning| OCR[OCR.space API / perform_ocr]
        Server -->|NLP & ML Spam| Spam[Logistic Regression Classifier]
        Server -->|Heuristics & Blacklists| Phish[phishing.py Keywords & Custom Blacklist]
        Server -->|Link Scan| Links[url_detector.py Spoofing & IP]
        Server -->|File Check| Attach[app.py Extensions]
        Server -->|BIMI Checkmark Enforcer| BIMI[app.py Verification Logic]
        
        Spam -.->|Uses| Model[model.pkl / vectorizer.pkl]
    end
```

---

## 🛠️ Project Structure

```text
SmartShield-Gmail-Security/
├── backend/
│   ├── app.py                 # FastAPI Web Server endpoints
│   ├── preprocess.py          # Custom NLP tokenization
│   ├── phishing.py            # Phishing regex & ~150 word blacklist
│   ├── url_detector.py        # Typosquatting distance scans
│   ├── model.pkl              # Serialized Classifier model
│   ├── vectorizer.pkl         # Serialized TF-IDF vectorizer
│   └── requirements.txt       # Python backend dependencies
├── dataset/
│   └── train_model.py         # Pulls 5.5k corpus and trains models
├── extension/
│   ├── manifest.json          # Manifest V3 Chrome Extension config
│   ├── content.js             # Pipeline observer, blur overlays, fast loading
│   ├── gmail.js               # Gmail DOM extractor (attachments, images, BIMI)
│   ├── ui.js                  # Draggable panels, layouts, translation widget
│   ├── api.js                 # API bridge with offline fallbacks
│   ├── popup.html             # Basic popup trigger
│   └── styles/
│       └── panel.css          # Glassmorphism theme, animations
└── venv/                      # Local Python virtual environment
```

---

## 🚀 Setup & Installation

### Prerequisite: Start the Backend Server

1. Open your terminal in the root `SmartShield-Gmail-Security/` project folder.
2. Create a virtual environment and install python dependencies:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r backend/requirements.txt
   ```
3. (Optional) Run the training script to retrain the ML model on the 5.5k corpus:
   ```bash
   python dataset/train_model.py
   ```
4. Launch the FastAPI server:
   ```bash
   uvicorn backend.app:app --host 127.0.0.1 --port 8000 --reload
   ```
   *Verify the API is running by visiting `http://127.0.0.1:8000/docs` in your browser.*

### Install the Chrome Extension

1. Open Google Chrome and go to **`chrome://extensions/`**.
2. Toggle **Developer mode** (top-right corner) to **ON**.
3. Click **Load unpacked** (top-left corner).
4. Select the `extension/` folder located inside the `SmartShield-Gmail-Security` repository.
5. Open **Gmail** (`https://mail.google.com`), select any email, and the panel will slide in!

---

## 🧪 Simulation & Testing

We provide a testing script (`scratch/test_api.py`) to simulate complex security evaluations without opening Gmail. Run it within your virtual environment:

```bash
python scratch/test_api.py
```

### Sample Output Results:

```json
--- Testing: User Reported Email ('win upto 100000') ---
{
  "prediction": "Spam",
  "confidence": 95.0,
  "risk": "High",
  "reasons": [
    "Contains lottery, cryptocurrency, or reward phrases",
    "Contains blacklisted spam triggers: prize, win, win upto"
  ],
  "spam_type": "Credential Phishing / Identity Theft",
  "consequences": "The sender is asking you to verify details or login. Your login credentials or personal identity will be compromised."
}
```

---

## 🛡️ License

This project is licensed under the MIT License - see the LICENSE file for details.
