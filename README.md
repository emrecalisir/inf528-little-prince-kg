# The Little Prince Knowledge Graph and GraphRAG chatbot

Repository: https://github.com/emrecalisir/inf528-little-prince-kg

INF 528 Advanced Topics in Computer Engineering, Assignment 4 (topic 7: *The Little Prince*).

> **Final project:** the full-scale version (61 hand-written nodes, 3-level ontology, 3 chained rules,
> Wikidata enrichment, evaluation with gold answers, indexing and schema pruning) is in [`final/`](final/README.md). Pull Request to the course repository: https://github.com/turhansultan/INF528/pull/8

**LPG + Ontology + Inference = Knowledge Graph**, then a GraphRAG (Text2Cypher) chatbot on top of it:
`user question -> LLM writes Cypher -> Neo4j -> LLM writes a grounded answer`.

## Contents

| Path | What it is |
|---|---|
| `source/wikipedia_the_little_prince.txt` | Source text (Wikipedia, *The Little Prince*; we used the introduction, Plot and Inspirations sections) |
| `cypher/01_lpg_create.cypher` | Task 1: the Labeled Property Graph, hand-written CREATE statements (29 nodes, 43 relationships) |
| `ontology/build_ontology.py` → `ontology/little_prince.ttl` | Task 2: RDFS ontology written with rdflib (5 classes, 13 properties with domain and range) |
| `ontology/load_ontology.py` | Loads the ontology into Neo4j with **rdflib-neo4j** |
| `cypher/02_instance_of.cypher` | Links every story node to its ontology class with `INSTANCE_OF` |
| `cypher/03_domain_range_check.cypher` | Checks every relationship against the declared domain and range |
| `cypher/04_inference_met.cypher` | Inference rule R1, marks new relationships `inferred: true` |
| `cypher/export_full_graph.cypher` | Full export of the final graph as CREATE statements (LPG + ontology + INSTANCE_OF + inferred) |
| `chatbot/graphrag.py` | The chatbot (Text2Cypher prompt, read-only query runner, grounded answer, explicit/inferred source line) |
| `chatbot/little_prince_graphrag.ipynb` | Google Colab notebook: builds the graph and runs the chatbot |
| `scripts/run_tests.py` | Runs the 8 test questions and saves every attempt to `results/` |
| `results/tests_round*.json` | The four test rounds (baseline prompt to final prompt) |
| `figures/` | The graph before (LPG) and after (KG with inferred edges) |
| `report/` | Report (PDF) and presentation |

## How to run

Requirements: a Neo4j 5 database (Neo4j Aura Free or a local Neo4j) and Python 3.10+.

```bash
pip install neo4j rdflib rdflib-neo4j
export NEO4J_URI="neo4j+s://<your-instance>.databases.neo4j.io"   # or bolt://localhost:7687
export NEO4J_USER=<username>            # Aura: NEO4J_USERNAME from the credentials file
export NEO4J_PASSWORD="<your password>"
export NEO4J_DATABASE=<database>        # Aura Free: the instance id; local Neo4j: neo4j

python scripts/run_cypher.py -q "MATCH (n) DETACH DELETE n"    # empty database
python scripts/run_cypher.py cypher/01_lpg_create.cypher         # Task 1: LPG
python ontology/build_ontology.py                                # writes ontology/little_prince.ttl
python ontology/load_ontology.py                                 # Task 2: ontology with rdflib-neo4j
python scripts/run_cypher.py cypher/02_instance_of.cypher
python scripts/run_cypher.py cypher/03_domain_range_check.cypher
python scripts/run_cypher.py cypher/04_inference_met.cypher
```

Alternative without Python: paste `cypher/export_full_graph.cypher` into Neo4j Browser on an empty database.

### Chatbot

In Colab: open `chatbot/little_prince_graphrag.ipynb` (the first cell clones this repository) and add
`NEO4J_URI`, `NEO4J_USERNAME`, `NEO4J_PASSWORD`, `NEO4J_DATABASE` (and optionally `ANTHROPIC_API_KEY`) as Colab secrets.
Without an API key the notebook runs in **manual** mode: it prints the prompt for any chat interface
(ChatGPT, Claude, Gemini) and you paste the answer back.

Locally with Ollama (how our tests were run):

```bash
ollama pull qwen3:8b
python scripts/run_tests.py ollama 2
```

No API keys or passwords are stored in this repository.
