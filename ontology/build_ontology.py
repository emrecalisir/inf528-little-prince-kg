"""Build the RDFS ontology of the Little Prince graph and save it as Turtle.

Class and property names are the same as the node labels and relationship
types of the LPG, so the two can be matched in Neo4j.

    python ontology/build_ontology.py   ->   ontology/little_prince.ttl
"""
from pathlib import Path

from rdflib import Graph, Literal, Namespace
from rdflib.namespace import RDF, RDFS

LP = Namespace("http://example.org/littleprince#")

# classes: (name, parent class or None, comment)
CLASSES = [
    ("Character", None, "A being that acts in the story (person, animal or flower)."),
    ("Inhabitant", "Character", "A character who lives alone on one of the six small planets."),
    ("Place", None, "A location in the story."),
    ("Planet", "Place", "A planet or asteroid visited or inhabited in the story."),
    ("RealPerson", None, "A real person connected to the writing of the book."),
]

# properties: (relationship type, domain, range, comment)
PROPERTIES = [
    ("LIVES_ON", "Character", "Planet", "A character lives on a planet."),
    ("VISITED", "Character", "Place", "A character travelled to a place."),
    ("LOCATED_ON", "Place", "Place", "A place lies inside another place."),
    ("MET", "Character", "Character", "Two characters met."),
    ("LOVES", "Character", "Character", "A character loves another."),
    ("TAMED", "Character", "Character", "A character has tamed (created ties with) another."),
    ("DISCOVERED", "Character", "Planet", "A character discovered a planet."),
    ("RECOMMENDED", "Character", "Planet", "A character advised visiting a planet."),
    ("CRASHED_IN", "Character", "Place", "A character's plane crashed in a place."),
    ("FOUND", "Character", "Place", "A character found a place."),
    ("BIT", "Character", "Character", "A character bit another."),
    ("INSPIRED", "RealPerson", "Character", "A real person inspired a character."),
    ("MARRIED_TO", "RealPerson", "RealPerson", "Two real people were married."),
]


def build() -> Graph:
    g = Graph()
    g.bind("lp", LP)
    g.bind("rdfs", RDFS)
    for name, parent, comment in CLASSES:
        g.add((LP[name], RDF.type, RDFS.Class))
        g.add((LP[name], RDFS.label, Literal(name)))
        g.add((LP[name], RDFS.comment, Literal(comment)))
        if parent:
            g.add((LP[name], RDFS.subClassOf, LP[parent]))
    for name, domain, rng, comment in PROPERTIES:
        g.add((LP[name], RDF.type, RDF.Property))
        g.add((LP[name], RDFS.label, Literal(name)))
        g.add((LP[name], RDFS.comment, Literal(comment)))
        g.add((LP[name], RDFS.domain, LP[domain]))
        g.add((LP[name], RDFS.range, LP[rng]))
    return g


if __name__ == "__main__":
    out = Path(__file__).with_name("little_prince.ttl")
    graph = build()
    graph.serialize(destination=out, format="turtle")
    print(f"{len(graph)} triples written to {out}")
