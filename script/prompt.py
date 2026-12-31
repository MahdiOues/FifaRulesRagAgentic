import json, re
from retriever import Retriever

MAX_SOURCES = 4
INCLUDE_LAW_CHANGES = False   # default: never feed Law-changes as primary context

PROMPT_TEMPLATE = """You are a rules assistant for the IFAB Laws of the Game 2026/27.
Answer the QUESTION using ONLY the CONTEXT below.
- If the answer is not in the context, reply exactly: not found in the document
- Do not use outside knowledge. Do not guess.
- Cite sources using the bracket labels [S1], [S2], … after each claim.
- Prefer sources from part "Laws" over "Law changes 2026/27" when both say the same thing.

CONTEXT:
{context}

QUESTION: {question}

ANSWER:"""

def _norm_section(s: str) -> str:
    # "2. Number of substitutions" -> "number of substitutions"
    return re.sub(r"^\d+(\.\d+)*\.\s*", "", s or "").strip().lower()

def dedupe_prefer_laws(hits):
    # Order-independent: collect all Laws sections FIRST, then filter.
    laws_sections = {_norm_section(h.get("section", ""))
                     for h in hits if h.get("part") == "Laws"}
    out = []
    for h in hits:
        part = h.get("part")
        norm = _norm_section(h.get("section", ""))
        if part == "Law changes 2026/27" and norm in laws_sections:
            continue                              # duplicate -> drop, any order
        if part == "Law changes 2026/27" and not INCLUDE_LAW_CHANGES:
            continue                              # default: no Law-changes at all
        out.append(h)
    return out

def label(i, c):
    law = f"Law {c['law_num']} — {c['law_title']}" if c.get("law_num") else c.get("part", "?")
    pages = ", ".join(str(p) for p in c.get("pages", []))
    return f"[S{i}] {law} | §{c.get('section', '')} | p.{pages}"

def build_prompt(question, hits):
    hits = dedupe_prefer_laws(hits)[:MAX_SOURCES]
    blocks = [f"{label(i+1, c)}\n{c['text']}" for i, c in enumerate(hits)]
    return PROMPT_TEMPLATE.format(context="\n\n".join(blocks), question=question), hits

# ---------------- checks ----------------
if __name__ == "__main__":
    r = Retriever()

    def inspect(q, k=5, where=None, include_lc=False):
        globals()["INCLUDE_LAW_CHANGES"] = include_lc
        hits = r.retrieve(q, k=k, where=where)
        prompt, used = build_prompt(q, hits)
        print(f"\n===== Q: {q}  (raw={len(hits)} hits, used={len(used)}) =====")
        for i, h in enumerate(used, 1):
            print(f"  S{i}: {h['chunk_id']} [{h['part']}] Law {h.get('law_num')} "
                f"§{h['section'][:45]} p.{h['pages']}")
        print("  LAW-CHANGES IN PROMPT:",
            any(h["part"] == "Law changes 2026/27" for h in used))

    inspect("How many players can be substituted?", k=5)
    inspect("handball", k=4, where={"part": "Laws"})
    inspect("What is the offside rule in ice hockey?", k=3)
    # opt-in to see Law changes (for evaluation of that part)
    inspect("How many substitutes can be named in senior 'A' internationals?",
            k=5, include_lc=True)