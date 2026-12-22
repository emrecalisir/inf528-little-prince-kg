"""Build final/report/slides.html (16:9 pages, printed to PDF with headless Chrome) and
final/report/speaker_notes.html. Numbers are read from the result files."""
import html
import json
import statistics
from pathlib import Path

FINAL = Path(__file__).resolve().parents[1]
ROOT = FINAL.parent
E = html.escape


def load(name):
    return json.loads((FINAL / "results" / name).read_text())


full, pruned, grades, idx = load("eval_full.json"), load("eval_pruned.json"), load("grades.json"), load("index_benchmark.json")
n = len(full)
ok_f = sum(1 for t in full if grades["full"][t["id"]]["correct"])
ok_p = sum(1 for t in pruned if grades["pruned"][t["id"]]["correct"])
ok_cf = sum(1 for v in grades["coder_full"].values() if v["correct"])
ok_cp = sum(1 for v in grades["coder_pruned"].values() if v["correct"])
tok_f = statistics.mean(t["tokens"]["prompt"] for t in full if t["tokens"].get("prompt"))
tok_p = statistics.mean(t["tokens"]["prompt"] for t in pruned if t["tokens"].get("prompt"))
pt = load("pruning_timing.json")["summary"]
t2c_f, t2c_p = pt["full"]["median_seconds"], pt["pruned"]["median_seconds"]
cover = (ROOT / "figures/images/cover_first_edition.jpg").resolve().as_uri()
graph = (FINAL / "report/full_graph.png").resolve().as_uri()

eval_rows = "".join(
    f"<tr><td>{t['id']}</td><td>{E(t['type'])}</td><td>{'✔' if grades['full'][t['id']]['correct'] else '✘'}</td>"
    f"<td>{'✔' if grades['pruned'][t['id']]['correct'] else '✘'}</td>"
    f"<td>{'✔' if grades['coder_full'][t['id']]['correct'] else '✘'}</td><td>{'✔' if grades['coder_pruned'][t['id']]['correct'] else '✘'}</td></tr>" for t in full)
idx_rows = "".join(
    f"<tr><td>{E(q)}</td><td>{', '.join(b['scan_operators'])}</td><td>{b['db_hits']}</td>"
    f"<td>{', '.join(idx['after'][q]['scan_operators'])}</td><td>{idx['after'][q]['db_hits']}</td></tr>"
    for q, b in idx["before"].items())
errors = "".join(f"<li><b>{t['id']}</b>: {E(grades['full'][t['id']]['note'])}</li>"
                 for t in full if not grades["full"][t["id"]]["correct"]) or "<li>No wrong answers.</li>"

OP = {"NodeByLabelScan": "reads all nodes of the label", "NodeIndexSeek": "index lookup", "AllNodesScan": "reads every node"}
idx_rows = "".join(
    f"<tr><td>{E(q)}</td><td>{OP.get(b['scan_operators'][0], b['scan_operators'][0])}</td><td>{b['db_hits']}</td>"
    f"<td>{OP.get(idx['after'][q]['scan_operators'][0], idx['after'][q]['scan_operators'][0])}</td><td><b>{idx['after'][q]['db_hits']}</b></td></tr>"
    for q, b in idx["before"].items())


def key(text):
    return f'<p class="key">{text}</p>'


