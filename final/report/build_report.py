"""Build final/report/report.html for the final project (printed to PDF with headless Chrome).

All numbers come from the project files: the LPG Cypher, the ontology, the build log,
the Wikidata linking table, the evaluation runs, the hand-made grades and the index benchmark.
"""
import csv
import html
import json
import re
import statistics
import sys
from pathlib import Path

FINAL = Path(__file__).resolve().parents[1]
ROOT = FINAL.parent
sys.path.insert(0, str(ROOT / "chatbot"))
E = html.escape
REPO = "https://github.com/emrecalisir/inf528-little-prince-kg"


def lpg():
    src = (FINAL / "cypher/01_lpg_full.cypher").read_text()
    var, nodes = {}, []
    for m in re.finditer(r"CREATE \((\w+):([\w:]+) \{name: '((?:[^'\\]|\\')*)'", src):
        var[m.group(1)] = m.group(3).replace("\\'", "'")
        nodes.append((var[m.group(1)], m.group(2).split(":")[-1]))
    rels = [(var[a], t, var[b]) for a, t, b in re.findall(r"CREATE \((\w+)\)-\[:(\w+)[^\]]*\]->\((\w+)\)", src)]
    return nodes, rels


def load(name):
    return json.loads((FINAL / "results" / name).read_text())


