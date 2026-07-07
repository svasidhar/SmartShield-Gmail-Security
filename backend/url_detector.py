import re
from urllib.parse import urlparse

# URL Shorteners
SHORTENER_DOMAINS = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd", 
    "buff.ly", "rebrand.ly", "tiny.cc", "adf.ly", "shorte.st", "cut.ly"
}

# Major Brands to protect
TRUSTED_BRANDS = {
    "paypal": "paypal.com",
    "amazon": "amazon.com",
    "google": "google.com",
    "gmail": "gmail.com",
    "yahoo": "yahoo.com",
    "netflix": "netflix.com",
    "apple": "apple.com",
    "microsoft": "microsoft.com",
    "chase": "chase.com",
    "bankofamerica": "bankofamerica.com",
    "wellsfargo": "wellsfargo.com",
    "citibank": "citibank.com",
    "linkedin": "linkedin.com",
    "facebook": "facebook.com",
    "instagram": "instagram.com",
    "twitter": "twitter.com",
    "github": "github.com"
}

def levenshtein_distance(s1: str, s2: str) -> int:
    """Calculates Levenshtein distance between two strings."""
    if len(s1) < len(s2):
        return levenshtein_distance(s2, s1)
    if len(s2) == 0:
        return len(s1)
    
    previous_row = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        current_row = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = previous_row[j + 1] + 1
            deletions = current_row[j] + 1
            substitutions = previous_row[j] + (c1 != c2)
            current_row.append(min(insertions, deletions, substitutions))
        previous_row = current_row
    return previous_row[-1]

def extract_domain(url: str) -> str:
    """Extracts domain name from URL."""
    try:
        parsed = urlparse(url)
        netloc = parsed.netloc or parsed.path
        # Remove port if exists
        domain = netloc.split(':')[0]
        # Remove www.
        if domain.startswith("www."):
            domain = domain[4:]
        return domain.lower()
    except Exception:
        return ""

def is_ip_address(domain: str) -> bool:
    """Checks if domain is a raw IP address (v4)."""
    return bool(re.match(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$", domain))

def check_typosquatting(domain: str) -> tuple[bool, str]:
    """
    Checks if the domain tries to spoof a trusted brand.
    Returns: (is_suspicious, matching_brand)
    """
    if not domain:
        return False, ""
        
    # If the domain is exactly one of the official ones, it's safe
    if domain in TRUSTED_BRANDS.values():
        return False, ""
        
    # Check if a trusted brand name is used as a substring but it's not the official domain
    # e.g., 'paypal-security.com' contains 'paypal' but is not 'paypal.com'
    for brand, official in TRUSTED_BRANDS.items():
        # Check if the brand name is inside the domain (excluding official subdomains)
        if brand in domain:
            # Check that it's not just a subdomain of the official domain (e.g. support.paypal.com is fine)
            if not domain.endswith("." + official):
                return True, brand

    # Check edit distance (to catch things like paypa1.com, amaz0n.com)
    # We compare with the brand name or the full official domain name
    domain_parts = domain.split('.')
    # Usually the main domain part is the second to last, e.g., in paypa1.com it's paypa1
    if len(domain_parts) >= 2:
        main_part = domain_parts[-2]
    else:
        main_part = domain
        
    for brand, official in TRUSTED_BRANDS.items():
        # Check edit distance of main part of domain to the brand name
        dist = levenshtein_distance(main_part, brand)
        if dist > 0 and dist <= 2:
            return True, brand
            
    return False, ""

def analyze_urls(urls: list[str]) -> dict:
    """
    Scans a list of URLs and returns safety details.
    """
    suspicious_urls = []
    reasons = []
    
    insecure_links = 0
    shortened_links = 0
    ip_links = 0
    typosquatted_links = 0
    
    for url in urls:
        if not url:
            continue
            
        domain = extract_domain(url)
        is_suspicious = False
        url_reasons = []
        
        # 1. Check HTTP
        if url.startswith("http://"):
            insecure_links += 1
            is_suspicious = True
            url_reasons.append("Insecure HTTP protocol")
            
        # 2. Check IP Address
        if is_ip_address(domain):
            ip_links += 1
            is_suspicious = True
            url_reasons.append("Uses raw IP address instead of domain")
            
        # 3. Check Shortener
        if domain in SHORTENER_DOMAINS:
            shortened_links += 1
            is_suspicious = True
            url_reasons.append("Uses URL shortening service")
            
        # 4. Check Typosquatting
        is_typo, brand = check_typosquatting(domain)
        if is_typo:
            typosquatted_links += 1
            is_suspicious = True
            url_reasons.append(f"Looks suspiciously similar to brand '{brand}'")
            
        if is_suspicious:
            suspicious_urls.append({
                "url": url,
                "domain": domain,
                "reasons": url_reasons
            })
            
    # Compile aggregate reasons
    if insecure_links > 0:
        reasons.append(f"Contains {insecure_links} insecure HTTP link(s)")
    if shortened_links > 0:
        reasons.append(f"Contains {shortened_links} shortened link(s)")
    if ip_links > 0:
        reasons.append(f"Contains {ip_links} link(s) using raw IP addresses")
    if typosquatted_links > 0:
        reasons.append(f"Contains {typosquatted_links} suspicious/lookalike link(s)")
        
    return {
        "total_links": len(urls),
        "suspicious_count": len(suspicious_urls),
        "suspicious_urls": suspicious_urls,
        "reasons": reasons
    }
