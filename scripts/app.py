from flask import Flask, request, jsonify
import joblib
import os
import re
import redis
import psycopg2
from psycopg2.extras import RealDictCursor
import numpy as np
import time

app = Flask(__name__)

# --- Load Model and Vectorizer ---
MODEL_PATH = '/app/models/logistic_regression.pkl'
VECTORIZER_PATH = '/app/models/tfidf_vectorizer.pkl'

if not os.path.exists(MODEL_PATH) or not os.path.exists(VECTORIZER_PATH):
    raise RuntimeError("❌ Model or Vectorizer not found in /app/models")

model = joblib.load(MODEL_PATH)
vectorizer = joblib.load(VECTORIZER_PATH)

# --- Connect to Redis ---
REDIS_HOST = os.environ.get("REDIS_HOST", "sentiment_redis_lr")
REDIS_PORT = int(os.environ.get("REDIS_PORT", 6399))
r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=0, decode_responses=True)

# --- Connect to PostgreSQL ---
DB_HOST = os.environ.get("DB_HOST", "sentiment_db_lr")
DB_NAME = os.environ.get("DB_NAME", "sentiment_db")
DB_USER = os.environ.get("DB_USER", "postgres")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "postgres")

def get_db_connection():
    return psycopg2.connect(
        host=DB_HOST,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        cursor_factory=RealDictCursor
    )

# --- Initialize DB safely with retries ---
def init_db(retries=5, delay=5):
    for attempt in range(1, retries+1):
        try:
            with get_db_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                    CREATE TABLE IF NOT EXISTS predictions (
                        id SERIAL PRIMARY KEY,
                        text TEXT NOT NULL,
                        sentiment VARCHAR(10) NOT NULL,
                        confidence FLOAT NOT NULL,
                        created_at TIMESTAMP DEFAULT NOW()
                    )
                    """)
                    conn.commit()
            print("✅ Database initialized")
            return
        except Exception as e:
            print(f"⚠️ Could not initialize DB (attempt {attempt}/{retries}): {e}")
            time.sleep(delay)
    raise RuntimeError("❌ Failed to connect to DB after multiple retries")

# --- Preprocessing ---
def preprocess_text(text: str) -> str:
    text = re.sub(r'https?:\/\/\S+|www\.\S+', '', text)  # remove urls
    text = re.sub(r'@\w+', '', text)                     # remove mentions
    text = re.sub(r'#\w+', '', text)                     # remove hashtags
    text = re.sub(r'[^a-zA-Z\s]', '', text)             # remove special chars
    return text.strip().lower()

# --- Health endpoint ---
@app.route("/health")
def health():
    return {"status": "ok"}, 200

# --- Predict endpoint ---
@app.route("/predict", methods=["POST"])
def predict():
    data = request.get_json()
    text = data.get("text", "").strip()
    if not text:
        return jsonify({"error": "No text provided"}), 400

    # --- Check Redis Cache ---
    cached = r.get(text)
    if cached:
        sentiment, confidence = cached.split("|")
        return jsonify({"sentiment": sentiment, "confidence": float(confidence), "cached": True})

    # --- Preprocess & Predict ---
    cleaned_text = preprocess_text(text)
    X = vectorizer.transform([cleaned_text])
    pred = model.predict(X)[0]
    confidence = float(np.max(model.predict_proba(X)))
    sentiment = "POSITIVE" if pred == 1 else "NEGATIVE"

    # --- Save to Redis ---
    r.set(text, f"{sentiment}|{confidence}", ex=3600)  # cache for 1 hour

    # --- Save to PostgreSQL ---
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO predictions (text, sentiment, confidence) VALUES (%s, %s, %s)",
                    (text, sentiment, confidence)
                )
                conn.commit()
    except Exception as e:
        print("⚠️ Error saving to database:", e)

    return jsonify({"sentiment": sentiment, "confidence": round(confidence, 4), "cached": False})

# --- Startup ---
if __name__ == "__main__":
    print("🚀 Starting Flask app...")
    init_db()
    app.run(host="0.0.0.0", port=5000)