def main():
    nodes, rels = lpg()
    from collections import Counter
    cls = Counter(c for _, c in nodes)
    rtypes = Counter(t for _, t, _ in rels)
    links = list(csv.DictReader(open(FINAL / "wikidata/entity_links.csv", encoding="utf-8")))
    enrich = (FINAL / "cypher/05_wikidata_enrichment.cypher").read_text()
    wd_rels = re.findall(r"MATCH \(n(?::RealPlace)? \{name: '((?:[^'\\]|\\')*)'\}\).*?p.name = '((?:[^'\\]|\\')*)'.*?MERGE \(n\)-\[r:(\w+)\]", enrich)
    wd_rels = [(a, t, b) for a, b, t in wd_rels if not (t == "COUNTRY" and a in ("Reynal & Hitchcock", "The Morgan Library & Museum"))]
    full, pruned = load("eval_full.json"), load("eval_pruned.json")
    grades = load("grades.json")
    idx = load("index_benchmark.json")
    ok_full = sum(1 for t in full if grades["full"][t["id"]]["correct"])
    ok_pruned = sum(1 for t in pruned if grades["pruned"][t["id"]]["correct"])
    n = len(full)

    def avg(run, key):
        return statistics.mean(t["tokens"][key] for t in run if t["tokens"].get(key))

    def avg_t(run, key):
        vals = [t["timings"][key] for t in run if key in t["timings"]]
        return statistics.mean(vals)

    def med_total(run):
        return statistics.median(t["total_seconds"] for t in run)

    first_try_full = sum(1 for t in full if t["attempts"] and t["attempts"][0]["error"] is None)
    first_try_pr = sum(1 for t in pruned if t["attempts"] and t["attempts"][0]["error"] is None)

    exp_rows = "".join(f"<tr><td>{i}</td><td>{E(x['what'])}</td><td>{E(x['full'])}</td><td>{E(x['pruned'])}</td>"
                       f"<td>{E(x['why'])}</td></tr>" for i, x in enumerate(grades.get("experiments", []), 1))
    eval_rows = ""
    for t in full:
        g = grades["full"][t["id"]]
        gp = grades["pruned"][t["id"]]
        cf, cp = grades["coder_full"][t["id"]], grades["coder_pruned"][t["id"]]
        eval_rows += (f"<tr><td>{t['id']}</td><td>{E(t['type'])}</td><td>{E(t['question'])}</td>"
                      f"<td>{'✔' if g['correct'] else '✘'}</td><td>{'✔' if gp['correct'] else '✘'}</td>"
                      f"<td>{'✔' if cf['correct'] else '✘'}</td><td>{'✔' if cp['correct'] else '✘'}</td>"
                      f"<td>{E(g['note'])}</td></tr>")
    idx_rows = ""
    for q, b in idx["before"].items():
        a = idx["after"][q]
        idx_rows += (f"<tr><td>{E(q)}</td><td>{', '.join(b['scan_operators'])}</td><td>{b['db_hits']}</td>"
                     f"<td>{b['median_ms']:.2f}</td><td>{', '.join(a['scan_operators'])}</td><td>{a['db_hits']}</td>"
                     f"<td>{a['median_ms']:.2f}</td></tr>")
    link_rows = "".join(f"<tr><td>{E(r['node'])}</td><td>{r['qid']}</td><td>{E(r['how_chosen'])}</td></tr>"
                        for r in links)
    wd_rel_rows = "; ".join(f"{E(a)} –{t}→ {E(b)}" for a, t, b in wd_rels)
    test_details = ""
    for t in full:
        tp = next(x for x in pruned if x["id"] == t["id"])
        rows = json.dumps(t["result"], ensure_ascii=False, default=str)
        rows = rows[:420] + " ..." if len(rows) > 420 else rows
        test_details += (
            f"<div class='test'><p><b>{t['id']} · {E(t['type'])}:</b> <i>{E(t['question'])}</i></p>"
            f"<p class='small'><b>Gold:</b> {E(t['gold'])}</p>"
            f"<pre>{E(t['cypher'] or '(no query)')}</pre><p class='small'><b>Result:</b> {E(rows)}</p>"
            f"<p class='small'><b>Answer (full schema):</b> {E(t['answer']).replace(chr(10), '<br>')}</p>"
            f"<p class='small'><b>Answer (pruned schema):</b> {E(tp['answer']).replace(chr(10), '<br>')}</p>"
            f"<p class='small'><b>Grade:</b> full {'correct' if grades['full'][t['id']]['correct'] else 'wrong'}, "
            f"pruned {'correct' if grades['pruned'][t['id']]['correct'] else 'wrong'}. "
            f"{E(grades['pruned'][t['id']].get('pruned_note', ''))}</p>"
            f"<p class='small'><b>qwen2.5-coder:14b:</b> full {'correct' if grades['coder_full'][t['id']]['correct'] else 'wrong'}, "
            f"pruned {'correct' if grades['coder_pruned'][t['id']]['correct'] else 'wrong'}. {E(grades['coder_full'][t['id']]['note'])}"
            f"{(' Pruned: ' + E(grades['coder_pruned'][t['id']]['note'])) if grades['coder_pruned'][t['id']]['note'] != grades['coder_full'][t['id']]['note'] else ''}</p></div>")
    rules = (FINAL / "cypher/04_inference_rules.cypher").read_text()
    ttl = (FINAL / "ontology/little_prince_full.ttl").read_text()
    from graphrag import connect, GraphRAGChatbot, prune_schema  # schema example for the appendix
    import os
    example_schema = ""
    if os.environ.get("NEO4J_PASSWORD"):
        d = connect()
        bot = GraphRAGChatbot(d)
        q = "When and where was Antoine de Saint-Exupery born?"
        example_schema = prune_schema(bot.schema, ["Antoine de Saint-Exupery"], bot.name_labels, q)
        full_schema = bot.schema
        d.close()
        (FINAL / "results/schema_full.txt").write_text(full_schema)
        (FINAL / "results/schema_pruned_example.txt").write_text(example_schema)
    else:
        full_schema = (FINAL / "results/schema_full.txt").read_text()
        example_schema = (FINAL / "results/schema_pruned_example.txt").read_text()

    tok_full, tok_pr = avg(full, "prompt"), avg(pruned, "prompt")
    pt = load("pruning_timing.json")
    t2c_full, t2c_pr = avg_t(full, "text2cypher"), avg_t(pruned, "text2cypher")
    wrong_full = [t["id"] for t in full if not grades["full"][t["id"]]["correct"]]

    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>INF528 Final Project - The Little Prince</title>
