import networkx as nx
import pickle
import os
from app.db.neo4j_client import neo4j_client

class GraphStore:
    def __init__(self):
        self.use_neo4j = False
        try:
            # Test connection
            neo4j_client.driver.verify_connectivity()
            self.use_neo4j = True
            print("Connected to Neo4j")
        except Exception as e:
            print(f"Neo4j not available ({e}). Using NetworkX fallback.")
            self.use_neo4j = False
            self.graph = nx.Graph()
            self.persist_path = "graph_store.pkl"
            self._load()

    def _load(self):
        if os.path.exists(self.persist_path):
            with open(self.persist_path, "rb") as f:
                self.graph = pickle.load(f)

    def _save(self):
        with open(self.persist_path, "wb") as f:
            pickle.dump(self.graph, f)

    def add_node(self, node_id, text, chunk_count):
        if self.use_neo4j:
            query = """
            MERGE (n:Concept {id: $id})
            SET n.text = $text, n.chunk_count = $chunk_count
            """
            neo4j_client.run_query(query, {"id": node_id, "text": text, "chunk_count": chunk_count})
        else:
            self.graph.add_node(node_id, text=text, chunk_count=chunk_count)
            self._save()

    def add_edge(self, source_id, target_id, weight):
        if self.use_neo4j:
            query = """
            MATCH (a:Concept {id: $source})
            MATCH (b:Concept {id: $target})
            MERGE (a)-[r:RELATED]->(b)
            SET r.weight = $weight
            """
            neo4j_client.run_query(query, {"source": source_id, "target": target_id, "weight": weight})
        else:
            self.graph.add_edge(source_id, target_id, weight=weight)
            self._save()

    def add_entity(self, entity_id, text, label):
        if self.use_neo4j:
            query = """
            MERGE (e:Entity {id: $id})
            SET e.text = $text, e.label = $label
            """
            neo4j_client.run_query(query, {"id": entity_id, "text": text, "label": label})
        else:
            self.graph.add_node(entity_id, text=text, label=label, type="Entity")
            self._save()

    def add_entity_relation(self, concept_id, entity_id):
        if self.use_neo4j:
            query = """
            MATCH (c:Concept {id: $cid})
            MATCH (e:Entity {id: $eid})
            MERGE (c)-[:MENTIONS]->(e)
            """
            neo4j_client.run_query(query, {"cid": concept_id, "eid": entity_id})
        else:
            self.graph.add_edge(concept_id, entity_id, type="MENTIONS")
            self._save()

    def get_subgraph(self, start_id, depth=2):
        if self.use_neo4j:
            query = """
            MATCH p=(start:Concept {id: $start_id})-[*1..%d]-(end)
            WITH p
            UNWIND nodes(p) as n
            UNWIND relationships(p) as r
            RETURN collect(DISTINCT {id: n.id, text: n.text, labels: labels(n), label: n.label}) as nodes, 
                   collect(DISTINCT {source: startNode(r).id, target: endNode(r).id, weight: r.weight, type: type(r)}) as rels
            """ % depth
            results = neo4j_client.run_query(query, {"start_id": start_id})
            return self._format_neo4j_results(results)
        else:
            # NetworkX BFS
            if start_id not in self.graph:
                return {"nodes": [], "edges": []}
            
            subgraph_nodes = {start_id}
            current_level = {start_id}
            
            for _ in range(depth):
                next_level = set()
                for node in current_level:
                    neighbors = set(self.graph.neighbors(node))
                    next_level.update(neighbors)
                subgraph_nodes.update(next_level)
                current_level = next_level
            
            subgraph = self.graph.subgraph(subgraph_nodes)
            return self._format_networkx_results(subgraph)

    def get_node_degrees(self, node_ids):
        if self.use_neo4j:
            query = """
            MATCH (n:Concept)
            WHERE n.id IN $ids
            RETURN n.id as id, COUNT {(n)--()} as degree
            """
            data = neo4j_client.run_query(query, {"ids": node_ids})
            return {d['id']: d['degree'] for d in data}
        else:
            return {nid: self.graph.degree[nid] if nid in self.graph else 0 for nid in node_ids}

    def get_max_degree(self):
        if self.use_neo4j:
            query = "MATCH (n:Concept) RETURN max(COUNT {(n)--()}) as max_degree"
            result = neo4j_client.run_query(query)
            return result[0]['max_degree'] if result else 1
        else:
            if not self.graph.nodes:
                return 1
            degrees = [d for n, d in self.graph.degree()]
            return max(degrees) if degrees else 1

    def reset(self):
        if self.use_neo4j:
            query = "MATCH (n) DETACH DELETE n"
            neo4j_client.run_query(query)
        else:
            self.graph.clear()
            self._save()

    def _format_neo4j_results(self, results):
        nodes = {}
        edges = []
        if not results:
            return {"nodes": [], "edges": []}
            
        row = results[0] # Should be only one row due to collect
        for n in row['nodes']:
            nodes[n['id']] = {
                "id": n['id'],
                "label": n.get('text', '')[:20] + "...",
                "full_text": n.get('text', ''),
                "type": "Entity" if "Entity" in n['labels'] else "Concept",
                "entity_label": n.get('label', '')
            }
        for r in row['rels']:
            edges.append({
                "from": r['source'],
                "to": r['target'],
                "weight": r.get('weight', 0)
            })
        return {"nodes": list(nodes.values()), "edges": edges}

    def _format_networkx_results(self, subgraph):
        nodes = []
        edges = []
        for nid in subgraph.nodes:
            data = subgraph.nodes[nid]
            nodes.append({
                "id": nid,
                "label": data.get('text', '')[:20] + "...",
                "full_text": data.get('text', ''),
                "type": data.get('type', 'Concept'),
                "entity_label": data.get('label', '')
            })
        for u, v, data in subgraph.edges(data=True):
            edges.append({
                "from": u,
                "to": v,
                "weight": data.get('weight', 0)
            })
        return {"nodes": nodes, "edges": edges}

graph_store = GraphStore()
