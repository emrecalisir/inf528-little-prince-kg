"""Task 4 (evaluation) and task 5b (schema pruning): run the test set with the full schema and
with the pruned schema; save every question, Cypher, result, answer, time and token count.

    python final/scripts/run_eval.py full      -> final/results/eval_full.json
    python final/scripts/run_eval.py pruned    -> final/results/eval_pruned.json
    OLLAMA_MODEL=qwen2.5-coder:14b python final/scripts/run_eval.py full   -> eval_full_qwen25-coder-14b.json

Correctness is judged by hand against the gold answers (final/results/gold_and_grades.json).
"""
import json
import os
import sys
import time
from pathlib import Path

FINAL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FINAL.parent / "chatbot"))
from graphrag import GraphRAGChatbot, connect  # noqa: E402

TESTS = [  # (id, question type, question, gold answer written by us)
    ("Q1", "Entity information", "Who is the Lamplighter and what is special about his planet?",
     "He lights and puts out his lamp every 30 seconds. He lives on the Planet of the Lamplighter, where a day "
     "lasts 1 minute and there are 1440 sunsets a day."),
    ("Q2", "Entity information (Wikidata)", "When and where was Antoine de Saint-Exupery born?",
     "On 29 June 1900 in Lyon - information from Wikidata."),
    ("Q3", "Relationship (inferred, R1)", "Did the Little Prince meet the King?",
     "Yes. Inferred by rule R1: he visited the Planet of the King, where the King lives."),
    ("Q4", "Relationship (chained rules R2+R3)", "Did the Little Prince visit the Sahara Desert?",
     "Yes. Not written in the graph: inferred by rule R3 via The Well, which lies in the Sahara."),
    ("Q5", "Path-finding (4 hops)", "How is Elizabeth Reynal connected to the Lamplighter?",
     "Elizabeth Reynal -ENCOURAGED-> Saint-Exupery -INSPIRED-> The Narrator <-MET- The Little Prince "
     "-MET (inferred)-> The Lamplighter (any valid 4-hop path)."),
    ("Q6", "Path-finding (4 hops)", "How is Leon Werth connected to the Geographer?",
     "Saint-Exupery -FRIEND_OF-> Leon Werth; Saint-Exupery -INSPIRED-> The Narrator -VISITED-> Earth "
     "<-RECOMMENDED- The Geographer (any valid 4-hop path)."),
    ("Q7", "Listing", "Which planets did the Little Prince visit, in order?",
     "King, Conceited Man, Tippler, Businessman, Lamplighter, Geographer, Earth (orders 1-7)."),
    ("Q8", "Listing", "Which drawings did the narrator make and what does each one show?",
     "Drawing Number One: the boa constrictor and the elephant; Drawing Number Two: the boa constrictor; "
     "The Crate Drawing: the sheep."),
    ("Q9", "Comparison", "Who has more relationships in the graph, the Fox or the Snake?",
     "The Fox (5 relationships) has more than the Snake (3), not counting INSTANCE_OF."),
    ("Q10", "Comparison (Wikidata)", "Who was born earlier, Antoine de Saint-Exupery or Consuelo de Saint-Exupery?",
     "Antoine (29 June 1900) was born before Consuelo (10 April 1901) - information from Wikidata."),
]

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "full"
    driver = connect()
    bot = GraphRAGChatbot(driver, backend="ollama", schema_mode=mode)
    bot.ask("Who lives on Earth?")  # warm-up: load the model once, not counted
    out = []
    for qid, qtype, q, gold in TESTS:
        t0 = time.time()
        t = bot.ask(q)
        out.append({"id": qid, "type": qtype, "question": q, "gold": gold,
                    "attempts": [{"cypher": c, "error": e} for c, e in t.attempts],
                    "cypher": t.cypher, "result": t.result, "answer": t.answer,
                    "timings": {k: round(v, 2) for k, v in t.timings.items()},
                    "total_seconds": round(time.time() - t0, 2), "tokens": t.tokens})
        print(f"\n### {qid} {qtype}: {q}\nCYPHER: {t.cypher}\nRESULT: {json.dumps(t.result, default=str)[:300]}"
              f"\nANSWER: {t.answer}\nTIME {time.time() - t0:.1f}s TOKENS {t.tokens}", flush=True)
    driver.close()
    tag = os.environ.get("OLLAMA_MODEL", "qwen3:8b")
    suffix = "" if tag == "qwen3:8b" else "_" + tag.replace(":", "-").replace(".", "")
    (FINAL / "results" / f"eval_{mode}{suffix}.json").write_text(json.dumps(out, indent=2, default=str, ensure_ascii=False))
