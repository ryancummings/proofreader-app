"""Seams 2 and 3 run against tests/FakePowerScribe.ahk, which the harness starts itself (so both run in
one Wine session) with a copy of AutoHotkey named Nuance.PowerScribe360.exe, the name Proofreader
looks for. `press(body, stub)` runs body with the fake in front and returns the results and each
report the fake was asked to sign."""
import shutil
import tempfile
from pathlib import Path

from ahk import INTERPRETER, harness, run, windows

FAKE = Path(__file__).with_name("FakePowerScribe.ahk")

REPORT = (
    "EXAM: CT ABDOMEN AND PELVIS WITH CONTRAST\n"
    "MRN: 48213377\n"
    "INDICATION: Right flank pain.\n"
    "FINDINGS:\n"
    "Liver: Know focal hepatic lesion. Normal contour.\n"
    "Kidneys: 9 mm nonobstructing right renal calculus.\n"
    "IMPRESSION:\n"
    "1. 9 mm nonobstructing left renal calculus.\n"
    "Electronically signed by: Jane Q Doe, MD on 12/14/2026 3:41 PM\n"
)

# Helpers every press harness has. FakeStart() starts the fake and waits for it in front; Press() is
# Ctrl+F12 through the real hotkey (sent at SendLevel 1, which the script's own hotkeys hear) and
# returns once the press is handled; Pacs() puts another window in front; Report() is the draft's text.
SUPPORT = r"""
FakeStart() {
    Run('"' FAKE_EXE '" "' FAKE_SCRIPT '" "' FAKE_REPORT '" "' FAKE_LOG '" "' FAKE_OPTIONS '"', , , &pid)
    if !WinWait("PowerScribe 360 ahk_pid " pid, , 20)
        throw Error("the fake PowerScribe did not start")
    WinActivate("PowerScribe 360 ahk_pid " pid)
    if !WinWaitActive("PowerScribe 360 ahk_pid " pid, , 5)
        throw Error("the fake PowerScribe did not come in front")
    Sleep(300)
    OnExit(FakeStop.Bind(pid))
    PrStart()
    return pid
}
FakeStop(pid, *) {
    try ProcessClose(pid)
}
Press(keys := "^{F12}") {
    SendLevel(1)
    SendEvent(keys)
    SendLevel(0)
    Sleep(300)
    while PR_BUSY
        Sleep(50)
    Sleep(300)
}
Pacs() {
    global PACS_GUI := Gui(, "PACS")
    PACS_GUI.Add("Text", "w300 h200", "PACS")
    PACS_GUI.Show("x400 y200")
    WinWaitActive("PACS ahk_class AutoHotkeyGUI", , 3)
}
Report() => StrReplace(StrReplace(ControlGetText("RICHEDIT50W1", "PowerScribe 360"), "`r`n", "`n"), "`r", "`n")
FakeEditor() => ControlGetHwnd("RICHEDIT50W1", "PowerScribe 360")
IssuesShown() => PR_ISSUES.gui && DllCall("IsWindowVisible", "Ptr", PR_ISSUES.gui.Hwnd)
Caret() => SendMessage(0xB0, 0, 0, FakeEditor())  ; EM_GETSEL: start in the low word, end in the high word
"""


def ahk_string(s: str) -> str:
    return '"' + s.replace("`", "``").replace('"', '`"').replace("\n", "`n").replace("\r", "`r") + '"'


def press(body, stub, report=REPORT, options="", settings="", program="Nuance.PowerScribe360.exe"):
    """Runs body (after FakeStart) with Proofreader's settings pointed at stub. Returns (results, signed):
    signed is the text of each report the fake was asked to sign, line breaks as \\n. program names the
    fake's executable: another name makes it some other reporting program, not PowerScribe."""
    with tempfile.TemporaryDirectory(prefix="psp-fake-", ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp)
        exe = tmp / program
        shutil.copy(INTERPRETER, exe)
        report_file, log = tmp / "report.txt", tmp / "fake.log"
        report_file.write_bytes(report.replace("\n", "\r\n").encode("utf-8"))
        before = "\n".join([
            f'global PR_TEST_SETTINGS := Map("ApiBase", "{stub.base}", "ApiKey", "sk-or-test-key", "Hotkey", "^F12"'
            ', "AlsoOnF12", 0, "Paused", 0, "BackgroundFix", 1, "TimeoutSec", 20)',
            settings,
            *(f'global {name} := {ahk_string(windows(value) if isinstance(value, Path) else value)}' for name, value in
              [("FAKE_EXE", exe), ("FAKE_SCRIPT", FAKE), ("FAKE_REPORT", report_file), ("FAKE_LOG", log),
               ("FAKE_OPTIONS", options)]),
        ])
        out = run(harness(SUPPORT + "\nFakeStart()\n" + body + "\nOut(\"done\", 1)\n", before=before))
        lines = log.read_text(encoding="utf-8-sig").splitlines() if log.exists() else []
    signed = [line.split("\t", 1)[1].replace("\\r", "\n") for line in lines if line.startswith("sign\t")]
    return out, signed
