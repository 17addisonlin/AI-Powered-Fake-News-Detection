# app/models.py
import os
from pathlib import Path
from typing import Optional

import torch
from transformers import DistilBertForSequenceClassification, DistilBertTokenizer

class FakeNewsModel:
    def __init__(self, model_path: Optional[str] = None):
        default_local = Path(__file__).resolve().parent.parent / "models" / "fakenews-distilbert"
        resolved_path = model_path or os.getenv("FAKE_NEWS_MODEL_PATH")

        if resolved_path and Path(resolved_path).exists():
            self.model_name = resolved_path
        elif default_local.exists():
            self.model_name = str(default_local)
        else:
            self.model_name = "distilbert-base-uncased"

        self.model = DistilBertForSequenceClassification.from_pretrained(self.model_name)
        self.tokenizer = DistilBertTokenizer.from_pretrained(self.model_name)
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model.to(self.device)
        self.model.eval()

    def predict(self, text: str):
        inputs = self.tokenizer(
            text,
            return_tensors="pt",
            truncation=True,
            padding=True,
            max_length=512,
        )
        inputs = {key: value.to(self.device) for key, value in inputs.items()}
        with torch.no_grad():
            logits = self.model(**inputs).logits
        probabilities = torch.nn.functional.softmax(logits, dim=-1)
        pred_idx = probabilities.argmax(dim=-1).item()
        confidence = probabilities[0][pred_idx].item()
        label = self.model.config.id2label.get(pred_idx, "fake" if pred_idx == 1 else "real")
        label = label.lower()
        return label, confidence
