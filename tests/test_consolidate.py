from agent_memory.consolidate import consolidate
from agent_memory.store import MemoryStore


def test_single_valued_key_merged():
    s = MemoryStore(":memory:")
    s.add("user lives in Milan", key="user.city", ts=100)
    s.add("user lives in Turin", key="user.city", ts=200)
    out = consolidate(s)
    assert out["key_merged"] == 1
    assert [m.text for m in s.current()] == ["user lives in Turin"]


def test_multi_valued_key_not_merged():
    s = MemoryStore(":memory:")
    s.add("user likes espresso", key="user.preference", kind="preference", ts=100)
    s.add("user likes cycling", key="user.preference", kind="preference", ts=200)
    out = consolidate(s)
    assert out["key_merged"] == 0
    assert len(s.current()) == 2


def test_near_dup_free_text_merged():
    s = MemoryStore(":memory:")
    s.add("my garden shed is painted green", ts=100)
    s.add("the garden shed is painted green", ts=200)
    out = consolidate(s)
    assert out["dups_merged"] == 1
    assert len(s.current()) == 1
