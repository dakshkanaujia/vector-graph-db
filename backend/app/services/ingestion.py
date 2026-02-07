import uuid
from app.db.neo4j_client import neo4j_client
from app.db.faiss_client import faiss_client
from app.db.bm25_client import bm25_client
from app.services.embedding import embedding_service
from app.models.schemas import DocumentInput, Document, EdgeInput
import logging
import spacy
from bs4 import BeautifulSoup
from langdetect import detect
import numpy as np
import json

logger = logging.getLogger(__name__)

# -------------------------
# Load Spacy model (for ingestion helpers & NER)
# -------------------------
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    try:
        spacy.cli.download("en_core_web_sm")
        nlp = spacy.load("en_core_web_sm")
    except:
        logger.warning("Spacy model 'en_core_web_sm' not found. NER and preprocessing will be limited.")
        nlp = None

# -------------------------
# Preprocessing helpers (used by ingestion and imported by search.py)
# -------------------------

# Basic filler words list — add domain-specific tokens as needed
FILLER_WORDS = set([
    "um", "uh", "like", "you know", "i mean", "so", "actually", "basically", "right", "well",
    "okay", "ok", "hmm", "huh", "ah", "oh", "er", "erm", "mmm", "yeah", "yes", "no"
])

def normalize_token(tok):
    """
    Return token lemma or lowercased text if lemma is empty.
    """
    try:
        lemma = tok.lemma_.strip()
    except Exception:
        lemma = ""
    return lemma.lower() if lemma else tok.text.lower()

def preprocess_for_embedding(text: str, remove_stopwords: bool = True, remove_fillers: bool = True, lemmatize: bool = True) -> str:
    """
    Convert text to a cleaned string suitable for embeddings:
    - Remove stopwords (spaCy token.is_stop)
    - Remove filler words (custom list)
    - Optionally lemmatize tokens
    - Remove punctuation and collapse whitespace
    """
    if not text or not text.strip():
        return ""

    if not nlp:
        # Fallback: simple filtering by filler list and whitespace collapse
        tokens = []
        for t in text.split():
            tl = t.lower().strip()
            if remove_fillers and tl in FILLER_WORDS:
                continue
            # very basic punctuation strip
            tclean = "".join(ch for ch in tl if ch.isalnum())
            if tclean:
                tokens.append(tclean)
        return " ".join(tokens)

    doc = nlp(text)
    tokens = []
    for tok in doc:
        # skip spaces & punctuation
        if tok.is_space or tok.is_punct:
            continue

        if remove_stopwords and tok.is_stop:
            continue

        tnorm = normalize_token(tok) if lemmatize else tok.text.lower()
        # Check filler words after normalization
        if remove_fillers and tnorm in FILLER_WORDS:
            continue

        # avoid tokens that are only punctuation or empty
        if not tnorm or all(not ch.isalnum() for ch in tnorm):
            continue

        tokens.append(tnorm)

    return " ".join(tokens)

def preprocess_query_for_embedding(query: str) -> str:
    """
    Convenience wrapper used by search: preprocess the query before embedding.
    Falls back to original query if preprocessing produces an empty string.
    """
    cleaned = preprocess_for_embedding(query, remove_stopwords=True, remove_fillers=True, lemmatize=True)
    if not cleaned:
        return query
    return cleaned

# -------------------------
# Other existing cleaning + chunking utilities
# -------------------------
def clean_text(text: str) -> str:
    """
    Advanced text cleaning:
    1. Try to parse as JSON and flatten values.
    2. Remove HTML tags using BeautifulSoup.
    3. Remove extra whitespace.
    """
    # 0. JSON Parsing
    try:
        data = json.loads(text)
        # Flatten JSON to string
        if isinstance(data, dict) or isinstance(data, list):
            def extract_strings(obj):
                if isinstance(obj, str):
                    return [obj]
                if isinstance(obj, dict):
                    return [s for v in obj.values() for s in extract_strings(v)]
                if isinstance(obj, list):
                    return [s for v in obj for s in extract_strings(v)]
                return []
            text = " ".join(extract_strings(data))
    except json.JSONDecodeError:
        pass # Not JSON, continue as raw text

    # 1. HTML Cleaning
    soup = BeautifulSoup(text, "html.parser")
    text = soup.get_text(separator=" ")

    # 2. Whitespace Cleaning
    cleaned = " ".join(text.split())
    return cleaned

