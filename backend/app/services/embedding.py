import spacy
import numpy as np

class EmbeddingService:
    def __init__(self, model_name: str = "en_core_web_md"):
        try:
            self.nlp = spacy.load(model_name)
        except OSError:
            spacy.cli.download(model_name)
            self.nlp = spacy.load(model_name)

    def encode(self, text: str) -> np.ndarray:
        return self.nlp(text).vector

embedding_service = EmbeddingService()
