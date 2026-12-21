// Final project - task 2: three chained inference rules (run in this order).
// Every relationship a rule creates gets inferred: true, the rule text and, where useful, `via`.
// Relationships written by hand are marked inferred: false first.

MATCH ()-[r:MET|VISITED|LOCATED_ON]->()
WHERE r.inferred IS NULL
SET r.inferred = false;

// ---------------------------------------------------------------------------
// R2 (transitive): LOCATED_ON(a, b) AND LOCATED_ON(b, c)  =>  LOCATED_ON(a, c)
// e.g. The Well is in the Sahara and the Sahara is on Earth, so the Well is on Earth.
MATCH (a)-[:LOCATED_ON*2..]->(c)
WHERE a <> c AND NOT EXISTS { MATCH (a)-[:LOCATED_ON]->(c) }
MERGE (a)-[r:LOCATED_ON]->(c)
  ON CREATE SET r.inferred = true,
                r.rule = 'R2: LOCATED_ON(a,b) AND LOCATED_ON(b,c) => LOCATED_ON(a,c)'
RETURN a.name AS place, c.name AS located_on, 'R2' AS rule;

// ---------------------------------------------------------------------------
// R3 (uses R2): VISITED(c, x) AND LOCATED_ON(x, y)  =>  VISITED(c, y)
// Whoever stood at the well has been in the Sahara and on Earth.
MATCH (c)-[:VISITED]->(x)-[:LOCATED_ON]->(y)
WHERE NOT EXISTS { MATCH (c)-[:VISITED]->(y) }
MERGE (c)-[r:VISITED]->(y)
  ON CREATE SET r.inferred = true,
                r.rule = 'R3: VISITED(c,x) AND LOCATED_ON(x,y) => VISITED(c,y)',
                r.via = x.name
RETURN c.name AS visitor, y.name AS visited, x.name AS via, 'R3' AS rule;

// ---------------------------------------------------------------------------
// R1 (Assignment 4, uses R3): VISITED(c, p) AND LIVES_ON(i, p) AND Inhabitant(i)  =>  MET(c, i)
// Each of the six small planets has a single adult, so a visitor necessarily meets him.
// Limited to the class Inhabitant on purpose: visiting Earth does not mean meeting everyone on it.
MATCH (c)-[:VISITED]->(p:Planet)<-[:LIVES_ON]-(i)
MATCH (i)-[:INSTANCE_OF]->(:Resource:Class {label: 'Inhabitant'})
WHERE c <> i AND NOT EXISTS { MATCH (c)-[:MET]-(i) }
MERGE (c)-[m:MET]->(i)
  ON CREATE SET m.inferred = true,
                m.rule = 'R1: VISITED(c,p) AND LIVES_ON(i,p) AND Inhabitant(i) => MET(c,i)',
                m.via = p.name
RETURN c.name AS visitor, i.name AS met, p.name AS via, 'R1' AS rule;

// Summary
MATCH ()-[r]->() WHERE r.inferred = true
RETURN type(r) AS relationship, count(*) AS inferred_relationships ORDER BY relationship;
