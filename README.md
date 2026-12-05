# IFAB Laws of the Game 2026/27 — RAG QA System

Retrieval-Augmented Generation over the IFAB *Laws of the Game 2026/27*
(public PDF, ~34k words, pages 43–260). Answer questions with citations
(Law / section / page) or refuse when the answer is not in the document.

## Stack
- **PDF parsing:** pdfplumber
- **Chunking:** custom, structure-aware (Law → section → body), 200–350 words
- **Embeddings:** `sentence-transformers/all-MiniLM-L6-v2` (L2-normalised)
- **Vector store:** FAISS `IndexFlatIP` (cosine via normalised IP)
- **LLM:** Groq API — `llama-3.3-70b-versatile` (fallback `llama-3.1-8b-instant`)
- **UI:** Streamlit

## Setup
```bash
git clone <repo-url> && cd <repo>
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env       # then edit .env and paste your GROQ_API_KEY