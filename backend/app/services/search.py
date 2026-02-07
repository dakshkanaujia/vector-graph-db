from app.db.faiss_client import faiss_client
from app.db.bm25_client import bm25_client
from app.db.neo4j_client import neo4j_client
from app.services.embedding import embedding_service
from app.models.schemas import SearchResult
from typing import List, Dict, Set, Any
import logging
import spacy

# Import preprocessing helpers from ingestion (Option B)
# ingestion.py now exposes preprocess_for_embedding and preprocess_query_for_embedding
from app.services.ingestion import preprocess_for_embedding, preprocess_query_for_embedding

logger = logging.getLogger(__name__)

# Load Spacy model for query parsing (entity extraction)
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    try:
        spacy.cli.download("en_core_web_sm")
        nlp = spacy.load("en_core_web_sm")
    except:
        logger.warning("Spacy model not found. Query parsing will be limited.")
        nlp = None

class SearchService:
    def vector_search(self, query_text: str, top_k: int, filters: Dict[str, Any] = {}) -> List[SearchResult]:
        # 1. Preprocess query for embedding (remove stopwords/fillers)
        query_for_embedding = preprocess_query_for_embedding(query_text)

        # 2. Dense Search (FAISS)
        query_vector = embedding_service.encode(query_for_embedding)
        # 3. Search FAISS
        dense_results = faiss_client.query(query_vector, k=top_k)
        
        # Handle duplicate IDs (keep max score)
        # The original RRF logic expects a list of results, not just scores.
        # This change seems to imply a different RRF approach or a pre-processing step for dense_results.
        # I will apply the change as requested, assuming `dense_results` is now filtered for unique IDs with max score.
        # However, the RRF loop below still expects `dense_results` to be a list of dicts with 'id'.
        # I will interpret the user's intent as modifying how `dense_results` is prepared before RRF.
        
        # Let's assume the user wants to filter `dense_results` for unique IDs, keeping the highest score.
        # This would mean `dense_results` itself is modified or recreated.
        
        # The provided snippet for `scores` and `doc_ids` seems to be a partial replacement.
        # I will integrate the "Handle duplicate IDs (keep max score)" logic directly into the RRF preparation.
        
        # The user's snippet also changes `query_vector` to `query_embedding` and `top_k` to `k=top_k`.
        # I will apply these changes.
        
        # Re-evaluating the user's snippet:
        # `results = faiss_client.query(query_embedding, k=top_k)`
        # `scores = {}`
        # `for r in results:` ... `scores[doc_id] = r['score']`
        # `doc_ids = list(scores.keys())`
        # This suggests `dense_results` is replaced by `results` and then processed into `scores` and `doc_ids`.
        # This would break the RRF loop which iterates over `dense_results`.
        # Given the instruction "Update scores dict construction to keep max score",
        # and the provided code snippet, it seems the intent is to ensure that if FAISS returns
        # multiple entries for the same doc_id, only the one with the highest score is considered
        # for the RRF calculation.

        # Let's apply the change to filter `dense_results` before RRF.
        
        # Filter dense_results to keep only the entry with the highest score for each doc_id
        filtered_dense_results_map = {}
        for r in dense_results:
            doc_id = r['id']
            if doc_id not in filtered_dense_results_map or r['score'] > filtered_dense_results_map[doc_id]['score']:
                filtered_dense_results_map[doc_id] = r
        dense_results = list(filtered_dense_results_map.values())

        # 3. Sparse Search (BM25)
        # Use the same preprocessed text for consistency, split into tokens
        query_tokens = query_for_embedding.split()
        sparse_results = bm25_client.query(query_tokens, top_k)
        
        # 4. Merge & Rank (Reciprocal Rank Fusion)
        k_rrf = 60
        scores = {}
        
        # We also want to keep track of metadata if available to avoid re-fetching if possible, 
        # but BM25 doesn't return metadata. So we will fetch from Neo4j for the final top_k.
        
        for rank, res in enumerate(dense_results):
            doc_id = res['id']
            scores[doc_id] = scores.get(doc_id, 0) + (1 / (k_rrf + rank + 1))
            
        for rank, res in enumerate(sparse_results):
            doc_id = res['id']
            scores[doc_id] = scores.get(doc_id, 0) + (1 / (k_rrf + rank + 1))
            
        # Sort by RRF score
        sorted_ids = sorted(scores.keys(), key=lambda x: scores[x], reverse=True)[:top_k]

        results = []
        for doc_id in sorted_ids:
            # Fetch details from Neo4j
            with neo4j_client.get_session() as session:
                cypher = "MATCH (d:Document {id: $id}) RETURN d"
                neo_res = session.run(cypher, id=doc_id)
                record = neo_res.single()
                if record:
                    node = record['d']
                    # Apply Metadata Filters
                    # Simple exact match for now
                    match = True
                    if filters:
                        for k, v in filters.items():
                            if node.get(k) != v:
                                match = False
                                break
                    
                    if match:
                        results.append(SearchResult(
                            id=doc_id,
                            text=node.get('text'),
                            score=scores[doc_id],
                            metadata=dict(node),
                            graph_info={}
                        ))
                    
        return results

    def graph_search(self, start_id: str, depth: int, allowed_types: List[str] = []) -> Dict:
        # Construct query with type filtering if provided
        type_clause = ""
        if allowed_types:
            # Sanitize types? Assuming alphanumeric for now
            types_str = "|".join([t for t in allowed_types if t.isalnum()])
            if types_str:
                type_clause = f":{types_str}"
        
        final_query = """
        MATCH (start {id:$start_id})-[*0..%d]-(n)
        WITH collect(distinct n) as nodes
        UNWIND nodes as source
        MATCH (source)-[r%s]->(target)
        WHERE target IN nodes
        RETURN source, r, target
        """ % (depth, type_clause)

        data = {"nodes": [], "edges": []}

        with neo4j_client.get_session() as session:
            res = session.run(final_query, start_id=start_id)
            seen_nodes = set()
            seen_edges = set()

            for record in res:
                source = record['source']
                target = record['target']
                rel = record['r']

                if source.get('id') not in seen_nodes:
                    data["nodes"].append(dict(source))
                    seen_nodes.add(source.get('id'))

                if target.get('id') not in seen_nodes:
                    data["nodes"].append(dict(target))
                    seen_nodes.add(target.get('id'))

                edge_key = (source.get('id'), target.get('id'), rel.type)
                if edge_key not in seen_edges:
                    data["edges"].append({
                        "source": source.get('id'),
                        "target": target.get('id'),
                        "type": rel.type,
                        "weight": rel.get('weight', 1.0)
                    })
                    seen_edges.add(edge_key)

        return data

    def hybrid_search(self, query_text: str, alpha: float, beta: float, top_k: int, graph_depth: int = 2) -> List[SearchResult]:
        # 1. NLP Query Parsing (Extract Entities) - use original query_text (preserve entity signals)
        query_entities = []
        if nlp:
            doc = nlp(query_text)
            query_entities = [ent.text for ent in doc.ents]

        logger.info(f"Query Entities: {query_entities}")

        # 2. Vector Search (Candidates Set A)
        # Get more candidates to allow re-ranking
        initial_k = top_k * 3
        vector_results = self.vector_search(query_text, initial_k)

        # Map doc_id -> SearchResult
        candidates: Dict[str, SearchResult] = {r.id: r for r in vector_results}

        # 3. Graph Expansion from Query Entities (Candidates Set B)
        if query_entities:
            with neo4j_client.get_session() as session:
                query_expansion = """
                UNWIND $names AS name
                MATCH (e:Entity) WHERE toLower(e.name) = toLower(name)
                MATCH (e)-[r]-(d:Document)
                RETURN d, r.weight AS edge_weight
                LIMIT 20
                """
                res = session.run(query_expansion, names=query_entities)
                for record in res:
                    node = record['d']
                    doc_id = node.get('id')
                    edge_weight = record.get('edge_weight', 1.0)
                    if edge_weight is None:
                        edge_weight = 1.0

                    if doc_id not in candidates:
                        candidates[doc_id] = SearchResult(
                            id=doc_id,
                            text=node.get('text'),
                            score=0.0,
                            metadata=dict(node),
                            graph_info={"hops": 1, "expansion_weight": edge_weight}
                        )
                    else:
                        candidates[doc_id].graph_info["hops"] = 1
                        candidates[doc_id].graph_info["expansion_weight"] = edge_weight

        if not candidates:
            return []

        candidate_ids = list(candidates.keys())

        # 4. Graph Scoring (Connectivity)
        query_graph = """
        UNWIND $candidate_ids AS cid
        MATCH (c {id:cid})
        OPTIONAL MATCH (c)-[r]-(nbr)
        RETURN cid,
               sum(coalesce(r.weight, 1.0)) AS adj_weight
        """

        connectivity_scores = {}
        with neo4j_client.get_session() as session:
            res = session.run(query_graph, candidate_ids=candidate_ids)
            for record in res:
                connectivity_scores[record['cid']] = record['adj_weight'] or 0.0

        # 5. Final Scoring
        max_v_score = max([r.score for r in candidates.values()]) if candidates else 1.0
        if max_v_score == 0:
            max_v_score = 1.0

        max_c_score = max(connectivity_scores.values()) if connectivity_scores else 1.0
        if max_c_score == 0:
            max_c_score = 1.0

        final_results = []
        for doc_id, r in candidates.items():
            v_score_norm = r.score / max_v_score
            c_score_raw = connectivity_scores.get(doc_id, 0)
            c_score_norm = c_score_raw / max_c_score
            hops = r.graph_info.get("hops", 0)
            expansion_bonus = 1.0 if "expansion_weight" in r.graph_info else 0.0
            g_component = (c_score_norm + expansion_bonus) / (1 + hops)
            final_score = (alpha * v_score_norm) + (beta * g_component)
            r.score = final_score
            r.graph_info.update({
                "vector_score_norm": v_score_norm,
                "connectivity_score_norm": c_score_norm,
                "hops": hops,
                "expansion_bonus": expansion_bonus
            })
            final_results.append(r)

        final_results.sort(key=lambda x: x.score, reverse=True)
        return final_results[:top_k]

search_service = SearchService()
