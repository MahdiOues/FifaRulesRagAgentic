# app.py — Streamlit UI for the IFAB RAG
from retriever import get_retriever
import streamlit as st
from generate import answer

st.set_page_config(page_title="IFAB Laws RAG", page_icon="⚽", layout="wide")

# ---- session state ----
if "history" not in st.session_state:
    st.session_state.history = []     # list of {question, answer, not_found, sources}
if "diagnostic" not in st.session_state:
    st.session_state.diagnostic = False

# ---- sidebar ----
with st.sidebar:
    st.title("⚽ IFAB Laws RAG")
    st.caption("Laws of the Game 2026/27")
    st.session_state.diagnostic = st.toggle(
        "Diagnostic mode", value=st.session_state.diagnostic,
        help="Show retrieved chunks and scores for each question.")
    k = st.slider("Retrieval depth (k)", 1, 10, 5)
    filter_part = st.selectbox(
        "Metadata filter",
        ["None", "Laws only", "Glossary only", "Law changes only"],
        index=0,
    )
    WHERE = {
        "None": None,
        "Laws only": {"part": "Laws"},
        "Glossary only": {"part": "Glossary"},
        "Law changes only": {"part": "Law changes 2026/27"},
    }[filter_part]

    if st.button("Clear history", use_container_width=True):
        st.session_state.history = []
        st.rerun()

    st.divider()
    st.caption(f"History: {len(st.session_state.history)} turn(s)")

# ---- question input ----
st.header("Ask a question about the Laws of the Game")
q = st.chat_input("e.g. How many players can be substituted?")

if q:
    with st.spinner("Retrieving and generating…"):
        try:
            out = answer(q, k=k, where=WHERE)
        except Exception as e:
            st.error(f"Error: {e}")
            st.stop()
    st.session_state.history.append(out)

# ---- render history ----
for i, turn in enumerate(st.session_state.history):
    with st.chat_message("user"):
        st.write(turn["question"])
    with st.chat_message("assistant"):
        if turn["not_found"]:
            st.warning("Not found in the document.")
        else:
            st.markdown(turn["answer"])
            if turn["sources"]:
                with st.expander(f"Sources ({len(turn['sources'])})"):
                    for s in turn["sources"]:
                        law = f"Law {s['law_num']} — {s['law_title']}" if s.get("law_num") else s["part"]
                        pages = ", ".join(str(p) for p in s["pages"])
                        st.markdown(
                            f"**{s['label']}** · {law} · §{s['section']} · p.{pages}  \n"
                            f"`{s['chunk_id']}`"
                        )
        if st.session_state.diagnostic and i == len(st.session_state.history) - 1:
            with st.expander("Diagnostic — retrieved chunks (top-k)"):
                # re-run retrieval to show chunks (answer() doesn't return raw hits)
                
                r = get_retriever()
                hits = r.retrieve(turn["question"], k=k, where=WHERE)
                for h in hits:
                    st.markdown(
                        f"**{h['score']:.3f}** · `{h['chunk_id']}` · "
                        f"[{h['part']}] Law {h.get('law_num')} · "
                        f"§{h['section']} · p.{h['pages']}"
                    )
                    st.code(h["text"][:600] + ("…" if len(h["text"]) > 600 else ""))