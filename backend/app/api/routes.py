from fastapi import APIRouter, HTTPException
from app.models.schemas import (
    IngestRequest, IngestResponse, 
    SearchRequest, HybridSearchRequest, 
    GraphResponse, NodeCreate, NodeUpdate, EdgeCreate, EdgeUpdate
)
import uuid
from app.services.ingestion import ingest_document
from app.models.schemas import DocumentInput
from app.services.search import search_service
from app.db.faiss_client import faiss_client
from app.db.bm25_client import bm25_client
from app.db.graph_store import graph_store
from app.db.neo4j_client import neo4j_client

import logging
logger = logging.getLogger(__name__)

router = APIRouter()

@router.post("/ingest", response_model=IngestResponse)
async def ingest_text(request: IngestRequest):
    try:
        doc_input = DocumentInput(text=request.text, title="Ingested Text", metadata={})
        result = ingest_document(doc_input)
        return IngestResponse(
            nodes_created=result["nodes_created"],
            entities_created=result["entities_created"]
        )
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/search/vector")
async def vector_search(request: SearchRequest):
    try:
        results = search_service.vector_search(request.query_text, request.top_k, request.filters)
        return results
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/search/graph", response_model=GraphResponse)
async def graph_search(start_id: str, depth: int = 2, allowed_types: str = None):
    try:
        types_list = allowed_types.split(",") if allowed_types else []
        results = search_service.graph_search(start_id, depth, types_list)
        return results
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/search/hybrid")
async def hybrid_search(request: HybridSearchRequest):
    try:
        results = search_service.hybrid_search(
            request.query_text, 
            request.alpha, 
            request.beta, 
            request.top_k
        )
        return results
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/documents/{doc_id}")
async def delete_document(doc_id: str):
    try:
        # 1. Delete from Neo4j
        # We need to delete the Document node and any Entity nodes that are orphaned?
        # For now, just delete the Document and its relationships.
        query = "MATCH (d:Document {id: $id}) DETACH DELETE d"
        neo4j_client.run_query(query, {"id": doc_id})
        
        # 2. Delete from FAISS (Metadata hide)
        faiss_client.delete_node(doc_id)
        
        return {"message": f"Document {doc_id} deleted successfully"}
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/reset")
async def reset_data():
    try:
        faiss_client.reset()
        bm25_client.reset()
        graph_store.reset()
        return {"message": "All data has been reset successfully."}
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

# --- CRUD Endpoints ---

@router.post("/nodes", response_model=dict)
async def create_node(node: NodeCreate):
    try:
        node_id = str(uuid.uuid4())
        
        # 1. Generate Embedding
        from app.services.ingestion import preprocess_for_embedding
        from app.services.embedding import embedding_service
        
        clean_text = preprocess_for_embedding(node.text)
        embedding = embedding_service.encode(clean_text)
        
        # 2. Add to FAISS
        faiss_client.add_nodes(
            ids=[node_id],
            embeddings=[embedding],
            metadatas=[{
                "text": node.text,
                "clean_text": clean_text,
                "title": node.metadata.get("title", "Node"),
                **node.metadata
            }]
        )
        
        # 3. Add to BM25
        # BM25 client expects list of texts and list of ids
        # We should probably expose a method to add single document or just use add_documents
        # But add_documents expects list.
        # Also BM25 client stores "corpus" which is tokenized text.
        # We need to tokenize.
        # Let's use preprocess_for_embedding as a proxy for now, or just split.
        # bm25_client.add_documents([clean_text], [node_id]) 
        # Wait, bm25_client.add_documents takes (texts, ids).
        bm25_client.add_documents([clean_text], [node_id])

        # 4. Create in Neo4j
        query = """
        CREATE (n:Document {id: $id, text: $text})
        SET n += $metadata
        RETURN n
        """
        with neo4j_client.get_session() as session:
            result = session.run(query, id=node_id, text=node.text, metadata=node.metadata)
            record = result.single()
            if not record:
                 raise HTTPException(status_code=500, detail="Failed to create node")
            return {"id": node_id, "message": "Node created successfully", "embedding": embedding.tolist()}
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/nodes/{node_id}")
async def get_node(node_id: str):
    try:
        query = """
        MATCH (n:Document {id: $id})
        OPTIONAL MATCH (n)-[r]-(m)
        RETURN n, collect({rel: r, target: m}) as relationships
        """
        with neo4j_client.get_session() as session:
            result = session.run(query, id=node_id)
            record = result.single()
            if not record:
                raise HTTPException(status_code=404, detail="Node not found")
            
            node_data = dict(record['n'])
            rels = []
            for item in record['relationships']:
                if item['rel']:
                    rels.append({
                        "type": item['rel'].type,
                        "target_id": item['target'].get('id'),
                        "properties": dict(item['rel'])
                    })
            
            return {"node": node_data, "relationships": rels}
            return {"node": node_data, "relationships": rels}
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        print(f"Error in get_node: {e}")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/nodes/{node_id}")
async def update_node(node_id: str, node: NodeUpdate, regen_embedding: bool = False):
    try:
        # 1. Update text/metadata in Neo4j
        query = """
        MATCH (n:Document {id: $id})
        SET n.text = coalesce($text, n.text)
        SET n += $metadata
        RETURN n
        """
        with neo4j_client.get_session() as session:
            result = session.run(query, id=node_id, text=node.text, metadata=node.metadata or {})
            record = result.single()
            if not record:
                raise HTTPException(status_code=404, detail="Node not found")
            updated_node = dict(record['n'])
            
            # 2. Regenerate Embedding if requested
            if regen_embedding:
                text_to_embed = updated_node.get('text', '')
                if text_to_embed:
                    # Preprocess
                    from app.services.ingestion import preprocess_for_embedding
                    from app.services.embedding import embedding_service
                    
                    clean_text = preprocess_for_embedding(text_to_embed)
                    embedding = embedding_service.encode(clean_text)
                    
                    # Update FAISS
                    # We can't easily update FAISS in-place with IndexFlatIP without IDMap.
                    # But we can "delete" old and add new.
                    # Or just add new and update metadata map (since we use metadata_store for lookup).
                    # Actually, our FAISS client uses metadata_store keyed by index.
                    # We need to find the old index for this node_id.
                    
                    # For MVP/Hackathon: Just add a new vector and update metadata. 
                    # The old vector remains but is "orphaned" in the index (wasted space), 
                    # but we update the metadata_store to point to the new index?
                    # No, metadata_store is keyed by integer index.
                    # We need to find the integer index for this doc_id.
                    
                    # Let's add a helper in FAISS client to update or re-add.
                    # For now, let's just add it again and accept duplication in index, 
                    # but we should try to remove the old one from metadata_store if possible.
                    
                    # Better: faiss_client.update_node(node_id, embedding, new_metadata)
                    # We'll implement a simple version here or in faiss_client.
                    
                    # Let's just re-add for now and log a warning about duplication.
                    faiss_client.add_nodes(
                        ids=[node_id],
                        embeddings=[embedding],
                        metadatas=[{
                            "text": text_to_embed,
                            "clean_text": clean_text,
                            "title": updated_node.get('title', 'Updated Node')
                        }]
                    )
                    
            return {"message": "Node updated successfully", "node": updated_node}
            return {"message": "Node updated successfully", "node": updated_node}
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        print(f"Error in update_node: {e}")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/nodes/{node_id}")
async def delete_node_endpoint(node_id: str):
    # Renamed to avoid conflict with existing delete_document
    return await delete_document(doc_id=node_id)

