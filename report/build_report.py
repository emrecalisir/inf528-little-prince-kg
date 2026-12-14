"""Build report/report.html (then print it to PDF with headless Chrome).

The appendix tables are generated from the project files (LPG Cypher, ontology, test results),
so the report always matches the code.
"""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
E = html.escape


def lpg_lists():
    src = (ROOT / "cypher/01_lpg_create.cypher").read_text()
    var, nodes = {}, []
    for m in re.finditer(r"CREATE \((\w+):([\w:]+) \{name: '((?:[^'\\]|\\')*)'", src):
        name = m.group(3).replace("\\'", "'")
        var[m.group(1)] = name
        nodes.append((name, m.group(2).replace(":", ", ")))
    rels = [(var[a], t, var[b]) for a, t, b in re.findall(r"CREATE \((\w+)\)-\[:(\w+)[^\]]*\]->\((\w+)\)", src)]
    return nodes, rels


def tests(name):
    return json.loads((ROOT / "results" / name).read_text())


def detail(t):
    rows = json.dumps(t["result"], ensure_ascii=False)
    if len(rows) > 600:
        rows = rows[:600] + " ..."
    return (f"<div class='test'><p><b>{E(t['type'])}:</b> <i>{E(t['question'])}</i></p>"
            f"<pre>{E(t['cypher'])}</pre><p class='small'><b>Raw result:</b> {E(rows)}</p>"
            f"<p class='small'><b>Answer:</b> {E(t['answer']).replace(chr(10), '<br>')}</p></div>")


def main():
    nodes, rels = lpg_lists()
    final = tests("tests_round4_final.json")
    base = tests("tests_round1_baseline.json")
    by_type = {t["type"]: t for t in final}
    ttl = (ROOT / "ontology/little_prince.ttl").read_text()
    ttl_excerpt = "\n".join(ttl.split("\n")[:24]) + "\n...\nlp:LIVES_ON a rdf:Property ;\n    rdfs:domain lp:Character ;\n    rdfs:range lp:Planet ."
    n_counts = {}
    for _, lab in nodes:
        k = lab.split(", ")[-1]
        n_counts[k] = n_counts.get(k, 0) + 1

    def ok(round_):
        return sum(1 for t in round_ if t["cypher"]), sum(1 for t in round_ if t["result"])

    b_ok, b_rows = ok(base)
    f_ok, f_rows = ok(final)

    appendix_entities = "".join(f"<tr><td>{E(n)}</td><td>{E(l)}</td></tr>" for n, l in nodes)
    appendix_rels = "".join(f"<tr><td>{E(a)}</td><td>{E(t)}</td><td>{E(b)}</td></tr>" for a, t, b in rels)
    appendix_tests = ""
    for i, (b, f) in enumerate(zip(base, final), 1):
        b_status = ("OK" if b["result"] else ("empty result" if b["cypher"] else "query failed: " +
                    E((b["attempts"][-1]["error"] or "")[:110])))
        appendix_tests += (f"<tr><td>{i}</td><td>{E(f['type'])}<br><i>{E(f['question'])}</i></td>"
                           f"<td class='small'>{b_status}</td><td><pre class='tiny'>{E(f['cypher'])}</pre></td>"
                           f"<td class='small'>{E(f['answer']).replace(chr(10), '<br>')}</td></tr>")

    prompt_v2 = (ROOT / "chatbot/graphrag.py").read_text()
    t2c = prompt_v2[prompt_v2.index('TEXT2CYPHER = """') + 17: prompt_v2.index('"""', prompt_v2.index('TEXT2CYPHER = """') + 17)]
    rules = prompt_v2[prompt_v2.index('EXTRA_RULES_V2 = """') + 20: prompt_v2.index('"""', prompt_v2.index('EXTRA_RULES_V2 = """') + 20)]
    ans = prompt_v2[prompt_v2.index('ANSWER = """') + 12: prompt_v2.index('"""', prompt_v2.index('ANSWER = """') + 12)]

    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>INF 528 Assignment 4 - The Little Prince</title>
