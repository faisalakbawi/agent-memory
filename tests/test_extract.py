from agent_memory.extract import extract


def test_city_fact():
    r = extract("I live in Milan.")
    assert r[0]["key"] == "user.city" and r[0]["value"] == "Milan"
    assert "Milan" in r[0]["text"]


def test_correction_flagged():
    r = extract("Actually, I moved to Turin.")
    assert r[0]["is_update"] and r[0]["key"] == "user.city"


def test_preference_with_hyphen():
    r = extract("I like pour-over coffee.")
    assert r and r[0]["kind"] == "preference"
    assert "pour-over coffee" in r[0]["text"]


def test_distractor_extracts_nothing():
    assert extract("How is the weather this week?") == []


def test_remember_boosts_keyed_fact_no_duplicate():
    r = extract("Remember that my manager's name is Sara.")
    assert len(r) == 1
    assert r[0]["key"] == "user.manager" and r[0]["salience"] == 0.9


def test_remember_free_text():
    r = extract("Remember that the wifi password is bluefox42.")
    assert len(r) == 1 and r[0]["key"] is None and r[0]["salience"] == 0.9
