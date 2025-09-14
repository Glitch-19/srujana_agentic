import sqlite3
import threading
import time
from typing import Optional, List, Dict, Any

_DB_PATH = "concept_gap.db"
_lock = threading.Lock()

INIT_SQL = [
    # Existing tables
    """CREATE TABLE IF NOT EXISTS session (
        id TEXT PRIMARY KEY,
        problem TEXT NOT NULL,
        created_at REAL
    );""",
    """CREATE TABLE IF NOT EXISTS step (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT,
        raw TEXT,
        created_at REAL,
        FOREIGN KEY(session_id) REFERENCES session(id)
    );""",
    # New: problem repository (for adaptive next tasks)
    """CREATE TABLE IF NOT EXISTS problem_bank (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        expression TEXT NOT NULL,
        target_concepts TEXT,
        difficulty INTEGER DEFAULT 1
    );""",
    # New: concept mastery (EWMA style evidence)
    """CREATE TABLE IF NOT EXISTS concept_mastery (
        session_id TEXT,
        concept TEXT,
        score REAL DEFAULT 0.0,
        attempts INTEGER DEFAULT 0,
        PRIMARY KEY(session_id, concept)
    );""",
    # New: gamification stats per session
    """CREATE TABLE IF NOT EXISTS gamification (
        session_id TEXT PRIMARY KEY,
        streak INTEGER DEFAULT 0,
        last_correct_step INTEGER DEFAULT -1,
        recovery_bonus INTEGER DEFAULT 0,
        badges TEXT DEFAULT ''
    );""",
]

def get_conn():
    conn = sqlite3.connect(_DB_PATH)
    return conn

with _lock:
    conn = get_conn()
    cur = conn.cursor()
    for sql in INIT_SQL:
        cur.execute(sql)
    conn.commit()
    conn.close()


def create_session(session_id: str, problem: str):
    with _lock:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("INSERT OR REPLACE INTO session(id, problem, created_at) VALUES (?, ?, ?)", (session_id, problem, time.time()))
        conn.commit()
        conn.close()


def append_step(session_id: str, raw: str):
    with _lock:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("INSERT INTO step(session_id, raw, created_at) VALUES (?,?,?)", (session_id, raw, time.time()))
        conn.commit()
        conn.close()


def fetch_session(session_id: str) -> Optional[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, problem, created_at FROM session WHERE id=?", (session_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return None
    cur.execute("SELECT raw FROM step WHERE session_id=? ORDER BY id", (session_id,))
    steps = [r[0] for r in cur.fetchall()]
    # Mastery
    cur.execute("SELECT concept, score, attempts FROM concept_mastery WHERE session_id=?", (session_id,))
    mastery = {c: {"score": s, "attempts": a} for c, s, a in cur.fetchall()}
    # Gamification
    cur.execute("SELECT streak, last_correct_step, recovery_bonus, badges FROM gamification WHERE session_id=?", (session_id,))
    g_row = cur.fetchone()
    gamification = None
    if g_row:
        gamification = {
            "streak": g_row[0],
            "last_correct_step": g_row[1],
            "recovery_bonus": g_row[2],
            "badges": [b for b in g_row[3].split(',') if b]
        }
    conn.close()
    return {"id": row[0], "problem": row[1], "created_at": row[2], "steps": steps, "mastery": mastery, "gamification": gamification}


def update_mastery(session_id: str, concept: str, delta: float):
    with _lock:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT score, attempts FROM concept_mastery WHERE session_id=? AND concept=?", (session_id, concept))
        row = cur.fetchone()
        if row:
            score, attempts = row
            # Exponential moving style: new_score = score + alpha*delta
            alpha = 0.3
            new_score = max(0.0, min(1.0, score + alpha * delta))
            cur.execute("UPDATE concept_mastery SET score=?, attempts=? WHERE session_id=? AND concept=?", (new_score, attempts + 1, session_id, concept))
        else:
            base = 0.5 + 0.3 * delta  # initialize around neutral, shift by delta
            init = max(0.0, min(1.0, base))
            cur.execute("INSERT INTO concept_mastery(session_id, concept, score, attempts) VALUES (?,?,?,?)", (session_id, concept, init, 1))
        conn.commit()
        conn.close()


def ensure_gamification_row(session_id: str):
    with _lock:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT session_id FROM gamification WHERE session_id=?", (session_id,))
        if cur.fetchone() is None:
            cur.execute("INSERT INTO gamification(session_id, streak, last_correct_step, recovery_bonus, badges) VALUES (?,?,?,?,?)", (session_id, 0, -1, 0, ''))
            conn.commit()
        conn.close()


def update_gamification(session_id: str, correct: bool, step_index: int, recovered: bool = False):
    with _lock:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT streak, last_correct_step, recovery_bonus, badges FROM gamification WHERE session_id=?", (session_id,))
        row = cur.fetchone()
        if not row:
            conn.close()
            return
        streak, last_correct, recovery_bonus, badges = row
        badges_list = [b for b in badges.split(',') if b]
        if correct:
            streak += 1
            # Recovery bonus: previous step incorrect but now correct within 2 steps
            if last_correct != -1 and step_index - last_correct == 1 and recovered:
                recovery_bonus += 1
            last_correct = step_index
            if streak == 5 and 'STREAK_5' not in badges_list:
                badges_list.append('STREAK_5')
        else:
            streak = 0
        cur.execute("UPDATE gamification SET streak=?, last_correct_step=?, recovery_bonus=?, badges=? WHERE session_id=?", (
            streak, last_correct, recovery_bonus, ','.join(badges_list), session_id
        ))
        conn.commit()
        conn.close()
