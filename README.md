# ⚽ Football Agentic RAG

An assistant that chooses, queries and combines **three information sources** to answer
football questions:

| Source | Tool | Content |
|---|---|---|
| Documents | `search_laws` | IFAB *Laws of the Game 2026/27* (PDF, pages 43–260) |
| SQL database | `query_database` | Matches, teams and events of a **fictional** league |
| Web | `web_search` | External and recent information, with URLs |

It evolves a classic RAG system (previous mini-project) into a single-agent architecture
built with **LangChain** and **LangGraph**.

Two additions: an independent **fact-checking agent** and an **MCP server** for the database tool.

## Architecture

```mermaid
flowchart TD
    U([User]) --> G[Guard]
    G -- blocked --> E([Answer])
    G --> A[Agent LLM]
    A -- tool call --> T[Tools: documents, SQL, web]
    T --> A
    A -- draft answer --> R[Review]
    R -- revise, once --> A
    R -- OK --> F[Fact-checker agent]
    F -- verifies with Laws and SQL --> T
    F -- revise, once --> A
    F -- OK --> E
```

**Why a single agent:** there are only three tools with clearly different purposes, so one
LLM can choose between them. It needs no extra LLM calls for orchestration, which matters
with a limited API quota.

| Feature | Implementation |
|---|---|
| Tool selection and chaining | Decided by the LLM from the tool descriptions |
| Query reformulation | The agent rewrites a search that returns an error or irrelevant results |
| Reflection | A second LLM call checks the draft, with one revision at most |
| Fact-checking | A second agent on another model checks the claims, with its own access to the Laws and the database |
| Retrieval | 4 chunks, plus the rest of any short Law among them, so that exceptions are not cut off |
| Memory | LangGraph checkpointer, one thread per conversation (lost on restart) |
| Iteration limit | 4 tool rounds, then the agent must answer |
| Guardrails | Input filter, read-only SQL (`SELECT` only), row limit, tool results treated as data |
| Traceability | Actions, observations and sources shown in the UI and saved to `script/traces.jsonl` |

## Stack

- **Python** 3.11
- **LLM:** Groq API, `qwen/qwen3.8-27b`
- **Fact-checker model:** Groq API, `openai/gpt-oss-20b`
- **MCP:** official Python SDK (`mcp<2`), stdio transport
- **Agent:** LangGraph, LangChain
- **Embeddings:** `sentence-transformers/all-MiniLM-L6-v2`
- **Vector store:** FAISS (cosine similarity)
- **Database:** SQLite
- **Web search:** DuckDuckGo via `ddgs` (no API key)
- **UI:** Streamlit

## Installation

