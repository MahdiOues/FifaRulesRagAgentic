import json, numpy as np
from sentence_transformers import SentenceTransformer

CHUNKS_PATH = "chunks.json"
EMB_PATH    = "embeddings.npy"
IDS_PATH    = "chunk_ids.json"
META_PATH   = "embed_meta.json"
MODEL_NAME  = "sentence-transformers/all-MiniLM-L6-v2"
BATCH       = 32

with open(CHUNKS_PATH, encoding="utf-8") as f:
    chunks = json.load(f)

texts = [c["text"] for c in chunks]
ids   = [c["chunk_id"] for c in chunks]

model = SentenceTransformer(MODEL_NAME)
vecs  = model.encode(
    texts,
    batch_size=BATCH,
    normalize_embeddings=True,   # L2-normalize → cosine = dot
    show_progress_bar=True,
    convert_to_numpy=True,
).astype(np.float32)

np.save(EMB_PATH, vecs)
with open(IDS_PATH, "w", encoding="utf-8") as f:
    json.dump(ids, f, ensure_ascii=False)
with open(META_PATH, "w", encoding="utf-8") as f:
    json.dump({"model": MODEL_NAME, "normalized": True,
               "dim": int(vecs.shape[1]), "count": int(vecs.shape[0])}, f)

# ---------------- checks ----------------
norms = np.linalg.norm(vecs, axis=1)
print("vectors:", vecs.shape)
print("dtype:", vecs.dtype)
print("norm min/max:", float(norms.min()), float(norms.max()))   # must be ~1.0
print("ids match chunks:", len(ids) == len(chunks))
print("meta:", json.load(open(META_PATH)))

# semantic sanity: similar Law text should be close to itself, not to another Law
q = "What is the penalty area?"
qv = model.encode([q], normalize_embeddings=True)[0]
sims = vecs @ qv
top  = np.argsort(-sims)[:5]
for i in top:
    print(f"{sims[i]:.3f}  [{chunks[i]['chunk_id']}] {chunks[i]['section'][:60]}")