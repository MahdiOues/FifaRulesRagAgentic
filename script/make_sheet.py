import json
from pathlib import Path
import pandas as pd
from openpyxl.styles import Alignment

BASE = Path(__file__).resolve().parent
OUT  = BASE / "marking.xlsx"
if OUT.exists():
    raise SystemExit("marking.xlsx already exists; delete it first if you want a fresh one.")

df = pd.DataFrame(json.loads((BASE / "eval_compare.json").read_text(encoding="utf-8")))
df["manual_correct"] = df["auto_correct"]     # pre-filled: change only the wrong ones
df["invented"] = 0
df = df[["system", "id", "question", "answer", "auto_correct", "manual_correct", "invented"]]

with pd.ExcelWriter(OUT, engine="openpyxl") as writer:
    df.to_excel(writer, index=False, sheet_name="marks")
    ws = writer.sheets["marks"]
    ws.freeze_panes = "A2"
    for col, width in zip("ABCDEFG", [12, 6, 40, 100, 13, 15, 10]):
        ws.column_dimensions[col].width = width
    for row in ws.iter_rows():
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
print("created", OUT)