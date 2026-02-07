import faiss
import numpy as np
import pickle
import os
from app.core.config import settings

class FAISSClient:
    def __init__(self):
        self.index_path = "faiss_index.bin"
        self.metadata_path = "faiss_metadata.pkl"
        self.dimension = 300  # en_core_web_md dimension
        
        if os.path.exists(self.index_path):
            self.index = faiss.read_index(self.index_path)
            with open(self.metadata_path, "rb") as f:
                self.metadata_store = pickle.load(f)
        else:
            self.index = faiss.IndexFlatIP(self.dimension) # Inner Product (Cosine Similarity if normalized)
            self.metadata_store = {}

    def add_nodes(self, ids, embeddings, metadatas):
        # embeddings should be a numpy array of float32
        embeddings = np.array(embeddings).astype('float32')
        faiss.normalize_L2(embeddings) # Normalize for cosine similarity
        
        faiss.normalize_L2(embeddings) # Normalize for cosine similarity
        
        start_idx = self.index.ntotal
        self.index.add(embeddings)
        
        for i, (id_str, meta) in enumerate(zip(ids, metadatas)):
            self.metadata_store[start_idx + i] = {
                "id": id_str,
                "metadata": meta
            }
            
        self._save()

    def query(self, query_embedding, k=10):
        query_embedding = np.array([query_embedding]).astype('float32')
        faiss.normalize_L2(query_embedding)
        
        faiss.normalize_L2(query_embedding)
        
        distances, indices = self.index.search(query_embedding, k)
        
        results = []
        for dist, idx in zip(distances[0], indices[0]):
            # Cast idx to int just in case
            idx = int(idx)
            if idx != -1 and idx in self.metadata_store:
                item = self.metadata_store[idx]
                results.append({
                    "id": item["id"],
                    "score": float(dist),
                    "metadata": item["metadata"]
                })
        return results
        return results

    def _save(self):
        faiss.write_index(self.index, self.index_path)
        with open(self.metadata_path, "wb") as f:
            pickle.dump(self.metadata_store, f)

    def delete_node(self, doc_id: str):
        # FAISS doesn't support easy deletion by ID unless we use IDMap, but we are using IndexFlatIP.
        # However, we can remove by ID if we track the IDs.
        # Since we are using a simple IndexFlatIP, we can't easily remove from the index without rebuilding it 
        # or using an IDMap wrapper.
        # But wait, `remove_ids` is supported if we use `IndexIDMap`.
        # Our init uses `IndexFlatIP`.
        
        # Workaround for Hackathon: 
        # We will just remove from metadata_store. The vector will remain but won't be findable.
        # In `query`, we check `if idx in self.metadata_store`.
        # So removing from metadata_store is sufficient to "hide" it.
        
        keys_to_remove = []
        for k, v in self.metadata_store.items():
            if v['id'] == doc_id:
                keys_to_remove.append(k)
        
        for k in keys_to_remove:
            del self.metadata_store[k]
            
        self._save()
        print(f"Deleted {len(keys_to_remove)} chunks for doc_id {doc_id} from FAISS metadata.")

    def reset(self):
        self.index = faiss.IndexFlatIP(self.dimension)
        self.metadata_store = {}
        self._save()

faiss_client = FAISSClient()
