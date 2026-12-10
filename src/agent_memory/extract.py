"""Rule-based memory extraction from user turns. English, first person,
deliberately simple: it demonstrates the write policy, not NLP.

Each rule emits a natural-language memory text (so keyword retrieval has
surface to match against) plus a normalized key for supersede semantics.
Correction turns ("actually, ...") mark the extracted fact as an UPDATE.
"""

import re

# (pattern, key, kind, salience, text template; {v} = captured value)
RULES = [
    (r"\bremember that (.+)", None, "fact", 0.9, "{v}"),
    (r"\bi moved to ([A-Z][a-z]+)\b", "user.city", "fact", 0.7,
     "user lives in {v}"),
    (r"\bi live in ([A-Z][a-z]+)\b", "user.city", "fact", 0.6,
     "user lives in {v}"),
    (r"\bmy (?:manager|boss)(?:'s name)? is ([A-Z][a-z]+)\b", "user.manager",
     "fact", 0.6, "user manager is {v}"),
    (r"\bmy email is (\S+@\S+)", "user.email", "fact", 0.6,
     "user email is {v}"),
    (r"\bi(?:'m| am) allergic to ([a-z ]+?)(?:\.|,|$)", "user.allergy", "fact",
     0.8, "user is allergic to {v}"),
    (r"\bi (?:really )?(?:like|love|prefer) ([a-z][a-z -]*?)(?:\.|,|$)",
     "user.preference", "preference", 0.5, "user likes {v}"),
    (r"\bi(?:'m| am) (?:a|an) ([a-z ]+?)(?:\.|,|$)", "user.role", "fact", 0.5,
     "user works as {v}"),
]

SINGLE_VALUED = {"user.city", "user.manager", "user.email", "user.allergy",
                 "user.role"}

CORRECTION = re.compile(r"\bactually\b|\bcorrection\b|\bno, ", re.I)


def extract(turn: str) -> list[dict]:
    """-> [{text, key, value, kind, salience, is_update}]

    'Remember that X' is an explicit-write marker: if X itself matches a
    more specific rule, keep the keyed fact and boost its salience to the
    remember level instead of writing a duplicate free-text memory."""
    out = []
    is_update = bool(CORRECTION.search(turn))
    remembered = False
    for pattern, key, kind, salience, template in RULES:
        m = re.search(pattern, turn, re.I)
        if m:
            value = m.group(1).strip().rstrip(".")
            if key is None:  # the remember rule
                remembered = True
                continue
            out.append({"text": template.format(v=value), "key": key,
                        "value": value, "kind": kind, "salience": salience,
                        "is_update": is_update})
    if remembered:
        if out:
            out[0]["salience"] = 0.9  # explicit remember boosts the keyed fact
        else:
            m = re.search(RULES[0][0], turn, re.I)
            value = m.group(1).strip().rstrip(".")
            out.append({"text": value, "key": None, "value": value,
                        "kind": "fact", "salience": 0.9,
                        "is_update": is_update})
    return out


def write_turn(store, turn: str, ts: float | None = None) -> list[int]:
    """Extract from one user turn and write. Single-valued keys always
    supersede the older current memory; multi-valued keys (preferences)
    coexist unless the turn is a correction."""
    ids = []
    for fact in extract(turn):
        new_id = store.add(fact["text"], fact["kind"], fact["key"],
                           fact["value"], fact["salience"], ts=ts)
        if fact["key"] and (fact["is_update"]
                            or fact["key"] in SINGLE_VALUED):
            for m in store.current():
                if m.key == fact["key"] and m.id != new_id:
                    store.supersede(m.id, new_id)
        ids.append(new_id)
    return ids
