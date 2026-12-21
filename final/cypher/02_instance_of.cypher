// Final project - task 2: connect every story node to its ontology class.
// Run after 01_lpg_full.cypher (and again after the Wikidata enrichment, which adds nodes) and ontology/load_ontology.py.
// Node labels and class names are the same (16 classes, see ontology/build_ontology.py).
// Each node is linked to its most specific class: e.g. The King has the labels
// Character and Inhabitant, and Inhabitant subClassOf Character, so he gets
// (The King)-[:INSTANCE_OF]->(Inhabitant). Character follows through subClassOf.

MATCH (n)
WHERE NOT n:Resource
MATCH (c:Resource:Class)
WHERE c.label IN labels(n)
  AND NOT EXISTS {
    MATCH (sub:Resource:Class)-[:subClassOf]->(c)
    WHERE sub.label IN labels(n)
  }
MERGE (n)-[:INSTANCE_OF]->(c);

// Every story node must now have exactly one class.
MATCH (n)
WHERE NOT n:Resource
OPTIONAL MATCH (n)-[:INSTANCE_OF]->(c:Class)
RETURN c.label AS class, count(n) AS nodes
ORDER BY class;
