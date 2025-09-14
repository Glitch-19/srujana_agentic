import networkx as nx
from typing import Dict, Any

# Simple seed concept graph for algebra (extendable)
G = nx.DiGraph()
# Nodes: concept -> attributes
concepts = {
    "distribution": {"prereq": ["parentheses"], "description": "Apply a(b+c)=ab+ac"},
    "combining_like_terms": {"prereq": ["addition"], "description": "Combine terms with same variable part"},
    "linear_equation_simplification": {"prereq": ["distribution", "combining_like_terms"], "description": "Simplify LHS/RHS before solving"},
}
for c, meta in concepts.items():
    G.add_node(c, **meta)
    for p in meta.get("prereq", []):
        G.add_edge(p, c, type="prereq")

def get_concept_subgraph(topic: str) -> Dict[str, Any]:
    # In MVP just return all with simple filter
    nodes = {}
    for n, data in G.nodes(data=True):
        if topic in n or topic == "all":
            nodes[n] = data
    edges = [(u, v, d) for u, v, d in G.edges(data=True) if u in nodes and v in nodes]
    return {"nodes": nodes, "edges": edges}