<style>
@page {{ size: A4; margin: 16mm 16mm 15mm 16mm; }}
body {{ font-family: 'Times New Roman', Times, serif; font-size: 11pt; line-height: 1.3; color: #111; }}
h1 {{ font-size: 15pt; text-align: center; margin: 0 0 2px; }}
.sub {{ text-align: center; font-size: 10pt; margin-bottom: 8px; }}
h2 {{ font-size: 11.5pt; margin: 9px 0 3px; page-break-after: avoid; }}
h3 {{ font-size: 10.4pt; margin: 6px 0 2px; }}
p {{ margin: 2px 0 4px; text-align: justify; }}
pre {{ font-family: Menlo, Consolas, monospace; font-size: 7.3pt; background: #f4f4f4; padding: 3px 6px;
       white-space: pre-wrap; margin: 3px 0; border-left: 2px solid #999; }}
table {{ border-collapse: collapse; width: 100%; font-size: 8.5pt; margin: 3px 0; }}
td, th {{ border: 1px solid #aaa; padding: 1.5px 4px; vertical-align: top; text-align: left; }}
th {{ background: #e9e9e9; }}
.small {{ font-size: 8.3pt; }}
.test {{ border: 1px solid #ccc; padding: 3px 6px; margin: 4px 0; page-break-inside: avoid; }}
.fig {{ text-align: center; margin: 3px 0; }} .fig img {{ width: 100%; }}
.cap {{ font-size: 8.4pt; text-align: center; margin-top: 0; }}
.pb {{ page-break-before: always; }}
ul {{ margin: 2px 0 4px 18px; padding: 0; }} li {{ margin: 1px 0; }}
</style></head><body>

<h1>Scaling the Knowledge Graph: a Full-Scale GraphRAG System<br>for <i>The Little Prince</i></h1>
<div class="sub">INF 528 Advanced Topics in Computer Engineering, Final Project (topic 7, one-person team)<br>
Emre Çalışır (26421004), Galatasaray University, December 2026 · code: <code>{REPO}</code> (folder <code>final/</code>)</div>

<h2>1. From Assignment 4 to a full-scale graph</h2>
<p>Assignment 4 built a small Knowledge Graph (KG) for Saint-Exupéry's <i>The Little Prince</i> with the formula
<i>LPG + Ontology + Inference = Knowledge Graph</i> and a Text2Cypher chatbot on top of it. The final project keeps the
same topic and architecture (LPG → Ontology/Inference → GraphRAG chatbot → Evaluation → Performance optimization) and scales
it to the whole story and to the story of how the book was written. The source text grew from about five pages
(Plot and Inspirations sections) to the whole English Wikipedia article (about 11,000 words: Plot, Inspirations,
Background, Manuscript and Dedication). Although the one-person requirements are 25 nodes / 40 relationships, one rule,
8 test questions and indexing only, we built the graph at the three-person scale and also did the optional Wikidata
enrichment and schema pruning.</p>
<p>The graph is still written by hand as Cypher <code>CREATE</code> statements (<code>final/cypher/01_lpg_full.cypher</code>);
no downloaded graph is used. It has <b>{len(nodes)} nodes</b> and <b>{len(rels)} relationships</b> of {len(rtypes)} types
(Assignment 4: 29 nodes, 43 relationships, 13 types). New parts of the story are the narrator's drawings (the boa
constrictor, the crate with the sheep), the prince's care for the rose (the glass globe and the screen), the volcanoes and
baobabs of B-612, the lamp post and the stars; new real-world parts are the people behind the book (Léon Werth, to whom it is
dedicated; Elizabeth and Eugene Reynal of the publisher Reynal &amp; Hitchcock; Thomas De Koninck and Land Lindbergh, who are
thought to have inspired the prince), the places where it was written (New York City, Asharoken, Quebec) and the original
manuscript, now at the Morgan Library &amp; Museum. Every node carries the labels of its class and of the parent classes
(e.g. <code>:Place:Planet:Asteroid</code>), so it can be matched to the ontology. (The course repository
<code>turhansultan/INF528</code> had no commits on 21 December 2026 and GitHub refuses to fork an empty repository, so the
Pull Request could not be opened yet; see <code>final/PULL_REQUEST.md</code>.)</p>

<div class="fig"><img src="full_graph.png"></div>
<p class="cap">Figure 1. The final KG: {len(nodes)} hand-written nodes plus {77 - len(nodes)} places added from Wikidata. Colours are
classes; red dashed edges were inferred by the rules, green dotted edges come from Wikidata.</p>

<h2>2. Ontology and chained inference</h2>
<p>We kept the RDFS/Turtle approach of Assignment 4 (rdflib + rdflib-neo4j) and scaled it up
(<code>final/ontology/build_ontology.py</code> → <code>little_prince_full.ttl</code>, 292 triples). The ontology has
<b>16 classes on three levels</b>: Character (Inhabitant, Animal, Flower), Place (Planet → Asteroid, EarthPlace),
Object (Drawing, Artifact, NaturalFeature), RealPerson, RealPlace, Work and Organization; and <b>48 properties</b>, each with an
<code>rdfs:domain</code> and <code>rdfs:range</code> (domain = the class a relationship may start from, range = the class it may
point to; e.g. <code>WROTE</code>: RealPerson → Work). After loading, each node is linked to its most specific class with
<code>INSTANCE_OF</code>, and a Cypher check compares every relationship with the domain and range of its type, following
<code>subClassOf</code> upwards. All {len(rels) + len(wd_rels)} explicit and Wikidata relationships passed with <b>0 violations</b>.</p>
<p>Three chained rules run in Cypher (<code>final/cypher/04_inference_rules.cypher</code>); each creates relationships with
<code>inferred: true</code>, the rule text and, where useful, <code>via</code>:</p>
<ul>
<li><b>R2 (transitive):</b> LOCATED_ON(a,b) ∧ LOCATED_ON(b,c) ⇒ LOCATED_ON(a,c). The Well is in the Sahara, the Sahara is on
Earth, so the Well is on Earth (1 new relationship).</li>
<li><b>R3 (uses R2):</b> VISITED(c,x) ∧ LOCATED_ON(x,y) ⇒ VISITED(c,y). The text says the prince and the narrator were at the
well, not that they were in the Sahara, so their Sahara (and the narrator's Earth) visits are inferred (3 new relationships).</li>
<li><b>R1 (Assignment 4, uses R3):</b> VISITED(c,p) ∧ LIVES_ON(i,p) ∧ Inhabitant(i) ⇒ MET(c,i) (6 new MET relationships).
It is limited to the class Inhabitant because each of the six small planets has a single adult; visiting Earth does not mean
meeting everyone on it.</li>
</ul>
<p>The rules created 10 relationships in total (the one-person requirement is a single rule).</p>

<h2>3. External knowledge: Wikidata enrichment</h2>
<p><b>Entity linking.</b> We linked {len(links)} major nodes to Wikidata items (table in Appendix A). Candidates came from the
Wikidata search API (<code>wbsearchentities</code>); the prince and the rose are not found by name, so we found them with a
SPARQL query for items that are <i>present in work</i> (P1441) <i>The Little Prince</i> (Q25338). Ambiguities were resolved by
the description and by facts in our text: "The Little Prince" matches a novel, two films, an opera and a TV series (we took the
1943 novel); "Saint-Amour" matches five places (the text says Werth's village is in the Jura); "Quebec" can be the province or
the city (the De Koninck family lived in Quebec City); Thomas De Koninck's birth year (1934) fits "eight years old in 1942".
Two nodes have no Wikidata item (Silvia Hamilton Reinhardt, Elizabeth Reynal) and stayed unlinked.</p>
<p><b>Retrieval and integration.</b> <code>final/wikidata/enrich.py</code> sends one query to the SPARQL endpoint for all
QIDs and writes <code>05_wikidata_enrichment.cypher</code>. Every linked node gets <code>wikidata_id</code> and at least two more
properties (e.g. <code>birth_date</code>, <code>death_date</code>, <code>citizenship</code>, <code>publication_date</code>,
<code>area_km2</code>, <code>description_wd</code>). Places of birth and death and countries become
<b>{len(wd_rels)} relationships with <code>source: "wikidata"</code></b> (BORN_IN, DIED_IN, COUNTRY) to 16 new
<code>RealPlace</code> nodes, e.g. Saint-Exupéry –BORN_IN→ Lyon. Two problems needed care: Wikidata gives Earth's mass in
another unit and its age as a negative year, so we left those out; and a place already in the graph (New York City, birthplace
of Eugene Reynal) is matched by its QID instead of being created twice. The graph now has three provenance types:
hand-built (explicit), rule-made (<code>inferred: true</code>) and external (<code>source: "wikidata"</code>).</p>

<h2>4. The extended GraphRAG chatbot</h2>
<p>The chatbot keeps the Text2Cypher flow of Assignment 4: question → LLM writes Cypher → Neo4j → LLM writes an answer that
uses only the returned rows. The LLM is <code>qwen3:8b</code>, run locally with Ollama (temperature 0); the code also supports
the Anthropic API or pasting prompts into any chat interface, and contains no API key. Changes for the large graph:</p>
<ul>
<li><b>Three provenance types.</b> The schema tells the LLM which properties and relationships come from Wikidata. The source line
of each answer is computed in code from the result (explicit / inferred / Wikidata, or a mix), not left to the LLM, and the LLM
is asked to say when information comes from Wikidata.</li>
<li><b>Longer paths.</b> The path template searches up to 6 hops and ignores <code>INSTANCE_OF</code> edges, so 4-5-hop answers
are found (e.g. Elizabeth Reynal → Saint-Exupéry → Narrator ← Little Prince → Lamplighter).</li>
<li><b>Entity linking</b> before Text2Cypher: names in the question are matched to node names; a clear typo is corrected
("Geografer" → The Geographer), an unclear name gets a "did you mean ...?" answer without calling the LLM.</li>
<li><b>Browser interface</b> (<code>chatbot/web_app.py</code>, local only): per-step times, the provenance badges and a drawing of
the subgraph behind each answer.</li>
</ul>
<div class="fig"><img src="chatbot_wikidata.png" style="width:78%"></div>
<p class="cap">Figure 2. A live answer that needs Wikidata (test question Q10). The badge and the source line say that the facts come
from Wikidata; the step times show that almost all of the 37.6 s is spent by the LLM, the Neo4j query takes about 0 s; below, the
subgraph behind the answer with the Wikidata edges dotted in green.</p>

<h2>5. Quantitative evaluation: two local LLMs, two schemas</h2>
<p>We wrote {n} test questions with our own gold answers, two per question type (entity information, relationship,
path-finding, listing, comparison); two of them need Wikidata, two need inferred relationships and two need 4-hop paths
(Appendix B). Each answer was graded by hand against the gold answer: correct only if it answers every part of the question correctly and adds
nothing wrong; supporting details of the gold answer (counts, dates, the <code>via</code> node) are noted but not required. <b>Accuracy: {ok_full}/{n} = {100 * ok_full / n:.0f}%</b> with the full schema and
<b>{ok_pruned}/{n} = {100 * ok_pruned / n:.0f}%</b> with the pruned schema (Section 6), after one round of fixes
(round 1: {grades['round1']['full']}/{n} and {grades['round1']['pruned']}/{n}).
{first_try_full}/{n} queries ran on the first try with the full schema ({first_try_pr}/{n} pruned). The table also shows a third
experiment with a larger model trained for code, <code>qwen2.5-coder:14b</code> ({sum(v['correct'] for v in grades['coder_full'].values())}/{n} full,
{sum(v['correct'] for v in grades['coder_pruned'].values())}/{n} pruned; its errors are listed in Appendix B).</p>
<table><tr><th rowspan="2">#</th><th rowspan="2">Type</th><th rowspan="2">Question</th><th colspan="2">qwen3:8b</th><th colspan="2">coder:14b</th><th rowspan="2">qwen3:8b: cause of the error / remark</th></tr>
<tr><th>full</th><th>pruned</th><th>full</th><th>pruned</th></tr>
{eval_rows}</table>
<p><b>Error analysis.</b> {E(grades['analysis'])}</p>
<h3>Experiments in order</h3>
<p>We changed one thing at a time and ran the whole test set again after each change (all logs in <code>final/results/</code>):</p>
<table><tr><th>#</th><th>What we tried</th><th>Full schema</th><th>Pruned schema</th><th>Why (main causes)</th></tr>
{exp_rows}</table>
<p>{E(grades.get('experiments_remark', ''))}</p>

<h2>6. Performance optimization</h2>
<h3>6.1 Indexing</h3>
<p>We created range indexes on <code>name</code> for the seven most queried labels (Character, Place, RealPerson, RealPlace,
Work, Object, Organization) and compared six typical chatbot queries with <code>PROFILE</code> (db hits = how many times the
engine touched the store; plan operators) and the median of 200 runs, before and after
(<code>final/scripts/index_benchmark.py</code>).</p>
<table><tr><th>Query</th><th>Before: operator</th><th>db hits</th><th>ms</th><th>After: operator</th><th>db hits</th><th>ms</th></tr>
{idx_rows}</table>
<p>With an index, the first node is found with <code>NodeIndexSeek</code> instead of scanning all nodes of the label
(<code>NodeByLabelScan</code>); db hits fall by up to 77% (entity lookup 48 → 11). The relationship check rose slightly
(47 → 55): the planner now seeks both endpoints and then joins them, which costs more on so small a graph. Times are below
1 ms in both cases, because 77 nodes fit in memory; the gain in db hits is what grows with the graph. The last row shows a
lesson for the prompt: a path query without labels (<code>(a {{name: ...}})</code>) cannot use any label index and stays an
<code>AllNodesScan</code> (632 db hits), so the Text2Cypher rules ask the LLM to write labels.</p>
<h3>6.2 Schema pruning</h3>
<p>The full schema (all labels, {full_schema.count('-[:')} relationship patterns and all {len(nodes) + 16} node names) is
{len(full_schema):,} characters. In pruned mode the chatbot keeps only the labels and patterns that touch the nodes named in
the question, patterns whose relationship type matches a word of the question (e.g. <i>born</i> → BORN_IN), and only the node
names used (Appendix C shows a pruned schema of {len(example_schema):,} characters).</p>
<table><tr><th></th><th>Full schema</th><th>Pruned schema</th></tr>
<tr><td>Prompt tokens of the Text2Cypher step (mean over the test set, incl. retries)</td><td>{tok_full:,.0f}</td><td>{tok_pr:,.0f} ({100 * (tok_pr - tok_full) / tok_full:+.0f}%)</td></tr>
<tr><td>Text2Cypher time per question (median of 20 alternating runs)</td><td>{pt['summary']['full']['median_seconds']:.1f} s</td><td>{pt['summary']['pruned']['median_seconds']:.1f} s ({100 * (pt['summary']['pruned']['median_seconds'] - pt['summary']['full']['median_seconds']) / pt['summary']['full']['median_seconds']:+.0f}%)</td></tr>
<tr><td>Accuracy on the test set</td><td>{ok_full}/{n}</td><td>{ok_pruned}/{n}</td></tr></table>
<p>{E(grades['pruning_remark'])}</p>

<h2>7. Limitations and conclusion</h2>
<p>The graph is hand-built from one source text, so it holds only what that text says; a larger code model did not raise the accuracy (Section 5); MET and VISITED have no time or place
properties. Rule R1 depends on the assumption of one adult per small planet. The test set is small (10 questions) and graded by
one person, so the accuracy is an indication, not a benchmark; the times come from a laptop (M2, 16 GB) and an 8B model. Still,
the project shows the full chain at a larger scale: a hand-written LPG of {len(nodes)} nodes, a three-level ontology with a
0-violation domain/range check, three chained rules, links to {len(links)} Wikidata items, a chatbot that tells the three
provenance types apart, and measured gains from indexing and schema pruning.</p>

<h2>References</h2>
<p class="small">[1] Wikipedia contributors, "The Little Prince", English Wikipedia, accessed December 2026 (source text).
[2] Wikidata, https://www.wikidata.org, and its SPARQL endpoint https://query.wikidata.org/sparql, accessed 21 December 2026.
[3] Neo4j 5 Cypher Manual: indexes, EXPLAIN and PROFILE. [4] rdflib and rdflib-neo4j documentation.
[5] D. Edge et al., "From Local to Global: A Graph RAG Approach to Query-Focused Summarization", arXiv:2404.16130, 2024.
[6] INF 528 lecture notes (S. N. Turhan), weeks 2-11.</p>

<h2>AI-use note</h2>
<p class="small">As the assignment encourages, I used LLMs actively. I used Claude (Anthropic) as a coding and writing assistant
to draft the expanded entity/relationship list from the source text, the Cypher statements, the ontology, the inference rules,
the Wikidata linking and retrieval code, the chatbot changes, the evaluation and benchmark scripts, and first drafts of this
report and the slides. I was personally involved in each of these parts: I chose the topic and the source text, read and
checked the entity/relationship list and the graph against the text, reviewed the ontology, the rules and their assumptions,
checked the Wikidata matches, wrote and checked the gold answers, went through the test results and the error analysis, and
read, corrected and edited the report and the slides. Every query was run on Neo4j 5.26, and all numbers in this report come
from those runs. The chatbot's own LLM in all reported tests was qwen3:8b, run locally with Ollama.</p>

<h2 class="pb">Appendix A. Wikidata entity-linking table</h2>
<table><tr><th>Node</th><th>QID</th><th>How the item was chosen</th></tr>{link_rows}</table>
<p class="small"><b>Relationships added from Wikidata ({len(wd_rels)}, all with source: "wikidata"):</b> {wd_rel_rows}.</p>

<h2>Appendix B. Test set: gold answers, Cypher and answers</h2>
{test_details}

<h2>Appendix C. Schema given to the LLM</h2>
<h3>Pruned schema for "When and where was Antoine de Saint-Exupery born?"</h3><pre>{E(example_schema)}</pre>
<h3>Full schema</h3><pre>{E(full_schema)}</pre>

<h2>Appendix D. Inference rules (Cypher)</h2><pre>{E(rules)}</pre>

<h2>Appendix E. Ontology (Turtle, beginning)</h2><pre>{E(chr(10).join(ttl.split(chr(10))[:60]))}\n...</pre>
</body></html>"""
    (FINAL / "report/report.html").write_text(page, encoding="utf-8")
    print("final/report/report.html written;", f"accuracy full {ok_full}/{n}, pruned {ok_pruned}/{n}; wrong (full): {wrong_full}")


if __name__ == "__main__":
    main()
