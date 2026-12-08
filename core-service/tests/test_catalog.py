from app.catalog import search


def test_prefix_and_alias_match():
    assert [i["form"] for i in search("salb")] == ["Inhaler", "Tablet"]
    assert search("albuterol")[0]["name"] == "Salbutamol"   # nama lain
    assert search("CTM")[0]["name"] == "Klorfeniramin (CTM)"


def test_empty_or_unknown_returns_nothing():
    assert search("  ") == [] and search("zzz") == []


def test_limit():
    assert len(search("a", limit=3)) == 3
