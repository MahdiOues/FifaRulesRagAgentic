import os
from dotenv import load_dotenv
from openai import OpenAI
from retriever import Retriever, get_retriever
from prompt import build_prompt, MAX_SOURCES
import time
load_dotenv()
client = OpenAI(
    api_key  = os.environ["GROQ_API_KEY"],
    base_url = "https://api.groq.com/openai/v1",
)
MODEL    = "qwen/qwen3.8-27b"
NOT_FOUND = "not found in the document"

def answer(question, k=5, where=None, temperature=0.0):
    t0 = time.perf_counter()
    r = get_retriever()
    hits = r.retrieve(question, k=k, where=where)
    prompt, used = build_prompt(question, hits)
    resp = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=temperature,
    )
    text  = resp.choices[0].message.content.strip()
    is_nf = NOT_FOUND in text.lower()
    sources = [] if is_nf else [
        {"label": f"S{i+1}", "chunk_id": h["chunk_id"], "part": h["part"],
         "law_num": h.get("law_num"), "law_title": h.get("law_title"),
         "section": h["section"], "pages": h["pages"]}
        for i, h in enumerate(used)
    ]
    return {"question": question, "answer": text,
            "not_found": is_nf, "sources": sources,
            "input_tokens": resp.usage.prompt_tokens,
            "output_tokens": resp.usage.completion_tokens,
            "latency_s": round(time.perf_counter() - t0, 2),
            "llm_calls": 1}

# ---------------- checks ----------------
if __name__ == "__main__":
    tests = [
        "How many players can be substituted?",
        "What is the penalty area?",
        "What is the offside rule in ice hockey?",   # unanswerable
        "What is handball?",
    ]
    for q in tests:
        out = answer(q)
        print(f"\n===== {q}")
        print(f"  NOT FOUND : {out['not_found']}")
        print(f"  ANSWER    : {out['answer'][:500]}")
        print(f"  SOURCES   : {[s['chunk_id'] for s in out['sources']]}")