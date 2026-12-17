# 🛡️ Misinformation Shield

AI-Powered Fake News Detection System using Natural Language Processing (NLP) and Machine Learning. Misinformation Shield combines a **FastAPI** inference backend with a multi-page **Streamlit** web interface to classify news articles as **Real News** or **Fake News** along with a confidence score.

---

## ✨ Features

- **Real-Time News Classification**: Paste any headline or article body to classify it as `Real News` or `Fake News` with a confidence percentage.
- **NLP Embedding + ML Pipeline**: Uses `all-MiniLM-L6-v2` sentence embeddings paired with a trained Random Forest classifier (`rf_fake_news_model.pkl`).
- **Interactive Multi-Page Streamlit UI**:
  - **Home**: Overview, quick navigation, and live session ticker.
  - **News Detection**: Text analyzer with one-click sample Real/Fake articles and visual confidence breakdown.
  - **How It Works**: Step-by-step walkthrough of the preprocessing, embedding, and classification pipeline.
  - **About Project**: Project objectives, technologies, advantages, and limitations.
  - **Insights**: Live session statistics (total analyzed, Real vs. Fake breakdown, average confidence) and confidence-band explainers.
- **REST API Endpoint**: Standalone FastAPI `/predict` endpoint for programmatic integration.

---

## 🧠 How It Works

1. **Text Preprocessing** (`clean_text` in `app.py`):
   - Lowercases input text
   - Strips URLs, HTML tags, and non-alphabetic characters
   - Removes English stopwords and applies `WordNetLemmatizer` via **NLTK**
2. **Semantic Embedding**:
   - Encodes cleaned text into dense vector representations using **`sentence-transformers/all-MiniLM-L6-v2`**.
3. **Classification**:
   - Feeds the embedding into the pre-trained **Random Forest** classifier (`rf_fake_news_model.pkl`) via `predict_proba` to output the predicted label (`Real News` / `Fake News`) and confidence percentage.

---

## 🛠️ Tech Stack

- **Language**: Python 3.11+
- **Backend API**: FastAPI, Uvicorn, Pydantic
- **Frontend UI**: Streamlit, Requests
- **NLP & ML**: Sentence-Transformers (`all-MiniLM-L6-v2`), scikit-learn, NLTK, joblib

---

## 📁 Project Structure

```text
├── app.py                                                # FastAPI backend (/predict endpoint)
├── ui.py                                                 # Streamlit multi-page frontend
├── run.txt                                               # Quick-start run instructions
├── rf_fake_news_model.pkl                                # Trained Random Forest model (active)
├── rf_fake_news_model2.pkl                               # Alternate trained Random Forest model
├── Fake.csv                                              # Fake news training dataset
├── True.csv                                              # Real news training dataset
├── Misinformation_Shield_NLP_based_Fake_News_Detection.ipynb  # Model training & experimentation notebook
├── codefile.ipynb                                        # Additional training/analysis notebook
├── inspect_model.ipynb                                   # Model inspection notebook
└── .gitignore                                            # Ignores .venv, __pycache__, and oversized CSV (>100 MB)
```

---

## 🚀 Getting Started (Run Locally)

### 1. Clone the repository
```bash
git clone https://github.com/ashutosh23703/misinformation.git
cd misinformation
```

### 2. Create a virtual environment & install dependencies
```bash
python -m venv .venv
```

**Windows (PowerShell):**
```powershell
.\.venv\Scripts\Activate.ps1
pip install fastapi uvicorn streamlit requests joblib scikit-learn sentence-transformers nltk
```

**macOS / Linux:**
```bash
source .venv/bin/activate
pip install fastapi uvicorn streamlit requests joblib scikit-learn sentence-transformers nltk
```

> **Note:** On first run, `app.py` downloads NLTK corpora (`stopwords`, `wordnet`, `omw-1.4`) and the `all-MiniLM-L6-v2` model from Hugging Face.

### 3. Start the FastAPI backend
Open a terminal and run:
```bash
uvicorn app:app --reload
```
The API server starts at `http://127.0.0.1:8000`.

### 4. Start the Streamlit UI
Open a second terminal (with the virtual environment activated) and run:
```bash
streamlit run ui.py
```
Streamlit will open in your browser at `http://localhost:8501`.

---

## 📡 API Reference

### `POST /predict`

**Request Body** (`application/json`):
```json
{
  "text": "The national statistics office released its quarterly report on Tuesday..."
}
```

**Response** (`200 OK`):
```json
{
  "prediction": "Real News",
  "confidence": 84.5
}
```

---

## ⚠️ Limitations & Disclaimer

- Evaluates linguistic and stylistic writing patterns rather than verifying factual claims against external knowledge bases.
- Works best on English news-style articles and reflects the distribution of the training datasets (`Fake.csv` / `True.csv`).
- Designed as an automated first-pass screening aid—not a replacement for human judgment or independent fact-checking.
