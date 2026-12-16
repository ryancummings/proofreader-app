"""Seam 5, copy-paste mode: the hotkey in a reporting program that is not PowerScribe copies the
report with Ctrl+A, Ctrl+C, and Replace report pastes the fixed text with Ctrl+A, Ctrl+V. Nothing is
signed. The fake PowerScribe stands in for the other program under another executable name."""
import json

from fake import REPORT, press
from stub_openrouter import StubOpenRouter, issue

OTHER = "OtherReporting.exe"
ON = 'PR_TEST_SETTINGS["CopyPaste"] := 1'
KNOW = issue("Know focal hepatic lesion", "No focal hepatic lesion")
SIDE = issue("nonobstructing right renal calculus", "nonobstructing left renal calculus", category="laterality")
KEEP = 'A_Clipboard := "the radiologist\'s own clipboard"\nSleep(200)\n'
LOOK = ('Out("clipboard", A_Clipboard)\nOut("report", Report())\nOut("shown", IssuesShown())\n'
        's := Caret()\nOut("collapsed", (s & 0xFFFF) = ((s >> 16) & 0xFFFF))\n')


def copy_press(body, replies, settings=ON):
    with StubOpenRouter() as stub:
        for issues in replies:
            stub.reply(issues=issues)
        out, signed = press(KEEP + "Press()\n" + body + LOOK, stub, settings=settings, program=OTHER)
    return out, signed, stub


def test_the_report_is_copied_checked_and_nothing_is_signed_or_left_selected():
    out, signed, stub = copy_press("", [[]])
    assert len(stub.requests) == 1
    sent = json.dumps(stub.requests[0]["body"])
    assert "Know focal hepatic lesion" in sent and "48213377" not in sent
    assert signed == []
    assert out["clipboard"] == "the radiologist's own clipboard"
    assert out["collapsed"] == "1"
    assert out["report"].rstrip("\n") == REPORT.rstrip("\n")


def test_replace_report_pastes_only_the_chosen_fixes():
    out, signed, _ = copy_press('Out("shown-first", IssuesShown())\n'
                                'PrChooseClicked(PR_ISSUES.issues[1]["index"])\nPrCopyReplace(false)\nSleep(300)\n',
                                [[KNOW, SIDE]])
    assert out["shown-first"] == "1"
    assert out["report"].rstrip("\n") == REPORT.replace("Know focal", "No focal").rstrip("\n")
    assert out["clipboard"] == "the radiologist's own clipboard"
    assert out["shown"] == "0"
    assert signed == []


def test_a_report_changed_after_the_check_is_not_replaced():
    out, _, _ = copy_press('SendMessage(0xB1, -1, -1, FakeEditor()), SendMessage(0xC2, 1, StrPtr(" Edited."), FakeEditor())\n'
                           'PrCopyReplace(true)\nSleep(300)\n', [[KNOW]])
    assert "Know focal hepatic lesion" in out["report"] and "Edited." in out["report"]
    assert out["clipboard"] == "the radiologist's own clipboard"


def test_without_copy_paste_mode_the_hotkey_does_nothing_outside_powerscribe():
    out, signed, stub = copy_press("", [[]], settings="")
    assert stub.requests == []
    assert out["clipboard"] == "the radiologist's own clipboard"


ANY = 'global PR_EDITION := "Generic"'
FIXED = REPORT.replace("Know focal", "No focal")


def same(a, b):
    return a.replace("\r\n", "\n").rstrip("\n") == b.replace("\r\n", "\n").rstrip("\n")


def test_the_generic_edition_hotkey_copies_and_replaces_even_in_powerscribe_and_never_signs():
    with StubOpenRouter() as stub:
        stub.reply(issues=[KNOW])
        out, signed = press(KEEP + 'Press()\nOut("shown-first", IssuesShown())\nPrCopyReplace(true)\nSleep(300)\n' + LOOK,
                            stub, settings=ANY)
    assert out["shown-first"] == "1"
    assert same(out["report"], FIXED)
    assert out["clipboard"] == "the radiologist's own clipboard"
    assert signed == []


def test_text_already_copied_is_checked_and_the_fixed_text_goes_on_the_clipboard():
    from fake import ahk_string
    with StubOpenRouter() as stub:
        stub.reply(issues=[KNOW])
        out, signed = press('A_Clipboard := ' + ahk_string(REPORT) + '\nSleep(200)\nPrCheckClipboard()\n'
                            'Out("shown-first", IssuesShown())\nPrCopyReplace(true)\nSleep(300)\n'
                            'Out("clip", A_Clipboard)\nOut("report", Report())\n', stub, settings=ANY)
    assert len(stub.requests) == 1
    assert out["shown-first"] == "1"
    assert same(out["clip"], FIXED)
    assert same(out["report"], REPORT)
    assert signed == []