<style>
@page {{ size: A4; margin: 17mm 17mm 16mm 17mm; }}
body {{ font-family: 'Times New Roman', Times, serif; font-size: 10.3pt; line-height: 1.27; color: #111; }}
h1 {{ font-size: 15pt; text-align: center; margin: 0 0 2px; }}
.sub {{ text-align: center; font-size: 10pt; margin-bottom: 10px; }}
h2 {{ font-size: 11.6pt; margin: 11px 0 4px; }}
h3 {{ font-size: 10.6pt; margin: 8px 0 3px; }}
p {{ margin: 3px 0 5px; text-align: justify; }}
pre {{ font-family: Menlo, Consolas, monospace; font-size: 7.6pt; background: #f4f4f4; padding: 4px 6px;
       white-space: pre-wrap; margin: 3px 0; border-left: 2px solid #999; }}
pre.tiny {{ font-size: 6.6pt; padding: 2px 3px; border: 0; }}
table {{ border-collapse: collapse; width: 100%; font-size: 8.8pt; margin: 4px 0; }}
td, th {{ border: 1px solid #aaa; padding: 2px 4px; vertical-align: top; text-align: left; }}
th {{ background: #e9e9e9; }}
.small {{ font-size: 8.4pt; }}
.test {{ border: 1px solid #ccc; padding: 3px 6px; margin: 4px 0; page-break-inside: avoid; }}
.fig {{ text-align: center; margin: 4px 0; }}
.fig img {{ width: 80%; }}
.cap {{ font-size: 8.6pt; text-align: center; margin-top: 0; }}
.pb {{ page-break-before: always; }}
ul {{ margin: 2px 0 5px 18px; padding: 0; }} li {{ margin: 1px 0; }}
</style></head><body>

<h1>Knowledge Graph Construction and GraphRAG Chatbot Simulation:<br>The Little Prince</h1>
<div class="sub">INF 528 Advanced Topics in Computer Engineering, Assignment 4, Topic 7<br>
Emre Çalışır (26421004), Galatasaray University, December 2026</div>

<h2>1. Introduction, chosen topic and LPG construction</h2>
<p>This assignment applies the formula <i>Labeled Property Graph (LPG) + Ontology + Inference = Knowledge Graph</i>
to Antoine de Saint-Exupéry's novella <i>The Little Prince</i> (topic 7), and builds a GraphRAG (Text2Cypher)
chatbot on the resulting Knowledge Graph (KG). Code, data and test logs: <code>https://github.com/emrecalisir/inf528-little-prince-kg</code>. The source text is the English Wikipedia article
<i>The Little Prince</i> (introduction, <i>Plot</i> and <i>Inspirations</i> sections, about five pages).
The story suits a graph well: a prince leaves his asteroid B-612, visits six small planets that each have a single
adult inhabitant, then lands on Earth, where he meets the snake, the fox and the narrator.</p>
<p>We read the text and wrote a flat entity/relationship list (Appendix 1), e.g.
<code>The Little Prince -- VISITED --&gt; Planet of the King</code>. From it we wrote the Cypher
<code>CREATE</code> statements by hand (<code>cypher/01_lpg_create.cypher</code>). The LPG has
<b>{len(nodes)} nodes</b> ({n_counts.get('Character', 0)} Character, {n_counts.get('Inhabitant', 0)} Inhabitant,
{n_counts.get('Planet', 0)} Planet, {n_counts.get('Place', 0)} other Place, {n_counts.get('RealPerson', 0)} RealPerson)
and <b>{len(rels)} relationships</b> of 13 types (LIVES_ON, VISITED, MET, LOCATED_ON, LOVES, TAMED, DISCOVERED,
RECOMMENDED, CRASHED_IN, FOUND, BIT, INSPIRED, MARRIED_TO). Nodes carry properties such as
<code>name</code>, <code>role</code>, <code>description</code>, <code>visit_order</code> and
<code>sunsets_per_day</code> (1440 for the lamplighter's planet). At this stage there is no class or ontology.</p>
<p><b>(a) Questions the LPG answers directly.</b> Which planets did the prince visit, and in which order
(<code>VISITED</code> + <code>visit_order</code>)? Who lives on Earth? Who inspired the Rose
(Consuelo de Saint-Exupéry)? Where did the narrator crash (the Sahara)? Whom did the prince meet on Earth?</p>
<p><b>(b) A relationship that is not written but can be derived.</b> The prince <i>met</i> the King (and the
Conceited Man, the Tippler, the Businessman, the Lamplighter and the Geographer): he visited each of their planets,
and each planet is inhabited by exactly one adult.</p>
<p><b>(c) Why the LPG cannot answer it yet.</b> The query
<code>MATCH (:Character {{name:'The Little Prince'}})-[:MET]-&gt;(k {{name:'The King'}})</code> returns no rows:
the text never says "met" for these six encounters, so there is no <code>MET</code> edge. The fact follows only from
two edges (<code>VISITED</code>, <code>LIVES_ON</code>) plus knowledge that the graph does not hold: that these
characters are the <i>sole inhabitants</i> of small planets. Without a class for such characters and a rule that
combines the two edges, the LPG cannot tell this case apart from Earth, where visiting does not mean meeting everyone.</p>

<div class="fig"><img src="../figures/kg_after.png"><p class="cap">Figure 1. The final Knowledge Graph.
Grey edges are written in the text; red dashed edges were created by inference rule R1.
(<code>figures/lpg_before.png</code> shows the LPG without them.)</p></div>

<h2>2. Ontology, inference rule and before/after comparison</h2>
<p><b>Ontology.</b> We wrote a small RDFS ontology with Python's <code>rdflib</code>
(<code>ontology/build_ontology.py</code> → <code>little_prince.ttl</code>, 82 triples). It defines five classes:
<code>Character</code>, <code>Place</code> and <code>RealPerson</code>, plus two <code>rdfs:subClassOf</code> relations,
<code>Inhabitant ⊑ Character</code> and <code>Planet ⊑ Place</code>. All 13 relationship types are declared as
<code>rdf:Property</code> with <code>rdfs:domain</code> and <code>rdfs:range</code> (e.g. LIVES_ON: Character → Planet,
INSPIRED: RealPerson → Character). Class and property names are identical to the LPG labels and relationship types.</p>
<pre>{E(ttl_excerpt)}</pre>
<p><b>Loading.</b> We used <b>rdflib-neo4j</b> (v1.1) with <code>HANDLE_VOCAB_URI_STRATEGY.IGNORE</code>
(<code>ontology/load_ontology.py</code>). The ontology becomes <code>:Resource:Class</code> and
<code>:Resource:Property</code> nodes with <code>uri</code> and <code>label</code>, connected by
<code>subClassOf</code>, <code>domain</code> and <code>range</code> relationships. A Cypher statement then links every
story node to its most specific class with <code>INSTANCE_OF</code> (29 links: 9 Character, 6 Inhabitant, 8 Planet,
3 Place, 3 RealPerson); superclasses are reached through <code>subClassOf</code>.</p>
<p><b>Domain/range check.</b> <code>cypher/03_domain_range_check.cypher</code> tests every story relationship:
the subject must be an instance of the declared domain or of one of its subclasses
(<code>(s)-[:INSTANCE_OF]-&gt;(:Class)-[:subClassOf*0..]-&gt;(domain)</code>), and likewise for the object and the range.
<b>Result: 43 relationships checked, 0 violations, 0 relationship types missing from the ontology.</b>
To make sure the check really detects errors, we temporarily added an invalid edge
(<i>Antoine de Saint-Exupery</i> –LIVES_ON→ <i>The Well</i>); the query reported both problems
("subject is not a Character", "object is not a Planet"), and we then deleted the test edge.</p>
<p><b>Inference rule R1</b> (<code>cypher/04_inference_met.cypher</code>):
<code>VISITED(c, p) ∧ LIVES_ON(i, p) ∧ Inhabitant(i) ⇒ MET(c, i)</code>.
Assumption: each of the six small planets has a single inhabitant, so a visitor necessarily meets him; the rule is
restricted to the ontology class <code>Inhabitant</code> so that it does not fire on Earth. The six explicit MET edges
from the text are marked <code>inferred: false</code>; the rule created <b>6 new MET relationships</b> with
<code>inferred: true</code>, the rule name and the planet (<code>via</code>).</p>
<pre>MATCH (c)-[:VISITED]-&gt;(p:Planet)&lt;-[:LIVES_ON]-(i)
MATCH (i)-[:INSTANCE_OF]-&gt;(:Resource:Class {{label: 'Inhabitant'}})
WHERE c &lt;&gt; i AND NOT EXISTS {{ MATCH (c)-[:MET]-(i) }}
MERGE (c)-[m:MET]-&gt;(i)
  ON CREATE SET m.inferred = true, m.rule = 'R1: ...', m.via = p.name</pre>
<p><b>(a) Before/after.</b> In the LPG stage I could not answer <i>"Did the Little Prince meet the King?"</i> because
the meeting is never written in the text and the graph had no notion that the King is the sole inhabitant of his
planet. After adding the ontology (the class <code>Inhabitant</code>) and inference rule R1, the
<code>MET</code> relationship (marked <code>inferred: true</code>) became part of the graph, and I can now answer this
question. The same query that returned no rows now returns the King, and the chatbot says the answer came from the
rule. In total the prince's MET relationships grew from 6 (all explicit) to 12 (6 explicit, 6 inferred).</p>
<p><b>(b)</b> The Turtle excerpt and the check result are shown above; the loading method is rdflib-neo4j.</p>

<h2>3. GraphRAG chatbot design</h2>
<p>The chatbot (<code>chatbot/graphrag.py</code>, Colab notebook <code>little_prince_graphrag.ipynb</code>) follows
<i>question → LLM (Text2Cypher) → Neo4j → LLM (grounded answer)</i>:</p>
<ul>
<li><b>Schema in the prompt.</b> The schema is read from the database: labels with their properties, every
relationship pattern with its direction (e.g. <code>(:Character)-[:LIVES_ON]-&gt;(:Planet)</code>), the meaning of
<code>inferred</code>, and the exact node names. Ontology nodes are left out.</li>
<li><b>Text2Cypher.</b> The LLM writes one read-only query. The runner refuses write clauses and uses a READ
transaction. If Neo4j returns an error, the error is sent back to the LLM once for a corrected query.</li>
<li><b>Grounded answer.</b> The rows go back to the LLM with the instruction to use only these facts.</li>
<li><b>Explicit or inferred.</b> The <code>Source:</code> line is computed in code from the <code>inferred</code>
values in the result (explicit, inferred or mixed) and appended to every answer, so it does not depend on the LLM.</li>
<li><b>LLM backends.</b> <code>ollama</code> (local model), <code>anthropic</code> (API key from Colab secrets) and
<code>manual</code> (copy the prompt into any chat interface). All tests below used the free local model
<b>qwen3:8b</b> via Ollama at temperature 0, against Neo4j 5.26.</li>
</ul>

<h2>4. Test results and error analysis</h2>
<p>We tested eight questions of six types: entity information, relationship (general, explicit and inferred),
path-finding, listing (with and without inferred edges) and comparison. We ran the whole set four times while
improving the prompt; every attempt is stored in <code>results/</code>. With the first prompt only
<b>{b_ok} of 8</b> questions produced a query that ran, and only <b>{b_rows}</b> returned data. With the final prompt
<b>{f_ok} of 8</b> queries ran on the first attempt and <b>{f_rows} of 8</b> returned the expected data.
Three representative tests (full table in Appendix 5):</p>
{detail(by_type['Relationship (explicit)'])}
{detail(by_type['Relationship (inferred)'])}
{detail(by_type['Path-finding'])}
<p><b>Cases in which the LLM produced a wrong query, and the fixes.</b></p>
<ul>
<li><i>Unnamed relationship variable</i> (5 of 8 questions in round 1): the model read properties from a relationship
it had not named, e.g. <code>(c)-[:MET]-&gt;(k).inferred</code>, <code>MET.inferred</code> or an undefined
<code>r</code>; the one-time error feedback did not help, as the model repeated the same mistake. Fix: a rule
("give the relationship a variable: <code>-[m:MET]-&gt;</code> … <code>m.inferred</code>") and one example.</li>
<li><i>Outdated syntax</i>: <code>size((f)-[]-&gt;())</code>, removed in Neo4j 5; the corrected attempt invented a
<code>FROM</code> clause. Fix: a rule to use <code>COUNT {{ }}</code>.</li>
<li><i>Wrong guess instead of a path query</i>: for "How is Silvia Hamilton Reinhardt connected to the Little Prince?"
the model guessed a <code>MARRIED_TO</code> edge, got no rows, and the bot answered "not in the graph". Fix: a
<code>shortestPath</code> template.</li>
<li><i>Wrong property name</i>: <code>p.sunsets_per</code> instead of <code>p.sunsets_per_day</code>, so the 1440 sunsets
were missed in round 1; with the schema rules this did not recur.</li>
<li><i>Errors in the answer, not the query</i> (round 2): the model read <code>inferred: false</code> as "the prince did
not meet the fox", and counted the ontology link <code>INSTANCE_OF</code> as a story relationship. Fixes: an answer
rule ("<code>inferred = false</code> means written in the book, never 'did not happen'") and excluding
<code>INSTANCE_OF</code> when counting. We also moved the explicit/inferred label from the LLM into code after the
model labelled a plain count as "inferred".</li>
<li><i>Lost direction in paths</i> (round 3): the path returned only relationship types, and the model said the prince
"is tamed by" the fox. Fix: the query returns directed steps (<code>The Little Prince -[TAMED]-&gt; The Fox</code>).</li>
</ul>
<p>One extra run failed only because of a bug in our own prompt template (doubled braces copied into the
examples); it is not counted as a model error.</p>

<h2>5. Discussion and limitations</h2>
<p>The ontology added two things the LPG lacked: a check that every relationship makes sense (domain/range) and a
safe basis for inference (R1 fires only for the class <code>Inhabitant</code>). R1 is still an assumption, true for
this story's six one-person planets but not a general law. The graph is small and hand-made (29 nodes), so it covers
only the main plot; e.g. the sheep, the baobabs and the volcanoes are properties rather than nodes. RDFS does not
reason by itself in Neo4j: subclass, domain and range are used only through our Cypher queries. The 8B local model
needed explicit rules and examples to write correct Cypher; with them all eight test queries worked, but answer
wording can still be imprecise (the final path answer says Reinhardt is "inspired by the Fox" instead of the reverse),
which is why the provenance line is computed in code.</p>

<h2>6. Conclusion</h2>
<p>Starting from about five pages of text we built an LPG of {len(nodes)} nodes and {len(rels)} relationships, added an
RDFS ontology loaded with rdflib-neo4j, validated all relationships against it, and derived six new MET relationships
with a class-aware Cypher rule. A question that the LPG could not answer ("Did the prince meet the King?") is
answered after the transformation, with a source line showing that the answer comes from the inference rule. The
GraphRAG chatbot's queries ran and returned the expected data for all eight test questions once the Text2Cypher
prompt contained the schema, explicit rules and two examples.</p>

<h2>References</h2>
<p class="small">[1] Wikipedia contributors, "The Little Prince", <i>Wikipedia</i>, accessed 8 December 2026.
[2] Neo4j, <i>rdflib-neo4j</i> documentation and package v1.1. [3] W3C, <i>RDF Schema 1.1</i>, 2014.
[4] S. N. Turhan, INF 528 lecture notes: "Combining Large Language Models with Knowledge Graphs" and
"Performance Optimisation Techniques", Galatasaray University, 2026.</p>

<h2>AI-use note</h2>
<p class="small">As the assignment encourages, I used LLMs actively. I used Claude (Anthropic) as a coding and writing
assistant to draft the entity/relationship list from the source text, the Cypher statements, the rdflib ontology and loader,
the chatbot code, the test script, and first drafts of this report and the slides. I was personally involved in each of these
parts: I chose the topic and the source text, read and checked the entity/relationship list and the graph against the text,
reviewed the ontology, the inference rule and its assumption, went through the chatbot tests and the error analysis, and
read, corrected and edited the report and the slides. Every query was run on Neo4j (local 5.26 and Aura Free), and all
numbers in this report come from those runs. The chatbot's own LLM in all reported tests was qwen3:8b, run locally with
Ollama.</p>

<div class="pb"></div>
<h2>Appendix 1. Entity and relationship list</h2>
<table><tr><th>Entity</th><th>Labels</th></tr>{appendix_entities}</table>
<table><tr><th>Subject</th><th>Relationship</th><th>Object</th></tr>{appendix_rels}</table>
<p class="small">Added by rule R1 (inferred: true): The Little Prince –MET→ The King, The Conceited Man, The Tippler,
The Businessman, The Lamplighter, The Geographer.</p>

<h2>Appendix 2. Graph schema (as given to the LLM)</h2>
<pre>{E((ROOT / 'results/schema.txt').read_text())}</pre>

<h2>Appendix 3. Full RDFS ontology (Turtle)</h2>
<pre>{E(ttl)}</pre>

<h2>Appendix 4. Prompts</h2>
<h3>Text2Cypher prompt</h3><pre>{E(t2c)}</pre>
<h3>Rules and examples added in round 2 (prompt v2)</h3><pre>{E(rules)}</pre>
<h3>Answer prompt</h3><pre>{E(ans)}</pre>

<h2>Appendix 5. All test questions</h2>
<table><tr><th>#</th><th>Type / question</th><th>Round 1 (baseline prompt)</th><th>Final Cypher</th><th>Final answer</th></tr>
{appendix_tests}</table>
</body></html>"""
    (ROOT / "report/report.html").write_text(page, encoding="utf-8")
    print("report/report.html written")


if __name__ == "__main__":
    main()
