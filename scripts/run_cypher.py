"""Run a .cypher file (statements separated by ';') or a single query against Neo4j.

    python scripts/run_cypher.py cypher/01_lpg_create.cypher
    python scripts/run_cypher.py -q "MATCH (n) RETURN count(n)"

Connection: NEO4J_URI, NEO4J_USER (default neo4j), NEO4J_PASSWORD, NEO4J_DATABASE.
"""
import argparse
import os
import re
import sys

from neo4j import GraphDatabase


def split_statements(text: str) -> list[str]:
    lines = [ln for ln in text.splitlines() if not ln.strip().startswith("//")]
    # a statement ends with ';' at the end of a line (';' inside strings is kept)
    return [s.strip() for s in re.split(r";\s*$", "\n".join(lines), flags=re.M) if s.strip()]


def driver():
    return GraphDatabase.driver(
        os.environ["NEO4J_URI"],
        auth=(os.environ.get("NEO4J_USER", "neo4j"), os.environ["NEO4J_PASSWORD"]),
    )


def run(statements: list[str]) -> None:
    db = os.environ.get("NEO4J_DATABASE", "neo4j")
    with driver() as d:
        for st in statements:
            records, summary, keys = d.execute_query(st, database_=db)
            first_line = re.sub(r"\s+", " ", st)[:90]
            print(f"--- {first_line}")
            if keys:
                print(" | ".join(keys))
                for r in records:
                    print(" | ".join(str(r[k]) for k in keys))
            c = summary.counters
            if c.contains_updates:
                print(f"(nodes +{c.nodes_created} -{c.nodes_deleted}, rels +{c.relationships_created} "
                      f"-{c.relationships_deleted}, props {c.properties_set})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("-q", "--query")
    a = ap.parse_args()
    if a.query:
        run([a.query])
    elif a.file:
        run(split_statements(open(a.file, encoding="utf-8").read()))
    else:
        sys.exit("give a .cypher file or -q QUERY")
