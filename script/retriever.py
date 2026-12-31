import json, numpy as np, faiss
from sentence_transformers import SentenceTransformer

from pathlib import Path
BASE = Path(__file__).resolve().parent

INDEX_F = str(BASE / "faiss_store" / "index.faiss")
IDMAP_F = BASE / "faiss_store" / "id_map.json"
IMETA_F = BASE / "faiss_store" / "index_meta.json"
CHUNKS  = BASE / "chunks.json"

class Retriever:
    def __init__(self):
        self.index = faiss.read_index(INDEX_F)
        with open(IDMAP_F, encoding="utf-8") as f:
            self.id_map = json.load(f)
        with open(IMETA_F, encoding="utf-8") as f:
            self.meta = json.load(f)
        with open(CHUNKS, encoding="utf-8") as f:
            self.chunks = {c["chunk_id"]: c for c in json.load(f)}
        assert self.index.ntotal == len(self.id_map) == len(self.chunks)
        self.model = SentenceTransformer(self.meta["model"])

    def retrieve(self, question, k=5, where=None, overfetch=3):
        # overfetch so post-filter still returns k
        n = k * overfetch if where else k
        qv = self.model.encode([question], normalize_embeddings=True).astype(np.float32)
        scores, rows = self.index.search(qv, n)
        out = []
        for s, r in zip(scores[0], rows[0]):
            cid = self.id_map[r]
            c   = self.chunks[cid]
            if where and not all(c.get(key) == val for key, val in where.items()):
                continue
            out.append({"chunk_id": cid, "score": float(s), **c})
            if len(out) == k:
                break
        return out
from functools import lru_cache

@lru_cache(maxsize=1)
def get_retriever():
    return Retriever()
# ---------------- checks ----------------
if __name__ == "__main__":
    r = Retriever()
    print("loaded:", r.index.ntotal, "chunks | model:", r.meta["model"])

    def show(q, k=5, where=None):
        hits = r.retrieve(q, k=k, where=where)
        print(f"\nQ: {q}   (k={k}, where={where})   -> {len(hits)} hits")
        for h in hits:
            print(f"  {h['score']:.3f}  {h['chunk_id']}  "
                f"[{h['part']} | Law {h['law_num']} | p.{h['pages']}]  "
                f"{h['section'][:50]}")

    # (1) baseline
    show("How many players can be substituted?")
    # (2) vary k
    show("What is offside?", k=3)
    show("What is offside?", k=8)
    # (3) metadata filter
    show("substitution", k=5, where={"law_num": 3})
    # (4) filter that excludes Law changes duplicates
    show("handball", k=5, where={"part": "Laws"})
    # (5) unanswerable-ish
    show("What is the offside rule in ice hockey?", k=3)