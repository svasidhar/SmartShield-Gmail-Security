import os
import pickle
import urllib.request
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

def clean_text(text):
    """Clean text by stripping emails, URLs, long numbers, and punctuation."""
    # Replace email addresses with 'email' token
    text = re.sub(r'[\w\.-]+@[\w\.-]+\.\w+', ' email ', text)
    # Replace URLs with 'url' token
    text = re.sub(r'https?://[^\s]+', ' url ', text)
    # Replace long numbers with 'number' token
    text = re.sub(r'\b\d{4,}\b', ' number ', text)
    # Remove non-alphabetical characters
    text = re.sub(r'[^a-zA-Z\s]', ' ', text)
    return ' '.join(text.lower().split())

def train_and_save():
    url = "https://raw.githubusercontent.com/justmarkham/pycon-2016-tutorial/master/data/sms.tsv"
    print("Downloading real-world spam dataset (5,574 messages)...")
    
    try:
        response = urllib.request.urlopen(url)
        content = response.read().decode('utf-8')
    except Exception as e:
        print(f"Error downloading dataset: {e}")
        return
        
    lines = content.strip().split('\n')
    texts = []
    labels = []
    
    for line in lines:
        parts = line.split('\t')
        if len(parts) >= 2:
            label = parts[0].strip().lower()
            text = parts[1].strip()
            
            # Map labels: spam = 1, ham = 0
            if label == 'spam':
                labels.append(1)
                texts.append(text)
            elif label == 'ham':
                labels.append(0)
                texts.append(text)
                
    print(f"Loaded {len(texts)} messages ({labels.count(1)} spam, {labels.count(0)} ham).")
    
    # Preprocess text
    print("Cleaning corpus...")
    cleaned_texts = [clean_text(t) for t in texts]
    
    # 80-20 Train-Test split to evaluate validation accuracy
    X_train, X_test, y_train, y_test = train_test_split(
        cleaned_texts, 
        labels, 
        test_size=0.2, 
        random_state=42, 
        stratify=labels
    )
    
    # Fit vectorizer on training set
    vectorizer = TfidfVectorizer(stop_words='english', lowercase=True, ngram_range=(1, 2), min_df=2)
    X_train_vec = vectorizer.fit_transform(X_train)
    X_test_vec = vectorizer.transform(X_test)
    
    # Train Logistic Regression model
    model = LogisticRegression(C=5.0)
    model.fit(X_train_vec, y_train)
    
    # Predict and check accuracy
    preds = model.predict(X_test_vec)
    acc = accuracy_score(y_test, preds)
    print("\n" + "="*30)
    print(f"--- MODEL VALIDATION REPORT ---")
    print(f"Evaluation Accuracy: {acc * 100:.2f}%")
    print("="*30 + "\n")
    
    # Retrain on 100% of data for final deployment
    print("Training final model on full dataset...")
    final_vectorizer = TfidfVectorizer(stop_words='english', lowercase=True, ngram_range=(1, 2), min_df=2)
    X_all = final_vectorizer.fit_transform(cleaned_texts)
    
    final_model = LogisticRegression(C=5.0)
    final_model.fit(X_all, labels)
    
    # Ensure backend directory exists
    os.makedirs("backend", exist_ok=True)
    
    # Save model and vectorizer
    with open("backend/model.pkl", "wb") as f:
        pickle.dump(final_model, f)
    with open("backend/vectorizer.pkl", "wb") as f:
        pickle.dump(final_vectorizer, f)
        
    print("Successfully saved optimized models to 'backend/model.pkl' and 'backend/vectorizer.pkl'!")

if __name__ == "__main__":
    train_and_save()
