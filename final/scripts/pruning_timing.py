"""Task 5b, controlled timing: time only the Text2Cypher LLM call with the full and the pruned schema.
Modes alternate for every question (full, pruned, pruned, full) so that a busy machine affects both alike.

    python final/scripts/pruning_timing.py   -> final/results/pruning_timing.json
"""
import json
import os
import statistics
import sys
import time
from pathlib import Path

FINAL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FINAL.parent / "chatbot"))
sys.path.insert(0, str(FINAL / "scripts"))
import graphrag as g  # noqa: E402
from run_eval import TESTS  # noqa: E402

driver = g.connect()
bot = g.GraphRAGChatbot(driver)


def schema_for(q, mode):
    if mode == "full":
        return bot.schema
    link = g.link_entities(q, bot.names)
    named = [n for n in bot.names if n.lower().replace("the ", "", 1) in q.lower()]
    named = [n for n in named if not any(n != m and n.lower() in m.lower() for m in named)]
    named += [name for _, name, _ in link["linked"]]
    return g.prune_schema(bot.schema, list(dict.fromkeys(named)), bot.name_labels, q)


g.llm_ollama("Say OK.")  # load the model
rows = []
for qid, _, q, _ in TESTS:
    for mode in ("full", "pruned", "pruned", "full"):
        prompt = g.TEXT2CYPHER.format(schema=schema_for(q, mode), question=q, extra_rules=g.EXTRA_RULES_V2, error_hint="")
        t0 = time.time()
        g.llm_ollama(prompt)
        rows.append({"id": qid, "mode": mode, "seconds": round(time.time() - t0, 2),
                     "prompt_tokens": g.LAST_USAGE["prompt_tokens"], "output_tokens": g.LAST_USAGE["output_tokens"]})
        print(rows[-1], flush=True)
summary = {m: {"median_seconds": statistics.median(r["seconds"] for r in rows if r["mode"] == m),
               "mean_prompt_tokens": statistics.mean(r["prompt_tokens"] for r in rows if r["mode"] == m)}
           for m in ("full", "pruned")}
(FINAL / "results" / ("pruning_timing.json" if os.environ.get("OLLAMA_MODEL", "qwen3:8b") == "qwen3:8b"
                        else "pruning_timing_" + os.environ["OLLAMA_MODEL"].replace(":", "-").replace(".", "") + ".json")).write_text(json.dumps({"summary": summary, "runs": rows}, indent=1))
print(summary)