def semantic_chunking(text: str, target_chunk_size: int = 50, overlap_sentences: int = 5) -> list:
    """
    Semantic chunking strategy:
    1. Split by sentences using Spacy.
    2. Group sentences until target_chunk_size (tokens) is reached.
    3. Overlap by N sentences.
    """
    if not nlp:
        # Fallback to simple word-based chunking if Spacy is not available
        return recursive_chunking(text, chunk_size=target_chunk_size, overlap=20)

    doc = nlp(text)
    sentences = list(doc.sents)
    
    chunks = []
    current_chunk = []
    current_length = 0
    
    # We will use a sliding window of sentences
    i = 0
    while i < len(sentences):
        sent = sentences[i]
        sent_len = len(sent)
        
        current_chunk.append(sent.text)
        current_length += sent_len
        
        if current_length >= target_chunk_size:
            # Chunk is full
            chunks.append(" ".join(current_chunk))
            
            # Move index forward, but keep overlap
            # If overlap is 1, we want to start next chunk from current index - overlap + 1?
            # Actually, simpler: just advance i, and for the next chunk, 
            # we start fresh but we might want to include previous sentences?
            # Standard sliding window:
            # We want the next chunk to start at i - overlap + 1
            
            # Let's reset for next chunk
            # But we need to handle the overlap logic correctly.
            # Let's collect sentences until full, then add to chunks.
            # Then step back 'overlap' sentences for the next start.
            
            # Calculate how many sentences we consumed in this chunk
            sentences_in_chunk = len(current_chunk)
            
            # Advance i by (sentences_in_chunk - overlap)
            step = max(1, sentences_in_chunk - overlap_sentences)
            
            # Reset i to the start of this chunk + step
            # Wait, i is currently the index of the last sentence added.
            # The start of this chunk was i - sentences_in_chunk + 1
            chunk_start_index = i - sentences_in_chunk + 1
            i = chunk_start_index + step
            
            current_chunk = []
            current_length = 0
            continue
            
        i += 1
    
    # Add remaining
    if current_chunk:
        chunks.append(" ".join(current_chunk))
        
    return chunks

def recursive_chunking(text: str, chunk_size: int = 50, overlap: int = 5) -> list:
    """
    Fallback simple chunking.
    """
    words = text.split()
    chunks = []
    for i in range(0, len(words), chunk_size - overlap):
        chunk = " ".join(words[i:i + chunk_size])
        if chunk:
            chunks.append(chunk)
    return chunks

