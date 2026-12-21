"""Build the RDFS ontology of the Little Prince graph and save it as Turtle.

Class and property names are the same as the node labels and relationship
types of the LPG, so the two can be matched in Neo4j.

    python ontology/build_ontology.py   ->   ontology/little_prince.ttl
"""
from pathlib import Path

from rdflib import Graph, Literal, Namespace
from rdflib.namespace import RDF, RDFS

LP = Namespace("http://example.org/littleprince#")

# classes: (name, parent class or None, comment) - three hierarchy levels (Place > Planet > Asteroid)
CLASSES = [
    ("Character", None, "A being that acts in the story (person, animal or flower)."),
    ("Inhabitant", "Character", "A character who lives alone on one of the six small planets."),
    ("Animal", "Character", "An animal character."),
    ("Flower", "Character", "A flower character."),
    ("Place", None, "A location in the story."),
    ("Planet", "Place", "A planet visited or inhabited in the story."),
    ("Asteroid", "Planet", "A very small planet, such as B-612."),
    ("EarthPlace", "Place", "A location on Earth."),
    ("Object", None, "A thing in the story."),
    ("Drawing", "Object", "A drawing made by the narrator."),
    ("Artifact", "Object", "A man-made thing."),
    ("NaturalFeature", "Object", "A natural thing: volcanoes, trees, stars."),
    ("RealPerson", None, "A real person connected to the writing of the book."),
    ("RealPlace", None, "A real place connected to the writing of the book."),
    ("Work", None, "A written work (book, letter, manuscript)."),
    ("Organization", None, "A publisher, library or other organization."),
]

# properties: (relationship type, domain, range, comment)
PROPERTIES = [
    ("LIVES_ON", "Character", "Planet", "A character lives on a planet."),
    ("GROWS_IN", "Flower", "Place", "A flower grows in a place."),
    ("VISITED", "Character", "Place", "A character travelled to a place."),
    ("LOCATED_ON", "Place", "Place", "A place lies inside another place (transitive, rule R2)."),
    ("HAS", "Planet", "Object", "A thing is found on a planet."),
    ("MET", "Character", "Character", "Two characters met."),
    ("LOVES", "Character", "Character", "A character loves another."),
    ("TAMED", "Character", "Character", "A character has tamed (created ties with) another."),
    ("TAUGHT", "Character", "Character", "A character taught another a lesson."),
    ("RESEMBLES", "Character", "Character", "A character looks like another."),
    ("MADE", "Character", "Artifact", "A character made a thing."),
    ("PROTECTS", "Object", "Character", "A thing protects a character."),
    ("TENDS", "Character", "NaturalFeature", "A character takes care of a natural thing."),
    ("DREW", "Character", "Drawing", "A character made a drawing."),
    ("DEPICTS", "Drawing", "Character", "A drawing shows a character."),
    ("ATE", "Animal", "Animal", "An animal ate another."),
    ("WANTS", "Character", "Character", "A character wants another (e.g. a sheep)."),
    ("EATS", "Animal", "NaturalFeature", "An animal eats a plant."),
    ("DISCOVERED", "Character", "Planet", "A character discovered a planet."),
    ("RECOMMENDED", "Character", "Planet", "A character advised visiting a planet."),
    ("LIGHTS", "Character", "Artifact", "A character lights a lamp."),
    ("COUNTS", "Character", "NaturalFeature", "A character counts things."),
    ("SELLS", "Character", "Artifact", "A character sells a product."),
    ("CRASHED_IN", "Character", "Place", "A character's plane crashed in a place."),
    ("REPAIRED", "Character", "Artifact", "A character repaired a thing."),
    ("FOUND", "Character", "Place", "A character found a place."),
    ("BIT", "Animal", "Character", "An animal bit a character."),
    ("INSPIRED", "RealPerson", "Character", "A real person inspired a character."),
    ("MARRIED_TO", "RealPerson", "RealPerson", "Two real people were married."),
    ("PARENT_OF", "RealPerson", "RealPerson", "A real person is the parent of another."),
    ("FRIEND_OF", "RealPerson", "RealPerson", "Two real people were friends."),
    ("ENCOURAGED", "RealPerson", "RealPerson", "A real person encouraged another to write."),
    ("WROTE", "RealPerson", "Work", "A real person wrote a work."),
    ("ILLUSTRATED", "RealPerson", "Work", "A real person drew the illustrations of a work."),
    ("DRAFT_OF", "Work", "Work", "A manuscript is a draft of a work."),
    ("DEDICATED_TO", "Work", "RealPerson", "A work is dedicated to a person."),
    ("WRITTEN_IN", "Work", "RealPlace", "A work was written in a place."),
    ("PUBLISHED", "Organization", "Work", "An organization published a work."),
    ("WORKED_AT", "RealPerson", "Organization", "A person worked at an organization."),
    ("OWNED", "RealPerson", "Work", "A person owned a work."),
    ("ACQUIRED", "Organization", "Work", "An organization acquired a work."),
    ("LIVED_IN", "RealPerson", "RealPlace", "A person lived in a place."),
    ("STAYED_IN", "RealPerson", "RealPlace", "A person stayed for a while in a place."),
    ("LOCATED_IN", "Organization", "RealPlace", "An organization is located in a place."),
    # filled by the Wikidata enrichment (source: "wikidata")
    ("BORN_IN", "RealPerson", "RealPlace", "A person was born in a place (from Wikidata)."),
    ("DIED_IN", "RealPerson", "RealPlace", "A person died in a place (from Wikidata)."),
    ("COUNTRY", "RealPlace", "RealPlace", "A place lies in a country (from Wikidata)."),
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
    out = Path(__file__).with_name("little_prince_full.ttl")
    graph = build()
    graph.serialize(destination=out, format="turtle")
    print(f"{len(graph)} triples written to {out}")
