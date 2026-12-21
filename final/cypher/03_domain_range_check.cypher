// Task 2: check every story relationship against the rdfs:domain and rdfs:range
// declared in the ontology. A node satisfies a class if its own class IS that
// class or a subclass of it (rdfs:subClassOf is followed, e.g. Planet -> Place).

// 1) Summary per relationship type
MATCH (s)-[r]->(o)
WHERE NOT s:Resource AND NOT o:Resource AND type(r) <> 'INSTANCE_OF'
OPTIONAL MATCH (p:Resource:Property {label: type(r)})
OPTIONAL MATCH (p)-[:domain]->(d:Class)
OPTIONAL MATCH (p)-[:range]->(rg:Class)
WITH type(r) AS relationship, d, rg, s, o, p,
     EXISTS { MATCH (s)-[:INSTANCE_OF]->(:Class)-[:subClassOf*0..]->(d) } AS domainOk,
     EXISTS { MATCH (o)-[:INSTANCE_OF]->(:Class)-[:subClassOf*0..]->(rg) } AS rangeOk
RETURN relationship,
       d.label  AS domain,
       rg.label AS range,
       count(*) AS checked,
       sum(CASE WHEN p IS NULL THEN 1 ELSE 0 END) AS not_in_ontology,
       sum(CASE WHEN p IS NOT NULL AND NOT (domainOk AND rangeOk) THEN 1 ELSE 0 END) AS violations
ORDER BY relationship;

// 2) The violating relationships themselves (empty result = no violations)
MATCH (s)-[r]->(o)
WHERE NOT s:Resource AND NOT o:Resource AND type(r) <> 'INSTANCE_OF'
MATCH (p:Resource:Property {label: type(r)})-[:domain]->(d:Class),
      (p)-[:range]->(rg:Class)
WITH s, r, o, d, rg,
     EXISTS { MATCH (s)-[:INSTANCE_OF]->(:Class)-[:subClassOf*0..]->(d) } AS domainOk,
     EXISTS { MATCH (o)-[:INSTANCE_OF]->(:Class)-[:subClassOf*0..]->(rg) } AS rangeOk
WHERE NOT (domainOk AND rangeOk)
RETURN s.name AS subject, type(r) AS relationship, o.name AS object,
       CASE WHEN domainOk THEN 'ok' ELSE 'subject is not a ' + d.label END AS domain_check,
       CASE WHEN rangeOk THEN 'ok' ELSE 'object is not a ' + rg.label END AS range_check;
