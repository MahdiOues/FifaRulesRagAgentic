import uuid
import streamlit as st
from agent import ask

st.set_page_config(page_title="Football Agentic RAG", page_icon="⚽", layout="wide")

if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())
    st.session_state.history = []

with st.sidebar:
    st.title("⚽ Football Agentic RAG")
    st.caption("Laws of the Game · match database · web")
    if st.button("New conversation", use_container_width=True):
        del st.session_state["thread_id"]
        st.rerun()

def show(turn):
    with st.chat_message("user"):
        st.write(turn["question"])
    with st.chat_message("assistant"):
        st.markdown(turn["answer"])
        st.caption(f"{turn['llm_calls']} LLM calls · "
                   f"{turn['input_tokens']} tokens in · "
                   f"{turn['output_tokens']} out · {turn['latency_s']} s")
        if turn["sources"]:
            with st.expander(f"Sources consulted ({len(turn['sources'])})"):
                for s in turn["sources"]:
                    st.text(s)
        if turn["trace"]:
            with st.expander("Agent trace"):
                for line in turn["trace"]:
                    st.code(line, language=None, wrap_lines=True)

for turn in st.session_state.history:
    show(turn)

q = st.chat_input("Ask about the rules, our league, or football news")
if q:
    with st.spinner("Thinking..."):
        turn = ask(q, thread_id=st.session_state.thread_id)
    st.session_state.history.append(turn)
    show(turn)