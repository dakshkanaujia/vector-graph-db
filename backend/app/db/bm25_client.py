import pickle
import os
import logging
from rank_bm25 import BM25Okapi
import numpy as np

logger = logging.getLogger(__name__)

class BM25Client:
    def __init__(self):
        self.index_path = "bm25_index.pkl"
        self.corpus = [] # List of list of tokens
        self.doc_ids = [] # List of doc_ids corresponding to corpus
        self.bm25 = None
        
        self._load()

    def _load(self):
        if os.path.exists(self.index_path):
            try:
                with open(self.index_path, "rb") as f:
                    data = pickle.load(f)
                    self.corpus = data.get("corpus", [])
                    self.doc_ids = data.get("doc_ids", [])
                    if self.corpus:
                        self.bm25 = BM25Okapi(self.corpus)
                    logger.info(f"Loaded BM25 index with {len(self.corpus)} documents.")
            except Exception as e:
                logger.error(f"Failed to load BM25 index: {e}")
                self.corpus = []
                self.doc_ids = []
                self.bm25 = None
        else:
            logger.info("No existing BM25 index found. Starting fresh.")

    def _save(self):
        try:
            with open(self.index_path, "wb") as f:
                pickle.dump({
                    "corpus": self.corpus,
                    "doc_ids": self.doc_ids
                }, f)
            logger.info("Saved BM25 index.")
        except Exception as e:
            logger.error(f"Failed to save BM25 index: {e}")

    def add_documents(self, ids: list, texts: list):
        """
        ids: list of document IDs
        texts: list of preprocessed space-separated strings (or list of tokens)
        """
        new_tokens_list = []
        for text in texts:
            if isinstance(text, str):
                tokens = text.split()
            else:
                tokens = text
            new_tokens_list.append(tokens)
            
        self.corpus.extend(new_tokens_list)
        self.doc_ids.extend(ids)
        
        # Rebuild index
        # Optimization: For very large corpus, this is slow. 
        # But for Hackathon/MVP size, it's fine.
        if self.corpus:
            self.bm25 = BM25Okapi(self.corpus)
            
        self._save()

    def query(self, query_tokens: list, top_k: int = 10):
        if not self.bm25:
            return []
            
        scores = self.bm25.get_scores(query_tokens)
        # scores is a numpy array
        
        # Get top_k indices
        top_n = np.argsort(scores)[::-1][:top_k]
        
        results = []
        for idx in top_n:
            if scores[idx] > 0:
                results.append({
                    "id": self.doc_ids[idx],
                    "score": float(scores[idx])
                })
                
        return results

    def reset(self):
        self.corpus = []
        self.doc_ids = []
        self.bm25 = None
        self._save()

bm25_client = BM25Client()
