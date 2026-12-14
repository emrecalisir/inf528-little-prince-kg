// Task 2: Cypher-based inference rule
//
// Rule R1 (MET):
//   VISITED(c, p)  AND  LIVES_ON(i, p)  AND  i is an Inhabitant   =>   MET(c, i)
//
// Assumption: the six small planets each have a single adult inhabitant
// (ontology class Inhabitant), so a visitor to such a planet necessarily
// meets that inhabitant. The rule is limited to the Inhabitant class on purpose:
// on a large planet such as Earth, visiting does not imply meeting everyone.
//
// Explicit MET relationships from the text are marked inferred: false,
// the ones created by the rule inferred: true (plus the rule name).

MATCH ()-[m:MET]->()
WHERE m.inferred IS NULL
SET m.inferred = false;

MATCH (c)-[:VISITED]->(p:Planet)<-[:LIVES_ON]-(i)
MATCH (i)-[:INSTANCE_OF]->(:Resource:Class {label: 'Inhabitant'})
WHERE c <> i AND NOT EXISTS { MATCH (c)-[:MET]-(i) }
MERGE (c)-[m:MET]->(i)
  ON CREATE SET m.inferred = true,
                m.rule = 'R1: VISITED(c,p) AND LIVES_ON(i,p) AND Inhabitant(i) => MET(c,i)',
                m.via = p.name
RETURN c.name AS visitor, i.name AS met, p.name AS on_planet;

// Explicit vs inferred MET relationships
MATCH ()-[m:MET]->()
RETURN m.inferred AS inferred, count(*) AS relationships;
