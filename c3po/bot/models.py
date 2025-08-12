from typing import List, Dict

import google.generativeai as genai
from sentence_transformers import SentenceTransformer, CrossEncoder

from config.constants import Config

# Configure the Gemini client
if Config.MODEL_PROVIDER == "gemini" and Config.GEMINI_API_KEY:
    genai.configure(api_key=Config.GEMINI_API_KEY)


class GenerativeModel:
    def generate(self, prompt: str) -> str:
        raise NotImplementedError

    def embed(self, texts: List[str]) -> List[List[float]]:
        raise NotImplementedError

    def rerank(self, query: str, candidates: List[Dict]) -> List[Dict]:
        raise NotImplementedError


class GeminiModel(GenerativeModel):
    def __init__(self, embedding_model="models/embedding-001", generation_model="gemini-pro",
                 rerank_model="models/reranker-001"):
        self.embedding_model = embedding_model
        self.generation_model = generation_model
        self.rerank_model = rerank_model

    def generate(self, prompt: str) -> str:
        model = genai.GenerativeModel(self.generation_model)
        response = model.generate_content(prompt)
        return response.text

    def embed(self, texts: List[str]) -> List[List[float]]:
        response = genai.embed_content(
            model=self.embedding_model,
            content=texts,
            task_type="retrieval_document"
        )
        return response["embedding"]

    def rerank(self, query: str, candidates: List[Dict]) -> List[Dict]:
        # The Gemini reranker API is not yet available.
        # We will use a cross-encoder for now.
        # Once the API is available, we can switch to it.
        cross_encoder = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
        pairs = [[query, c["text"]] for c in candidates]
        scores = cross_encoder.predict(pairs)
        for c, s in zip(candidates, scores):
            c["rerank_score"] = float(s)
        candidates.sort(key=lambda x: x["rerank_score"], reverse=True)
        return candidates


class HuggingFaceModel(GenerativeModel):
    def __init__(self, embedding_model="sentence-transformers/all-mpnet-base-v2",
                 rerank_model="cross-encoder/ms-marco-MiniLM-L-6-v2"):
        self.embedding_model = SentenceTransformer(embedding_model)
        self.rerank_model = CrossEncoder(rerank_model)

    def generate(self, prompt: str) -> str:
        # Implement generation using a Hugging Face model
        raise NotImplementedError

    def embed(self, texts: List[str]) -> List[List[float]]:
        return self.embedding_model.encode(texts, convert_to_numpy=True).tolist()

    def rerank(self, query: str, candidates: List[Dict]) -> List[Dict]:
        pairs = [[query, c["text"]] for c in candidates]
        scores = self.rerank_model.predict(pairs)
        for c, s in zip(candidates, scores):
            c["rerank_score"] = float(s)
        candidates.sort(key=lambda x: x["rerank_score"], reverse=True)
        return candidates


def get_model() -> GenerativeModel:
    if Config.MODEL_PROVIDER == "gemini":
        return GeminiModel()
    elif Config.MODEL_PROVIDER == "huggingface":
        return HuggingFaceModel()
    else:
        raise ValueError(f"Unknown model provider: {Config.MODEL_PROVIDER}")
