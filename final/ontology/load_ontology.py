"""Load the RDFS ontology (little_prince.ttl) into Neo4j with rdflib-neo4j.

Connection settings come from environment variables, never from the code:
    NEO4J_URI       e.g. neo4j+s://xxxx.databases.neo4j.io  or  bolt://localhost:7687
    NEO4J_USER      default: neo4j
    NEO4J_PASSWORD
    NEO4J_DATABASE  default: neo4j

With HANDLE_VOCAB_URI_STRATEGY.IGNORE the namespaces are dropped, so:
    - every ontology node gets the label :Resource and a `uri` property,
    - rdf:type rdfs:Class becomes the label :Class, rdf:Property the label :Property,
    - rdfs:label becomes the property `label`,
    - rdfs:subClassOf, rdfs:domain, rdfs:range become the relationships
      :subClassOf, :domain, :range.
"""
import os
from pathlib import Path

from rdflib import Graph
from rdflib_neo4j import HANDLE_VOCAB_URI_STRATEGY, Neo4jStore, Neo4jStoreConfig

TTL = Path(__file__).with_name("little_prince_full.ttl")


def load(ttl_path: Path = TTL) -> int:
    auth = {
        "uri": os.environ["NEO4J_URI"],
        "database": os.environ.get("NEO4J_DATABASE", "neo4j"),
        "user": os.environ.get("NEO4J_USER", "neo4j"),
        "pwd": os.environ["NEO4J_PASSWORD"],
    }
    config = Neo4jStoreConfig(
        auth_data=auth,
        handle_vocab_uri_strategy=HANDLE_VOCAB_URI_STRATEGY.IGNORE,
        batching=True,
    )
    n = len(Graph().parse(str(ttl_path), format="turtle"))
    graph = Graph(store=Neo4jStore(config=config))
    graph.parse(str(ttl_path), format="turtle")
    graph.close(True)  # flush the last batch to Neo4j
    return n


if __name__ == "__main__":
    print(f"Loaded {load()} triples from {TTL.name} into Neo4j")
