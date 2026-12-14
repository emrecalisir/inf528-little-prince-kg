"""Run the chatbot test questions and save every attempt (Cypher, error, result, answer).

    python scripts/run_tests.py                 # backend ollama (qwen3:8b), saves results/tests.json + .md
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "chatbot"))
from graphrag import GraphRAGChatbot, connect  # noqa: E402

TESTS = [
    ("Entity information", "Who is the Lamplighter and what is special about his planet?"),
    ("Relationship", "What is the relationship between the Little Prince and the Rose?"),
    ("Relationship (inferred)", "Did the Little Prince meet the King?"),
    ("Relationship (explicit)", "Did the Little Prince meet the Fox?"),
    ("Path-finding", "How is Silvia Hamilton Reinhardt connected to the Little Prince?"),
    ("Listing", "Which planets did the Little Prince visit, in order?"),
    ("Listing (inferred)", "Which characters did the Little Prince meet, and which of these meetings were inferred?"),
    ("Comparison", "Who has more relationships in the graph, the Fox or the Snake?"),
]


def main(backend: str = "ollama", prompt_version: int = 2):
    driver = connect()
    bot = GraphRAGChatbot(driver, backend=backend, max_retries=1, prompt_version=prompt_version)
    out = []
    for qtype, q in TESTS:
        t = bot.ask(q)
        out.append({"type": qtype, "question": q,
                    "attempts": [{"cypher": c, "error": e} for c, e in t.attempts],
                    "cypher": t.cypher, "result": t.result, "answer": t.answer})
        print(f"\n### {qtype}: {q}")
        for c, e in t.attempts:
            print(f"CYPHER: {c}\n{'ERROR: ' + e if e else 'OK'}")
        print(f"RESULT: {json.dumps(t.result, default=str)[:400]}\nANSWER: {t.answer}")
    driver.close()
    res = ROOT / "results"
    res.mkdir(exist_ok=True)
    (res / f"tests_{backend}_prompt_v{prompt_version}.json").write_text(
        json.dumps(out, indent=2, default=str, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "ollama",
         int(sys.argv[2]) if len(sys.argv) > 2 else 2)
