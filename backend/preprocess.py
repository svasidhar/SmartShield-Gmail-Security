import re

def clean_text(text: str) -> str:
    """
    Cleans text by converting to lowercase, removing extra whitespaces,
    and normalizing some punctuation.
    """
    if not text:
        return ""
    
    # Lowercase
    text = text.lower()
    
    # Remove extra spaces/newlines
    text = re.sub(r'\s+', ' ', text).strip()
    
    return text

def tokenize(text: str):
    """
    Splits text into words using simple regex.
    """
    return re.findall(r'\b\w+\b', clean_text(text))
