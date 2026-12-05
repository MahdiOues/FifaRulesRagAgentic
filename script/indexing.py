import json, numpy as np, faiss

EMB_PATH  = "embeddings.npy"
IDS_PATH  = "chunk_ids.json"
META_PATH = "embed_meta.json"
INDEX_DIR = "faiss_store"
INDEX_F   = f"{INDEX_DIR}/index.faiss"
IDMAP_F   = f"{INDEX_DIR}/id_map.json"
IMETA_F   = f"{INDEX_DIR}/index_meta.json"

import os
os.makedirs(INDEX_DIR, exist_ok=True)

vecs = np.load(EMB_PATH).astype(np.float32)
with open(IDS_PATH, encoding="utf-8") as f:
    ids = json.load(f)
with open(META_PATH, encoding="utf-8") as f:
    emeta = json.load(f)

assert len(ids) == vecs.shape[0], "ids/vector count mismatch"
assert emeta["model"] == "sentence-transformers/all-MiniLM-L6-v2"
assert emeta["normalized"] is True

# inner product == cosine because vectors are L2-normalized
index = faiss.IndexFlatIP(vecs.shape[1])
index.add(vecs)
print("indexed:", index.ntotal, "dim:", index.d)

faiss.write_index(index, INDEX_F)
with open(IDMAP_F, "w", encoding="utf-8") as f:
    json.dump(ids, f, ensure_ascii=False)
with open(IMETA_F, "w", encoding="utf-8") as f:
    json.dump({"model": emeta["model"], "dim": int(vecs.shape[1]),
               "count": int(index.ntotal), "metric": "IP (cosine)"}, f)

# ---------------- checks ----------------
print("\n--- reload from disk ---")
idx2 = faiss.read_index(INDEX_F)
with open(IDMAP_F, encoding="utf-8") as f:
    ids2 = json.load(f)
print("reloaded total:", idx2.ntotal, "| id_map len:", len(ids2))

print("\n--- roundtrip query ---")
from sentence_transformers import SentenceTransformer
model = SentenceTransformer(emeta["model"])

def query(q, k=5):
    qv = model.encode([q], normalize_embeddings=True).astype(np.float32)
    scores, rows = idx2.search(qv, k)
    return [(ids2[r], float(s)) for s, r in zip(scores[0], rows[0])]

for q in ["What is the penalty area?", "How many players can be substituted?"]:
    print(f"\nQ: {q}")
    for cid, s in query(q):
        print(f"  {s:.3f}  {cid}")