SLIDES = [
    ("title", f"""<div class="titlebox"><h1>Scaling the Knowledge Graph</h1>
<h2>A full-scale GraphRAG system for <i>The Little Prince</i></h2>
<p>INF 528 · Final Project · Topic 7<br>Emre Çalışır (26421004) · Galatasaray University · December 2026</p></div>
<img class="cover" src="{cover}"><p class="credit">Cover of the 1943 first edition (Reynal &amp; Hitchcock), low-resolution, for discussion</p>"""),
    ("What changed since Assignment 4", key("Same topic and same idea, but a 4× longer text, a deeper ontology, more rules, outside facts from Wikidata, and real measurements.")
     + """<table class="big"><tr><th></th><th>Assignment 4</th><th>Final project</th></tr>
<tr><td>Text we read</td><td>~5 pages</td><td><b>whole Wikipedia article (~11,000 words)</b></td></tr>
<tr><td>Nodes / relationships written by hand</td><td>29 / 43</td><td><b>61 / 101</b></td></tr>
<tr><td>Ontology (kinds of things)</td><td>5 classes, 2 levels</td><td><b>16 classes, 3 levels</b></td></tr>
<tr><td>Rules that add new facts</td><td>1 rule, 6 facts</td><td><b>3 rules in a chain, 10 facts</b></td></tr>
<tr><td>Outside knowledge (Wikidata)</td><td>-</td><td><b>22 nodes linked, 18 new relationships</b></td></tr>
<tr><td>Test questions</td><td>8</td><td><b>10, with our own correct answers</b></td></tr>
<tr><td>Speed work</td><td>-</td><td><b>indexes + schema pruning</b></td></tr></table>
<p class="note">Pipeline: build the graph (LPG) → add meaning (ontology + rules) → chatbot (GraphRAG) → test it → make it faster</p>"""),
    ("The final Knowledge Graph", key("77 nodes and 129 relationships. Left: the story. Right: the real people and places behind the book. "
     "<span class='red'>Red dashed</span> = added by our rules · <span class='green'>green dotted</span> = added from Wikidata.")
     + f"""<img class="full" style="height:5.2in" src="{graph}">"""),
    ("Ontology: the dictionary of the graph", key("The ontology says which kinds of things exist and which relationships are allowed between them, so the graph can be checked.")
     + """<div class="cols"><div><pre class="tree">Character
 ├─ Inhabitant   (the six adults)
 ├─ Animal       (Fox, Snake, Sheep ...)
 └─ Flower       (Rose, Desert Flower ...)
Place
 ├─ Planet
 │   └─ Asteroid (B-612)
 └─ EarthPlace   (Sahara, Well ...)
Object
 ├─ Drawing  ├─ Artifact  └─ NaturalFeature
RealPerson · RealPlace · Work · Organization</pre></div>
<div><ul><li><b>16 classes in a family tree</b>, 3 levels deep: e.g. Place → Planet → Asteroid</li>
<li>Every relationship type has a rule for its two ends: <b>WROTE</b> must start at a RealPerson (<i>domain</i>) and end at a Work (<i>range</i>)</li>
<li>Every node points to its class with <b>INSTANCE_OF</b></li>
<li>We checked all 119 relationships against these rules: <b>0 mistakes</b></li></ul>
<p class="note">Written in RDFS/Turtle with rdflib, loaded into Neo4j with rdflib-neo4j.</p></div></div>"""),
    ("Rules: facts the text never states", key("Rules let the graph work out new facts. Each new relationship is marked inferred: true and remembers which rule made it.")
     + """<table class="big"><tr><th>Rule</th><th>In plain words</th><th>Example</th><th>New</th></tr>
<tr><td><b>R2</b></td><td>If A is inside B and B is inside C, then A is inside C</td><td>Well → Sahara → Earth ⇒ <b>the Well is on Earth</b></td><td>1</td></tr>
<tr><td><b>R3</b></td><td>If you visited a place, you also visited what it lies in</td><td>The prince was at the Well ⇒ <b>he visited the Sahara</b></td><td>3</td></tr>
<tr><td><b>R1</b></td><td>Visiting a small planet means meeting its only inhabitant</td><td>He visited the King's planet ⇒ <b>he met the King</b></td><td>6</td></tr></table>
<p class="note">The rules work as a chain: R2 feeds R3, and R3 feeds R1. The book never says "the prince was in the Sahara": the graph derives it.</p>"""),
    ("Wikidata: facts from outside the book", key("Wikidata is a free public knowledge base. We linked our nodes to it and copied extra facts in, marked source: \"wikidata\".")
     + """<div class="cols"><div><ol class="steps">
<li><b>Find</b> the matching Wikidata item (QID) for 22 nodes, e.g. Saint-Exupéry = Q2908</li>
<li><b>Choose carefully</b> when names repeat: "The Little Prince" is also 2 films, an opera and a TV series → we took the 1943 novel; "Saint-Amour" is 5 places → the village in the Jura</li>
<li><b>Fetch</b> birth and death dates, places and countries with one SPARQL query</li>
<li><b>Add</b> them to the graph: 18 new relationships</li></ol></div>
<div><p class="chain">Saint-Exupéry <span>BORN_IN</span> Lyon · 29 June 1900</p><p class="chain">Léon Werth <span>BORN_IN</span> Remiremont</p>
<p class="chain">Consuelo <span>BORN_IN</span> Armenia (El Salvador)</p>
<h3>Now every fact has one of three sources</h3><ul style="font-size:15pt"><li>written in the book</li><li><span class="red">added by a rule</span> (inferred: true)</li><li><span class="green">taken from Wikidata</span> (source: "wikidata")</li></ul></div></div>"""),
    ("How the chatbot answers", key("You ask in English; the LLM turns the question into a database query (Cypher), Neo4j finds the facts, and the LLM writes the answer using only those facts.")
     + """<p class="flow">① question → ② fix typos in names → ③ LLM writes Cypher → ④ Neo4j runs it → ⑤ LLM writes the answer → ⑥ source line</p>
<ul><li><b>Every answer says where its facts come from</b>: book, rule or Wikidata. Our code decides this, not the LLM.</li>
<li><b>Typos are fixed first</b>: "Geografer" → The Geographer; an unclear name gets "Did you mean ...?"</li>
<li><b>Long chains work</b>: questions like "How is X connected to Y?" over 4-5 steps</li>
<li><b>Runs fully on the laptop</b>: local LLM with Ollama, no API key, no cost</li>
<li>Browser page shows the time of each step and the part of the graph behind the answer</li></ul>"""),
    ("Live example: a question answered from Wikidata", key("<b>Question 10:</b> <i>\"Who was born earlier, Antoine de Saint-Exupery or Consuelo de Saint-Exupery?\"</i><br>Below: the answer, its source badge (From Wikidata), how long each step took, and the part of the graph behind it.")
     + f"""<img class="full" style="height:4.7in" src="{(FINAL / 'report/chatbot_wikidata.png').resolve().as_uri()}">"""),
    ("Evaluation: two local LLMs × two schemas on 10 questions", key("We wrote 10 questions with their correct answers ourselves, ran them on two models, and checked every answer by hand.")
     + f"""<div class="cols"><div><table><tr><th>#</th><th>Type</th><th>8B full</th><th>8B pruned</th><th>14B full</th><th>14B pruned</th></tr>{eval_rows}</table></div>
<div><table class="kpitable"><tr><th></th><th>full schema</th><th>pruned schema</th></tr>
<tr><td><b>qwen3:8b</b><br><span class="small">general model</span></td><td class="kpi2">{ok_f}/{n}</td><td class="kpi2">{ok_p}/{n}</td></tr>
<tr><td><b>qwen2.5-coder:14b</b><br><span class="small">trained for code</span></td><td class="kpi2">{ok_cf}/{n}</td><td class="kpi2">{ok_cp}/{n}</td></tr></table>
<p class="note">Both models run on the laptop (M2, 16 GB) with Ollama, same code, same questions.
"Correct" = every part of the question answered right and nothing wrong added.</p></div></div>"""),
    ("What went wrong, and why", key("Most early errors were bugs in our own code, not in the LLM. After fixing them, three errors remain.")
     + f"""<div class="cols"><div><h3>First run: {grades['round1']['full']}/{n} - bugs in our code</h3><ul style="font-size:15pt">
<li>Our typo checker thought the word "born" was a misspelt name</li>
<li>Path answers forgot which steps were added by a rule</li>
<li>Wikidata facts were missed when the column had another name</li></ul></div>
<div><h3>After the fixes: {ok_f}/{n} - what is left</h3><ul style="font-size:15pt">
<li><b>Q1</b>: the LLM wrote a query that Neo4j could not run</li>
<li><b>Q6</b>: the LLM called a rule-made step "written in the book"</li>
<li><b>Q8</b>: the question said "make", so the LLM searched MADE instead of DREW</li></ul></div></div>
<p class="note">Two of the three are wrong queries, one is an invented claim in the answer text.</p>"""),
    ("Experiments in order: one change at a time", key("We changed one thing at a time and ran all 10 questions again after each change.")
     + "<table class='big'><tr><th>#</th><th>What we tried</th><th>Full</th><th>Pruned</th><th>Why</th></tr>"
     + "".join(f"<tr><td>{i}</td><td>{E(x['what'])}</td><td><b>{E(x['full'])}</b></td><td><b>{E(x['pruned'])}</b></td><td style='font-size:12pt'>{E(x['why_short'])}</td></tr>"
               for i, x in enumerate(grades.get("experiments", []), 1)) + "</table>"
     + "<p class='note'>Lesson: the bigger code model wrote better queries but worse answers, and was twice as slow, so qwen3:8b stays.</p>"),
    ("Speed 1: indexes", key("An index works like the index of a book: Neo4j jumps straight to a node by its name instead of reading all the nodes.")
     + f"""<table><tr><th>Typical chatbot query</th><th>Before: how Neo4j searched</th><th>work</th><th>After</th><th>work</th></tr>{idx_rows}</table>
<p class="note">"Work" = db hits, how many times Neo4j touched the data: down by up to 77%. Times stay under 1 ms because the graph is small.
A query without labels cannot use an index, so the prompt asks the LLM to always write labels.</p>"""),
    ("Speed 2: schema pruning", key("Schema pruning = give the LLM only the part of the graph's description that the question needs, not the whole description.")
     + f"""<table class="big"><tr><th>qwen3:8b</th><th>Full schema</th><th>Pruned schema</th></tr>
<tr><td>Text given to the LLM (tokens)</td><td>{tok_f:,.0f}</td><td><b>{tok_p:,.0f}</b> ({100 * (tok_p - tok_f) / tok_f:+.0f}%)</td></tr>
<tr><td>Time to write the query (median)</td><td>{t2c_f:.1f} s</td><td><b>{t2c_p:.1f} s</b> ({100 * (t2c_p - t2c_f) / t2c_f:+.0f}%)</td></tr>
<tr><td>Correct answers</td><td>{ok_f}/{n}</td><td>{ok_p}/{n}</td></tr></table>
<ul><li>The LLM spends most of its time reading the prompt, so a shorter prompt means a faster answer</li>
<li>Same accuracy for qwen3:8b; the 14B model did worse with pruning ({ok_cp}/{n})</li>
<li>If a question names no node, nothing can be pruned and the full schema is sent</li></ul>"""),
    ("Limitations, conclusion and next steps", key("The whole pipeline works at a larger scale and every answer says where its facts come from. "
     "The next step is better information and checks for the model, not a bigger model.")
     + f"""<div class="cols3"><div><h3>Limitations</h3><ul><li>All story facts come from one text; MET and VISITED have no date or place</li>
<li>Rule R1 assumes one adult per small planet</li><li>Only 10 test questions, graded by hand</li>
<li>Small local models (8B, 14B); the bigger one did not help</li></ul></div>
<div><h3>Conclusion</h3><ul><li>Hand-written graph: 61 nodes, 101 relationships</li>
<li>3-level ontology: every relationship passes its rule</li><li>3 rules in a chain add 10 new facts</li>
<li>22 nodes linked to Wikidata; answers say book / rule / Wikidata</li>
<li>Indexes: up to 77% less work; pruning: {abs(100 * (tok_p - tok_f) / tok_f):.0f}% shorter prompt, {abs(100 * (t2c_p - t2c_f) / t2c_f):.0f}% faster</li></ul></div>
<div class="next"><h3>Next steps</h3><ul><li>Describe each relationship in the schema (DREW = the narrator's drawings)</li>
<li>Example queries for every question type; check each query with EXPLAIN first</li>
<li>Only the code states the source; a second step checks the answer against the result</li>
<li>Neo4j full-text index and alternative names for name matching</li>
<li>Run all tests automatically after every change, on a larger test set</li></ul></div></div>
<p class="note">Code: github.com/emrecalisir/inf528-little-prince-kg (folder final/) · {ok_f}/{n} correct with qwen3:8b</p>"""),
]

