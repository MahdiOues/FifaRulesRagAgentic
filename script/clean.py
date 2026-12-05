
import json, re

RAW_PATH = "raw_pages.json"
OUT_PATH = "cleaned_pages.json"

# --- patterns ---
FOOTER = re.compile(r"^Laws of the Game 2026/27\s*\|\s*Law[^|]*\|\s*.+?\s*\d+\s*$", re.MULTILINE)
PAGE_NUM_ONLY = re.compile(r"^\s*\d{1,3}\s*$", re.MULTILINE)
DIVIDER = re.compile(r"^\s*Law\s*\n?\s*\d{1,2}\s*$")
# bullet-ish: unicode bullets + stray control chars (keep \n and \t)
CTRL = r"[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F-\u009F\u2022\u25CF\u25AA\u25E6\u2043\u2219]"

def clean_text(text: str) -> str:
    text = FOOTER.sub("", text)
    # remove mid-word bullet artifacts:  "t•he" -> "the"
    text = re.sub(rf"(\w){CTRL}(\w)", r"\1\2", text)
    # standalone bullets -> "- "
    text = re.sub(CTRL, "- ", text)
    text = PAGE_NUM_ONLY.sub("", text)            # remove bare page numbers
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)  # join hyphen-broken words
    text = re.sub(r"[ \t]+\n", "\n", text)        # trim trailing spaces
    text = re.sub(r"\n{3,}", "\n\n", text)        # collapse blank lines
    return text.strip()

def classify(text: str) -> str:
    words = text.split()
    if len(words) < 3:        return "divider"
    lines = [l for l in text.split("\n") if l.strip()]
    avg   = sum(len(l) for l in lines) / max(1, len(lines))
    if len(words) < 40 or avg < 25:   return "diagram"
    return "text"

with open(RAW_PATH, encoding="utf-8") as f:
    raw = json.load(f)

cleaned = []
for r in raw:
    text = clean_text(r["text"])
    if not text.strip():          # drop empty pages
        continue
    cleaned.append({
        "source":  r["source"],
        "page":    r["page"],
        "type":    classify(text),
        "words":   len(text.split()),
        "text":    text,
    })

with open(OUT_PATH, "w", encoding="utf-8") as f:
    json.dump(cleaned, f, ensure_ascii=False, indent=2)

# ---------- checks ----------
from collections import Counter
kinds = Counter(r["type"] for r in cleaned)
print("kept pages:", len(cleaned), "/ 218")
print("by type:", dict(kinds))
print("total words:", sum(r["words"] for r in cleaned))
print("pages with control chars left:",
      [r["page"] for r in cleaned if re.search(CTRL, r["text"])])

def show(p):
    r = next((x for x in cleaned if x["page"] == p), None)
    print(f"\n===== page {p} ({r['type'] if r else 'DROPPED'}) =====")
    if r: print(r["text"][:500])

for p in (45, 49, 50, 51, 115):
    show(p)