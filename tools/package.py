#!/usr/bin/env python3
"""Builds the two editions for colleagues, each a zip of Proofreader.ahk, START HERE.txt, LICENSE.txt,
the stock AutoHotkey v2 interpreter renamed Proofreader.exe (which runs the .ahk of its own name when
double-clicked) and its license:

    dist/Proofreader-for-PowerScribe-VERSION.zip     proofreads in PowerScribe 360, then signs
    dist/Proofreader-for-any-program-VERSION.zip     copy and paste in any program, never signs

The interpreter is stock AutoHotkey 2.0.31, 64-bit: AUTOHOTKEY_EXE, or tools/AutoHotkey64.exe, which
tools/get_autohotkey.py downloads.

    python3 tools/package.py
"""
import os
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INTERPRETER = Path(os.environ.get("AUTOHOTKEY_EXE") or ROOT / "tools" / "AutoHotkey64.exe")
DEFAULT = '    PR_EDITION := "PowerScribe"\n'
EDITIONS = {  # edition: (zip name, START HERE file)
    "PowerScribe": ("Proofreader-for-PowerScribe", "START HERE.txt"),
    "Generic": ("Proofreader-for-any-program", "START HERE (any program).txt"),
}


def edition_script(script: str, edition: str) -> str:
    """The script with its edition set: the one default line changes, nothing else."""
    if script.count(DEFAULT) != 1:
        sys.exit("Proofreader.ahk has no single PR_EDITION default line")
    return script.replace(DEFAULT, f'    PR_EDITION := "{edition}"\n')


def main():
    script = (ROOT / "Proofreader.ahk").read_text(encoding="utf-8")
    version = re.search(r'global PR_VERSION := "([^"]+)"', script)[1]
    if not INTERPRETER.exists():
        sys.exit(f"no AutoHotkey interpreter at {INTERPRETER}: run python3 tools/get_autohotkey.py")
    license_file = ROOT / "tools" / "AutoHotkey-license.txt"
    if not license_file.exists():
        sys.exit(f"no AutoHotkey license at {license_file}: run python3 tools/get_autohotkey.py")
    (ROOT / "dist").mkdir(exist_ok=True)
    for edition, (name, start_here) in EDITIONS.items():
        out = ROOT / "dist" / f"{name}-{version}.zip"
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("Proofreader/Proofreader.ahk", edition_script(script, edition).encode("utf-8"))
            z.write(ROOT / start_here, "Proofreader/START HERE.txt")
            z.write(INTERPRETER, "Proofreader/Proofreader.exe")
            z.write(license_file, "Proofreader/AutoHotkey license.txt")
            z.write(ROOT / "LICENSE", "Proofreader/LICENSE.txt")
        print(out)


if __name__ == "__main__":
    main()
