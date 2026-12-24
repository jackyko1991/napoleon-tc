import pytest

import strings


@pytest.mark.parametrize("en, zh", [
    ("Morale %+n for all units", "所有部隊士氣%+n"),
    ("Fire || Reload", "射擊||裝填"),
    ("One⏎Two", "一⏎二"),
])
def test_good_answers_pass(en, zh):
    assert strings.problems(en, zh) == []


@pytest.mark.parametrize("en, zh", [
    ("Morale %+n", "士氣"), ("One⏎Two", "一二"), ("Guard", "近衛"), ("Halt!", "停步!"), ("Morale", "Morale"), ("Morale", ""),
])
def test_bad_answers_are_reported(en, zh):
    assert strings.problems(en, zh)


def test_people_and_ships_are_not_filled_from_the_glossary(monkeypatch):
    monkeypatch.setattr(strings, "from_glossary", lambda key, text: "巴黎")
    assert strings.automatic("campaign_map_towns_paris", "Paris") == "巴黎"
    assert strings.automatic("names_name_names_french1", "Paris") is None
    assert strings.automatic("ui_x", "100%") == "100%"
