"""Memory storage with hybrid retrieval: keyword + recency + salience.

Stdlib only (sqlite3). Retrieval score:
    w_kw * token_overlap(query, memory)
  + w_rec * exp(-age_days / decay_days)
  + w_sal * salience
Salience is set at write time. Superseded memories are archived, not
deleted, so older records stay inspectable.
"""

import math
import sqlite3
import time
from dataclasses import dataclass

SCHEMA = """
CREATE TABLE IF NOT EXISTS memories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    text TEXT NOT NULL,
    key TEXT,              -- normalized subject-predicate key, e.g. user.city
    value TEXT,
    kind TEXT NOT NULL,    -- fact | preference | episode
    salience REAL NOT NULL,
    created_at REAL NOT NULL,
    superseded_by INTEGER  -- NULL = current
);
CREATE INDEX IF NOT EXISTS idx_mem_key ON memories(key, superseded_by);
"""

STOP = set("""a an the is are was were in on at to of for with as by my your
what who where when why how does do did it its this that these those s""".split())


def TOK(s):
    """Content tokens, lightly normalized: lowercase, alpha-num, stopwords
    dropped, trailing 's' stripped on words longer than 3 chars
    (lives/live, works/work)."""
    import re
    out = set()
    for t in re.findall(r"[a-z0-9]+", s.lower()):
        t = t[:-1] if len(t) > 3 and t.endswith("s") else t
        if t not in STOP:
            out.add(t)
    return out


@dataclass
class Memory:
    id: int
    text: str
    key: str | None
    value: str | None
    kind: str
    salience: float
    created_at: float


class MemoryStore:
    def __init__(self, path: str, half_life_days: float = 30.0,
                 w_kw: float = 1.0, w_rec: float = 0.6, w_sal: float = 0.4):
        self.conn = sqlite3.connect(path)
        self.conn.executescript(SCHEMA)
        self.half_life = half_life_days
        self.w_kw, self.w_rec, self.w_sal = w_kw, w_rec, w_sal

    def add(self, text: str, kind: str = "fact", key: str | None = None,
            value: str | None = None, salience: float = 0.5,
            ts: float | None = None) -> int:
        cur = self.conn.execute(
            "INSERT INTO memories (text, key, value, kind, salience,"
            " created_at) VALUES (?,?,?,?,?,?)",
            (text, key, value, kind, salience,
             ts if ts is not None else time.time()))
        self.conn.commit()
        return cur.lastrowid

    def supersede(self, old_id: int, new_id: int) -> None:
        self.conn.execute("UPDATE memories SET superseded_by=? WHERE id=?",
                          (new_id, old_id))
        self.conn.commit()

    def current(self) -> list[Memory]:
        rows = self.conn.execute(
            "SELECT id, text, key, value, kind, salience, created_at"
            " FROM memories WHERE superseded_by IS NULL").fetchall()
        return [Memory(*r) for r in rows]

    def archived(self) -> list[Memory]:
        rows = self.conn.execute(
            "SELECT id, text, key, value, kind, salience, created_at"
            " FROM memories WHERE superseded_by IS NOT NULL").fetchall()
        return [Memory(*r) for r in rows]

    def _recency(self, created_at: float, now: float) -> float:
        age_days = max(0.0, (now - created_at) / 86400)
        return math.exp(-age_days / self.half_life)

    def query(self, question: str, k: int = 3,
              now: float | None = None) -> list[tuple[Memory, float]]:
        """Hybrid score over CURRENT memories; archived ones are invisible."""
        now = now if now is not None else time.time()
        q = TOK(question)
        scored = []
        for m in self.current():
            overlap = len(q & TOK(m.text)) / (len(q) or 1)
            score = (self.w_kw * overlap
                     + self.w_rec * self._recency(m.created_at, now)
                     + self.w_sal * m.salience)
            scored.append((m, score))
        scored.sort(key=lambda t: t[1], reverse=True)
        return scored[:k]

    def close(self):
        self.conn.close()
