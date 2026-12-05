# eval.py
import json, re, time
from generate import answer

GOLD  = "gold.json"
CONFIGS = [
    {"k": 3, "where": None},
    {"k": 5, "where": None},
    {"k": 8, "where": None},
    {"k": 5, "where": {"part": "Laws"}},
]

def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9 .']", " ", (s or "").lower())

def is_correct(gold, out):
    if not gold["answerable"]:
        return out["not_found"]
    if out["not_found"]:
        return False
    return gold["expect"].lower() in norm(out["answer"])

def citation_valid(gold, out):
    if not gold["answerable"] or not out["sources"]:
        return None
    if gold.get("part"):
        return any(s["part"] == gold["part"] for s in out["sources"])
    if gold["law"] is None:
        return True
    return any(s.get("law_num") == gold["law"] for s in out["sources"])

def run(config):
    with open(GOLD, encoding="utf-8") as f:
        gold = json.load(f)
    rows = []
    for g in gold:
        t0 = time.perf_counter()
        try:
            out = answer(g["q"], k=config["k"], where=config["where"])
        except Exception as e:
            out = {"answer": f"ERROR {e}", "not_found": False, "sources": []}
        dt = time.perf_counter() - t0
        rows.append({
            "id": g["id"], "answerable": g["answerable"],
            "correct": is_correct(g, out),
            "cite":    citation_valid(g, out),
            "not_found": out["not_found"],
            "latency_s": round(dt, 2),
        })
    return rows

def summarize(name, rows):
    total      = len(rows)
    correct    = sum(r["correct"] for r in rows)
    unans      = [r for r in rows if not r["answerable"]]
    refusal_ok = sum(r["not_found"] for r in unans)
    cite_ok    = sum(1 for r in rows if r["cite"] is True)
    cite_n     = sum(1 for r in rows if r["cite"] is not None)
    avg_lat    = sum(r["latency_s"] for r in rows) / total
    print(f"\n=== {name} ===")
    print(f"  correct          : {correct}/{total}")
    print(f"  refusals correct : {refusal_ok}/{len(unans)}")
    print(f"  citation valid   : {cite_ok}/{cite_n}")
    print(f"  avg latency      : {avg_lat:.2f}s")
    return {"config": name, "correct": correct, "total": total,
            "refusals": refusal_ok, "unans": len(unans),
            "cite_ok": cite_ok, "cite_n": cite_n, "latency": avg_lat}

if __name__ == "__main__":
    results = []
    all_rows = {}
    for c in CONFIGS:
        name = f"k={c['k']} where={c['where'] or 'none'}"
        rows = run(c)
        all_rows[name] = rows
        results.append(summarize(name, rows))
    with open("eval_results.json", "w", encoding="utf-8") as f:
        json.dump({"summary": results, "details": all_rows}, f, indent=2, ensure_ascii=False)
    print("\nSaved -> eval_results.json")