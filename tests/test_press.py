"""Seam 2, the press: Ctrl+F12 in a fake PowerScribe, with OpenRouter stood in for by the stub."""
from fake import REPORT, press
from stub_openrouter import StubOpenRouter, issue


def same(signed_text, report=REPORT):
    return signed_text.rstrip("\n") == report.rstrip("\n")


def test_nothing_found_signs_the_report_that_was_checked():
    with StubOpenRouter() as stub:
        stub.reply(issues=[])
        out, signed = press('Out("editor-is-draft", PrEditor() = FakeEditor())\nOut("name", PrControlName(FakeEditor()))\nPress()\n', stub)
    assert out["editor-is-draft"] == "1"
    assert out["name"] == "rtbReport"
    assert len(stub.requests) == 1
    assert len(signed) == 1 and same(signed[0])

KNOW = issue("Know focal hepatic lesion", "No focal hepatic lesion")
EDIT = 'SendMessage(0xB1, -1, -1, FakeEditor()), SendMessage(0xC2, 1, StrPtr(" Edited."), FakeEditor())\n'  # EM_REPLACESEL


def test_issues_hold_the_sign_and_show_beside_powerscribe_without_taking_the_keyboard():
    with StubOpenRouter() as stub:
        stub.reply(issues=[KNOW])
        out, signed = press('Press()\nOut("shown", IssuesShown())\nOut("ps-in-front", WinActive(PR_PS) != 0)\n'
                            'Out("keyboard", PrKeyboardOn(FakeEditor()))\n', stub)
    assert signed == []
    assert out["shown"] == "1"
    assert out["ps-in-front"] == "1"
    assert out["keyboard"] == ""


def test_pressed_again_unchanged_signs_anyway_without_another_check():
    with StubOpenRouter() as stub:
        stub.reply(issues=[KNOW])
        out, signed = press('Press()\nPress()\nOut("shown", IssuesShown())\n', stub)
    assert len(stub.requests) == 1
    assert len(signed) == 1 and same(signed[0])
    assert out["shown"] == "0"


def test_a_changed_report_is_checked_again_before_it_signs():
    with StubOpenRouter() as stub:
        stub.reply(issues=[KNOW])
        stub.reply(issues=[])
        out, signed = press('Press()\n' + EDIT + 'Press()\n', stub)
    assert len(stub.requests) == 2
    assert len(signed) == 1 and signed[0].rstrip("\n").endswith("Edited.")


def test_no_answer_holds_the_sign_once():
    with StubOpenRouter() as stub:
        stub.reply(status=503, error="No endpoints found that can handle the requested parameters and routing requirements")
        out, signed = press('Press()\nOut("held", PR_HELD.state)\nPress()\n', stub)
    assert out["held"] == "unavailable"
    assert len(stub.requests) == 1
    assert len(signed) == 1


def test_esc_while_checking_cancels_and_nothing_is_signed():
    with StubOpenRouter() as stub:
        stub.reply(delay=3, issues=[])
        out, signed = press('EscLater() {\n    SendLevel(1)\n    SendEvent("{Esc}")\n}\n'
                            'SetTimer(EscLater, -800)\nPress()\nOut("held", PR_HELD.state)\n', stub)
    assert signed == []
    assert out["held"] == ""


def test_paused_signs_without_a_check():
    with StubOpenRouter() as stub:
        out, signed = press('Press()\n', stub, settings='PR_TEST_SETTINGS["Paused"] := 1')
    assert stub.requests == []
    assert len(signed) == 1


def test_ctrl_f12_outside_powerscribe_does_nothing():
    with StubOpenRouter() as stub:
        stub.reply(issues=[])
        out, signed = press('Pacs()\nPress()\nOut("front", WinGetTitle("A"))\n', stub)
    assert out["front"] == "PACS"
    assert stub.requests == []
    assert signed == []


WATCH = r"""
SetTimer(Watch, -700)
Watch() {
    Out("moving", PR_ANIM != 0)
    if !PR_ANIM
        return
    PrAnimPaint(0)
    Out("tube-at-0", DllCall("gdi32\GetPixel", "Ptr", PR_ANIM.dc, "Int", PR_ANIM.w - 2, "Int", PR_ANIM.h // 2, "UInt"))
    PrAnimPaint(450)
    Out("tube-at-450", DllCall("gdi32\GetPixel", "Ptr", PR_ANIM.dc, "Int", PR_ANIM.w - 2, "Int", PR_ANIM.h // 2, "UInt"))
}
"""


