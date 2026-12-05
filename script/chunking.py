# step3_chunk.py
import json, re
from collections import Counter

CLEAN_PATH = "cleaned_pages.json"
OUT_PATH   = "chunks.json"

TARGET_WORDS  = 275
MIN_WORDS     = 80
MAX_WORDS     = 350
OVERLAP_WORDS = 40

LAWS = [
    (1, "The Field of Play", 45),       (2, "The Ball", 55),
    (3, "The Players", 59),             (4, "The Players' Equipment", 67),
    (5, "The Referee", 73),             (6, "The Other Match Officials", 85),
    (7, "The Duration of the Match", 93),(8, "The Start and Restart of Play", 97),
    (9, "The Ball in and out of Play", 101),(10, "Determining the Outcome of a Match", 103),
    (11, "Offside", 109),               (12, "Fouls and Misconduct", 115),
    (13, "Free Kicks", 131),            (14, "The Penalty Kick", 135),
    (15, "The Throw-in", 141),          (16, "The Goal Kick", 145),
    (17, "The Corner Kick", 149),
]

OTHER_PARTS  = [
    ("VAR protocol", 152, 161),
    ("FIFA Quality Programme", 162, 165),
    ("Law changes 2026/27", 166, 193),
    ("Practical guidelines", 208, 260),
]
GLOSSARY     = ("Glossary", 194, 207)

SECTION_RE   = re.compile(r"^(\d{1,2})\.\s+([A-Z][^\n]{1,80})$")

with open(CLEAN_PATH, encoding="utf-8") as f:
    pages = json.load(f)
pages_dict = {p["page"]: p["text"] for p in pages if p["type"] == "text"}
source     = pages[0]["source"]

def sections_for_range(lo, hi, law_num=None, law_title=None, part="Laws"):
    result, cur_heading, cur_body, cur_pages = [], None, [], set()
    def emit():
        nonlocal cur_heading, cur_body, cur_pages
        if cur_heading is None and not cur_body: return
        body = "\n".join(cur_body).strip()
        if not body and cur_heading is None: return
        result.append({"heading": cur_heading, "body": body,
                       "pages": sorted(cur_pages) or [lo],
                       "law_num": law_num, "law_title": law_title, "part": part})
        cur_heading, cur_body, cur_pages = None, [], set()
    for pno in range(lo, hi + 1):
        if pno not in pages_dict: continue
        cur_pages.add(pno)
        for line in pages_dict[pno].split("\n"):
            if SECTION_RE.match(line.strip()):
                emit(); cur_heading = line.strip()
            else:
                cur_body.append(line)
    emit(); return result

def glossary_chunks(lo, hi):
    result, cur_term, cur_body, cur_pages = [], None, [], set()
    def emit():
        nonlocal cur_term, cur_body, cur_pages
        if cur_term and cur_body:
            result.append({"heading": cur_term, "body": "\n".join(cur_body).strip(),
                           "pages": sorted(cur_pages), "law_num": None,
                           "law_title": None, "part": "Glossary"})
        cur_term, cur_body, cur_pages = None, [], set()
    for pno in range(lo, hi + 1):
        if pno not in pages_dict: continue
        for line in pages_dict[pno].split("\n"):
            s = line.strip()
            if not s: continue
            is_term = (len(s.split()) <= 6 and not s.endswith(('.', ':', ';', ',')) and s[0].isupper())
            if is_term and (cur_body or cur_term is None):
                emit(); cur_term, cur_pages = s, {pno}
            else:
                cur_body.append(s); cur_pages.add(pno)
    emit(); return result

def merge_small(sections, min_words=MIN_WORDS):
    merged, i = [], 0
    while i < len(sections):
        s = sections[i]
        if len(s["body"].split()) < min_words and i + 1 < len(sections):
            n = sections[i + 1]
            merged.append({"heading": " / ".join(filter(None, [s["heading"], n["heading"]])),
                           "body": (s["body"] + "\n\n" + n["body"]).strip(),
                           "pages": sorted(set(s["pages"] + n["pages"])),
                           "law_num": s["law_num"], "law_title": s["law_title"],
                           "part": s["part"]})
            i += 2
        else:
            merged.append(s); i += 1
    return merged

def split_large(section, target=TARGET_WORDS, max_=MAX_WORDS, overlap=OVERLAP_WORDS):
    words = section["body"].split()
    if len(words) <= max_: return [section]
    pieces, start = [], 0
    while start < len(words):
        end = min(start + target, len(words))
        pieces.append({**section, "body": " ".join(words[start:end])})
        if end >= len(words): break
        start = end - overlap
    return pieces

# --- build raw sections ---
raw = []
for i, (num, title, start) in enumerate(LAWS):
    nxt = LAWS[i + 1][2] - 1 if i + 1 < len(LAWS) else 151
    raw.extend(sections_for_range(start, nxt, num, title, "Laws"))
for part, lo, hi in OTHER_PARTS:
    raw.extend(sections_for_range(lo, hi, None, None, part))
raw.extend(glossary_chunks(GLOSSARY[1], GLOSSARY[2]))

# --- merge within each law/part, then split if too long ---
grouped = {}
for s in raw: grouped.setdefault((s["part"], s["law_num"]), []).append(s)
final = []
for secs in grouped.values():
    for s in merge_small(secs):
        final.extend(split_large(s))

# --- final chunks ---
chunks = []
for i, s in enumerate(final):
    label   = f"Law {s['law_num']}: {s['law_title']}" if s["law_num"] else s["part"]
    section = s["heading"] or "(intro)"
    chunks.append({
        "chunk_id": f"c{i:04d}", "source": source, "part": s["part"],
        "law_num": s["law_num"], "law_title": s["law_title"],
        "section": section, "pages": s["pages"],
        "words": len(s["body"].split()),
        "text": f"{label} — {section}\n\n{s['body']}",
    })

with open(OUT_PATH, "w", encoding="utf-8") as f:
    json.dump(chunks, f, ensure_ascii=False, indent=2)

# ---------------- checks ----------------
wc = [c["words"] for c in chunks]
per_law  = Counter(c["law_num"] for c in chunks if c["law_num"])
per_part = Counter(c["part"] for c in chunks)
print("total chunks:", len(chunks))
print(f"words: min={min(wc)} max={max(wc)} avg={sum(wc)/len(wc):.0f}")
print("chunks <100 words:", sum(1 for w in wc if w < 100))
print("chunks >350 words:", sum(1 for w in wc if w > 350))
print("by part:", dict(per_part))
print("by law (num:chunks):", dict(sorted(per_law.items())))

def peek(cid_or_law):
    if isinstance(cid_or_law, str):
        c = next((x for x in chunks if x["chunk_id"] == cid_or_law), None)
    else:
        c = next((x for x in chunks if x["law_num"] == cid_or_law), None)
    print("\n", json.dumps(c, indent=2, ensure_ascii=False)[:700] if c else "not found")

peek(0)        # very first chunk (Law 1 preamble)
peek(12)       # first Law 12 chunk
peek("Glossary")  # won't work — peek by law_num only; instead:
for c in chunks:
    if c["part"] == "Glossary":
        print("\nfirst Glossary chunk:\n", json.dumps(c, indent=2, ensure_ascii=False)[:700])
        break