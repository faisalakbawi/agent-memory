"""Consolidation: merge same-key duplicate facts, keep newest; drop
near-duplicate free-text memories (token Jaccard)."""

from .extract import SINGLE_VALUED
from .store import TOK, MemoryStore


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if (a or b) else 1.0


def consolidate(store: MemoryStore, dup_threshold: float = 0.8) -> dict:
    """Two passes over CURRENT memories:
    1. same SINGLE-VALUED key, multiple current rows -> keep newest
       (multi-valued keys like preferences coexist)
    2. token-Jaccard >= dup_threshold between different texts -> archive older
    Returns counts for the report."""
    key_merged = 0
    dups_merged = 0

    by_key: dict = {}
    for m in store.current():
        if m.key and m.key in SINGLE_VALUED:
            by_key.setdefault(m.key, []).append(m)
    for key, mems in by_key.items():
        if len(mems) > 1:
            mems.sort(key=lambda m: m.created_at, reverse=True)
            for old in mems[1:]:
                store.supersede(old.id, mems[0].id)
                key_merged += 1

    current = store.current()
    for i in range(len(current)):
        for j in range(i + 1, len(current)):
            a, b = current[i], current[j]
            if a.key and a.key == b.key:
                continue  # already handled
            if jaccard(TOK(a.text), TOK(b.text)) >= dup_threshold:
                older, newer = (a, b) if a.created_at < b.created_at else (b, a)
                store.supersede(older.id, newer.id)
                dups_merged += 1
                break  # a is archived; stop comparing it
    return {"key_merged": key_merged, "dups_merged": dups_merged}
