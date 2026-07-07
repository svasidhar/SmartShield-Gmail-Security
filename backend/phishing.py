import re

PHISHING_KEYWORDS = {
    "urgent_language": [
        r"\baction\s+required\b",
        r"\bimmediate\s+action\b",
        r"\burgent\b",
        r"\bwithin\s+\d+\s+(hours|days|mins)\b",
        r"\baccount\s+suspended\b",
        r"\bsecurity\s+alert\b",
        r"\bunauthorized\s+access\b",
        r"\bcompromised\b",
        r"\bact\s+now\b"
    ],
    "verification_otp": [
        r"\bverify\s+account\b",
        r"\bverify\s+identity\b",
        r"\bconfirm\s+your\s+details\b",
        r"\blogin\s+here\b",
        r"\breset\s+password\b",
        r"\benter\s+otp\b",
        r"\bverify\s+otp\b",
        r"\bbank\s+login\b",
        r"\bupdate\s+credentials\b"
    ],
    "financial_scams": [
        r"\blottery\b",
        r"\bcash\s+prize\b",
        r"\bwon\s+\$\d+\b",
        r"\bfree\s+gift\s+card\b",
        r"\bclaims\s+reward\b",
        r"\bbitcoin\b",
        r"\bcrypto\b",
        r"\binstant\s+returns\b",
        r"\brefinance\b"
    ]
}

# The user's exact blacklist of spam triggers
SPAM_BLACKLIST_WORDS = [
    # Exaggerated claims and promises
    "100% more", "100% free", "100% satisfied", "additional income", "be your own boss",
    "best price", "big bucks", "billion", "cash bonus", "cents on the dollar",
    "consolidate debt", "double your cash", "double your income", "earn extra cash",
    "earn money", "eliminate bad credit", "extra cash", "extra income", "expect to earn",
    "fast cash", "financial freedom", "free access", "free consultation", "free gift",
    "free hosting", "free info", "free investment", "free membership", "free money",
    "free preview", "free quote", "free trial", "full refund", "get out of debt",
    "get paid", "giveaway", "guaranteed", "increase sales", "increase traffic",
    "incredible deal", "lower rates", "lowest price", "make money", "million dollars",
    "miracle", "money back", "once in a lifetime", "one time", "pennies a day",
    "potential earnings", "prize", "promise", "pure profit", "risk-free",
    "satisfaction guaranteed", "save big money", "save up to", "special promotion",
    "win", "win upto", "win up to", "upto", "up to", "cash prize", "claim reward", "claims reward",

    # Unnecessary urgency and pressure
    "act now", "apply now", "become a member", "call now", "click below",
    "click here", "get it now", "do it today", "don’t delete", "exclusive deal",
    "get started now", "important information regarding", "information you requested",
    "instant", "limited time", "new customers only", "order now", "please read",
    "see for yourself", "sign up free", "take action", "this won’t last",
    "urgent", "what are you waiting for?", "while supplies last",
    "will not believe your eyes", "winner", "winning", "you are a winner",
    "you have been selected",

    # Shady, spammy, or unethical behavior
    "bulk email", "buy direct", "cancel at any time", "check or money order",
    "congratulations", "confidentiality", "cures", "dear friend", "direct email",
    "direct marketing", "hidden charges", "human growth hormone", "internet marketing",
    "lose weight", "mass email", "meet singles", "multi-level marketing", "no catch",
    "no cost", "no credit check", "no fees", "no gimmick", "no hidden costs",
    "no hidden fees", "no interest", "no investment", "no obligation",
    "no purchase necessary", "no questions asked", "no strings attached", "not junk",
    "notspam", "obligation", "passwords", "requires initial investment",
    "social security number", "this isn’t a scam", "this isn’t junk", "this isn’t spam",
    "undisclosed", "unsecured credit", "unsecured debt", "unsolicited", "valium",
    "viagra", "vicodin", "we hate spam", "weight loss", "xanax",

    # Jargon or legalese (and everything else)
    "accept credit cards", "ad", "all new", "as seen on", "bargain",
    "beneficiary", "billing", "bonus", "cards accepted", "cash",
    "certified", "cheap", "claims", "clearance", "compare rates",
    "credit card offers", "deal", "debt", "discount", "fantastic",
    "in accordance with laws", "income", "investment", "join millions",
    "lifetime", "loans", "luxury", "marketing solution", "message contains",
    "mortgage rates", "name brand", "offer", "online marketing", "opt in",
    "pre-approved", "quote", "rates", "refinance", "removal",
    "reserves the right", "score", "search engine", "sent in compliance",
    "subject to…", "terms and conditions", "trial", "unlimited",
    "warranty", "web traffic", "work from home"
]

def analyze_phishing(subject: str, body: str):
    """
    Scans subject and body for phishing keywords and user blacklist triggers.
    Returns: (phishing_detected, matched_categories, reasons, triggered_blacklist_words)
    """
    subject_lower = subject.lower()
    body_lower = body.lower()
    full_text = f"{subject_lower} {body_lower}"
    
    matched_categories = []
    reasons = []
    triggered_blacklist_words = []
    
    # Check general phishing rules
    # Check urgent language
    urgent_matches = []
    for pattern in PHISHING_KEYWORDS["urgent_language"]:
        if re.search(pattern, full_text):
            urgent_matches.append(pattern)
    if urgent_matches:
        matched_categories.append("Urgent Language")
        reasons.append("Urgent or threatening language detected")
        
    # Check verification / OTP requests
    verification_matches = []
    for pattern in PHISHING_KEYWORDS["verification_otp"]:
        if re.search(pattern, full_text):
            verification_matches.append(pattern)
    if verification_matches:
        matched_categories.append("Verification Requests")
        reasons.append("Asks for verification, login, or security credentials")
        
    # Check financial / reward scams
    scam_matches = []
    for pattern in PHISHING_KEYWORDS["financial_scams"]:
        if re.search(pattern, full_text):
            scam_matches.append(pattern)
    if scam_matches:
        matched_categories.append("Financial / Reward Scam")
        reasons.append("Contains lottery, cryptocurrency, or reward phrases")
        
    # Check user blacklist words
    for word in SPAM_BLACKLIST_WORDS:
        # Match word as whole phrase (case insensitive)
        escaped_word = re.escape(word.lower())
        pattern = rf"\b{escaped_word}\b"
        if re.search(pattern, full_text):
            triggered_blacklist_words.append(word)
            
    if triggered_blacklist_words:
        matched_categories.append("Blacklisted Word Trigger")
        words_preview = ", ".join(triggered_blacklist_words[:3])
        if len(triggered_blacklist_words) > 3:
            words_preview += f" (+{len(triggered_blacklist_words) - 3} more)"
        reasons.append(f"Contains blacklisted spam triggers: {words_preview}")
        
    phishing_detected = (len(matched_categories) >= 1) or (len(triggered_blacklist_words) >= 1)
    
    return {
        "phishing_detected": phishing_detected,
        "categories": matched_categories,
        "reasons": reasons,
        "triggered_blacklist_words": triggered_blacklist_words
    }
