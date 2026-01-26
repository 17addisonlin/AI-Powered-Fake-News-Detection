# Import necessary libraries from FastAPI
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from app.models import FakeNewsModel  # Import the model for prediction
from app.utils import extract_text_from_url  # Import utility function to extract text from URLs

# Initialize FastAPI app
app = FastAPI()

# Initialize the fake news detection model
model = FakeNewsModel()

# Create a Pydantic model for input data
class NewsInput(BaseModel):
    text: str  # Text input from the user
    url: str = None  # URL input (optional)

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

# Home endpoint to check if the API is working
@app.get("/")
def read_root():
    return {"message": "Welcome to the AI Powered Fake News Detection API!"}