def test_the_wait_shows_a_moving_ct_gantry_that_stops_with_the_answer():
    with StubOpenRouter() as stub:
        stub.reply(issues=[], delay=1.5)
        out, signed = press(WATCH + 'Press()\nOut("after", PR_ANIM != 0)\n', stub)
    assert out["moving"] == "1"
    assert out["tube-at-0"] != out["tube-at-450"]
    assert out["after"] == "0"
    assert len(signed) == 1


def test_a_hold_is_forgotten_when_the_issues_window_is_closed_or_after_ten_minutes():
    with StubOpenRouter() as stub:
        stub.reply(issues=[KNOW])
        stub.reply(issues=[KNOW])
        stub.reply(issues=[])
        out, signed = press('Press()\nWinClose(PR_ISSUES.gui.Hwnd)\nSleep(300)\nOut("held-after-x", PR_HELD.state)\n'
                            'Press()\nPR_HELD.at -= PR_HOLD_MS\nPress()\n', stub)
    assert out["held-after-x"] == ""
    assert len(stub.requests) == 3
    assert len(signed) == 1 and same(signed[0])


def test_sign_immediately_refuses_a_report_changed_since_the_check():
    with StubOpenRouter() as stub:
        stub.reply(issues=[KNOW])
        out, signed = press('Press()\n' + EDIT + 'PrSignAnyway()\nOut("shown", IssuesShown())\n', stub)
    assert signed == []
    assert out["shown"] == "1"


def test_many_issues_show_only_the_cards_that_fit_and_the_buttons_stay_on_screen():
    quotes = [("Know focal", "No focal"), ("hepatic lesion", "hepatic lesions"), ("Normal contour", "Smooth contour"),
              ("Right flank pain", "Left flank pain"), ("CT ABDOMEN", "CT CHEST"), ("AND PELVIS", "OR PELVIS"),
              ("WITH CONTRAST", "WITHOUT CONTRAST"), ("Kidneys: 9 mm", "Kidneys: 8 mm"), ("1. 9 mm", "1. 7 mm"),
              ("INDICATION", "INDICATIONS"), ("FINDINGS", "FINDING"), ("IMPRESSION", "IMPRESSIONS"),
              ("Liver:", "Spleen:"), ("renal calculus.", "renal calculi.")]
    with StubOpenRouter() as stub:
        stub.reply(issues=[issue(q, f) for q, f in quotes])
        out, signed = press('Press()\nWinGetPos(, &y, , &h, PR_ISSUES.gui.Hwnd)\nPrWorkArea(PrPowerScribe(), , &top, , &bottom)\n'
                            'Out("shown", PR_ISSUES.issues.Length)\nOut("top", y >= top)\nOut("bottom", y + h <= bottom)\n', stub)
    assert signed == []
    assert 1 <= int(out["shown"]) < len(quotes)
    assert out["top"] == "1" and out["bottom"] == "1"


def test_proofread_only_shows_issues_and_never_signs_and_a_clean_report_is_left_unsigned():
    with StubOpenRouter() as stub:
        stub.reply(issues=[KNOW])
        stub.reply(issues=[])
        out, signed = press('Press("^+{F12}")\nOut("shown", IssuesShown())\nOut("ps-in-front", WinActive(PR_PS) != 0)\n'
                            + EDIT + 'Press("^+{F12}")\nOut("shown-after", IssuesShown())\n', stub)
    assert len(stub.requests) == 2
    assert signed == []
    assert out["shown"] == "1" and out["ps-in-front"] == "1"
    assert out["shown-after"] == "0"


def test_after_proofread_only_the_sign_hotkey_signs_the_unchanged_report_without_another_check():
    with StubOpenRouter() as stub:
        stub.reply(issues=[])
        out, signed = press('Press("^+{F12}")\nPress()\n', stub)
    assert len(stub.requests) == 1
    assert len(signed) == 1 and same(signed[0])
