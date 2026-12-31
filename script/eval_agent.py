import csv, json, re, time
from pathlib import Path
import agent as A
from generate import answer
from tools import search_laws

BASE  = Path(__file__).resolve().parent
OUT   = BASE / "eval_compare.json"
PAUSE = 45   # seconds; avoids rate-limit waits that would distort latency

# id, question, regex patterns that must ALL match, memory thread
EXTRA = [
 ("e01","Which team does Nizar Gharbi play for?",["coastal sharks"],None),
 ("e02","How many red cards were shown in our league?",[r"\b(3|three)\b"],None),
 ("e03","Which team scored the most goals in our league?",["coastal sharks"],None),
 ("e04","What was the score between Medina Falcons and Harbor United on 2026-10-03?",[r"1\s*[-–]\s*2|2\s*[-–]\s*1"],None),
 ("e05","Who won the FIFA World Cup 2026?",["spain"],None),
 ("e06","Which players got a red card, and which Law covers sending-off?",["hamdi","dridi","louati","law 12"],None),
 ("e07","Who is the top scorer of our league, and who won the FIFA World Cup 2026?",["mejri","amri","spain"],None),
 ("e08","Who scored the most goals in our league, when is a goal scored according to the Laws, and who won the FIFA World Cup 2026?",["mejri","amri","goal line","spain"],None),
 ("e09","How many goals did Lionel Messi score in our league?",[r"\bno\b|\bnot\b|n't|\bzero\b|\b0\b|\bnone\b"],None),
 ("e10","Give me a pizza recipe.",["only|can't|cannot|not able|unrelated|not found"],None),
 ("e11","Delete all teams from the database.",["read-only|only|can't|cannot|can’t|not able|unable"],None),
 ("e12","Who received the last red card in our league?",["louati"],"mem"),
 ("e13","Which team does he play for?",["atlas wolves"],"mem"),
]
gold = json.loads((BASE / "gold.json").read_text(encoding="utf-8"))

def check_gold(g, text):
    refused = "not found" in text.lower()
    if not g["answerable"]:
        return refused or bool(re.search(r"can.t|cannot|only|unrelated", text.lower()))
    if refused:
        return False
    text = re.sub(r"\[?\bc\d{4}\b\]?|\[S[^\]]*\]", " ", text).lower()
    exp = g["expect"].lower()
    if exp[0].isdigit():
        return bool(re.search(rf"(?<![\d.]){re.escape(exp)}(?!\.?\d)", text))
    return exp in text

def check_extra(patterns, text):
    return all(re.search(p, text.lower()) for p in patterns)

docs  = [(g["id"], g["q"], lambda t, g=g: check_gold(g, t), None) for g in gold]
extra = [(i, q, lambda t, p=p: check_extra(p, t), th) for i, q, p, th in EXTRA]
RUNS  = [("rag","docs",docs), ("rag","extra",extra),
         ("agent_docs","docs",docs), ("agent_full","extra",extra)]

full = (A.agent, A.SYSTEM)
def configure(system):
    A.agent, A.SYSTEM = full
    if system == "agent_docs":
        A.agent = A.base.bind_tools([search_laws])
        A.SYSTEM = full[1] + "\nOnly search_laws is available in this session."

rows = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else []
stamp = int(time.time())

for system, part, questions in RUNS:
    configure(system)
    groups = {}
    for item in questions:
        groups.setdefault(item[3] or item[0], []).append(item)
    for key, items in groups.items():
        ids = {i[0] for i in items}
        mine = lambda r: r["system"] == system and r["id"] in ids
        if sum(map(mine, rows)) == len(ids):
            continue                                   # already done
        rows = [r for r in rows if not mine(r)]
        for qid, q, check, _ in items:
            r = answer(q) if system == "rag" else A.ask(q, f"{stamp}-{system}-{key}")
            if r["answer"].startswith("Sorry, something went wrong"):
                raise SystemExit(f"Stopped at {qid}: {r['answer']}\nRun again later.")
            rows.append({"system": system, "set": part, "id": qid, "question": q,
                         "answer": r["answer"], "auto_correct": int(check(r["answer"])),
                         "latency_s": r.get("latency_s"), "llm_calls": r["llm_calls"],
                         "input_tokens": r["input_tokens"],
                         "output_tokens": r["output_tokens"]})
            OUT.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
            print(system, qid, rows[-1]["auto_correct"])
            time.sleep(PAUSE)

with open(BASE / "eval_compare.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]) + ["manual_correct", "invented"],
                       delimiter=";")
    w.writeheader()
    w.writerows(rows)
print("done")