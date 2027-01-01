import re
from langchain.agents import create_agent
from langchain_core.messages import HumanMessage
from langchain_groq import ChatGroq
from tools import search_laws, query_database
from dotenv import load_dotenv
load_dotenv()
FACT_MODEL = "openai/gpt-oss-20b"

PROMPT = """You are an independent fact-checker. You receive a question, the evidence already
collected and a draft answer. Check every claim of the draft. For claims about rules, search
the Laws again yourself; for claims about the league, query the database yourself.
Be strict: a claim that contradicts a source, or that no source supports, is wrong.
A polite refusal or an honest "not found" is acceptable.
End with exactly one line:
VERDICT: OK
or
VERDICT: REVISE: <the wrong claim and what the source says>"""

checker = create_agent(ChatGroq(model=FACT_MODEL, temperature=0, max_retries=2),
                       tools=[search_laws, query_database], system_prompt=PROMPT)

def check(transcript):
    """Returns the problem found, '' if the draft is fine, None if the check failed."""
    try:
        out = checker.invoke({"messages": [HumanMessage(transcript)]},
                             {"recursion_limit": 10})
    except Exception:
        return None
    text = out["messages"][-1].content
    found = re.search(r"VERDICT:\s*REVISE:?(.*)", text, re.S)
    if found:
        return found.group(1).strip()
    return "" if "VERDICT: OK" in text else None