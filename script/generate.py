import os
from dotenv import load_dotenv
from openai import OpenAI
from retriever import Retriever
from prompt import build_prompt, MAX_SOURCES

load_dotenv()
client = OpenAI(
    api_key  = os.environ["GROQ_API_KEY"],
    base_url = "https://api.groq.com/openai/v1",
)
MODEL    = "qwen/qwen3.8-27b"
NOT_FOUND = "not found in the document"

def answer(question, k=5, where=None, temperature=0.0):
    r = Retriever()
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
            "not_found": is_nf, "sources": sources}

# ---------------- checks ----------------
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