"""Build the 10-minute presentation (report/presentation.pptx) with speaker notes."""
import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
NAVY, RED, GREY, LIGHT = RGBColor(0x1F, 0x2A, 0x44), RGBColor(0xD7, 0x26, 0x3D), RGBColor(0x55, 0x55, 0x55), RGBColor(0xF2, 0xF2, 0xF2)

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


def box(slide, x, y, w, h, text, size=18, bold=False, color=NAVY, align=PP_ALIGN.LEFT, font="Calibri"):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    lines = text if isinstance(text, list) else [text]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run()
        r.text = line
        r.font.size, r.font.bold, r.font.color.rgb, r.font.name = Pt(size), bold, color, font
        p.space_after = Pt(6)
    return tb


def code(slide, x, y, w, h, text, size=13):
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = LIGHT
    sh.line.color.rgb = RGBColor(0xCC, 0xCC, 0xCC)
    tf = sh.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    for i, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        r = p.add_run()
        r.text = line
        r.font.size, r.font.name, r.font.color.rgb = Pt(size), "Consolas", RGBColor(0x22, 0x22, 0x22)


IMG = ROOT / "figures/images"
STAR_YELLOW, CREAM = RGBColor(0xF6, 0xD3, 0x6B), RGBColor(0xFF, 0xF6, 0xE0)


def night_sky(slide, seed=7, n=40):
    """Dark navy background with small stars and a crescent, drawn as shapes (no image)."""
    import random
    rnd = random.Random(seed)
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = RGBColor(0x14, 0x1B, 0x33)
    placed = 0
    while placed < n:
        d = rnd.choice([0.03, 0.04, 0.05, 0.07])
        x, y = rnd.uniform(0.1, 13.2), rnd.uniform(0.1, 7.35)
        if (0.5 < x < 9.0 and 1.5 < y < 6.1) or (8.8 < x < 13.4 and 0.8 < y < 7.2):
            continue  # keep stars away from the title text and the cover
        placed += 1
        st = slide.shapes.add_shape(MSO_SHAPE.OVAL if d < 0.07 else MSO_SHAPE.STAR_5_POINT,
                                    Inches(x), Inches(y),
                                    Inches(d if d < 0.07 else 0.16), Inches(d if d < 0.07 else 0.16))
        st.fill.solid()
        st.fill.fore_color.rgb = STAR_YELLOW if rnd.random() < 0.35 else CREAM
        st.line.fill.background()


def photo(slide, path, x, y, h, caption, cap_w=2.6, color=GREY):
    pic = slide.shapes.add_picture(str(path), Inches(x), Inches(y), height=Inches(h))
    pic.line.color.rgb = RGBColor(0xDD, 0xDD, 0xDD)
    box(slide, x, y + h + 0.03, cap_w, 0.6, caption, size=11, color=color)
    return pic


def slide(title, notes):
    s = prs.slides.add_slide(BLANK)
    box(s, 0.6, 0.35, 12.1, 0.9, title, size=30, bold=True)
    line = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(1.2), Inches(1.2), Emu(40000))
    line.fill.solid()
    line.fill.fore_color.rgb = RED
    line.line.fill.background()
    s.notes_slide.notes_text_frame.text = notes
    return s


tests = {t["type"]: t for t in json.loads((ROOT / "results/tests_round4_final.json").read_text())}
base = json.loads((ROOT / "results/tests_round1_baseline.json").read_text())


def full_screen(image):
    """A slide that is only the graph, edge to edge (16:9 image on a 16:9 slide)."""
    sl = prs.slides.add_slide(BLANK)
    sl.shapes.add_picture(str(ROOT / "figures" / image), 0, 0, width=prs.slide_width, height=prs.slide_height)
    return sl

# 1 title
s = prs.slides.add_slide(BLANK)
night_sky(s)
box(s, 0.8, 1.9, 8.0, 1.6, "The Little Prince as a Knowledge Graph", size=44, bold=True, color=RGBColor(255, 255, 255))
box(s, 0.8, 3.55, 7.6, 1.0, "LPG + Ontology + Inference = Knowledge Graph, and a GraphRAG (Text2Cypher) chatbot",
    size=21, color=STAR_YELLOW)
box(s, 0.8, 5.3, 7.8, 1.0, ["INF 528 Advanced Topics in Computer Engineering, Assignment 4, Topic 7",
                            "Emre Çalışır, 26421004"], size=16, color=CREAM)
