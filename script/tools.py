import sqlite3
from pathlib import Path
from ddgs import DDGS
from langchain_core.tools import tool
from retriever import get_retriever
from prompt import dedupe_prefer_laws

DB = Path(__file__).resolve().parent / "football.db"
MAX_ROWS = 50


def expand(hits):
    """If a hit belongs to a short Law (3 chunks or fewer), add the rest of that Law."""
    r = get_retriever()
    out, seen = list(hits), {h["chunk_id"] for h in hits}
    for h in hits:
        if h["part"] != "Laws":
            continue
        siblings = [c for c in r.chunks.values()
                    if c["part"] == "Laws" and c["law_num"] == h["law_num"]]
        if len(siblings) <= 3:
            for c in siblings:
                if c["chunk_id"] not in seen:
                    out.append(c)
                    seen.add(c["chunk_id"])
    return out
@tool
def search_laws(query: str, include_law_changes: bool = False) -> str:
    """Search the official IFAB Laws of the Game 2026/27. Use for rules, definitions,
    offences, sanctions, field and ball measurements, and VAR.
    Set include_law_changes=True only if the user asks what changed this season."""
    r = get_retriever()
    if include_law_changes:
        hits = r.retrieve(query, k=4, where={"part": "Law changes 2026/27"})
    else:
        hits = expand(dedupe_prefer_laws(r.retrieve(query, k=5))[:4])
    if not hits:
        return "NO_RESULTS"
    return "\n\n".join(
        f"[{h['chunk_id']} | {h['part']} | Law {h.get('law_num')} | p.{h['pages']}]\n{h['text']}"
        for h in hits)

@tool
def query_database(sql: str) -> str:
    """Run ONE read-only SQLite SELECT on the match database (fictional league).
    Use for teams, matches, results, players, goals, cards and statistics.

    Tables:
      teams(team_id, name, city)
      matches(match_id, match_date 'YYYY-MM-DD', home_team_id, away_team_id, referee)
      match_events(event_id, match_id, team_id, player, minute, event_type, law_number)
    event_type: 'goal', 'yellow_card', 'red_card', 'substitution', 'penalty', 'offside'.
    Scores are not stored: count the 'goal' events per team_id."""
    if not sql.strip().lower().startswith(("select", "with")):
        return "ERROR: only SELECT queries are allowed."
    con = sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)
    con.set_progress_handler(lambda: 1, 1_000_000)   # stop runaway queries
    try:
        cur = con.execute(sql)
        cols = [c[0] for c in cur.description]
        rows = cur.fetchmany(MAX_ROWS)
        if not rows:
            return "NO_RESULTS"
        return "\n".join([" | ".join(cols)] + [" | ".join(map(str, r)) for r in rows])
    except sqlite3.Error as e:
        return f"ERROR: {e}"        # returned, not raised, so the agent can fix its SQL
    finally:
        con.close()

@tool
def web_search(query: str) -> str:
    """Search the web for recent or external information that is in neither the
    Laws of the Game nor the match database (news, real competitions, real people)."""
    try:
        results = DDGS().text(query, max_results=4)
    except Exception as e:
        return f"ERROR: {e}"
    if not results:
        return "NO_RESULTS"
    return "\n\n".join(f"{x['title']}\nURL: {x['href']}\n{x['body']}" for x in results)

TOOLS = [search_laws, query_database, web_search]

if __name__ == "__main__":
    print(search_laws.invoke({"query": "penalty mark distance"})[:400])
    print(query_database.invoke({"sql": "SELECT name, city FROM teams LIMIT 3"}))
    print(query_database.invoke({"sql": "DELETE FROM teams"}))
    print(query_database.invoke({"sql": "SELECT wrong FROM teams"}))
    print(web_search.invoke({"query": "IFAB latest news"})[:600])