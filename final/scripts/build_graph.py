"""Build the full Little Prince Knowledge Graph from scratch, step by step.

    python final/scripts/build_graph.py            # uses NEO4J_URI / NEO4J_USER / NEO4J_PASSWORD / NEO4J_DATABASE

Steps: empty the database -> LPG (01) -> RDFS ontology via rdflib-neo4j -> INSTANCE_OF (02)
-> Wikidata enrichment (05) -> INSTANCE_OF again for the new Wikidata places -> domain/range check (03)
-> inference rules R2, R3, R1 (04) -> export everything to final/cypher/export_full_graph.cypher
"""
import subprocess
import sys
from pathlib import Path

FINAL = Path(__file__).resolve().parents[1]
ROOT = FINAL.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(FINAL / "ontology"))
from run_cypher import run, split_statements  # noqa: E402


def step(title, path=None, query=None):
    print(f"\n========== {title}")
    run([query] if query else split_statements(path.read_text(encoding="utf-8")))


if __name__ == "__main__":
    c = FINAL / "cypher"
    step("empty the database", query="MATCH (n) DETACH DELETE n")
    step("01 LPG", c / "01_lpg_full.cypher")
    print("\n========== ontology")
    subprocess.run([sys.executable, str(FINAL / "ontology/build_ontology.py")], check=True)
    import load_ontology  # noqa: E402
    load_ontology.load()
    step("02 INSTANCE_OF", c / "02_instance_of.cypher")
    step("05 Wikidata enrichment", c / "05_wikidata_enrichment.cypher")
    step("02 INSTANCE_OF (new Wikidata places)", c / "02_instance_of.cypher")
    step("03 domain/range check", c / "03_domain_range_check.cypher")
    step("04 inference rules", c / "04_inference_rules.cypher")
    step("totals", query="MATCH (n) WHERE NOT n:Resource RETURN count(n) AS story_nodes")
    step("totals", query="MATCH (a)-[r]->(b) WHERE NOT a:Resource AND NOT b:Resource AND type(r) <> 'INSTANCE_OF' "
                         "RETURN CASE WHEN r.source = 'wikidata' THEN 'wikidata' WHEN r.inferred THEN 'inferred' "
                         "ELSE 'explicit' END AS provenance, count(*) AS relationships")
    out = c / "export_full_graph.cypher"
    with open(out, "w", encoding="utf-8") as f:
        subprocess.run([sys.executable, str(ROOT / "scripts/export_cypher.py")], stdout=f, check=True)
    print(f"\nexported -> {out}")