cover = s.shapes.add_picture(str(IMG / "cover_first_edition.jpg"), Inches(9.2), Inches(1.0), height=Inches(5.2))
box(s, 8.9, 6.3, 4.3, 0.8, "Cover of the 1943 first edition, art by Antoine de Saint-Exupéry (via Wikipedia, fair use)",
    size=10, color=CREAM, align=PP_ALIGN.CENTER)
s.notes_slide.notes_text_frame.text = (
    "Good morning. My topic is number 7, The Little Prince. I will show how a plain property graph of the story "
    "becomes a knowledge graph once we add an ontology and an inference rule, and then a chatbot that answers "
    "questions from that graph and tells you whether each answer was written in the book or inferred.")

# 2 topic and source
s = slide("Topic, source text and plan",
          "The source is the English Wikipedia article on The Little Prince: the introduction, the plot and the "
          "inspirations sections, about five pages. The story fits a graph naturally: a prince leaves asteroid "
          "B-612, visits six small planets with one adult each, then meets the snake, the fox and the pilot on Earth. "
          "The work has three steps, the same as the assignment: the LPG, the ontology with inference, and the chatbot.")
box(s, 0.6, 1.45, 6.2, 2.9, [
    "Source: Wikipedia, \"The Little Prince\" (introduction, Plot, Inspirations; about 5 pages)",
    "A prince leaves asteroid B-612, visits six small planets with one adult on each, then meets the snake, the fox and the pilot on Earth",
    "Real people behind it: Saint-Exupéry; Consuelo (the Rose); Silvia Hamilton Reinhardt (the Fox)"], size=17)
box(s, 7.2, 1.45, 5.6, 2.9, [
    "1. LPG: hand-written Cypher CREATE statements",
    "2. RDFS ontology (rdflib), loaded with rdflib-neo4j; INSTANCE_OF links, domain/range check, inference rule",
    "3. GraphRAG chatbot in Python / Colab: question → LLM (Text2Cypher) → Neo4j → LLM"], size=17, color=NAVY)
photo(s, IMG / "saint_exupery.jpg", 0.6, 4.35, 2.15, "Antoine de Saint-Exupéry: author and pilot (→ the Narrator)", cap_w=3.0)
photo(s, IMG / "consuelo_1942.jpg", 4.05, 4.35, 2.15, "Consuelo de Saint-Exupéry, 1942 (→ the Rose)", cap_w=2.15)
photo(s, IMG / "sahara_crash_1935.jpg", 6.35, 4.35, 2.15, "His 1935 crash in the Sahara (→ the pilot's crash)", cap_w=2.6)
box(s, 9.1, 6.9, 4.0, 0.4, "Photos: Wikimedia Commons, public domain", size=10, color=GREY)

# 3 LPG
s = slide("Task 1: the Labeled Property Graph",
          "From a flat entity and relationship list I wrote the CREATE statements by hand: 29 nodes and 43 "
          "relationships of 13 types. The graph answers direct questions, such as which planets the prince visited "
          "and in which order. But it cannot answer: did the prince meet the King? The text never says met for the "
          "six planets, so there is no MET edge. The fact only follows from VISITED and LIVES_ON plus the knowledge "
          "that the King is the only inhabitant of his planet, and the LPG has no such knowledge.")
s.shapes.add_picture(str(ROOT / "figures/lpg_before.png"), Inches(0.5), Inches(1.45), height=Inches(5.8))
box(s, 9.0, 1.6, 3.9, 5.6, [
    "29 nodes, 43 relationships, 13 types",
    "Answers directly: planets visited and their order, who lives on Earth, who inspired the Rose",
    "Cannot answer: \"Did the prince meet the King?\"",
    "No MET edge: the meeting is never written; it follows only from VISITED + LIVES_ON + \"the King is the only inhabitant\""],
    size=16)

full_screen("lpg_before.png")

# 4 ontology
s = slide("Task 2: RDFS ontology and the domain/range check",
          "The ontology is written with rdflib in Turtle: five classes, two subclass relations, and all 13 "
          "relationship types with a domain and a range, using exactly the same names as the graph. I loaded it with "
          "rdflib-neo4j and linked every story node to its class with INSTANCE_OF. The check query follows subClassOf, "
          "so a Planet counts as a Place. All 43 relationships passed. To be sure the check works, I added a wrong edge "
          "on purpose, Saint-Exupery lives on the Well, and the query caught both problems.")
