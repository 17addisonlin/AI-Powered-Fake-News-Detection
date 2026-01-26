# app/models.py
from transformers import DistilBertTokenizer, DistilBertForSequenceClassification
import torch

class FakeNewsModel:
    def __init__(self):
        self.model_name = "distilbert-base-uncased"
        self.model = DistilBertForSequenceClassification.from_pretrained(self.model_name)
        self.tokenizer = DistilBertTokenizer.from_pretrained(self.model_name)

    def predict(self, text: str):
        inputs = self.tokenizer(text, return_tensors="pt", truncation=True, padding=True, max_length=512)
        with torch.no_grad():
            logits = self.model(**inputs).logits
        probabilities = torch.nn.functional.softmax(logits, dim=-1)
        confidence = probabilities.max().item()
        label = "fake" if probabilities[0][1] > 0.5 else "real"
        return label, confidence
