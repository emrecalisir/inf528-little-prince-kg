"""GraphRAG (Text2Cypher) chatbot for the Little Prince Knowledge Graph.

Flow:  user question -> LLM writes Cypher (Text2Cypher) -> Neo4j -> LLM writes a grounded answer

The LLM backend is pluggable:
    - "ollama":    a local model through Ollama (used for our tests: qwen3:8b)
    - "anthropic": Claude through the Anthropic API (key from env / Colab secrets)
    - "manual":    print the prompt, paste it into any chat interface, paste the answer back

No API key is stored in this file.
"""
from __future__ import annotations

import json
import os
import time
import re
import urllib.request
from dataclasses import dataclass, field
from difflib import SequenceMatcher

from neo4j import GraphDatabase, RoutingControl

# --------------------------------------------------------------------------- Neo4j


def connect():
    return GraphDatabase.driver(
        os.environ["NEO4J_URI"],
        auth=(os.environ.get("NEO4J_USER", "neo4j"), os.environ["NEO4J_PASSWORD"]),
    )


def default_db() -> str:
    return os.environ.get("NEO4J_DATABASE", "neo4j")  # Aura Free uses the instance id as database name


def get_schema(driver, db: str | None = None) -> str:
    """Describe the story graph (not the ontology nodes) for the Text2Cypher prompt."""
    db = db or default_db()
    labels, _, _ = driver.execute_query(
        """MATCH (n) WHERE NOT n:Resource
           UNWIND labels(n) AS label
           WITH label, collect(DISTINCT keys(n)) AS ks
           RETURN label, reduce(acc = [], k IN ks | acc + [x IN k WHERE NOT x IN acc]) AS props
           ORDER BY label""", database_=db, routing_=RoutingControl.READ)
    patterns, _, _ = driver.execute_query(
        """MATCH (a)-[r]->(b) WHERE NOT a:Resource AND NOT b:Resource AND type(r) <> 'INSTANCE_OF'
           WITH head([l IN labels(a) WHERE l <> 'Character' OR size(labels(a)) = 1]) AS from,
                type(r) AS rel, collect(DISTINCT keys(r)) AS ks,
                head([l IN labels(b) WHERE l <> 'Place' AND l <> 'Character' OR size(labels(b)) = 1]) AS to
           RETURN DISTINCT from, rel, to,
                  reduce(acc = [], k IN ks | acc + [x IN k WHERE NOT x IN acc]) AS props
           ORDER BY rel, from, to""", database_=db, routing_=RoutingControl.READ)
    names, _, _ = driver.execute_query(
        "MATCH (n) WHERE NOT n:Resource RETURN n.name AS name ORDER BY name",
        database_=db, routing_=RoutingControl.READ)

    lines = ["Node labels and their properties:"]
    for r in labels:
        lines.append(f"  (:{r['label']}) properties: {', '.join(sorted(r['props']))}")
    lines.append("Note: nodes also carry the labels of their parent classes, e.g. an Inhabitant is also a Character, "
                 "a Planet is also a Place.")
    lines.append("Relationship patterns (direction matters):")
    for r in patterns:
        extra = f"  relationship properties: {', '.join(sorted(r['props']))}" if r["props"] else ""
        lines.append(f"  (:{r['from']})-[:{r['rel']}]->(:{r['to']}){extra}")
    lines.append("Each story node is also linked to its ontology class: (n)-[:INSTANCE_OF]->(c:Class {label: 'Inhabitant'}).")
    lines.append("Relationships may have the property inferred: false (written in the book) or true "
                 "(created by an inference rule, with properties rule and via).")
    if any(r["rel"] in ("BORN_IN", "DIED_IN", "COUNTRY") for r in patterns):
        lines.append("Data from Wikidata: nodes with a wikidata_id have extra properties taken from Wikidata "
                     "(e.g. birth_date, death_date, citizenship, publication_date, description_wd); "
                     "relationships with source: 'wikidata' (BORN_IN, DIED_IN, COUNTRY) come from Wikidata.")
    lines.append("Exact node names: " + "; ".join(r["name"] for r in names))
    return "\n".join(lines)


