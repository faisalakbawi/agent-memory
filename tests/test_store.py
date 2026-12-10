from agent_memory.extract import write_turn
from agent_memory.store import MemoryStore, TOK


def test_tok_normalizes_and_stops():
    assert "live" in TOK("user lives in Turin")
    assert "the" not in TOK("the user")
    assert "work" in TOK("works")


def test_single_valued_supersede():
    s = MemoryStore(":memory:")
    write_turn(s, "I live in Milan.", ts=100)
    write_turn(s, "Actually, I moved to Turin.", ts=200)
    texts = [m.text for m in s.current()]
    assert any("Turin" in t for t in texts)
    assert not any("Milan" in t for t in texts)
    assert any("Milan" in m.text for m in s.archived())


def test_multi_valued_preferences_coexist():
    s = MemoryStore(":memory:")
    write_turn(s, "I like espresso.", ts=100)
    write_turn(s, "I love cycling.", ts=200)
    prefs = [m for m in s.current() if m.kind == "preference"]
    assert len(prefs) == 2


def test_archived_invisible_to_query():
    s = MemoryStore(":memory:")
    write_turn(s, "I live in Milan.", ts=100)
    write_turn(s, "Actually, I moved to Turin.", ts=200)
    top = s.query("Where does the user live?", k=1, now=300)[0][0]
    assert "Turin" in top.text


def test_recency_decays():
    s = MemoryStore(":memory:", half_life_days=10)
    a = s.add("user likes espresso", ts=0)
    b = s.add("user likes espresso beans", ts=20 * 86400)
    top = s.query("espresso", k=1, now=21 * 86400)[0][0]
    assert top.id == b  # near-tie on keywords, newer wins
