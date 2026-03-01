from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel

from src.spam_detector import SpamDetector

MODEL_PATH = "models/spam_model.joblib"
app = FastAPI(title="AI Spam Mail Detector", version="1.0.0")


class PredictRequest(BaseModel):
    text: str


class PredictResponse(BaseModel):
    label: str
    spam_probability: float


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/predict", response_model=PredictResponse)
def predict(req: PredictRequest) -> PredictResponse:
    detector = SpamDetector.load(MODEL_PATH)
    pred = detector.predict([req.text])[0]
    prob = detector.predict_proba_spam([req.text])[0]
    return PredictResponse(label="spam" if pred == 1 else "ham", spam_probability=prob)
