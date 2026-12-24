from linebreak import ZWSP, add_breaks


def test_breaks_respect_punctuation():
    assert add_breaks("將軍，「出陣」。").split(ZWSP) == ["將", "軍，", "「出", "陣」。"]


def test_markup_and_placeholders_survive():
    text = '忠誠%+n||見[[url="a/b.html#x"]]氏族[[/url]]，共%d人<br />'
    broken = add_breaks(text)
    assert broken.replace(ZWSP, "") == text
    for token in ("%+n", "||", '[[url="a/b.html#x"]]', "[[/url]]", "%d", "<br />"):
        assert token in broken


def test_english_unchanged():
    assert add_breaks("Load Game 12%") == "Load Game 12%"