code(s, 0.6, 1.5, 6.0, 4.2, "lp:Inhabitant a rdfs:Class ;\n    rdfs:subClassOf lp:Character .\n"
     "lp:Planet a rdfs:Class ;\n    rdfs:subClassOf lp:Place .\n\nlp:LIVES_ON a rdf:Property ;\n"
     "    rdfs:domain lp:Character ;\n    rdfs:range  lp:Planet .\n\nlp:INSPIRED a rdf:Property ;\n"
     "    rdfs:domain lp:RealPerson ;\n    rdfs:range  lp:Character .", size=14)
box(s, 7.0, 1.5, 5.9, 5.6, [
    "5 classes: Character ⊒ Inhabitant, Place ⊒ Planet, RealPerson",
    "13 properties, each with domain and range",
    "Loaded with rdflib-neo4j (82 triples)",
    "29 INSTANCE_OF links to the most specific class",
    "Domain/range check: 43 relationships, 0 violations",
    "Test edge Saint-Exupéry –LIVES_ON→ The Well was caught: \"subject is not a Character\", \"object is not a Planet\""],
    size=17)

# 5 inference
s = slide("Inference rule R1: before and after",
          "The rule says: if someone visited a planet and an Inhabitant lives there, they met. It is limited to the "
          "Inhabitant class on purpose, because on Earth visiting does not mean meeting everyone. It created six new MET "
          "relationships, all marked inferred true, so the prince's meetings went from six to twelve. Now the question "
          "from Task 1 has an answer: in the LPG stage I could not answer whether the prince met the King, after the "
          "ontology and the rule the MET relationship is part of the graph.")
s.shapes.add_picture(str(ROOT / "figures/kg_after.png"), Inches(5.2), Inches(1.5), height=Inches(5.5))
code(s, 0.5, 1.5, 4.6, 2.6, "MATCH (c)-[:VISITED]->(p:Planet)\n      <-[:LIVES_ON]-(i)\n"
     "MATCH (i)-[:INSTANCE_OF]->\n      (:Class {label:'Inhabitant'})\nWHERE NOT EXISTS {(c)-[:MET]-(i)}\n"
     "MERGE (c)-[m:MET]->(i)\n  ON CREATE SET m.inferred = true", size=12)
box(s, 0.5, 4.3, 4.6, 3.0, [
    "VISITED(c,p) ∧ LIVES_ON(i,p) ∧ Inhabitant(i) ⇒ MET(c,i)",
    "+6 MET edges (red), inferred: true",
    "Prince's MET: 6 explicit → 6 explicit + 6 inferred"], size=16)

full_screen("kg_after.png")

# 6 chatbot design
s = slide("Task 3: GraphRAG chatbot",
          "The chatbot reads the schema from Neo4j and puts it into the prompt: labels, relationship directions, the "
          "meaning of inferred, and the exact node names. The LLM writes one read-only Cypher query; if Neo4j returns an "
          "error, the error goes back once for a corrected query. The rows go back to the LLM for a grounded answer. "
          "The source line, explicit or inferred, is computed in code from the inferred values, not left to the model. "
          "For the tests I used a free local model, qwen3 8B, through Ollama. In Colab you can use the Claude API or "
          "copy the prompt into any chat window.")
steps = ["User question", "LLM: Text2Cypher\n(schema in prompt)", "Neo4j\n(read-only)", "LLM: grounded\nanswer", "+ Source line\n(explicit / inferred)"]
for i, t in enumerate(steps):
    sh = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6 + i * 2.5), Inches(2.0), Inches(2.1), Inches(1.4))
    sh.fill.solid()
    sh.fill.fore_color.rgb = RED if i == 4 else NAVY
    sh.line.fill.background()
    sh.text_frame.text = t
    for p in sh.text_frame.paragraphs:
        p.alignment = PP_ALIGN.CENTER
        for r in p.runs:
            r.font.size, r.font.color.rgb, r.font.bold = Pt(15), RGBColor(255, 255, 255), True
    if i < 4:
        a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(2.75 + i * 2.5), Inches(2.5), Inches(0.3), Inches(0.4))
        a.fill.solid()
        a.fill.fore_color.rgb = GREY
        a.line.fill.background()
box(s, 0.6, 4.0, 12.2, 3.2, [
    "Schema read from the database: labels, relationship directions, `inferred`, exact node names",
    "Write clauses refused; on a Neo4j error the error is sent back once for a corrected query",
    "Backends: local model via Ollama (tests: qwen3:8b), Claude API, or manual copy-paste into any chat",
    "Python module + Google Colab notebook; credentials only from Colab secrets"], size=18)