CSS = """@page { size: 13.333in 7.5in; margin: 0; }
body { margin: 0; font-family: -apple-system, 'Helvetica Neue', Arial, sans-serif; color: #1F2A44; }
.slide { width: 13.333in; height: 7.5in; box-sizing: border-box; padding: 0.55in 0.7in; page-break-after: always; position: relative; overflow: hidden; }
.slide h2.t { font-size: 30pt; margin: 0 0 0.25in; color: #1F2A44; border-bottom: 3px solid #E9A23B; padding-bottom: 6px; }
.slide.title { background: radial-gradient(circle at 70% 30%, #26365f, #0f1730 70%); color: #fff; }
.titlebox { position: absolute; left: 0.8in; top: 2.0in; width: 7.4in; }
.titlebox h1 { font-size: 40pt; margin: 0 0 10px; } .titlebox h2 { font-size: 22pt; font-weight: 400; color: #E9C46A; margin: 0 0 30px; }
.titlebox p { font-size: 15pt; line-height: 1.5; color: #dfe5f2; }
.cover { position: absolute; right: 0.9in; top: 0.9in; height: 5.2in; border-radius: 6px; box-shadow: 0 8px 30px rgba(0,0,0,.5); }
.credit { position: absolute; right: 0.9in; bottom: 0.45in; font-size: 9pt; color: #aab3c8; }
table { border-collapse: collapse; width: 100%; font-size: 13pt; } table.big { font-size: 15pt; }
td, th { border-bottom: 1px solid #d5d9e2; padding: 6px 8px; text-align: left; vertical-align: top; } th { background: #eef1f7; }
ul, ol { font-size: 17pt; line-height: 1.4; } li { margin-bottom: 6px; }
.key { font-size: 17pt; background: #fff4d6; border-left: 6px solid #E9A23B; padding: 10px 16px; margin: 0 0 18px; line-height: 1.35; }
ol.steps { font-size: 15.5pt; }
.cols3 { display: flex; gap: 0.3in; } .cols3 > div { flex: 1; } .cols3 ul { font-size: 13.5pt; line-height: 1.3; padding-left: 20px; } .cols3 h3 { margin: 0 0 4px; }
.next { background: #eef6ee; border-radius: 8px; padding: 2px 12px; }
.note { font-size: 13pt; color: #4b5563; margin-top: 16px; }
.cols { display: flex; gap: 0.5in; } .cols > div { flex: 1; }
pre.tree { font-size: 15pt; line-height: 1.35; background: #f6f7fb; padding: 14px 18px; border-radius: 8px; }
.chain { font-size: 16pt; background: #f6f7fb; padding: 8px 14px; border-radius: 8px; margin: 10px 0; }
.chain span { color: #6b7280; font-size: 12pt; margin: 0 6px; }
.flow { font-size: 17pt; background: #fff4d6; padding: 12px 16px; border-radius: 8px; }
.kpitable td, .kpitable th { font-size: 15pt; vertical-align: middle; } .kpitable td.kpi2 { font-size: 40pt; font-weight: 700; text-align: center; } .small { font-size: 11pt; color: #6b7280; }
.kpi { font-size: 54pt; font-weight: 700; margin: 10px 0 0; color: #1F2A44; } .kpilabel { font-size: 15pt; margin: 0 0 18px; color: #4b5563; }
.red { color: #D7263D; font-weight: 600; } .green { color: #1e7a3c; font-weight: 600; }
img.full { width: 100%; height: 6.0in; object-fit: contain; }
.num { position: absolute; right: 0.5in; bottom: 0.3in; font-size: 10pt; color: #9aa3b5; }"""

