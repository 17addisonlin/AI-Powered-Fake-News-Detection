# app/main.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from app.models import FakeNewsModel

app = FastAPI()
model = FakeNewsModel()

class NewsInput(BaseModel):
    text: str

@app.post("/predict/")
def predict_fake_news(news: NewsInput):
    label, confidence = model.predict(news.text)
    return {
        "prediction": label,
        "confidence": confidence
    }