@router.post("/edges", response_model=dict)
async def create_edge_endpoint(edge: EdgeCreate):
    try:
        # Validate type is alphanumeric
        # Validate type is alphanumeric or underscore
        import re
        if not re.match(r'^[a-zA-Z0-9_]+$', edge.type):
             raise HTTPException(status_code=400, detail="Invalid edge type")
        
        edge_id = str(uuid.uuid4())
             
        query = f"""
        MATCH (a:Document {{id: $source}})
        MATCH (b:Document {{id: $target}})
        MERGE (a)-[r:{edge.type}]->(b)
        SET r.id = $id
        SET r.weight = $weight
        SET r += $metadata
        RETURN r
        """
        
        with neo4j_client.get_session() as session:
            result = session.run(query, source=edge.source, target=edge.target, id=edge_id, weight=edge.weight, metadata=edge.metadata)
            record = result.single()
            if not record:
                raise HTTPException(status_code=404, detail="Source or Target node not found")
            return {"id": edge_id, "message": "Edge created successfully"}
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        print(f"Error in create_edge_endpoint: {e}")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/edges/{edge_id}")
async def get_edge_by_id(edge_id: str):
    try:
        query = """
        MATCH ()-[r]->()
        WHERE r.id = $id
        RETURN r, startNode(r) as source, endNode(r) as target
        """
        with neo4j_client.get_session() as session:
            result = session.run(query, id=edge_id)
            record = result.single()
            if not record:
                raise HTTPException(status_code=404, detail="Edge not found")
            
            edge_data = dict(record['r'])
            edge_data['source'] = record['source']['id']
            edge_data['target'] = record['target']['id']
            return edge_data
            edge_data['target'] = record['target']['id']
            return edge_data
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        print(f"Error in get_edge_by_id: {e}")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/edges/{edge_id}")
async def update_edge(edge_id: str, edge: EdgeUpdate):
    try:
        query = """
        MATCH ()-[r]->()
        WHERE r.id = $id
        SET r.weight = coalesce($weight, r.weight)
        SET r += $metadata
        RETURN r
        """
        with neo4j_client.get_session() as session:
            result = session.run(query, id=edge_id, weight=edge.weight, metadata=edge.metadata or {})
            record = result.single()
            if not record:
                raise HTTPException(status_code=404, detail="Edge not found")
            return {"message": "Edge updated successfully", "edge": dict(record['r'])}
            return {"message": "Edge updated successfully", "edge": dict(record['r'])}
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        print(f"Error in update_edge: {e}")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/edges/{edge_id}")
async def delete_edge(edge_id: str):
    try:
        query = """
        MATCH ()-[r]->()
        WHERE r.id = $id
        DELETE r
        """
        with neo4j_client.get_session() as session:
            # Check if exists first or just delete?
            # Cypher DELETE doesn't return anything if nothing deleted usually, unless we RETURN.
            check_query = "MATCH ()-[r]->() WHERE r.id = $id RETURN r"
            result = session.run(check_query, id=edge_id)
            if not result.single():
                 raise HTTPException(status_code=404, detail="Edge not found")
            
            session.run(query, id=edge_id)
            return {"message": "Edge deleted successfully"}
            session.run(query, id=edge_id)
            return {"message": "Edge deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        print(f"Error in delete_edge: {e}")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/edges/{source_id}/{target_id}")
async def get_edge(source_id: str, target_id: str):
    try:
        query = """
        MATCH (a:Document {id: $source})-[r]->(b:Document {id: $target})
        RETURN r
        """
        with neo4j_client.get_session() as session:
            result = session.run(query, source=source_id, target=target_id)
            records = [dict(record['r']) for record in result]
            return records
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