WRITE_WORDS = re.compile(r"\b(CREATE|MERGE|DELETE|DETACH|SET|REMOVE|DROP|LOAD\s+CSV|CALL\s+db\.|CALL\s+apoc)\b", re.I)


def run_cypher(driver, cypher: str, db: str | None = None) -> list[dict]:
    db = db or default_db()
    if WRITE_WORDS.search(cypher):
        raise ValueError("Only read queries are allowed in the chatbot.")
    records, _, _ = driver.execute_query(cypher, database_=db, routing_=RoutingControl.READ)
    return [dict(r) for r in records]


# --------------------------------------------------------------------------- LLM backends

LAST_USAGE: dict = {}  # token counts of the last Ollama call (prompt_tokens, output_tokens)


def llm_ollama(prompt: str, model: str | None = None) -> str:
    model = model or os.environ.get("OLLAMA_MODEL", "qwen3:8b")  # e.g. OLLAMA_MODEL=qwen2.5-coder:14b
    payload = {"model": model, "stream": False, "keep_alive": "60m", "options": {"temperature": 0},
               "messages": [{"role": "user", "content": prompt}]}
    if model.startswith("qwen3"):
        payload["think"] = False  # qwen3 is a thinking model; we want the answer only
    body = json.dumps(payload).encode()
    req = urllib.request.Request(os.environ.get("OLLAMA_URL", "http://localhost:11434") + "/api/chat",
                                 data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        data = json.loads(resp.read())
    LAST_USAGE.update(prompt_tokens=data.get("prompt_eval_count", 0), output_tokens=data.get("eval_count", 0))
    return data["message"]["content"]


def llm_anthropic(prompt: str, model: str = "claude-sonnet-5-5") -> str:
    import anthropic  # pip install anthropic; key in ANTHROPIC_API_KEY
    msg = anthropic.Anthropic().messages.create(
        model=model, max_tokens=800, messages=[{"role": "user", "content": prompt}])
    return msg.content[0].text


def llm_manual(prompt: str) -> str:
    print("=" * 70 + "\nCopy this prompt into ChatGPT / Claude / Gemini:\n" + "=" * 70)
    print(prompt)
    print("=" * 70 + "\nPaste the answer, then an empty line:")
    lines = []
    while (line := input()) != "":
        lines.append(line)
    return "\n".join(lines)


BACKENDS = {"ollama": llm_ollama, "anthropic": llm_anthropic, "manual": llm_manual}

# --------------------------------------------------------------------------- prompts

TEXT2CYPHER = """You translate questions about the book "The Little Prince" into one Neo4j Cypher query.

Graph schema:
{schema}

Rules:
- Use only the labels, relationship types, directions and properties listed above.
- Match nodes by their exact name, e.g. (p:Character {{name: 'The Little Prince'}}).
- Read-only query: no CREATE, MERGE, SET or DELETE.
- Return readable values (names, properties), not whole nodes.
- When the answer uses a MET, VISITED or LOCATED_ON relationship, also return its `inferred` property (and `rule` if inferred).
- When the answer uses Wikidata data, return the relationship's `source` property, or name the returned
  Wikidata properties as they are (e.g. RETURN a.birth_date AS birth_date).
- Do not use the ontology nodes (:Resource, :Class) unless the question is about classes.
- Output only the Cypher query, without explanation or markdown fences.
{extra_rules}{error_hint}
Question: {question}
Cypher:"""

# Prompt v2: rules and two examples added after the first test round (see report, error analysis).
EXTRA_RULES_V2 = """- To read a relationship's properties, give the relationship a variable: -[m:MET]-> ... RETURN m.inferred.
  Never write (a)-[:MET]->(b).inferred and never use a relationship variable you did not define.
- Use Neo4j 5 syntax: COUNT { (n)--() } to count relationships, not size((n)--()).
  When counting a character's relationships, leave out the ontology link: COUNT { (n)-[r]-() WHERE type(r) <> 'INSTANCE_OF' }.
- For "how is X connected to Y" questions use
  MATCH p = shortestPath((x {name: 'X'})-[*..6]-(y {name: 'Y'}))
  WHERE all(r IN relationships(p) WHERE type(r) <> 'INSTANCE_OF')
  RETURN [r IN relationships(p) | startNode(r).name + ' -[' + type(r) + ']-> ' + endNode(r).name] AS steps,
         [r IN relationships(p) | coalesce(r.inferred, false)] AS inferred,
         [r IN relationships(p) | coalesce(r.source, 'book')] AS source
  (each step keeps the real direction of the relationship)
- For "who is X" questions also return X.description (and X.role if it exists).
- For "what is the relationship between X and Y" match any relationship in both directions:
  MATCH (x {name: 'X'})-[r]-(y {name: 'Y'}) RETURN startNode(r).name AS from, type(r) AS relationship, endNode(r).name AS to

Example question: Did the Little Prince meet the Snake?
Example Cypher:
MATCH (p:Character {name: 'The Little Prince'})-[m:MET]->(s:Character {name: 'The Snake'})
RETURN p.name AS who, s.name AS met, m.inferred AS inferred, m.rule AS rule

Example question: Who lives on Earth?
Example Cypher:
MATCH (c:Character)-[:LIVES_ON]->(:Planet {name: 'Earth'}) RETURN c.name AS character ORDER BY character
"""

ANSWER = """You answer questions about the book "The Little Prince" using ONLY the database result below.

Question: {question}
Cypher query that was run: {cypher}
Database result (JSON): {result}
Provenance computed from the result: {provenance}

Rules:
- Use only facts in the result. If the result is empty, say that the graph does not contain the answer.
- A row means the relationship EXISTS. inferred = false means it is written in the book;
  inferred = true means an inference rule created it. inferred = false never means "did not happen".
- If the provenance includes wikidata, say in the answer that this information comes from Wikidata.
- Answer in 1-4 sentences. Do not add a "Source" line: it is added automatically.
Answer:"""

SOURCE_LINE = {
    "explicit": "Source: explicit relationships written in the book (no inferred relationship was used).",
    "inferred": "Source: this answer was produced by the graph's inference rules (inferred = true).",
    "mixed": "Source: partly explicit relationships from the book and partly the graph's inference rules "
             "(rows with inferred = true come from a rule).",
    "wikidata": "Source: Wikidata (external knowledge base, source = 'wikidata'), not the book.",
    "none": "Source: the graph returned no rows for this question.",
}

# properties that only exist because of the Wikidata enrichment
WIKIDATA_KEYS = ("wikidata", "birth_date", "death_date", "citizenship", "description_wd", "publication_date",
                 "population", "area_km2", "occupation_wd", "language", "instance_of", "country_label",
                 "country_of_origin", "inception", "born_in", "died_in")


def _flat(v):
    return [x for item in v for x in _flat(item)] if isinstance(v, list) else [v]


def provenance(rows: list[dict], cypher: str = "") -> str:
    """explicit / inferred / mixed / wikidata (+ combinations), read from the result and the query, not left to the LLM.
    A Wikidata value is recognised by its column name, by source = 'wikidata' in the result, or by a Wikidata
    property used in the Cypher query (e.g. a.birth_date returned under another name)."""
    if not rows:
        return "none"
    flags = [x for r in rows for k, v in r.items() if "inferred" in k.lower()
             for x in _flat(v) if isinstance(x, bool)]
    wiki = any((("source" in k.lower() and "wikidata" in _flat(v)) or any(w in k.lower() for w in WIKIDATA_KEYS))
               and v not in (None, "", [])
               for r in rows for k, v in r.items())
    wiki = wiki or bool(re.search(r"\.(" + "|".join(k for k in WIKIDATA_KEYS if k != "wikidata") + r")\b", cypher or ""))
    if any(flags) and not all(flags):
        base = "mixed"
    elif flags and all(flags):
        base = "inferred"
    else:
        base = "explicit"
    if wiki:
        return "wikidata" if base == "explicit" else f"{base}+wikidata"
    return base


def source_line(prov: str) -> str:
    if "+" in prov:
        a, b = prov.split("+")
        return SOURCE_LINE[a] + " " + SOURCE_LINE[b].replace("Source: ", "Also: ")
    return SOURCE_LINE[prov]


def clean_cypher(text: str) -> str:
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    m = re.search(r"```(?:cypher)?\s*(.*?)```", text, flags=re.S | re.I)
    if m:
        text = m.group(1)
    return text.strip().rstrip(";")


# --------------------------------------------------------------------------- entity linking
# Step 2 of the lecture's grounding flow: map names in the question to exact node names before Text2Cypher,
# so a typo ("Tipler") is corrected and an unclear name ("Littler") is asked back instead of guessed.

STOP = set("""a an the and or of to in on at by with for from about is are was were be been did do does done has have had
who whom what which when where why how many much more most than then there their his her its it they them this that these
those meet meets met meeting visit visits visited visiting live lives lived living on planet planets order relationship
relationships connected connection between same type kind special inferred explicit written book graph character
characters list all any some each every count compare comparison number people person did tell give show say said
born died earlier later older younger first last made make drew drawings drawing wrote written each one
little prince""".split())


def _sim(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def prune_schema(schema: str, keep_names: list[str], name_labels: dict, question: str) -> str:
    """Schema pruning: keep only the schema lines relevant to this question.

    Kept: the label lines and relationship patterns that touch the labels of the nodes named in the
    question, patterns whose relationship type matches a word of the question (e.g. 'born' -> BORN_IN),
    the general notes, and only the node names used in the question. Falls back to the full schema
    when the question names no node."""
    if not keep_names:
        return schema
    labels = {l for n in keep_names for l in name_labels.get(n, [])}
    stems = {w.lower().strip("?.,!'\"")[:4] for w in question.split() if len(w) > 3}
    out, kept_labels = [], set(labels)
    lines = schema.split("\n")
    for line in lines:
        m = re.match(r"\s*\(:(\w+)\)-\[:(\w+)\]->\(:(\w+)\)", line)
        if m:
            a, rel, b = m.groups()
            rel_words = {w[:4] for w in rel.lower().split("_") if len(w) > 2}
            if a in labels or b in labels or rel_words & stems:
                out.append(line)
                kept_labels |= {a, b}
    result = []
    for line in lines:
        lm = re.match(r"\s*\(:(\w+)\) properties:", line)
        if lm:
            if lm.group(1) in kept_labels:
                result.append(line)
        elif re.match(r"\s*\(:\w+\)-\[", line):
            if line in out:
                result.append(line)
        elif line.startswith("Exact node names:"):
            result.append("Exact node names: " + "; ".join(keep_names))
        else:
            result.append(line)
    return "\n".join(result)


def strip_accents(text: str) -> str:
    """'Saint-Exupéry' -> 'Saint-Exupery': node names are stored without accents."""
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


def link_entities(question: str, names: list[str], auto=0.8, margin=0.15, floor=0.5) -> dict:
    """Return {"linked": [(word, name, score)], "ambiguous": [(word, [(name, score), ...])]}."""
    question = strip_accents(question)
    plain = {n: n.lower().replace("the ", "", 1) for n in names}
    q = question.lower()
    present = {n for n, p in plain.items() if p in q}  # names already written correctly in the question
    covered = {w for n in present for w in plain[n].split()}
    # a typo is compared with characters and places, not with "Planet of the ..." unless the question says planet
    pool = {n: p for n, p in plain.items() if n not in present and (not n.startswith("Planet of") or "planet" in q)}
    words = [w.strip("?.,!'\"") for w in question.split()]
    linked, ambiguous, skip = [], [], set()
    for i, w in enumerate(words):
        lw = w.lower()
        if i in skip or len(lw) < 3 or lw in STOP or lw in covered:
            continue
        cands, used_pair = [], {}
        for n, p in pool.items():
            best = max(_sim(lw, part) for part in [p] + p.split())
            if i + 1 < len(words):  # two-word spelling of a one-word name ("lamp lighter")
                pair = _sim(lw + words[i + 1].lower(), p.replace(" ", ""))
                if pair > best:
                    best, used_pair[n] = pair, True
            cands.append((round(best, 2), n))
        if len(cands) < 2:
            continue
        cands.sort(reverse=True)
        (s1, n1), (s2, _) = cands[0], cands[1]
        if s1 >= 0.97 and not used_pair.get(n1):
            continue  # an exact word of a name
        if s1 >= auto and s1 - s2 >= margin:
            linked.append((w + (" " + words[i + 1] if used_pair.get(n1) else ""), n1, s1))
            if used_pair.get(n1):
                skip.add(i + 1)
        elif s1 >= floor and w[:1].isupper():  # ask back only for capitalised words (names), not for 'born
            ambiguous.append((w, [(n, sc) for sc, n in cands[:3] if sc >= floor]))
    return {"linked": linked, "ambiguous": ambiguous}


def subgraph(driver, names: list[str], db: str | None = None, limit: int = 25) -> dict:
    """Nodes with the given names and the story relationships among them (for the picture under an answer)."""
    db = db or default_db()
    names = list(dict.fromkeys(names))[:limit]
    nodes, _, _ = driver.execute_query(
        "MATCH (n) WHERE n.name IN $names AND NOT n:Resource RETURN n.name AS name, labels(n) AS labels, "
        "[k IN keys(n) WHERE NOT k IN ['name', 'description', 'role'] | k + ': ' + toString(n[k])] AS props",
        names=names, database_=db, routing_=RoutingControl.READ)
    rels, _, _ = driver.execute_query(
        """MATCH (a)-[r]->(b) WHERE a.name IN $names AND b.name IN $names AND type(r) <> 'INSTANCE_OF'
           RETURN a.name AS a, type(r) AS t, b.name AS b, coalesce(r.inferred, false) AS inferred, r.via AS via,
                  r.source AS source""",
        names=names, database_=db, routing_=RoutingControl.READ)
    return {"nodes": [dict(r) for r in nodes], "edges": [dict(r) for r in rels]}


def neighbours(driver, names: list[str], db: str | None = None, limit: int = 8) -> list[str]:
    """Direct neighbours of the given nodes (story relationships only)."""
    recs, _, _ = driver.execute_query(
        """MATCH (n)-[r]-(m) WHERE n.name IN $names AND NOT m:Resource AND type(r) <> 'INSTANCE_OF'
           RETURN DISTINCT m.name AS name LIMIT $limit""",
        names=names, limit=limit, database_=db or default_db(), routing_=RoutingControl.READ)
    return [r["name"] for r in recs]


def names_in(value, known: set) -> list[str]:
    """Node names found in a query result (plain values, lists, and path steps like 'A -[T]-> B')."""
    out = []
    if isinstance(value, dict):
        for v in value.values():
            out += names_in(v, known)
    elif isinstance(value, (list, tuple)):
        for v in value:
            out += names_in(v, known)
    elif isinstance(value, str):
        if value in known:
            out.append(value)
        elif " -[" in value:
            out += [p.strip() for p in re.split(r" -\[\w+\]-> ", value) if p.strip() in known]
    return out


# --------------------------------------------------------------------------- chatbot


@dataclass
class Turn:
    question: str
    attempts: list = field(default_factory=list)  # [(cypher, error or None)]
    cypher: str = ""
    result: list = field(default_factory=list)
    answer: str = ""
    timings: dict = field(default_factory=dict)
    linking: dict = field(default_factory=dict)  # seconds per step: text2cypher, neo4j, answer
    tokens: dict = field(default_factory=dict)  # prompt / output tokens of the Text2Cypher step (Ollama)


class GraphRAGChatbot:
    def __init__(self, driver, backend: str = "ollama", db: str | None = None, max_retries: int = 1,
                 prompt_version: int = 2, schema_mode: str = "full"):
        self.driver, self.db, self.max_retries = driver, db or default_db(), max_retries
        self.schema_mode = schema_mode  # "full" or "pruned" (only the schema relevant to the question)
        self.llm = BACKENDS[backend]
        self.schema = get_schema(driver, db)
        self.extra_rules = EXTRA_RULES_V2 if prompt_version >= 2 else ""
        recs, _, _ = driver.execute_query("MATCH (n) WHERE NOT n:Resource RETURN n.name AS name, labels(n) AS labels",
                                          database_=self.db, routing_=RoutingControl.READ)
        self.names = [r["name"] for r in recs]
        self.name_labels = {r["name"]: r["labels"] for r in recs}

    def ask(self, question: str) -> Turn:
        question = strip_accents(question)  # names in the graph have no accents
        turn, hint = Turn(question), ""
        turn.linking = link_entities(question, self.names)
        if turn.linking["ambiguous"]:
            word, cands = turn.linking["ambiguous"][0]
            options = ", ".join(n for n, _ in cands)
            turn.answer = (f"I could not find '{word}' in the graph. Did you mean: {options}?\n"
                           "Source: entity linking (no query was run).")
            return turn
        for word, name, _ in turn.linking["linked"]:
            hint += f"\nEntity linking: in this question '{word}' means the node named '{name}'.\n"
        tm = turn.timings
        tm.update(text2cypher=0.0, neo4j=0.0, answer=0.0)
        schema = self.schema
        if self.schema_mode == "pruned":
            q = question.lower()
            named = [n for n in self.names if n.lower().replace("the ", "", 1) in q]
            named = [n for n in named if not any(n != m and n.lower() in m.lower() for m in named)]
            named += [name for _, name, _ in turn.linking["linked"]]
            schema = prune_schema(self.schema, list(dict.fromkeys(named)), self.name_labels, question)
        turn.tokens.update(prompt=0, output=0, schema_chars=len(schema))
        for _ in range(self.max_retries + 1):
            t0 = time.time()
            cypher = clean_cypher(self.llm(TEXT2CYPHER.format(schema=schema, question=question,
                                                              extra_rules=self.extra_rules,
                                                              error_hint=hint)))
            tm["text2cypher"] += time.time() - t0
            turn.tokens["prompt"] += LAST_USAGE.get("prompt_tokens", 0)
            turn.tokens["output"] += LAST_USAGE.get("output_tokens", 0)
            t0 = time.time()
            try:
                rows = run_cypher(self.driver, cypher, self.db)
                tm["neo4j"] += time.time() - t0
            except Exception as e:  # syntax error, unknown label, write attempt ...
                err = str(e).split("\n")[0][:300]
                turn.attempts.append((cypher, err))
                hint = (f"\nYour previous query\n{cypher}\nfailed with this error: {err}\n"
                        "Write a corrected query.\n")
                continue
            turn.attempts.append((cypher, None))
            turn.cypher, turn.result = cypher, rows
            break
        else:
            turn.answer = "I could not build a working Cypher query for this question."
            return turn
        prov = provenance(turn.result, turn.cypher)
        t0 = time.time()
        answer = self.llm(ANSWER.format(question=question, cypher=turn.cypher, provenance=prov,
                                        result=json.dumps(turn.result, default=str))).strip()
        answer = re.sub(r"<think>.*?</think>", "", answer, flags=re.S).strip()
        answer = re.sub(r"\n*Source:.*$", "", answer, flags=re.S | re.I).strip()
        tm["answer"] = time.time() - t0
        turn.answer = f"{answer}\n{source_line(prov)}"
        return turn
