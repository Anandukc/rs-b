"""
ML Model Loader — Singleton pattern
Loads spaCy and sentence-transformers models once at application startup.
"""
import spacy
from sentence_transformers import SentenceTransformer
import config


class ModelLoader:
    """Singleton that holds all ML models in memory."""
    _instance = None
    _nlp = None
    _embedder = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def load(self):
        """Load all models. Call once at startup."""
        if self._nlp is None:
            print(f"[ModelLoader] Loading spaCy model: {config.SPACY_MODEL}")
            self._nlp = spacy.load(config.SPACY_MODEL)
        if self._embedder is None:
            print(f"[ModelLoader] Loading sentence-transformer: {config.SENTENCE_TRANSFORMER_MODEL}")
            self._embedder = SentenceTransformer(config.SENTENCE_TRANSFORMER_MODEL)
        print("[ModelLoader] All models loaded successfully.")

    @property
    def nlp(self):
        """Return the spaCy NLP pipeline."""
        if self._nlp is None:
            self.load()
        return self._nlp

    @property
    def embedder(self):
        """Return the SentenceTransformer model."""
        if self._embedder is None:
            self.load()
        return self._embedder


# Global singleton instance
model_loader = ModelLoader()


def get_nlp():
    """Dependency: returns spaCy NLP pipeline."""
    return model_loader.nlp


def get_embedder():
    """Dependency: returns SentenceTransformer model."""
    return model_loader.embedder
