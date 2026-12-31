import sqlite3
from pathlib import Path

DB = Path(__file__).resolve().parent / "football.db"

SCHEMA = """
CREATE TABLE teams (
    team_id INTEGER PRIMARY KEY,
    name    TEXT NOT NULL UNIQUE,
    city    TEXT NOT NULL
);
CREATE TABLE matches (
    match_id     INTEGER PRIMARY KEY,
    match_date   TEXT NOT NULL,          -- YYYY-MM-DD
    home_team_id INTEGER NOT NULL REFERENCES teams(team_id),
    away_team_id INTEGER NOT NULL REFERENCES teams(team_id),
    referee      TEXT NOT NULL,
    CHECK (home_team_id <> away_team_id)
);
CREATE TABLE match_events (
    event_id   INTEGER PRIMARY KEY,
    match_id   INTEGER NOT NULL REFERENCES matches(match_id),
    team_id    INTEGER NOT NULL REFERENCES teams(team_id),
    player     TEXT NOT NULL,
    minute     INTEGER NOT NULL CHECK (minute BETWEEN 1 AND 120),
    event_type TEXT NOT NULL CHECK (event_type IN
               ('goal','yellow_card','red_card','substitution','penalty','offside')),
    law_number INTEGER NOT NULL
);
"""

TEAMS = [(1, "Medina Falcons", "Tunis"),  (2, "Coastal Sharks", "Sousse"),
         (3, "Harbor United", "Sfax"),    (4, "Olive Town FC", "Monastir"),
         (5, "Desert Foxes", "Tozeur"),   (6, "Atlas Wolves", "Kasserine")]

MATCHES = [  # id, date, home, away, referee
    (1, "2026-09-05", 1, 2, "N. Haddad"), (2, "2026-09-06", 3, 4, "S. Mabrouk"),
    (3, "2026-09-12", 5, 6, "L. Ben Ali"),(4, "2026-09-19", 2, 3, "N. Haddad"),
    (5, "2026-09-20", 4, 5, "S. Mabrouk"),(6, "2026-09-26", 6, 1, "L. Ben Ali"),
    (7, "2026-10-03", 1, 3, "S. Mabrouk"),(8, "2026-10-04", 2, 4, "N. Haddad"),
]

EVENTS = [  # match, team, player, minute, type
    (1,1,"Youssef Amri",12,"goal"), (1,2,"Omar Jlassi",30,"yellow_card"),
    (1,2,"Nizar Gharbi",44,"goal"), (1,1,"Youssef Amri",78,"goal"),
    (2,3,"Walid Mejri",23,"penalty"), (2,3,"Walid Mejri",24,"goal"),
    (2,4,"Bilel Hamdi",51,"red_card"), (2,3,"Anis Chaabane",66,"substitution"),
    (3,5,"Marwen Ayari",8,"offside"), (3,6,"Tarek Ferchichi",39,"goal"),
    (3,5,"Skander Bouzid",88,"goal"),
    (4,2,"Omar Jlassi",15,"goal"), (4,3,"Firas Dridi",33,"yellow_card"),
    (4,3,"Firas Dridi",70,"red_card"), (4,2,"Hatem Sassi",81,"goal"),
    (5,4,"Rami Khelifi",5,"goal"), (5,5,"Hedi Mansour",47,"yellow_card"),
    (5,4,"Aymen Zouari",60,"substitution"),
    (6,1,"Karim Belhadj",19,"offside"), (6,1,"Youssef Amri",55,"penalty"),
    (6,1,"Youssef Amri",56,"goal"), (6,6,"Mehdi Louati",90,"red_card"),
    (7,1,"Sami Trabelsi",27,"goal"), (7,3,"Walid Mejri",49,"goal"),
    (7,1,"Karim Belhadj",63,"yellow_card"), (7,3,"Walid Mejri",85,"goal"),
    (8,2,"Nizar Gharbi",11,"goal"), (8,4,"Rami Khelifi",37,"goal"),
    (8,4,"Bilel Hamdi",58,"yellow_card"), (8,2,"Omar Jlassi",73,"goal"),
]

LAW = {"goal": 10, "yellow_card": 12, "red_card": 12,
       "substitution": 3, "penalty": 14, "offside": 11}

DB.unlink(missing_ok=True)            # rebuild from scratch each run
con = sqlite3.connect(DB)
con.execute("PRAGMA foreign_keys = ON")
con.executescript(SCHEMA)
con.executemany("INSERT INTO teams VALUES (?,?,?)", TEAMS)
con.executemany("INSERT INTO matches VALUES (?,?,?,?,?)", MATCHES)
con.executemany(
    "INSERT INTO match_events (match_id,team_id,player,minute,event_type,law_number) "
    "VALUES (?,?,?,?,?,?)", [(*e, LAW[e[4]]) for e in EVENTS])
con.commit()

# ---------- checks ----------
print("broken foreign keys:", con.execute("PRAGMA foreign_key_check").fetchall())
print("events by a team not playing:", con.execute("""
    SELECT e.event_id FROM match_events e JOIN matches m USING (match_id)
    WHERE e.team_id NOT IN (m.home_team_id, m.away_team_id)""").fetchall())
print("top scorers:", con.execute("""
    SELECT e.player, t.name, COUNT(*) AS goals
    FROM match_events e JOIN teams t USING (team_id)
    WHERE e.event_type = 'goal'
    GROUP BY e.player, t.name ORDER BY goals DESC LIMIT 3""").fetchall())
con.close()

ro = sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)
try:
    ro.execute("DELETE FROM teams")
    print("PROBLEM: write succeeded")
except sqlite3.OperationalError as e:
    print("write blocked:", e)
ro.close()