import joblib
import re
from fastapi import FastAPI
from pydantic import BaseModel
from sentence_transformers import SentenceTransformer
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer


import nltk
# Add these three lines to fix the error:
nltk.download('stopwords')
nltk.download('wordnet')
nltk.download('omw-1.4')

# Initialize FastAPI app
app = FastAPI()

# Load the saved Random Forest model and the Embedding model
rf_model = joblib.load('rf_fake_news_model.pkl')
embedding_model = SentenceTransformer('all-MiniLM-L6-v2')

# Setup minimal preprocessing structures
lemmatizer = WordNetLemmatizer()
stop_words = set(stopwords.words('english'))

def clean_text(text):
    text = text.lower()
    text = re.sub(r'https?://\S+|www\.\S+', '', text)  # Remove URLs
    text = re.sub(r'<.*?>', '', text)                  # Remove HTML
    text = re.sub(r'[^a-z\s]', '', text)               # Remove special chars
    words = text.split()
    cleaned = [lemmatizer.lemmatize(w) for w in words if w not in stop_words]
    return " ".join(cleaned)

# Define the expected request structure
class NewsInput(BaseModel):
    text: str

@app.post("/predict")
def predict_news(data: NewsInput):
    # 1. Clean the incoming text
    cleaned = clean_text(data.text)
    
    # 2. Convert to NLP Embedding
    embedding = embedding_model.encode([cleaned])
    
    # 3. Predict probability [Prob of Real, Prob of Fake]
    probabilities = rf_model.predict_proba(embedding)[0]
    fake_probability = probabilities[1]
    
    # 4. Determine final label
    label = "Fake News" if fake_probability > 0.5 else "Real News"
    confidence = fake_probability if label == "Fake News" else probabilities[0]
    
    return {
        "prediction": label,
        "confidence": round(float(confidence) * 100, 2)
    }