# -------------------------
# Ingestion main function (updated to use preprocessing)
# -------------------------
def ingest_document(doc_input: DocumentInput) -> Document:
    logger.info(f"--- Starting Ingestion for Document: {doc_input.title} ---")

    # 1. Clean Text
    cleaned_text = clean_text(doc_input.text)
    logger.info(f"Cleaned Text length: {len(cleaned_text)} characters")

    # Optional: Language Detection
    try:
        lang = detect(cleaned_text) if cleaned_text else "unknown"
        logger.info(f"Detected Language: {lang}")
    except:
        lang = "unknown"

    # 2. Chunking
    # Use semantic chunking with ~200 tokens per chunk
    chunks = semantic_chunking(cleaned_text, target_chunk_size=50, overlap_sentences=5)
    logger.info(f"Generated {len(chunks)} chunks.")

    first_doc_id = None
    total_entities = 0

    for i, chunk_text in enumerate(chunks):
        doc_id = str(uuid.uuid4())
        if i == 0:
            first_doc_id = doc_id

        chunk_title = f"{doc_input.title} (Chunk {i+1})" if doc_input.title else f"Chunk {i+1}"

        # 3. Preprocess chunk for embedding (remove stopwords/fillers)
        clean_for_embedding = preprocess_for_embedding(chunk_text, remove_stopwords=True, remove_fillers=True, lemmatize=True)
        if not clean_for_embedding:
            # If aggressive cleaning removed everything, fallback to original chunk_text
            clean_for_embedding = chunk_text

        # 4. Generate Embedding using cleaned text
        embedding = embedding_service.encode(clean_for_embedding)

        # 5. Add to FAISS
        faiss_client.add_nodes(
            ids=[doc_id],
            embeddings=[embedding],
            metadatas=[{
                "text": chunk_text,
                "clean_text": clean_for_embedding,
                "title": chunk_title
            }]
        )
        
        # 5b. Add to BM25
        bm25_client.add_documents(ids=[doc_id], texts=[clean_for_embedding])

        # Get an approximated vector_id (note: this depends on your faiss_client implementation)
        try:
            vector_id = faiss_client.index.ntotal - 1
        except Exception:
            vector_id = -1

        # 6. Create Node in Neo4j (store both raw and cleaned fields)
        query = """
        CREATE (d:Document {
            id: $id,
            text: $text,
            clean_text: $clean_text,
            title: $title,
            vector_id: $vector_id,
            lang: $lang,
            chunk_index: $chunk_index
        })
        SET d += $metadata
        RETURN d
        """

        try:
            with neo4j_client.get_session() as session:
                session.run(query,
                            id=doc_id,
                            text=chunk_text,
                            clean_text=clean_for_embedding,
                            title=chunk_title,
                            vector_id=vector_id,
                            lang=lang,
                            chunk_index=i,
                            metadata=doc_input.metadata or {})

                # 7. Semantic Edge Creation (RELATED_TO)
                # Find similar existing chunks
                results = faiss_client.query(embedding, k=5)

                for res in results:
                    neighbor_id = res.get("id")
                    sim_score = res.get("score", 0.0)
                    if neighbor_id and neighbor_id != doc_id:
                        if sim_score > 0.85:
                            rel_query = """
                            MATCH (a:Document {id: $id})
                            MATCH (b:Document {id: $neighbor_id})
                            MERGE (a)-[r:RELATED_TO]->(b)
                            SET r.weight = $weight, r.type = 'semantic'
                            """
                            session.run(rel_query, id=doc_id, neighbor_id=neighbor_id, weight=sim_score)
                            logger.info(f"Created Semantic Edge: {doc_id} <-> {neighbor_id} (Score: {sim_score:.4f})")

                # 8. NER Extraction & Edge Creation
                if nlp:
                    doc = nlp(chunk_text)
                    for ent in doc.ents:
                        if ent.label_ in ["ORG", "PERSON", "GPE", "DATE"]:
                            merge_entity_query = """
                            MERGE (e:Entity {name: $name, type: $type})
                            RETURN e
                            """
                            session.run(merge_entity_query, name=ent.text, type=ent.label_)

                            create_rel_query = """
                            MATCH (d:Document {id: $doc_id})
                            MATCH (e:Entity {name: $name, type: $type})
                            MERGE (d)-[r:MENTIONS]->(e)
                            SET r.weight = 1.0
                            """
                            session.run(create_rel_query, doc_id=doc_id, name=ent.text, type=ent.label_)
                            total_entities += 1

        except Exception as e:
            logger.error(f"Failed to write to Neo4j: {e}")
            raise Exception(f"Neo4j connection failed: {e}")

    return {
        "document": Document(
            id=first_doc_id if first_doc_id else "error",
            text=cleaned_text,  # Return full text
            title=doc_input.title,
            metadata=doc_input.metadata,
            vector_id=-1  # Placeholder
        ),
        "nodes_created": len(chunks),
        "entities_created": total_entities
    }

def create_edge(edge_input: EdgeInput):
    query = f"""
    MATCH (source {{id: $source_id}})
    MATCH (target {{id: $target_id}})
    MERGE (source)-[r:{edge_input.type}]->(target)
    SET r.weight = $weight
    SET r += $metadata
    RETURN r
    """

    with neo4j_client.get_session() as session:
        result = session.run(query,
                    source_id=edge_input.source,
                    target_id=edge_input.target,
                    weight=edge_input.weight,
                    metadata=edge_input.metadata)
        record = result.single()
        if not record:
            logger.warning(f"Could not create edge between {edge_input.source} and {edge_input.target}")
            return None
        return record['r']
