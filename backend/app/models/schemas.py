from pydantic import BaseModel
from typing import List, Optional, Dict, Any

class IngestRequest(BaseModel):
    text: str

class IngestResponse(BaseModel):
    nodes_created: int
    entities_created: int = 0

class SearchRequest(BaseModel):
    query_text: str
class SearchRequest(BaseModel):
    query_text: str
    top_k: int = 10
    filters: Dict[str, Any] = {}

class HybridSearchRequest(BaseModel):
    query_text: str
    alpha: float = 0.7
    beta: float = 0.3
    top_k: int = 10

class Node(BaseModel):
    id: str
    text: str
    score: Optional[float] = None
    metadata: Dict[str, Any] = {}

class NodeCreate(BaseModel):
    text: str
    metadata: Dict[str, Any] = {}
    
class NodeUpdate(BaseModel):
    text: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

class Edge(BaseModel):
    id: Optional[str] = None
    source: str
    target: str
    weight: float
    type: Optional[str] = None
    metadata: Dict[str, Any] = {}

class GraphResponse(BaseModel):
    nodes: List[Dict[str, Any]]
    edges: List[Dict[str, Any]]

class DocumentInput(BaseModel):
    text: str
    title: Optional[str] = None
    metadata: Dict[str, Any] = {}

class Document(BaseModel):
    id: str
    text: str
    title: Optional[str] = None
    metadata: Dict[str, Any] = {}
    vector_id: int

class EdgeInput(BaseModel):
    source: str
    target: str
    type: str
    weight: float = 1.0
    metadata: Dict[str, Any] = {}

class EdgeCreate(BaseModel):
    source: str
    target: str
    type: str
    weight: float = 1.0
    weight: float = 1.0
    metadata: Dict[str, Any] = {}

class EdgeUpdate(BaseModel):
    weight: Optional[float] = None
    metadata: Optional[Dict[str, Any]] = None

class SearchResult(BaseModel):
    id: str
    text: Optional[str] = None
    score: float
    metadata: Dict[str, Any] = {}
    graph_info: Dict[str, Any] = {}