pages = []
for i, (title, body) in enumerate(SLIDES, 1):
    if title == "title":
        pages.append(f'<section class="slide title">{body}</section>')
    else:
        pages.append(f'<section class="slide"><h2 class="t">{title}</h2>{body}<div class="num">{i}</div></section>')
(FINAL / "report/slides.html").write_text(f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>INF528 Final - The Little Prince</title>"
                                          f"<style>{CSS}</style></head><body>{''.join(pages)}</body></html>", encoding="utf-8")
print(len(SLIDES), "slides -> final/report/slides.html")

# ------------------------------------------------------------------ speaker notes (English script + Turkish terms)
NOTES = [
 [
  "Good morning. The topic is The Little Prince, topic 7. Assignment 4 built a small knowledge graph of the story and a chatbot that answers questions from it.\n\nThe final project scales this up in five steps: a bigger graph written by hand, a deeper ontology with rules that work as a chain, facts from Wikidata, a test with correct answers, and two speed improvements.\n\nEverything runs locally on a laptop: Neo4j 5.26 for the graph and a local language model with Ollama. The code is public on GitHub.",
  "knowledge graph = bilgi graph'ı · chatbot = soru-cevap programı · locally = bilgisayarda, buluta bağlı olmadan"
 ],
 [
  "This table compares Assignment 4 with the final project, row by row.\n\nText: Assignment 4 used about five pages of the Wikipedia article; the final project uses the whole article, about 11,000 words, so the story and the history of the book are both covered.\n\nGraph: 61 nodes and 101 relationships, all written by hand as Cypher CREATE statements; about twice the size of Assignment 4. No downloaded graph is used.\n\nOntology: from 5 classes on 2 levels to 16 classes on 3 levels. Rules: from 1 rule to 3 rules in a chain, which add 10 facts.\n\nNew parts: 22 nodes linked to Wikidata, a test set of 10 questions with correct answers, and two speed improvements, indexes and schema pruning.\n\nThe pipeline stays the same: build the graph, add meaning, chatbot, test, make it faster.",
  "node = düğüm · relationship = ilişki · pipeline = baştan sona akış"
 ],
 [
  "This is the whole graph. Each colour is a class.\n\nLeft side, the story: the Little Prince is in the middle. Around him are his asteroid B-612 with the rose, the six small planets, each with one adult (the King, the Lamplighter and the others), and Earth with the fox, the snake, the rose garden and the well in the Sahara.\n\nRight side, the real world: the author Saint-Exupéry; his wife Consuelo, who inspired the rose; his friend Léon Werth, to whom the book is dedicated; Silvia Hamilton, who inspired the fox; the publishers; and the original manuscript, now at the Morgan Library in New York.\n\nRed dashed lines were added by the rules. Green dotted lines and the light purple places come from Wikidata.\n\nIn numbers: 61 hand-written nodes plus 16 places from Wikidata make 77 nodes; 101 hand-written relationships plus 10 from rules plus 18 from Wikidata make 129.",
  "class = sınıf · dashed = kesikli · dotted = noktalı · manuscript = el yazması"
 ],
 [
  "The ontology is the dictionary of the graph. It was built for this project, from the labels and relationship types of the graph; it was not downloaded. It is written in RDFS with the Python library rdflib and loaded into Neo4j with rdflib-neo4j.\n\nThe tree on the left shows the 16 classes on three levels. Character has three sub-classes: Inhabitant for the six adults, Animal and Flower. Place has Planet, with Asteroid below it, and EarthPlace. Object has Drawing, Artifact and NaturalFeature. RealPerson, RealPlace, Work and Organization cover the real world.\n\nEach of the 48 relationship types has a domain, the class where the arrow starts, and a range, the class where it ends. For example WROTE must go from a RealPerson to a Work.\n\nEvery node is linked to its class with INSTANCE_OF. A Cypher query then checks all 119 hand-written and Wikidata relationships, following the sub-class links upward, so a Planet also counts as a Place. The result: zero violations.",
  "ontology = kavram sözlüğü · sub-class = alt sınıf · domain = okun başladığı sınıf · range = okun bittiği sınıf · violation = kural ihlali"
 ],
 [
  "The assignment suggests combining a transitive rule with a rule-based inference. These three rules do exactly that, and each one follows a fact in the story. They are written in Cypher and run in this order: R2, then R3, then R1.\n\nR2 is transitive: if A is inside B and B is inside C, then A is inside C. The well is in the Sahara and the Sahara is on Earth, so the well is on Earth. One new fact.\n\nR3 uses R2: whoever visited a place also visited the place it lies in. The text only says that the prince and the narrator were at the well, so the graph infers that they visited the Sahara. Three new facts.\n\nR1 comes from Assignment 4: visiting a small planet means meeting its only inhabitant. It adds the six meetings with the King, the Lamplighter and the others. R1 is limited to the class Inhabitant on purpose: visiting Earth does not mean meeting everyone on Earth.\n\nEvery new relationship is marked inferred true and stores the rule that made it.",
  "transitive = geçişli · rule-based inference = kurala dayalı çıkarım · inferred = kuralla çıkarılan · chain = zincir"
 ],
 [
  "Wikidata is a free public knowledge base, like a Wikipedia for machines. The work had four steps.\n\nFind: 22 nodes were matched to a Wikidata item, called a QID, for example Saint-Exupéry is Q2908. Most came from the Wikidata search. The prince and the rose are not found by name, so a SPARQL query looked for items that appear in the novel.\n\nChoose carefully: many names repeat. The Little Prince is also two films, an opera and a TV series, so the 1943 novel was chosen. Saint-Amour is five places; the text says Werth's village is in the Jura. Two people have no Wikidata item and stay unlinked.\n\nFetch: one SPARQL query returns at least two extra properties per node, such as birth and death dates, citizenship and publication date.\n\nAdd: the properties go onto the nodes, and places of birth, death and countries become 18 new relationships, all marked source wikidata, for example Saint-Exupéry was born in Lyon.\n\nSo every fact now has one of three sources: the book, a rule, or Wikidata.",
  "QID = Wikidata kimlik numarası · SPARQL = Wikidata'nın sorgu dili · ambiguity = aynı adı taşıyan birden çok kayıt"
 ],
 [
  "The chatbot follows six steps.\n\nOne: a question comes in English. Two: names in the question are matched to node names; a clear typo is fixed, for example Geografer becomes The Geographer, and an unclear name gets a 'Did you mean' answer.\n\nThree: the language model writes a Cypher query. It sees a description of the graph, some rules and two example queries. The query is read-only; if Neo4j returns an error, the model gets the error and one more try.\n\nFour: Neo4j runs the query. Five: the model writes the answer, using only the rows that Neo4j returned.\n\nSix: the source line. It is computed by the code from the result, inferred true or source wikidata, not by the model. So the model cannot invent the source.\n\nThe model is qwen3 8B, running locally with Ollama at temperature 0, with no API key and no cost. A browser page shows each step's time and the part of the graph behind the answer.",
  "entity linking = sorudaki adı graph'taki düğüme eşleme · read-only = yalnızca okuma · temperature 0 = her seferinde aynı cevap"
 ],
 [
  "This is a real answer from the browser page, test question 10: who was born earlier, Antoine or Consuelo de Saint-Exupéry?\n\nThe answer is correct and gives both dates: Antoine on 29 June 1900, Consuelo on 10 April 1901. The green badge says the facts come from Wikidata.\n\nThe grey boxes show the time of each step: about 38 seconds in total; almost all of it is the language model, the Neo4j query takes almost no time.\n\nThe drawing below shows the part of the graph behind the answer: the two people, their places of birth, Lyon and Armenia in El Salvador, from Wikidata as green dotted lines, and their marriage, which comes from the book.",
  "badge = etiket · step = adım · subgraph = cevabın dayandığı küçük graph parçası"
 ],
 [
  "The test set has 10 questions, two for each question type: entity information, relationship, path-finding, listing and comparison. Two questions need Wikidata (Q2 and Q10), two need facts from the rules (Q3 and Q4), and two need paths of four steps (Q5 and Q6).\n\nEach question has a correct answer written in advance, the gold answer. The grading is strict: an answer counts only if every part of the question is answered right and nothing wrong is added.\n\nThe table shows four columns: two local models, each with the full and the pruned schema. qwen3 8B, a general model, gets 7 out of 10 with both schemas. qwen2.5-coder 14B, trained for code, gets 7 with the full schema and 5 with the pruned one.\n\nAll models run locally on the laptop with Ollama, with the same code and the same questions.",
  "gold answer = doğru kabul edilen cevap · accuracy = doğruluk · path-finding = iki düğüm arasındaki yolu bulma"
 ],
 [
  "The first run gave only 5 out of 10. Most errors were bugs in the code, not in the model, and all three were fixed in Python.\n\nFirst bug: the typo checker compared the word born with node names, found it close to Boa Constrictor, and asked 'Did you mean' instead of running the query. Now only capitalised words, which are names, are questioned.\n\nSecond bug: path answers returned only the text of each step, so the code could not see which steps came from a rule and called the whole path 'written in the book'. Now the path query also returns, for each step, whether it was inferred and where it came from.\n\nThird bug: Wikidata facts were recognised by the column name. When the model named a column antoine_birth, the code missed it. Now the code also reads the Cypher query.\n\nAfter these fixes the score is 7. Three errors remain. Q1: the model wrote a query that Neo4j could not run. Q8: the question says make, so the model searched MADE instead of DREW. Q6: the path is right, but the answer text calls a rule-made step 'written in the book'. No answer added facts that were not in the result.",
  "bug = kod hatası · typo checker = yazım hatası kontrolü · capitalised = büyük harfle başlayan · column = sütun"
 ],
 [
  "This slide lists the experiments in the order they were run. Only one thing changed each time, and all 10 questions ran again with both the full and the pruned schema.\n\nRow 1: the first version scored 5 out of 10 with the full schema and 6 with the pruned one. The difference is one question, Q10, and it is chance, not pruning: with the pruned schema the model happened to return a column that the code recognised as Wikidata. The real problems were three bugs in the code.\n\nRow 2: after fixing these bugs, both schemas give 7 out of 10. The remaining errors are two wrong queries and one wrong claim about the source.\n\nRow 3: the same code and questions with a bigger model trained for code, qwen2.5-coder 14B. It writes better queries, and every query runs on the first try, but its answers have new mistakes; with the pruned schema it also makes two more query errors, so it gets 5. It is about two times slower too, so the smaller qwen3 8B model stays.\n\nAll models run locally with Ollama.",
  "experiment = deney · run = tur · pruned schema = kısaltılmış şema · first try = ilk denemede · chance = şans"
 ],
 [
  "An index works like the index at the back of a book: Neo4j can jump straight to a node by its name instead of reading all nodes with that label.\n\nWhere the indexes are: range indexes on the name property of the seven most used node labels: Character, Place, Object, RealPerson, RealPlace, Work and Organization. The reason: almost every chatbot query starts by finding a node by its name, for example the Character named The King. Sub-classes are covered too, because every node also carries the labels of its parent classes: an Inhabitant is also a Character, a Planet is also a Place. Relationships have no index, because the queries always start from a node.\n\nHow it was measured: six typical chatbot queries, with PROFILE, before and after. The work column is db hits: how many times Neo4j touched the data.\n\nBefore, Neo4j read all nodes of the label; after, it uses an index lookup. The work goes down by up to 77 percent, for example the entity lookup from 48 to 11. One query, the relationship check, got slightly more expensive, from 47 to 55, because Neo4j now looks up both ends and joins them, which costs a little more on such a small graph.\n\nThe time stays under one millisecond in all cases, because the graph has only 77 nodes; the saving grows with the graph.\n\nThe last row is a lesson: a query without labels cannot use any index, so the prompt asks the model to always write labels.",
  "index = dizin · range index = değere göre sıralı dizin · property = özellik · PROFILE = sorgunun maliyetini ölçen Neo4j komutu · db hits = veritabanına erişim sayısı · label = düğüm etiketi"
 ],
 [
  "To write a query, the model needs a description of the graph, called the schema.\n\nThe full schema lists everything: all labels, all 59 relationship patterns and all 77 node names, about 6,400 characters. The pruned schema keeps only the parts that touch the nodes named in the question, plus relationship types that match a word in the question; for example born keeps BORN_IN.\n\nResult for qwen3 8B: the prompt goes from about 2,700 to 1,600 tokens, 40 percent shorter, and writing the query goes from 25.5 to 13.9 seconds, 45 percent faster. The accuracy stays at 7 out of 10. The model spends most of its time reading the prompt, so a shorter prompt gives a faster answer.\n\nThe times were measured separately, switching between full and pruned for every question, because during one test run another program was using the same model.\n\nTwo limits: the 14B model lost two answers with the pruned schema, so pruning does not help every model equally; and a question that names no node cannot be pruned, so the full schema is sent.",
  "schema = graph'ın tarifi · token = modelin okuduğu metin parçası · prompt = modele verilen metin · pruning = budama"
 ],
 [
  "This last slide has three parts: what the project cannot do yet, what it achieved, and what should come next.\n\nLIMITATIONS (left column)\n- One text: all story facts come from the Wikipedia article. Meetings and visits have no date or place, so a question like \"when did the prince meet the fox?\" cannot be answered.\n- Rule R1 assumes that each small planet has exactly one adult. This is true in the book, but the rule would be wrong for a planet with two people.\n- Only 10 test questions, graded by hand. One question changes the score by 10 percent, so the numbers are an indication, not a benchmark.\n- Small local models on a laptop. The bigger 14B model did not improve the score.\n\nCONCLUSION (middle column)\n- A graph of 61 nodes and 101 relationships, written by hand.\n- A three-level ontology, and every relationship passes its domain and range check.\n- Three rules in a chain that add 10 new facts.\n- 22 nodes linked to Wikidata, and every answer says whether its facts come from the book, a rule or Wikidata.\n- Indexes cut the database work by up to 77 percent; schema pruning makes the prompt 40 percent shorter and the query step 45 percent faster.\n\nNEXT STEPS (green column): the remaining errors come from missing information and missing checks, not from the size of the model. Each step fixes a specific error:\n1. Describe each relationship in the schema. Today the model sees only the name DREW; with \"DREW = the narrator's drawings\", the word make no longer leads to MADE. This fixes Q8.\n2. Give example queries for every question type, and test each query with EXPLAIN before running it. EXPLAIN finds a broken query without running it. This fixes Q1.\n3. Only the code states the source, and a second step compares the answer with the result. Then the model cannot call a rule-made fact \"written in the book\". This fixes Q6.\n4. Use Neo4j's full-text index and alternative names, for example with and without accents, instead of our own typo checker. This avoids errors like \"born\" or \"Saint-Exupéry\".\n5. Run all tests automatically after every change, on a larger test set. Q1 broke because of a new prompt rule; an automatic test would have shown it at once.\n\nThank you. Questions are welcome.",
  "limitation = sınırlılık · benchmark = kapsamlı karşılaştırma testi · next step = sonraki adım · EXPLAIN = sorguyu çalıştırmadan planlayan Neo4j komutu · full-text index = metin arama dizini · regression = bir düzeltmenin başka yeri bozması"
 ]
]
notes_html = "".join(f"<div class='n'><h3>Slide {i}: {E(SLIDES[i - 1][0] if SLIDES[i - 1][0] != 'title' else 'Title')}</h3>"
                     f"<p>{E(en).replace(chr(10) + chr(10), '</p><p>').replace(chr(10), '<br>')}</p><p class='tr'><b>Terimler (TR):</b> {E(tr)}</p></div>"
                     for i, (en, tr) in enumerate(NOTES, 1))
(FINAL / "report/speaker_notes.html").write_text(
    "<!DOCTYPE html><html><head><meta charset='utf-8'><title>Speaker notes</title><style>"
    "@page{size:A4;margin:16mm} body{font-family:-apple-system,Arial,sans-serif;font-size:11pt;line-height:1.4;color:#1F2A44}"
    "h1{font-size:16pt} h3{font-size:12pt;margin:12px 0 3px} .tr{color:#4b5563;font-size:10pt} .n{page-break-inside:avoid}"
    "</style></head><body><h1>INF 528 Final Project: speaker notes (about 10 minutes)</h1>" + notes_html + "</body></html>",
    encoding="utf-8")
print("speaker notes -> final/report/speaker_notes.html")
