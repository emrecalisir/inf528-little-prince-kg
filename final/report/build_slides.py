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

SLIDES = [
    ("title", f"""<div class="titlebox"><h1>Scaling the Knowledge Graph</h1>
<h2>A full-scale GraphRAG system for <i>The Little Prince</i></h2>
<p>INF 528 · Final Project · Topic 7<br>Emre Çalışır (26421004) · Galatasaray University · December 2026</p></div>
<img class="cover" src="{cover}"><p class="credit">Cover of the 1943 first edition (Reynal &amp; Hitchcock), low-resolution, for discussion</p>"""),
    ("From Assignment 4 to the final project", """<table class="big"><tr><th></th><th>Assignment 4</th><th>Final project</th><th>1-person minimum</th></tr>
<tr><td>Source text</td><td>~5 pages (Plot, Inspirations)</td><td>whole article, ~11,000 words</td><td>full topic</td></tr>
<tr><td>Hand-written nodes / relationships</td><td>29 / 43</td><td><b>61 / 101</b></td><td>25 / 40</td></tr>
<tr><td>Ontology classes (levels)</td><td>5 (2)</td><td><b>16 (3)</b></td><td>4-5 (2)</td></tr>
<tr><td>Inference rules / inferred relationships</td><td>1 / 6</td><td><b>3 chained / 10</b></td><td>1</td></tr>
<tr><td>Wikidata</td><td>-</td><td><b>22 nodes linked, 18 relationships</b></td><td>optional</td></tr>
<tr><td>Test set</td><td>8 questions</td><td><b>10 with gold answers</b></td><td>8</td></tr>
<tr><td>Performance</td><td>-</td><td><b>indexing + schema pruning</b></td><td>indexing</td></tr></table>
<p class="note">Architecture: LPG → Ontology/Inference → GraphRAG chatbot → Evaluation → Performance optimization</p>"""),
    ("The final Knowledge Graph", f"""<img class="full" src="{graph}">"""),
    ("Ontology: 16 classes on three levels", """<div class="cols"><div><pre class="tree">Character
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
<div><ul><li>RDFS in Turtle with rdflib, loaded with rdflib-neo4j (292 triples)</li>
<li>48 relationship types, each with a <b>domain</b> (from which class) and a <b>range</b> (to which class)</li>
<li>Each node → its most specific class with INSTANCE_OF</li>
<li>Domain/range check over all 119 explicit + Wikidata relationships: <b>0 violations</b></li></ul></div></div>"""),
    ("Three chained inference rules", """<table class="big"><tr><th>Rule</th><th>Logic</th><th>New</th></tr>
<tr><td>R2 transitive</td><td>LOCATED_ON(a,b) ∧ LOCATED_ON(b,c) ⇒ LOCATED_ON(a,c)</td><td>1</td></tr>
<tr><td>R3 uses R2</td><td>VISITED(c,x) ∧ LOCATED_ON(x,y) ⇒ VISITED(c,y)</td><td>3</td></tr>
<tr><td>R1 uses R3</td><td>VISITED(c,p) ∧ LIVES_ON(i,p) ∧ Inhabitant(i) ⇒ MET(c,i)</td><td>6</td></tr></table>
<p class="chain">The Well <span>LOCATED_ON</span> Sahara <span>LOCATED_ON</span> Earth &nbsp;⇒&nbsp; <b>The Well LOCATED_ON Earth</b> (R2)</p>
<p class="chain">The prince <span>VISITED</span> The Well &nbsp;⇒&nbsp; <b>The prince VISITED the Sahara</b> (R3, via The Well)</p>
<p class="note">Every created relationship has inferred: true, the rule text and via. The text never says the prince was "in the Sahara": the graph derives it.</p>"""),
    ("Wikidata enrichment", """<div class="cols"><div><ul>
<li><b>Linking:</b> 22 nodes → QIDs (search API + SPARQL <i>present in work</i> = Q25338 for the prince and the rose)</li>
<li><b>Ambiguities:</b> "The Little Prince" = novel / 2 films / opera / TV series → the 1943 novel (Q25338); "Saint-Amour" = 5 places → the commune in the Jura; "Quebec" → Quebec City</li>
<li><b>Retrieval:</b> one SPARQL query; ≥ 2 properties per node (birth_date, death_date, citizenship, publication_date ...)</li>
<li><b>Integration:</b> 18 relationships with source: "wikidata" (BORN_IN, DIED_IN, COUNTRY) to 16 new places</li></ul></div>
<div><p class="chain">Saint-Exupéry <span>BORN_IN</span> Lyon · 1900-06-29</p><p class="chain">Léon Werth <span>BORN_IN</span> Remiremont</p>
<p class="chain">Consuelo <span>BORN_IN</span> Armenia (El Salvador)</p>
<h3>Three provenance types</h3><p>written in the book · <span class="red">inferred: true</span> · <span class="green">source: "wikidata"</span></p></div></div>"""),
    ("The extended GraphRAG chatbot", """<p class="flow">Question → entity linking → LLM writes Cypher (schema in the prompt) → Neo4j → LLM writes the answer → source line</p>
<ul><li>LLM: qwen3:8b, local with Ollama, temperature 0; no API key in the code</li>
<li>Source line computed in code: book / inferred rule / Wikidata (or a mix)</li>
<li>Paths up to 6 hops, INSTANCE_OF excluded → 4-5-hop answers</li>
<li>Entity linking: "Geografer" → The Geographer; unclear names → "did you mean ...?"</li>
<li>Browser interface: step times, provenance badges, the subgraph behind each answer</li>
<li><b>Schema pruning</b> option: only the part of the schema relevant to the question</li></ul>"""),
    ("Live example: a question answered from Wikidata", f"""<img class="full" src="{(FINAL / 'report/chatbot_wikidata.png').resolve().as_uri()}">"""),
    ("Evaluation: two local LLMs × two schemas on 10 questions", f"""<div class="cols"><div><table><tr><th>#</th><th>Type</th><th>8B full</th><th>8B pruned</th><th>14B full</th><th>14B pruned</th></tr>{eval_rows}</table></div>
<div><p class="note" style="margin-top:0">Both models run locally on the laptop (M2, 16 GB) with Ollama, temperature 0, same code and questions.</p>
<table class="kpitable"><tr><th></th><th>full schema</th><th>pruned schema</th></tr>
<tr><td><b>qwen3:8b</b><br><span class="small">general model</span></td><td class="kpi2">{ok_f}/{n}</td><td class="kpi2">{ok_p}/{n}</td></tr>
<tr><td><b>qwen2.5-coder:14b</b><br><span class="small">trained for code</span></td><td class="kpi2">{ok_cf}/{n}</td><td class="kpi2">{ok_cp}/{n}</td></tr></table>
<p class="note">Graded by hand against our gold answers: correct only if every part of the question is answered correctly and nothing wrong is added.
Round 1 of qwen3:8b (before fixing three bugs in our own code): {grades['round1']['full']}/{n} and {grades['round1']['pruned']}/{n}.</p></div></div>"""),
    ("Error analysis", f"""<h3>Round 1: {grades['round1']['full']}/{n} (full) and {grades['round1']['pruned']}/{n} (pruned): three bugs in our own code</h3>
<ul><li>Typo checker took "born" for a misspelt name → only capitalised words are questioned now</li>
<li>Path answers lost the inferred flag of their steps → the path template returns inferred and source per step</li>
<li>Wikidata values under another column name were missed → provenance also reads the Cypher query</li></ul>
<h3>Round 2: {ok_f}/{n} - the remaining errors</h3><ul style="font-size:14pt">{errors}</ul>"""),
    ("Experiments in order: one change at a time", "<table class='big'><tr><th>#</th><th>What we tried</th><th>Full</th><th>Pruned</th><th>Why</th></tr>"
     + "".join(f"<tr><td>{i}</td><td>{E(x['what'])}</td><td><b>{E(x['full'])}</b></td><td><b>{E(x['pruned'])}</b></td><td style='font-size:12pt'>{E(x['why_short'])}</td></tr>"
               for i, x in enumerate(grades.get("experiments", []), 1)) + "</table>"),
    ("Performance 1: range indexes on name", f"""<table><tr><th>Query</th><th>Before</th><th>db hits</th><th>After</th><th>db hits</th></tr>{idx_rows}</table>
<p class="note">PROFILE: NodeByLabelScan → NodeIndexSeek, db hits down by up to 77%. Times stay below 1 ms on 77 nodes.
A query without labels cannot use an index (AllNodesScan) → the prompt asks the LLM for labels.</p>"""),
    ("Performance 2: schema pruning", f"""<table class="big"><tr><th></th><th>Full schema</th><th>Pruned schema</th></tr>
<tr><td>Prompt tokens (Text2Cypher, mean)</td><td>{tok_f:,.0f}</td><td><b>{tok_p:,.0f}</b> ({100 * (tok_p - tok_f) / tok_f:+.0f}%)</td></tr>
<tr><td>Text2Cypher time (median, 20 alternating runs)</td><td>{t2c_f:.1f} s</td><td><b>{t2c_p:.1f} s</b> ({100 * (t2c_p - t2c_f) / t2c_f:+.0f}%)</td></tr>
<tr><td>Accuracy</td><td>{ok_f}/{n}</td><td>{ok_p}/{n}</td></tr></table>
<ul><li>Most of the time is spent reading the prompt → fewer tokens, faster answer, same accuracy</li>
<li>Times measured separately, alternating full / pruned for each question (20 calls each): during the test run another program shared the model</li>
<li>Risk: a question that names no node cannot be pruned (full schema is sent)</li></ul>"""),
    ("Limitations and conclusion", """<div class="cols"><div><h3>Limitations</h3><ul><li>One source text; MET/VISITED have no time or place</li>
<li>R1 assumes one adult per small planet</li><li>10 questions, graded by one person</li><li>Laptop (M2) and an 8B local model</li></ul></div>
<div><h3>Conclusion</h3><ul><li>Hand-written LPG at the three-person scale</li><li>3-level ontology, 0 domain/range violations</li>
<li>3 chained rules, 10 inferred relationships</li><li>22 Wikidata links; answers tell book / rule / Wikidata apart</li>
<li>Indexing and schema pruning measured before and after</li></ul></div></div>
<p class="note">Code: github.com/emrecalisir/inf528-little-prince-kg (folder final/)</p>"""),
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
ul { font-size: 17pt; line-height: 1.45; } li { margin-bottom: 6px; }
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
    ("Good morning. For the final project I continued with my Assignment 4 topic, The Little Prince, and scaled the small "
     "knowledge graph into a full GraphRAG system: a bigger hand-written graph, a deeper ontology with chained rules, "
     "links to Wikidata, an evaluation with gold answers and two performance optimizations.",
     "GraphRAG = graph'tan bilgi çekip LLM'e veren sistem · scale up = büyütmek"),
    ("This table compares Assignment 4 with the final project and with the one-person minimum. I used the whole Wikipedia "
     "article instead of five pages, so the hand-written graph grew from 29 to 61 nodes and from 43 to 101 relationships, "
     "which is above even the three-person requirement. I also did the two parts that are optional for one person: "
     "Wikidata and schema pruning.",
     "minimum = ödevin istediği en az değer · optional = isteğe bağlı"),
    ("This is the whole graph. Blue is the story, purple is the real world behind the book: the author, his wife Consuelo, "
     "Léon Werth to whom the book is dedicated, the publisher and the places where it was written. Red dashed edges were "
     "created by the rules, green dotted edges come from Wikidata.",
     "node = düğüm · edge/relationship = ilişki (ok)"),
    ("The ontology has sixteen classes on three levels: for example Place, then Planet, then Asteroid for B-612. Every "
     "relationship type has a domain, the class the arrow may start from, and a range, the class it may point to. "
     "A Cypher query checked all relationships against these rules and found zero violations.",
     "class = sınıf · domain = okun çıkabileceği sınıf · range = okun gidebileceği sınıf · violation = kural ihlali"),
    ("The rules work as a chain. R2 is transitive: the well is in the Sahara and the Sahara is on Earth, so the well is on "
     "Earth. R3 uses it: the text only says the prince was at the well, so the graph infers that he visited the Sahara. "
     "R1 from Assignment 4 then turns planet visits into meetings with the single inhabitant. Together they add ten "
     "relationships, each marked inferred true with the rule that made it.",
     "transitive = geçişli (a→b, b→c ise a→c) · chained = birbirini besleyen · inferred = kuralla çıkarılan"),
    ("For Wikidata I linked 22 nodes to their QIDs. The prince and the rose are not found by name, so I used a SPARQL query "
     "for items that appear in the novel. The main problem was ambiguity: The Little Prince is also two films, an opera and "
     "a TV series, and Saint-Amour is five different places, so I used the descriptions and facts from my text. Wikidata "
     "added birth and death dates and 18 relationships such as Saint-Exupéry born in Lyon, all marked source wikidata.",
     "QID = Wikidata kimlik numarası · ambiguity = aynı adı taşıyan birden çok kayıt · SPARQL = Wikidata'nın sorgu dili"),
    ("The chatbot keeps the Text2Cypher flow. New is that the source line now tells three cases apart: written in the book, "
     "inferred by a rule, or taken from Wikidata. It is computed in code, not by the LLM. Paths can now be up to six hops, "
     "and entity linking corrects typos before the LLM is called. If time allows I can show the browser interface live.",
     "Text2Cypher = soruyu Cypher sorgusuna çeviren LLM adımı · entity linking = sorudaki adı graph'taki düğüme eşlemek · hop = adım"),
    ("Here is a real answer from the browser interface to a question that needs Wikidata: who was born earlier, Antoine or "
     "Consuelo. The green badge says the facts come from Wikidata, the step times show that the LLM takes almost all the time "
     "and Neo4j almost none, and the drawing shows the part of the graph behind the answer, with the Wikidata edges dotted in green.",
     "badge = etiket · subgraph = graph'ın cevaba dayanak olan küçük parçası"),
    (f"I wrote ten questions with my own gold answers, two per question type. With the full schema {ok_f} of {n} answers were "
     f"correct, with the pruned schema {ok_p} of {n}. I graded strictly: an answer is correct only if it answers every part of the question and adds nothing wrong. "
     "The last two columns are a larger model trained for code, which I explain in a moment.",
     "gold answer = doğru kabul edilen cevap · accuracy = doğruluk oranı"),
    ("Here are the wrong answers and their causes. The categories are the ones from the assignment: wrong Cypher, missing "
     "schema information, or the LLM adding something that is not in the result.",
     "hallucination = modelin sonuçta olmayan bir şey uydurması"),
    ("This table shows the experiments in the order we ran them, changing one thing at a time. First the 8B model with our "
     "first code, then the same model after fixing three bugs in our own code, then a model trained for code, "
     "qwen2.5-coder with 14 billion parameters, with exactly the same code and questions.",
     "experiment = deney · one change at a time = her seferinde tek değişiklik · parameter = model büyüklüğü ölçüsü"),
    ("For indexing I created range indexes on the name property and compared six typical queries with PROFILE. The first "
     "node is now found with an index seek instead of a label scan, and db hits fall by up to 77 percent. On a graph this "
     "small the time stays under one millisecond. A query without labels cannot use any index, so the prompt asks for labels.",
     "index seek = indeksten doğrudan bulma · label scan = o etiketteki tüm düğümleri tarama · db hits = veritabanına erişim sayısı"),
    (f"Schema pruning gives the LLM only the part of the schema that matches the question. Prompt tokens fell from about "
     f"{tok_f:,.0f} to {tok_p:,.0f} and the median time of the Cypher step went from {t2c_f:.1f} to {t2c_p:.1f} seconds, with the same accuracy.",
     "schema pruning = şemanın yalnızca ilgili kısmını vermek · token = modelin okuduğu metin parçası"),
    ("To conclude: the limitations are one source text, the one-adult assumption of R1 and a small test set graded by one "
     "person. But the whole chain now works at a larger scale, and every answer says whether it comes from the book, from a "
     "rule or from Wikidata. Thank you, I am happy to take questions.",
     "limitation = sınırlılık"),
]
notes_html = "".join(f"<div class='n'><h3>Slide {i}: {E(SLIDES[i - 1][0] if SLIDES[i - 1][0] != 'title' else 'Title')}</h3>"
                     f"<p>{E(en)}</p><p class='tr'><b>Terimler (TR):</b> {E(tr)}</p></div>"
                     for i, (en, tr) in enumerate(NOTES, 1))
(FINAL / "report/speaker_notes.html").write_text(
    "<!DOCTYPE html><html><head><meta charset='utf-8'><title>Speaker notes</title><style>"
    "@page{size:A4;margin:16mm} body{font-family:-apple-system,Arial,sans-serif;font-size:11pt;line-height:1.4;color:#1F2A44}"
    "h1{font-size:16pt} h3{font-size:12pt;margin:12px 0 3px} .tr{color:#4b5563;font-size:10pt} .n{page-break-inside:avoid}"
    "</style></head><body><h1>INF 528 Final Project: speaker notes (about 10 minutes)</h1>" + notes_html + "</body></html>",
    encoding="utf-8")
print("speaker notes -> final/report/speaker_notes.html")
