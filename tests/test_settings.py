"""Seam 4, settings: Proofreader.ini beside the script, the key encrypted, and the Test button."""
import tempfile
from pathlib import Path

from ahk import harness, run
from stub_openrouter import StubOpenRouter

KEY = "sk-or-v1-test-not-a-real-key-000000000000"


def test_the_key_comes_back_on_the_next_start_and_the_ini_never_holds_it():
    with tempfile.TemporaryDirectory(prefix="psp-ini-") as folder:
        run(harness(f'A_Clipboard := "{KEY}"\nPrShowSettings()\nPrPasteKeyClicked()\n'
                    'Out("clipboard", A_Clipboard)\nOut("status", PR_WINDOW.status.Text)\n'), folder=folder)
        ini = (Path(folder) / "Proofreader.ini").read_text(encoding="utf-16")
        out = run(harness('Out("key", PrSetting("ApiKey"))\n'), folder=folder)
    assert KEY not in ini and "Key=" in ini
    assert out["key"] == KEY


def test_a_hotkey_chosen_in_the_box_proofreads_and_a_plain_letter_is_refused():
    from fake import press
    with StubOpenRouter() as stub:
        stub.reply(issues=[])
        out, signed = press('PrHotkeyChosen({Value: "p"})\nOut("refused", PrSetting("Hotkey"))\n'
                            'PrHotkeyChosen({Value: "F9"})\nPress("{F9}")\nOut("chosen", PrSetting("Hotkey"))\n', stub)
    assert out["refused"] == "^F12"
    assert out["chosen"] == "F9"
    assert len(stub.requests) == 1 and len(signed) == 1


def test_test_is_one_tiny_request_and_says_what_it_cost_and_what_is_left():
    with StubOpenRouter() as stub:
        stub.key_info = {"label": "x", "limit": 5, "limit_remaining": 4.9644, "usage": 0.0356}
        stub.reply(content="OK", cost=0.00213, provider="Amazon Bedrock")
        out = run(harness('Out("test", PrTest())\n',
                          before=f'global PR_TEST_SETTINGS := Map("ApiBase", "{stub.base}", "ApiKey", "{KEY}")'))
    chat = [r["body"] for r in stub.requests if r["path"].endswith("/chat/completions")]
    assert len(chat) == 1 and len(str(chat[0]["messages"])) < 300 and chat[0]["max_tokens"] <= 1000
    assert chat[0]["provider"]["zdr"] is True and chat[0]["model"] == "anthropic/claude-opus-5.5"
    text = out["test"]
    assert text.startswith("✓ Working")
    for part in ("Amazon Bedrock", "$0.0021", "$4.96", "$5.00"):
        assert part in text, part


def test_test_says_what_went_wrong_when_the_key_is_refused():
    with StubOpenRouter() as stub:
        stub.key_status = 401
        out = run(harness('Out("test", PrTest())\n',
                          before=f'global PR_TEST_SETTINGS := Map("ApiBase", "{stub.base}", "ApiKey", "{KEY}")'))
    assert not [r for r in stub.requests if r["path"].endswith("/chat/completions")]
    text = out["test"]
    assert text.startswith("✗") and "refused the key" in text
    assert "401" in text and "No auth credentials found" in text
