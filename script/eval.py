import json, re, time
from pathlib import Path
from generate import answer
from retriever import get_retriever

BASE  = Path(__file__).resolve().parent
GOLD  = BASE / "gold.json"
OUT   = BASE / "baseline_rag.json"
K     = 5
PAUSE = 15   # seconds between questions, to avoid Groq rate limits

def is_correct(gold, out):
    if not gold["answerable"]:
        return out["not_found"]
    if out["not_found"]:
        return False
    text = re.sub(r"\[S[^\]]*\]", " ", out["answer"]).lower()   # drop citations
    exp  = gold["expect"].lower()
    if exp[0].isdigit():   # "1" must not match "11" or "1.5"
        return re.search(rf"(?<![\d.]){re.escape(exp)}(?!\.?\d)", text) is not None
    return exp in text

get_retriever()   # warm up, so model loading is not timed
rows = []
for g in json.loads(GOLD.read_text(encoding="utf-8")):
    t0 = time.perf_counter()
    try:
        out = answer(g["q"], k=K)
    except Exception as e:
        print(g["id"], "ERROR", e)
        continue
    latency = time.perf_counter() - t0
    rows.append({"id": g["id"], "question": g["q"], "answerable": g["answerable"],
                 "answer": out["answer"], "correct": is_correct(g, out),
                 "latency_s": round(latency, 2),
                 "input_tokens": out["input_tokens"],
                 "output_tokens": out["output_tokens"],
                 "llm_calls": out["llm_calls"]})
    print(g["id"], rows[-1]["correct"], rows[-1]["latency_s"])
    time.sleep(PAUSE)

n = len(rows)
unans = [r for r in rows if not r["answerable"]]
summary = {
    "questions": n,
    "correct": sum(r["correct"] for r in rows),
    "correct_refusals": f"{sum(r['correct'] for r in unans)}/{len(unans)}",
    "avg_latency_s": round(sum(r["latency_s"] for r in rows) / max(n, 1), 2),
    "input_tokens": sum(r["input_tokens"] for r in rows),
    "output_tokens": sum(r["output_tokens"] for r in rows),
    "llm_calls": sum(r["llm_calls"] for r in rows),
}
OUT.write_text(json.dumps({"summary": summary, "details": rows},
                          indent=2, ensure_ascii=False), encoding="utf-8")
print(summary)