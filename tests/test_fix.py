"""Seam 3, the fix: Apply, Apply all and Select in the Issues window, against the fake PowerScribe."""
from fake import REPORT, press
from stub_openrouter import StubOpenRouter, issue

KNOW = issue("Know focal hepatic lesion", "No focal hepatic lesion")
SIDE = issue("nonobstructing left renal calculus", "nonobstructing right renal calculus", category="laterality")
TWICE = issue("9 mm nonobstructing", "9 mm obstructing", category="measurement")

# Index(n) is the nth Issue shown; Sampler notes whether PowerScribe came in front while it ran.
SUPPORT = r"""
Index(n) => PR_ISSUES.issues[n]["index"]
global CAME_FORWARD := 0
Sampler() {
    global CAME_FORWARD
    if WinActive(PR_PS)
        CAME_FORWARD := 1
}
"""


def fix(body, issues, **kw):
    with StubOpenRouter() as stub:
        stub.reply(issues=issues)
        return press(SUPPORT + "Press()\n" + body, stub, **kw)


def test_apply_puts_the_fix_in_and_signs_nothing():
    out, signed = fix('Out("applied", PrApply([Index(1)]))\nOut("report", Report())\nOut("caret", Caret() & 0xFFFF)\n', [KNOW])
    want = REPORT.replace("Know focal hepatic lesion", "No focal hepatic lesion")
    assert out["applied"] == "1"
    assert out["report"].rstrip("\n") == want.rstrip("\n")
    assert int(out["caret"]) == want.index("No focal hepatic lesion") + len("No focal hepatic lesion")
    assert signed == []


def test_apply_all_leaves_left_and_right_to_its_own_apply():
    out, _ = fix('PrApplyAll()\nOut("after-all", Report())\nPrApply([Index(2)])\nOut("after-side", Report())\n', [KNOW, SIDE])
    after_all = out["after-all"]
    assert "No focal hepatic lesion" in after_all and "nonobstructing left renal calculus" in after_all
    assert "nonobstructing right renal calculus." in out["after-side"].split("IMPRESSION:")[1]


def test_words_that_appear_twice_are_not_changed():
    out, _ = fix('Out("applied", PrApply([Index(1)]))\nOut("report", Report())\nOut("button", PR_ISSUES.buttons[Index(1)].apply.Text)\n', [TWICE])
    assert out["applied"] == "0"
    assert out["report"].rstrip("\n") == REPORT.rstrip("\n")
    assert out["button"] == "Not applied"


SELECT_THEN_LOOK = 'PrSelectClicked(Index(1))\nSleep(800)\ns := Caret()\nOut("start", s & 0xFFFF)\nOut("stop", (s >> 16) & 0xFFFF)\n'


def test_select_selects_exactly_the_words_and_they_stay_selected():
    out, _ = fix(SELECT_THEN_LOOK, [KNOW])
    start = REPORT.index("Know focal hepatic lesion")
    assert (int(out["start"]), int(out["stop"])) == (start, start + len("Know focal hepatic lesion"))


def test_select_from_behind_pacs_keeps_exactly_the_words_selected():
    out, _ = fix('Pacs()\nSleep(1000)\n' + SELECT_THEN_LOOK, [KNOW])
    start = REPORT.index("Know focal hepatic lesion")
    assert (int(out["start"]), int(out["stop"])) == (start, start + len("Know focal hepatic lesion"))


def test_with_powerscribe_behind_the_fix_goes_in_without_bringing_it_forward():
    body = ('Pacs()\nSleep(1500)\nSetTimer(Sampler, 20)\nOut("applied", PrApply([Index(1)]))\nSetTimer(Sampler, 0)\n'
            'Out("came-forward", CAME_FORWARD)\nOut("front", WinGetTitle("A"))\nOut("report", Report())\n')
    out, _ = fix(body, [KNOW])
    assert out["applied"] == "1"
    assert "No focal hepatic lesion" in out["report"]
    assert out["came-forward"] == "0" and out["front"] == "PACS"


def test_while_dictation_runs_the_fix_is_made_in_front_instead():
    body = ('Pacs()\nSleep(1500)\nSetTimer(Sampler, 20)\nOut("applied", PrApply([Index(1)]))\nSetTimer(Sampler, 0)\n'
            'Out("came-forward", CAME_FORWARD)\nOut("report", Report())\n')
    out, _ = fix(body, [KNOW], options="dictating")
    assert out["applied"] == "1"
    assert "No focal hepatic lesion" in out["report"]
    assert out["came-forward"] == "1"


def test_a_press_or_sign_immediately_while_a_fix_goes_in_signs_nothing():
    body = ('During() {\n    Out("busy", PR_DOING)\n    PrPress()\n    PrSignAnyway()\n}\n'
            'SetTimer(During, -20)\nOut("applied", PrApply([Index(1)]))\nSleep(300)\nOut("report", Report())\n')
    out, signed = fix(body, [KNOW])
    assert out["busy"] == "fix"
    assert out["applied"] == "1"
    assert "No focal hepatic lesion" in out["report"]
    assert signed == []


def test_sign_immediately_after_apply_signs_the_fixed_report():
    out, signed = fix('PrApply([Index(1)])\nPrSignAnyway()\n', [KNOW])
    want = REPORT.replace("Know focal hepatic lesion", "No focal hepatic lesion")
    assert len(signed) == 1 and signed[0].rstrip("\n") == want.rstrip("\n")


def test_a_fix_holding_a_removed_age_is_not_put_in():
    from ahk import harness, run
    out = run(harness('issues := [Map("index", 1, "quote", "year-old man", "fix", "[90+] year-old man", "category", "misheard_word")]\n'
                      'Out("apply", PrPlanFixes("A 95 year-old man.", issues, [1], Map()).apply.Length)\n'))
    assert out["apply"] == "0"
