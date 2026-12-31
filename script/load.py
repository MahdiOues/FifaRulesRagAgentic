import json
import pdfplumber

from pathlib import Path
PDF_PATH = str(Path(__file__).resolve().parent.parent / "Laws of the Game 2026_27_single pages.pdf") # Kaggle: "/kaggle/input/.../file.pdf"
OUT_PATH  = "raw_pages.json"
START, END = 43, 260   # inclusive PDF page numbers (218 pages)

records = []
with pdfplumber.open(PDF_PATH) as pdf:
    for pno in range(START, END + 1):
        page = pdf.pages[pno - 1]                 # 0-indexed in pdfplumber
        text = page.extract_text() or ""          # raw, no cleaning
        records.append({"source": PDF_PATH, "page": pno, "text": text})

with open(OUT_PATH, "w", encoding="utf-8") as f:
    json.dump(records, f, ensure_ascii=False, indent=2)

# ---------- checks ----------
total_words   = sum(len(r["text"].split()) for r in records)
empty_pages   = [r["page"] for r in records if r["text"].strip() == ""]
near_empty    = [r["page"] for r in records if len(r["text"].split()) < 5]

print("records:", len(records))
print("total words:", total_words)
print("fully empty pages:", len(empty_pages))
print("near-empty pages (<5 words):", len(near_empty))
print("empty page numbers:", empty_pages)

for p in (45, 115, 195):                          # Law 1, Law 12 area, Glossary area
    r = next(x for x in records if x["page"] == p)
    print(f"\n===== page {p} (first 600 chars) =====")
    print(r["text"][:600])