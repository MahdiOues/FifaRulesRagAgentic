import json
from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd

BASE = Path(__file__).resolve().parent
df = pd.DataFrame(json.loads((BASE / "eval_compare.json").read_text(encoding="utf-8")))
man = pd.read_excel(BASE / "marking.xlsx",
                    usecols=["system", "id", "manual_correct", "invented"])
df = df.merge(man, on=["system", "id"], how="left")

print("rows not marked by hand:", df.manual_correct.isna().sum())
df["correct"]  = pd.to_numeric(df.manual_correct, errors="coerce").fillna(df.auto_correct)
df["invented"] = pd.to_numeric(df.invented, errors="coerce").fillna(0)

table = df.groupby(["set", "system"]).agg(
    accuracy_pct=("correct", "mean"), invented=("invented", "sum"),
    avg_latency_s=("latency_s", "mean"), input_tokens=("input_tokens", "sum"),
    output_tokens=("output_tokens", "sum"), llm_calls=("llm_calls", "sum"))
table["accuracy_pct"] *= 100
table = table.round(2)
print(table.to_string())
table.to_csv(BASE / "summary.csv", sep=";")

for part in ["docs", "extra"]:
    t = table.loc[part]
    fig, axes = plt.subplots(1, 5, figsize=(18, 4))
    for ax, col in zip(axes, ["accuracy_pct", "invented", "avg_latency_s",
                              "input_tokens", "llm_calls"]):
        ax.bar_label(ax.bar(t.index, t[col], color=["gray", "seagreen"][::-1]))
        ax.set_title(col)
    fig.suptitle(f"Question set: {part}")
    fig.tight_layout()
    fig.savefig(BASE / f"comparison_{part}.png", dpi=150)