# Import necessary libraries from FastAPI
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from app.fact_checker import ClaimVerifier, WikipediaEvidenceRetriever, verify_claim
from app.models import FakeNewsModel  # Import the model for prediction
from app.utils import extract_text_from_url  # Import utility function to extract text from URLs

# Initialize FastAPI app
app = FastAPI()

# Template + static assets setup
BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
templates = Jinja2Templates(directory=str(PROJECT_ROOT / "templates"))
app.mount("/static", StaticFiles(directory=str(PROJECT_ROOT / "static")), name="static")

# Initialize the fake news detection model
model = FakeNewsModel()
retriever = WikipediaEvidenceRetriever()
verifier: Optional[ClaimVerifier] = None

# Create a Pydantic model for input data
class NewsInput(BaseModel):
    text: str  # Text input from the user
    url: Optional[str] = None  # URL input (optional)


class ClaimInput(BaseModel):
    claim: str

# Prediction endpoint for text input or URL input
@app.post("/predict/")
def predict_fake_news(news: NewsInput):
    # If URL is provided, extract the text from the URL
    if news.url:
        try:
            news.text = extract_text_from_url(news.url)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Error extracting text from URL: {str(e)}")
    
    # If no text or URL is provided, return an error
    if not news.text:
        raise HTTPException(status_code=400, detail="No text or URL provided.")
    
    # Make the prediction using the model
    label, confidence = model.predict(news.text)
    
    # Return the prediction and confidence score
    return {
        "prediction": label,
        "confidence": confidence
    }


@app.post("/fact-check/")
def fact_check(claim_input: ClaimInput):
    if not claim_input.claim or not claim_input.claim.strip():
        raise HTTPException(status_code=400, detail="No claim provided.")

    global verifier
    if verifier is None:
        verifier = ClaimVerifier()

    result = verify_claim(claim_input.claim.strip(), retriever, verifier)
    return result

# UI home
@app.get("/")
def ui_home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

# Health endpoint to check if the API is working
@app.get("/health")
def read_root():
    return {"message": "AI Powered Fake News Detection API is up."}
