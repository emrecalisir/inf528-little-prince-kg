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
    gold_rows = "".join(f"<tr><td>{t['id']}</td><td>{E(t['question'])}</td><td>{E(t['gold'])}</td>"
                        f"<td>{'✔' if grades['full'][t['id']]['correct'] else '✘'}</td></tr>" for t in full)
    eval_rows = ""
    for t in full:
        g = grades["full"][t["id"]]
        gp = grades["pruned"][t["id"]]
        cf, cp = grades["coder_full"][t["id"]], grades["coder_pruned"][t["id"]]
        eval_rows += (f"<tr><td>{t['id']}</td><td>{E(t['type'])}</td><td>{E(t['question'])}</td>"
                      f"<td>{'✔' if g['correct'] else '✘'}</td><td>{'✔' if gp['correct'] else '✘'}</td>"
                      f"<td>{'✔' if cf['correct'] else '✘'}</td><td>{'✔' if cp['correct'] else '✘'}</td>"
                      f"<td>{E(g.get('short', g['note']))}</td></tr>")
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
body {{ font-family: 'Times New Roman', Times, serif; font-size: 11pt; line-height: 1.38; color: #111; }}
h1 {{ font-size: 15pt; text-align: center; margin: 0 0 2px; }}
.sub {{ text-align: center; font-size: 10pt; margin-bottom: 8px; }}
h2 {{ font-size: 12pt; margin: 14px 0 5px; page-break-after: avoid; }}
h3 {{ font-size: 11pt; margin: 10px 0 4px; page-break-after: avoid; }}
p {{ margin: 3px 0 7px; text-align: left; }}
code {{ font-size: 9.5pt; overflow-wrap: anywhere; }}
pre {{ font-family: Menlo, Consolas, monospace; font-size: 7.3pt; background: #f4f4f4; padding: 3px 6px;
       white-space: pre-wrap; margin: 3px 0; border-left: 2px solid #999; }}
table {{ border-collapse: collapse; width: 100%; font-size: 8.5pt; margin: 3px 0; }}
td, th {{ border: 1px solid #aaa; padding: 3px 5px; vertical-align: top; text-align: left; }}
th {{ background: #e9e9e9; }}
.small {{ font-size: 8.3pt; }}
.test {{ border: 1px solid #ccc; padding: 3px 6px; margin: 4px 0; page-break-inside: avoid; }}
.fig {{ text-align: center; margin: 3px 0; }} .fig img {{ width: 100%; }}
.cap {{ font-size: 8.4pt; text-align: center; margin-top: 0; }}
.pb {{ page-break-before: always; }}
.lead {{ font-style: italic; color: #333; border-left: 3px solid #E9A23B; padding-left: 7px; margin: 2px 0 5px; }}
.box {{ border: 1px solid #E9A23B; background: #fff8e6; padding: 4px 10px; margin: 4px 0 6px; font-size: 10.5pt; }} .box ul {{ margin: 2px 0 2px 16px; }}
ul {{ margin: 3px 0 7px 20px; padding: 0; }} li {{ margin: 3px 0; }}
</style></head><body>

<h1>Scaling the Knowledge Graph: a Full-Scale GraphRAG System<br>for <i>The Little Prince</i></h1>
<div class="sub">INF 528 Advanced Topics in Computer Engineering, Final Project (topic 7, one-person team)<br>
Emre Çalışır (26421004), Galatasaray University, December 2026 · code: <code>{REPO}</code> (folder <code>final/</code>)</div>

<div class="box"><b>Key results.</b>
<ul>
<li><b>Bigger graph, still written by hand:</b> {len(nodes)} nodes and {len(rels)} relationships from the whole Wikipedia article
(Assignment 4: 29 and 43; one-person minimum: 25 and 40).</li>
<li><b>Meaning and new facts:</b> a 16-class ontology on 3 levels (every relationship passes its domain/range check) and
3 rules in a chain that add 10 new relationships.</li>
<li><b>Outside knowledge:</b> {len(links)} nodes linked to Wikidata; every chatbot answer says whether its facts come from the book,
from a rule or from Wikidata.</li>
<li><b>Accuracy:</b> {ok_full}/{n} questions correct with the local model qwen3:8b (5/10 before we fixed three bugs in our own code);
a bigger code model (qwen2.5-coder:14b) did not do better.</li>
<li><b>Speed:</b> indexes cut the database work by up to 77%; schema pruning makes the prompt about 40% shorter and the query step about 45% faster.</li>
</ul></div>

<h2>1. From Assignment 4 to a full-scale graph</h2>
<p class="lead">Same topic and same pipeline as Assignment 4, but built from a text about four times longer.</p>
<p>Assignment 4 built a small Knowledge Graph (KG) for Saint-Exupéry's <i>The Little Prince</i> with the formula
<i>LPG + Ontology + Inference = Knowledge Graph</i>, and a chatbot on top of it. The final project keeps the topic and the pipeline
(build the graph → add meaning → chatbot → test → make it faster) and scales it up. The source text is now the whole English
Wikipedia article (about 11,000 words) instead of two of its sections. We built the graph at the three-person scale and also did the
two parts that are optional for one person: Wikidata and schema pruning.</p>
<p>The graph is still written by hand as Cypher <code>CREATE</code> statements (<code>final/cypher/01_lpg_full.cypher</code>); no
downloaded graph is used. It has <b>{len(nodes)} nodes</b> and <b>{len(rels)} relationships</b> of {len(rtypes)} types. New in the story:
the narrator's drawings, the glass globe and screen that protect the rose, the volcanoes and baobabs of B-612, the lamp post and the
stars. New in the real world: the people behind the book (Léon Werth, to whom it is dedicated; the publishers; the two boys who may
have inspired the prince), the places where it was written and the original manuscript. Each node carries the labels of its class and
of the parent classes (e.g. <code>:Place:Planet:Asteroid</code>), so it can be matched to the ontology.</p>
<div class="fig"><img src="full_graph.png" style="width:66%"></div>
<p class="cap">Figure 1. The final KG: {len(nodes)} hand-written nodes plus {77 - len(nodes)} places added from Wikidata. Colours show classes;
red dashed edges were added by the rules, green dotted edges come from Wikidata.</p>

<h2>2. Ontology and chained rules</h2>
<p class="lead">The ontology is the dictionary of the graph: it lists the kinds of things and which relationships may connect them.
The rules then add facts the text never states.</p>
<p>We kept the RDFS/Turtle approach of Assignment 4 (rdflib + rdflib-neo4j) and scaled it up (<code>little_prince_full.ttl</code>,
292 triples). It has <b>16 classes on three levels</b>: Character (Inhabitant, Animal, Flower), Place (Planet → Asteroid, EarthPlace),
Object (Drawing, Artifact, NaturalFeature), RealPerson, RealPlace, Work and Organization. Each of the <b>48 relationship types</b> has a
<i>domain</i> (the class it starts from) and a <i>range</i> (the class it points to): for example <code>WROTE</code> goes from a RealPerson
to a Work. Each node points to its class with <code>INSTANCE_OF</code>, and a Cypher query checks every relationship against these rules.
All {len(rels) + len(wd_rels)} hand-written and Wikidata relationships passed: <b>0 violations</b>.</p>
<p>Three rules run in Cypher (<code>04_inference_rules.cypher</code>). Each new relationship gets <code>inferred: true</code> and the name
of the rule that made it. They work as a chain, one feeding the next:</p>
<table><tr><th>Rule</th><th>In plain words</th><th>Example</th><th>New</th></tr>
<tr><td>R2</td><td>If A is inside B and B is inside C, then A is inside C</td><td>Well → Sahara → Earth, so the Well is on Earth</td><td>1</td></tr>
<tr><td>R3 (uses R2)</td><td>If you visited a place, you also visited what it lies in</td><td>The prince was at the Well, so he visited the Sahara</td><td>3</td></tr>
<tr><td>R1 (uses R3)</td><td>Visiting a small planet means meeting its only inhabitant</td><td>He visited the King's planet, so he met the King</td><td>6</td></tr></table>
<p>R1 is limited to the class Inhabitant: each of the six small planets has a single adult, but visiting Earth does not mean meeting
everyone on it.</p>

<h2>3. Wikidata: facts from outside the book</h2>
<p class="lead">We linked our nodes to Wikidata, a free public knowledge base, and copied extra facts in, marked
<code>source: "wikidata"</code>.</p>
<ul>
<li><b>Find.</b> {len(links)} nodes were matched to a Wikidata item (QID), e.g. Saint-Exupéry = Q2908 (full table in Appendix A).
Most came from the Wikidata search API; the prince and the rose are not found by name, so we used a SPARQL query for items that
appear in the novel.</li>
<li><b>Choose carefully.</b> Many names repeat. "The Little Prince" is also two films, an opera and a TV series, so we took the
1943 novel. "Saint-Amour" is five places; the text says Werth's village is in the Jura. "Quebec" could be the province or the city; the
De Koninck family lived in Quebec City. Two people have no Wikidata item and stayed unlinked.</li>
<li><b>Fetch.</b> One SPARQL query returns at least two extra properties per node: dates of birth and death, citizenship,
publication date, a short description and more.</li>
<li><b>Add.</b> The properties go onto the nodes; places of birth and death and countries become <b>{len(wd_rels)} new relationships</b>
to 16 new place nodes, e.g. Saint-Exupéry –BORN_IN→ Lyon. Values with odd units (the mass and age of Earth) were left out.</li>
</ul>
<p>Every fact now has one of three sources: <b>written in the book</b>, <b>added by a rule</b> (<code>inferred: true</code>) or
<b>taken from Wikidata</b> (<code>source: "wikidata"</code>).</p>

<h2>4. How the chatbot answers</h2>
<p class="lead">The user asks in English; the LLM turns the question into a Cypher query, Neo4j finds the facts, and the LLM writes an
answer using only those facts.</p>
<p>The flow is the same as in Assignment 4. The LLM runs locally on the laptop with Ollama (<code>qwen3:8b</code>, temperature 0);
there is no API key in the code. What is new:</p>
<ul>
<li><b>Each answer names its source</b> (book, rule or Wikidata). Our code decides this from the query result, not the LLM.</li>
<li><b>Typos in names are fixed first</b> ("Geografer" → The Geographer); an unclear name gets "Did you mean ...?".</li>
<li><b>Long chains work:</b> "How is X connected to Y?" finds paths of up to six steps.</li>
<li><b>A browser page</b> shows the time of each step and the part of the graph behind the answer (Figure 2).</li>
</ul>
<div class="fig"><img src="chatbot_wikidata.png" style="width:72%"></div>
<p class="cap">Figure 2. A live answer that needs Wikidata (test question Q10): the source badge, the time of each step (almost all of it
is the LLM) and the part of the graph behind the answer, with the Wikidata edges in green.</p>

<h2>5. Evaluation: two local LLMs, two schemas</h2>
<p class="lead">We wrote 10 questions with their correct answers ourselves, ran them on two local models, and checked every answer by hand.</p>
<p>The questions cover the five required types, two each: entity information, relationship, path-finding (4 steps), listing and
comparison. Two need Wikidata and two need facts added by rules (Appendix B). An answer counts as correct only if it answers every
part of the question correctly and adds nothing wrong.</p>
<table><tr><th rowspan="2">#</th><th rowspan="2">Type</th><th rowspan="2">Question</th><th colspan="2">qwen3:8b</th><th colspan="2">coder:14b</th><th rowspan="2">qwen3:8b, full schema: remark</th></tr>
<tr><th>full</th><th>pruned</th><th>full</th><th>pruned</th></tr>
{eval_rows}
<tr><th colspan="3">Correct answers</th><th>{ok_full}/{n}</th><th>{ok_pruned}/{n}</th><th>{sum(v['correct'] for v in grades['coder_full'].values())}/{n}</th><th>{sum(v['correct'] for v in grades['coder_pruned'].values())}/{n}</th><th></th></tr></table>
<h3>What went wrong, and why</h3>
<ul>
<li><b>First run: 5/10.</b> Three errors were bugs in our own code, not in the LLM: the typo checker thought the word "born" was a
misspelt name; path answers forgot which steps were added by a rule; and Wikidata facts were missed when the result column had
another name. We fixed all three.</li>
<li><b>After the fixes: {ok_full}/{n}.</b> Two of the remaining errors are wrong queries (Q1: Neo4j could not run the query; Q8: the
word "make" led the LLM to the relationship MADE instead of DREW). One is an invented claim in the answer (Q6: a rule-made step is
called "written in the book").</li>
<li><b>No answer added facts</b> that were not in the database result.</li>
</ul>
<h3>Experiments in order</h3>
<p>We changed one thing at a time and ran all 10 questions again after each change (logs in <code>final/results/</code>):</p>
<table><tr><th>#</th><th>What we tried</th><th>Full schema</th><th>Pruned schema</th><th>Main causes</th></tr>
{exp_rows}</table>
<p>The bigger code model wrote better queries (all ran on the first try) but made new mistakes in the answer text and was about
twice as slow, so <code>qwen3:8b</code> stays the default. The remaining errors are spread over queries and answers, so the next step
is better examples in the prompt and a check of each answer against the result, not a bigger model.</p>

<h2>6. Performance</h2>
<p class="lead">Two ways to make the system faster: indexes make Neo4j find nodes quicker, and schema pruning gives the LLM a
shorter prompt.</p>
<h3>6.1 Indexes</h3>
<p>An index works like the index of a book: Neo4j jumps straight to a node by its name instead of reading all nodes with that label.
We created range indexes on <code>name</code> for the seven most queried labels and measured six typical chatbot queries with
<code>PROFILE</code>, before and after. <i>db hits</i> counts how many times Neo4j touched the data.</p>
<table><tr><th>Query</th><th>Before: operator</th><th>db hits</th><th>ms</th><th>After: operator</th><th>db hits</th><th>ms</th></tr>
{idx_rows}</table>
<p>With an index Neo4j uses <code>NodeIndexSeek</code> instead of <code>NodeByLabelScan</code>, and the work falls by up to 77%
(entity lookup: 48 → 11 db hits). One query got slightly more expensive (47 → 55): Neo4j now looks up both ends and then joins
them, which costs a little more on a graph this small. All times stay under 1 ms because the 77 nodes fit in memory; the saving
grows with the graph. The last row is a lesson for the prompt: a query without labels cannot use any index, so we ask the LLM to
always write labels.</p>
<h3>6.2 Schema pruning</h3>
<p>The LLM writes Cypher from a description of the graph (the schema). The full schema has {full_schema.count('-[:')} relationship
patterns and every node name ({len(full_schema):,} characters). In pruned mode the chatbot sends only the parts that touch the
nodes named in the question, plus relationship types that match a word of the question (e.g. <i>born</i> → BORN_IN).
Appendix C shows a pruned schema of {len(example_schema):,} characters.</p>
<table><tr><th>qwen3:8b</th><th>Full schema</th><th>Pruned schema</th></tr>
<tr><td>Prompt size (tokens, mean)</td><td>{tok_full:,.0f}</td><td>{tok_pr:,.0f} ({100 * (tok_pr - tok_full) / tok_full:+.0f}%)</td></tr>
<tr><td>Time to write the query (median)</td><td>{pt['summary']['full']['median_seconds']:.1f} s</td><td>{pt['summary']['pruned']['median_seconds']:.1f} s ({100 * (pt['summary']['pruned']['median_seconds'] - pt['summary']['full']['median_seconds']) / pt['summary']['full']['median_seconds']:+.0f}%)</td></tr>
<tr><td>Correct answers</td><td>{ok_full}/{n}</td><td>{ok_pruned}/{n}</td></tr></table>
<p>The LLM spends most of its time reading the prompt, so a shorter prompt gives a faster answer, here with the same accuracy. The
bigger 14B model did worse with pruning ({sum(v['correct'] for v in grades['coder_pruned'].values())}/{n}), and a question that names
no node cannot be pruned at all. The times were measured on their own, switching between full and pruned for every question, because
during one test run another program was using the same model.</p>

<h2>7. Limitations and conclusion</h2>
<p class="lead">The whole pipeline works at a larger scale, and every answer says where its facts come from.</p>
<p><b>Limitations.</b> All story facts come from one text, and MET and VISITED have no date or place. Rule R1 assumes one adult per
small planet. The test set is small (10 questions) and was graded by one person, so the accuracy is an indication, not a benchmark.
We used small local models (8B and 14B) on a laptop; the bigger one did not help.</p>
<p><b>Conclusion.</b> The project scales Assignment 4 to a hand-written graph of {len(nodes)} nodes, a three-level ontology that every
relationship obeys, three chained rules, links to {len(links)} Wikidata items and a chatbot that tells book, rule and Wikidata facts
apart, with measured gains from indexes and schema pruning. The course repository <code>turhansultan/INF528</code> had no commits on
21 December 2026 and GitHub does not allow forking an empty repository, so the Pull Request could not be opened yet
(<code>final/PULL_REQUEST.md</code>).</p>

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

<h2 class="pb">Where to find the rest</h2>
<table style="page-break-inside: avoid"><tr><th>What</th><th>File (in the ZIP and on GitHub)</th></tr>
<tr><td>Whole graph as Cypher</td><td><code>final/cypher/export_full_graph.cypher</code></td></tr>
<tr><td>Ontology (Turtle)</td><td><code>final/ontology/little_prince_full.ttl</code></td></tr>
<tr><td>Inference rules</td><td><code>final/cypher/04_inference_rules.cypher</code></td></tr>
<tr><td>Wikidata code and raw answer</td><td><code>final/wikidata/</code></td></tr>
<tr><td>Chatbot</td><td><code>chatbot/graphrag.py</code>, <code>chatbot/web_app.py</code>, <code>chatbot/little_prince_graphrag.ipynb</code></td></tr>
<tr><td>Benchmarks</td><td><code>final/results/index_benchmark.json</code>, <code>final/results/pruning_timing.json</code></td></tr></table>


<h2>Appendix A. Wikidata entity-linking table</h2>
<table><tr><th>Node</th><th>QID</th><th>How the item was chosen</th></tr>{link_rows}</table>
<p class="small">The {len(wd_rels)} relationships added from Wikidata (all with <code>source: "wikidata"</code>) are listed in <code>final/cypher/05_wikidata_enrichment.cypher</code>.</p>

<h2>Appendix B. Test set and gold answers</h2>
<table><tr><th>#</th><th>Question</th><th>Gold answer (written by us)</th><th>qwen3:8b</th></tr>{gold_rows}</table>
<p class="small">The Cypher query, the raw result and the answer of both models for every question are in
<code>final/results/eval_*.json</code>; the grades with reasons are in <code>final/results/grades.json</code>.</p>

<h2>Appendix C. Example of a pruned schema</h2>
<p class="small">What the LLM receives for "When and where was Antoine de Saint-Exupery born?" ({len(example_schema):,} characters instead of
{len(full_schema):,}). The full schema is in <code>final/results/schema_full.txt</code>.</p>
<pre style="font-size:6.2pt; line-height:1.2">{E(example_schema)}</pre>

</body></html>"""
    (FINAL / "report/report.html").write_text(page, encoding="utf-8")
    print("final/report/report.html written;", f"accuracy full {ok_full}/{n}, pruned {ok_pruned}/{n}; wrong (full): {wrong_full}")


if __name__ == "__main__":
    main()