# 7 examples
k, f = tests["Relationship (inferred)"], tests["Relationship (explicit)"]
s = slide("Two answers: inferred and explicit",
          "Here are two real answers. Did the prince meet the King? The query finds a MET relationship with inferred "
          "true, so the answer says it was produced by the inference rule. Did the prince meet the Fox? Same query "
          "shape, but inferred is false, so the answer comes from the book. Exactly this difference is what the "
          "assignment asked us to make visible.")
for col, t in enumerate([k, f]):
    x = 0.6 + col * 6.3
    box(s, x, 1.45, 6.0, 0.5, t["question"], size=18, bold=True, color=RED if col == 0 else NAVY)
    code(s, x, 2.05, 6.0, 1.5, t["cypher"], size=11)
    box(s, x, 3.7, 6.0, 3.5, t["answer"].split("\n"), size=15, color=GREY)

# 8 error analysis
first_ok = sum(1 for t in base if t["cypher"])
s = slide("What went wrong, and how we fixed it",
          f"With the first prompt only {first_ok} of 8 questions gave a query that ran. The main mistake was reading a "
          "property from a relationship without naming it, like MET dot inferred. The model also used old Cypher "
          "syntax and guessed a married-to edge instead of searching for a path. I added rules and two examples to the "
          "prompt, and then all eight queries ran on the first try. Two smaller errors were in the answer, not the "
          "query: the model read inferred false as did not meet, and it lost the direction of a path. Each got one rule.")
box(s, 0.6, 1.5, 4.2, 2.5, [f"Round 1: {first_ok}/8 queries ran", "Final: 8/8 ran on the first try"],
    size=26, bold=True, color=RED)
rows = [("(c)-[:MET]->(k).inferred, undefined r", "name the relationship: -[m:MET]-> … m.inferred"),
        ("size((f)-[]->()) (removed in Neo4j 5)", "use COUNT { }"),
        ("path question → guessed MARRIED_TO", "shortestPath template"),
        ("answer: inferred=false read as \"did not meet\"", "answer rule + source line computed in code"),
        ("path lost direction (\"tamed by the Fox\")", "return directed steps a -[T]-> b")]
tbl = s.shapes.add_table(len(rows) + 1, 2, Inches(5.0), Inches(1.5), Inches(7.9), Inches(4.6)).table
for j, h in enumerate(["LLM error", "Fix in the prompt / code"]):
    tbl.cell(0, j).text = h
for i, (a, b) in enumerate(rows, 1):
    tbl.cell(i, 0).text, tbl.cell(i, 1).text = a, b
for r in range(len(rows) + 1):
    for c in range(2):
        for p in tbl.cell(r, c).text_frame.paragraphs:
            for run in p.runs:
                run.font.size = Pt(14)

# 9 conclusion
s = slide("Limitations and conclusion",
          "Limitations: rule R1 is an assumption that holds for this story's one-person planets, not a general law. "
          "The graph is small and hand-made. RDFS does not reason inside Neo4j on its own; we use subclass, domain and "
          "range through Cypher. The 8B model needed explicit rules and its wording can still be imprecise. To conclude: "
          "the ontology gave us validation and a safe basis for inference, the rule added six facts, and the chatbot "
          "answers with a clear source. Thank you, I am happy to take questions.")
box(s, 0.6, 1.5, 4.1, 5.5, ["Limitations",
                            "• R1 is an assumption (one adult per small planet)",
                            "• Small, hand-made graph (main plot only)",
                            "• RDFS used through Cypher queries, no built-in reasoner",
                            "• 8B model needs rules; wording can be imprecise"], size=19)
box(s, 4.9, 1.5, 4.1, 5.5, ["Conclusion",
                            "• LPG 29 nodes / 43 edges → KG with ontology, 0 domain/range violations",
                            "• R1 adds 6 MET facts; \"Did the prince meet the King?\" is now answerable",
                            "• Chatbot: 8/8 test queries, every answer says explicit or inferred",
                            "Thank you. Questions?"], size=19, color=NAVY)
photo(s, IMG / "translations_osaka.jpg", 9.25, 1.6, 2.85,
      "The book in many of its 600+ languages (National Museum of Ethnology, Osaka). Photo: Yanajin33, CC BY-SA 3.0",
      cap_w=3.8)

import sys
sys.path.insert(0, str(ROOT / "report"))
from speaker_notes import text as note_text  # noqa: E402

for i, sl in enumerate(prs.slides):
    sl.notes_slide.notes_text_frame.text = note_text(i)

out = ROOT / "report/presentation.pptx"
prs.save(out)
print(f"{len(prs.slides)} slides written to {out}")
