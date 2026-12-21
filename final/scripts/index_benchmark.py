"""Task 5a: range indexes, compared with EXPLAIN / PROFILE before and after.

    python final/scripts/index_benchmark.py   -> final/results/index_benchmark.json (+ printed table)

For each typical chatbot query: the operators of the plan, total db hits (PROFILE) and the median time
of 200 runs, first without indexes, then with range indexes on `name` for the most queried labels.
"""
import json
import os
import statistics
import sys
import time
from pathlib import Path

from neo4j import GraphDatabase

FINAL = Path(__file__).resolve().parents[1]
DB = os.environ.get("NEO4J_DATABASE", "neo4j")
LABELS = ["Character", "Place", "RealPerson", "RealPlace", "Work", "Object", "Organization"]
QUERIES = {
    "entity lookup": "MATCH (c:Character {name: 'The Lamplighter'})-[:LIVES_ON]->(p:Planet) "
                     "RETURN c.description, p.day_length, p.sunsets_per_day",
    "relationship check": "MATCH (p:Character {name: 'The Little Prince'})-[m:MET]->(k:Character {name: 'The King'}) "
                          "RETURN m.inferred, m.rule",
    "Wikidata lookup": "MATCH (a:RealPerson {name: 'Antoine de Saint-Exupery'})-[r:BORN_IN]->(p:RealPlace) "
                       "RETURN a.birth_date, p.name, r.source",
    "listing": "MATCH (:Character {name: 'The Little Prince'})-[v:VISITED]->(p:Planet) "
               "RETURN p.name, v.order ORDER BY v.order",
    "path, labelled endpoints": "MATCH p = shortestPath((a:RealPerson {name: 'Elizabeth Reynal'})-[*..6]-"
                                "(b:Character {name: 'The Lamplighter'})) "
                                "WHERE all(r IN relationships(p) WHERE type(r) <> 'INSTANCE_OF') RETURN length(p)",
    "path, no labels": "MATCH p = shortestPath((a {name: 'Elizabeth Reynal'})-[*..6]-(b {name: 'The Lamplighter'})) "
                       "WHERE all(r IN relationships(p) WHERE type(r) <> 'INSTANCE_OF') RETURN length(p)",
}


def walk(plan):
    """All operators of a profiled plan with their db hits."""
    ops = [(plan["operatorType"].split("@")[0], plan.get("dbHits", 0), plan.get("rows", 0))]
    for child in plan.get("children", []):
        ops += walk(child)
    return ops


def measure(driver, label):
    out = {}
    for name, q in QUERIES.items():
        _, summary, _ = driver.execute_query("PROFILE " + q, database_=DB)
        ops = walk(summary.profile)
        _, ex, _ = driver.execute_query("EXPLAIN " + q, database_=DB)
        times = []
        for _ in range(200):
            t0 = time.perf_counter()
            driver.execute_query(q, database_=DB)
            times.append((time.perf_counter() - t0) * 1000)
        out[name] = {"db_hits": sum(h for _, h, _ in ops),
                     "scan_operators": sorted({o for o, _, _ in ops if "Scan" in o or "Seek" in o}),
                     "estimated_rows_first_op": round(ex.plan["args"].get("EstimatedRows", 0), 1),
                     "median_ms": round(statistics.median(times), 3)}
        print(f"{label:7} {name:26} db hits {out[name]['db_hits']:6}  {out[name]['median_ms']:7.3f} ms  "
              f"{', '.join(out[name]['scan_operators'])}")
    return out


if __name__ == "__main__":
    with GraphDatabase.driver(os.environ["NEO4J_URI"],
                              auth=(os.environ.get("NEO4J_USER", "neo4j"), os.environ["NEO4J_PASSWORD"])) as d:
        for lab in LABELS:
            d.execute_query(f"DROP INDEX idx_{lab.lower()}_name IF EXISTS", database_=DB)
        before = measure(d, "before")
        for lab in LABELS:
            d.execute_query(f"CREATE RANGE INDEX idx_{lab.lower()}_name IF NOT EXISTS FOR (n:{lab}) ON (n.name)",
                            database_=DB)
        d.execute_query("CALL db.awaitIndexes(60)", database_=DB)
        after = measure(d, "after")
        idx, _, _ = d.execute_query("SHOW RANGE INDEXES YIELD name, labelsOrTypes, properties, state", database_=DB)
    res = {"indexes": [dict(r) for r in idx], "before": before, "after": after}
    (FINAL / "results" / "index_benchmark.json").write_text(json.dumps(res, indent=2, default=str))
