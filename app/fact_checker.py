from __future__ import annotations

from dataclasses import dataclass
from typing import List
from urllib.parse import quote

import requests
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer


@dataclass
class Evidence:
    title: str
    snippet: str
    url: str


class WikipediaEvidenceRetriever:
    def __init__(self, timeout: int = 10):
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "FakeNewsDetection/1.0 (contact: localdev@example.com)"
            }
        )

    def search(self, query: str, limit: int = 3) -> List[str]:
        params = {"action": "query", "list": "search", "srsearch": query, "format": "json"}
        response = self.session.get(
            "https://en.wikipedia.org/w/api.php", params=params, timeout=self.timeout
        )
        response.raise_for_status()
        data = response.json()
        return [item["title"] for item in data.get("query", {}).get("search", [])[:limit]]

    def summary(self, title: str) -> Evidence | None:
        encoded = quote(title.replace(" ", "_"))
        url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{encoded}"
        response = self.session.get(url, timeout=self.timeout)
        if response.status_code != 200:
            return None
        data = response.json()
        snippet = data.get("extract")
        if not snippet:
            return None
        source_url = (
            data.get("content_urls", {})
            .get("desktop", {})
            .get("page", f"https://en.wikipedia.org/wiki/{encoded}")
        )
        return Evidence(title=title, snippet=snippet, url=source_url)

    def fetch_evidence(self, claim: str, limit: int = 3) -> List[Evidence]:
        titles = self.search(claim, limit=limit)
        evidence = []
        for title in titles:
            item = self.summary(title)
            if item:
                evidence.append(item)
        return evidence


class ClaimVerifier:
    def __init__(self, model_name: str = "facebook/bart-large-mnli"):
        self.model_name = model_name
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        self.model = AutoModelForSequenceClassification.from_pretrained(model_name)
        self.device = self._get_device()
        self.model.to(self.device)
        self.model.eval()

        label_map = {label.lower(): idx for idx, label in self.model.config.id2label.items()}
        self.entail_idx = label_map.get("entailment", 2)
        self.contra_idx = label_map.get("contradiction", 0)
        self.neutral_idx = label_map.get("neutral", 1)

    @staticmethod
    def _get_device() -> torch.device:
        if torch.backends.mps.is_available():
            return torch.device("mps")
        if torch.cuda.is_available():
            return torch.device("cuda")
        return torch.device("cpu")

    def score(self, premise: str, hypothesis: str) -> dict:
        inputs = self.tokenizer(
            premise,
            hypothesis,
            return_tensors="pt",
            truncation=True,
            max_length=512,
        )
        inputs = {key: value.to(self.device) for key, value in inputs.items()}
        with torch.no_grad():
            logits = self.model(**inputs).logits
        probs = torch.softmax(logits, dim=-1).squeeze(0)
        return {
            "entailment": probs[self.entail_idx].item(),
            "contradiction": probs[self.contra_idx].item(),
            "neutral": probs[self.neutral_idx].item(),
        }


def verify_claim(
    claim: str,
    retriever: WikipediaEvidenceRetriever,
    verifier: ClaimVerifier,
    evidence_limit: int = 3,
) -> dict:
    evidence = retriever.fetch_evidence(claim, limit=evidence_limit)
    if not evidence:
        return {
            "label": "Not enough info",
            "confidence": 0.0,
            "evidence": [],
        }

    best_supported = (0.0, None)
    best_refuted = (0.0, None)
    best_neutral = (0.0, None)

    for item in evidence:
        scores = verifier.score(item.snippet, claim)
        if scores["entailment"] > best_supported[0]:
            best_supported = (scores["entailment"], item)
        if scores["contradiction"] > best_refuted[0]:
            best_refuted = (scores["contradiction"], item)
        if scores["neutral"] > best_neutral[0]:
            best_neutral = (scores["neutral"], item)

    supported_score, supported_item = best_supported
    refuted_score, refuted_item = best_refuted
    neutral_score, neutral_item = best_neutral

    label_scores = {
        "Supported": (supported_score, supported_item),
        "Refuted": (refuted_score, refuted_item),
        "Not enough info": (neutral_score, neutral_item),
    }

    label, (confidence, picked) = max(label_scores.items(), key=lambda item: item[1][0])

    evidence_payload = []
    if picked:
        evidence_payload.append(
            {"title": picked.title, "snippet": picked.snippet, "url": picked.url}
        )

    return {
        "label": label,
        "confidence": float(confidence),
        "evidence": evidence_payload,
    }