You need Python 3.11 and a [Groq API key](https://console.groq.com/keys).
Commands are for Windows PowerShell.

```powershell
git clone https://github.com/MahdiOues/FifaRulesRagAgentic.git
cd FifaRulesRagAgentic
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r script\requirements.txt
Copy-Item .env.example .env
```

Then open `.env` and set `GROQ_API_KEY`.

On macOS or Linux, use `python3.11 -m venv .venv`, `.venv/bin/python` and `cp`.

### Build the search index (required once)

The index is not stored in the repository. Run these **from the `script` folder**:

```powershell
cd script
..\.venv\Scripts\python.exe load.py
..\.venv\Scripts\python.exe clean.py
..\.venv\Scripts\python.exe chunking.py
..\.venv\Scripts\python.exe embedding.py
..\.venv\Scripts\python.exe indexing.py
cd ..
```

The first run downloads the embedding model.

### Database

`script/football.db` is included. To recreate and repopulate it:

```powershell
.\.venv\Scripts\python.exe script\create_db.py
```

```
teams (team_id, name, city)
  └─< matches (match_id, match_date, home_team_id, away_team_id, referee)
        └─< match_events (event_id, match_id, team_id, player, minute, event_type, law_number)
```

`match_events.team_id` also references `teams`. Scores are computed from the `goal` events.

## Usage

```powershell
# Agentic RAG interface (http://localhost:8501)
.\.venv\Scripts\python.exe -m streamlit run script\agent_app.py

# Agent in the terminal
.\.venv\Scripts\python.exe script\agent.py

# Classic RAG interface, for comparison
.\.venv\Scripts\python.exe -m streamlit run script\app.py
```

Example questions:

- *How far is the penalty mark from the goal line?* (documents)
- *Which players received a red card?* (SQL)
- *Who won the FIFA World Cup 2026?* (web)
- *Who scored the most goals in our league, when is a goal scored according to the Laws,
  and who won the FIFA World Cup 2026?* (all three)

## MCP server

`script/mcp_server.py` exposes `query_database` through the Model Context Protocol, with the
same read-only protections as in the agent. The test client starts the server, lists its
tools, reads the teams and tries to delete them (no API key quota is used):

```powershell
.\.venv\Scripts\python.exe script\mcp_client.py
```

Expected: the tool `query_database`, six teams, then `ERROR: only SELECT queries are allowed.`

To use it from another MCP client, register a stdio server whose command is the full path to
`.venv\Scripts\python.exe` and whose argument is the full path to `script\mcp_server.py`.

## Fact-checking agent

`script/factcheck.py` runs after the self-review. It uses a different model, searches the
sources itself and can send the draft back once. It adds LLM calls and latency. In an
isolated test it caught a deliberately false claim about a player's team, but on our referee
question it approved a wrong answer, so it is a second opinion, not a guarantee.

## Evaluation

These results were measured **before** the fact-checker, the MCP server and the extended
retrieval were added.

Classic RAG and Agentic RAG use the same model, temperature 0 and the same retriever.

| | Classic RAG | Agentic RAG |
|---|---|---|
| Accuracy, 18 document questions (documents only for both) | 77.8 % | 88.9 % |
| Accuracy, 13 database, web, memory and robustness questions | 15.4 % | 100 % |
| Answers with invented facts (31 questions) | 0 | 3 |
| LLM calls (31 questions) | 31 | 100 |
| Input tokens (31 questions) | 33,291 | 130,637 |
| Average latency, document questions | 0.85 s | 11.79 s |

Answers were first scored by keyword matching, then corrected by hand
(`script/marking.xlsx`). The latency figures probably include waits caused by API rate limits.

![Document questions](script/comparison_docs.png)
![Additional questions](script/comparison_extra.png)

### Run the evaluation again

The full run takes about an hour and more than 100 LLM requests, which exceeds one day of
Groq's free quota for this model. It saves its progress and resumes on the next run.

A new run includes the additions, so its numbers will differ from the table above. The
fact-checker can query the database even in the "documents only" run; disable it there to
keep the sources identical.

```powershell
# Delete the previous results first, otherwise finished questions are skipped
Remove-Item script\eval_compare.json, script\marking.xlsx
.\.venv\Scripts\python.exe script\eval_agent.py
.\.venv\Scripts\python.exe script\make_sheet.py
# Correct the marks in script\marking.xlsx, then:
.\.venv\Scripts\python.exe script\charts.py
```

## Project structure

```
script/
  load.py, clean.py, chunking.py     PDF extraction and chunking
  embedding.py, indexing.py          Embeddings and FAISS index
  retriever.py, prompt.py, generate.py   Classic RAG
  app.py                             Classic RAG interface
  create_db.py, football.db          SQL database
  tools.py                           The three agent tools
  agent.py                           LangGraph agent
  factcheck.py                       Fact-checking agent
  mcp_server.py, mcp_client.py       MCP server and its test client
  agent_app.py                       Agentic RAG interface
  gold.json, eval.py                 Baseline evaluation
  eval_agent.py, make_sheet.py, charts.py   Comparison
```

## Limitations

- The agent can give a confident, cited but wrong answer, and neither the review nor the
  fact-checker always catches it.
- Some PDF content is missed by text extraction (for example the Glossary entry
  "Dropped ball").
- The input guardrail is a simple pattern filter and can be bypassed.
- Web search depends on an unofficial service that sometimes returns no result.
- The free Groq tier limits the main model to 100 requests per day; one agent question
  usually needs several of them.
- The league data is fictional.
