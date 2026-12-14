"""Export the whole Neo4j graph (story nodes, ontology nodes, INSTANCE_OF links,
explicit and inferred relationships) as plain Cypher CREATE statements.

    python scripts/export_cypher.py > cypher/export_full_graph.cypher

Re-importing that file into an empty database rebuilds the final Knowledge Graph
without rdflib-neo4j (the ontology nodes are included as :Resource nodes).
"""
import json
import os

from neo4j import GraphDatabase


def lit(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, list):
        return "[" + ", ".join(lit(x) for x in v) + "]"
    return json.dumps(str(v), ensure_ascii=False)


def props(d):
    if not d:
        return ""
    return " {" + ", ".join(f"{k}: {lit(d[k])}" for k in sorted(d)) + "}"


def main():
    d = GraphDatabase.driver(os.environ["NEO4J_URI"],
                             auth=(os.environ.get("NEO4J_USER", "neo4j"), os.environ["NEO4J_PASSWORD"]))
    db = os.environ.get("NEO4J_DATABASE", "neo4j")
    nodes, _, _ = d.execute_query(
        "MATCH (n) RETURN elementId(n) AS id, labels(n) AS labels, properties(n) AS p "
        "ORDER BY n:Resource, coalesce(n.name, n.label)", database_=db)
    rels, _, _ = d.execute_query(
        "MATCH (x)-[r]->(y) RETURN elementId(x) AS a, type(r) AS t, properties(r) AS p, elementId(y) AS b "
        "ORDER BY t, coalesce(x.name, x.label), coalesce(y.name, y.label)", database_=db)
    d.close()

    var = {}
    print("// INF 528 Assignment 4 - The Little Prince Knowledge Graph")
    print("// Full export: LPG + ontology (:Resource) + INSTANCE_OF + inferred relationships")
    print(f"// {len(nodes)} nodes, {len(rels)} relationships. Run on an empty database.\n")
    for i, n in enumerate(nodes):
        var[n["id"]] = f"n{i}"
        print(f"CREATE (n{i}:{':'.join(sorted(n['labels']))}{props(n['p'])})")
    print()
    for r in rels:
        print(f"CREATE ({var[r['a']]})-[:{r['t']}{props(r['p'])}]->({var[r['b']]})")
    print(";")


if __name__ == "__main__":
    main()
