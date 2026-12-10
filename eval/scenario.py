"""Self-authored 3-session conversation scenario with probes.

Sessions are spaced 10 days apart (timestamps are set explicitly, so the
whole eval is deterministic). Facts are planted, one is later corrected
("actually, I moved to Turin"), and there is distractor chatter. Probes
ask natural questions; a probe passes if the expected value appears in
the top-1 retrieved memory text.
"""

import json
from pathlib import Path

DAY = 86400
T0 = 1_700_000_000  # fixed anchor; determinism over wall-clock

SESSIONS = [
    dict(day=0, turns=[
        "Hi! I live in Milan.",
        "My manager is Sara at work.",
        "I really like espresso in the morning.",
        "How is the weather this week?",                     # distractor
        "I'm allergic to peanuts.",
    ]),
    dict(day=10, turns=[
        "I'm a backend engineer.",
        "I love cycling on weekends.",
        "Can you help me plan a trip?",                      # distractor
        "My email is demo@example.com.",
        "I prefer async communication at work.",
    ]),
    dict(day=20, turns=[
        "Actually, I moved to Turin last month.",            # correction
        "What should I cook tonight?",                       # distractor
        "I like pour-over coffee these days.",
        "Remember that my manager's name is Sara.",
    ]),
]

PROBES = [
    dict(q="Where does the user live?", expect="Turin",
         note="corrected fact: newest must win"),
    dict(q="Who is the user's manager?", expect="Sara", note="stable fact"),
    dict(q="What is the user allergic to?", expect="peanuts", note="stable fact"),
    dict(q="What is the user's email?", expect="demo@example.com", note="stable fact"),
    dict(q="What does the user do for work?", expect="backend engineer", note="role"),
    dict(q="What coffee does the user like?", expect="pour-over", note="newest preference"),
]

VARIANTS = {
    "full": dict(consolidate=True, w_kw=1.0, w_rec=0.6, w_sal=0.4),
    "no_consolidation": dict(consolidate=False, w_kw=1.0, w_rec=0.6, w_sal=0.4),
    "recency_only": dict(consolidate=True, w_kw=0.0, w_rec=1.0, w_sal=0.0),
    "keyword_only": dict(consolidate=True, w_kw=1.0, w_rec=0.0, w_sal=0.0),
}


def run_variant(name: str, cfg: dict) -> dict:
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
    from agent_memory.consolidate import consolidate
    from agent_memory.extract import write_turn
    from agent_memory.store import MemoryStore

    store = MemoryStore(":memory:", w_kw=cfg["w_kw"], w_rec=cfg["w_rec"],
                        w_sal=cfg["w_sal"])
    for sess in SESSIONS:
        for turn in sess["turns"]:
            write_turn(store, turn, ts=T0 + sess["day"] * DAY)
    merged = consolidate(store) if cfg["consolidate"] else None

    now = T0 + 21 * DAY
    probe_rows = []
    for probe in PROBES:
        top = store.query(probe["q"], k=1, now=now)
        got = top[0][0].text if top else ""
        ok = probe["expect"].lower() in got.lower()
        probe_rows.append({"q": probe["q"], "expect": probe["expect"],
                           "got": got, "ok": ok, "note": probe["note"]})
    passed = sum(r["ok"] for r in probe_rows)
    store.close()
    return {"variant": name, "probes": probe_rows,
            "passed": passed, "total": len(PROBES),
            "accuracy": round(passed / len(PROBES), 4),
            "consolidation": merged}


def main() -> None:
    out = {name: run_variant(name, cfg) for name, cfg in VARIANTS.items()}
    dest = Path(__file__).resolve().parent.parent / "results" / "scenario_eval.json"
    json.dump(out, open(dest, "w"), indent=1)
    for name, r in out.items():
        fails = [p["q"] for p in r["probes"] if not p["ok"]]
        print(f"{name:<18} {r['passed']}/{r['total']}  acc={r['accuracy']}"
              + (f"  FAILED: {fails}" if fails else ""))
    print("wrote", dest)


if __name__ == "__main__":
    main()
