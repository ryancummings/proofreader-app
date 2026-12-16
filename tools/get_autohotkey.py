#!/usr/bin/env python3
"""Downloads stock AutoHotkey 2.0.31 from its GitHub release, checks that the download is the
expected file, and puts AutoHotkey64.exe and its licence in tools/. The tests and tools/package.py
use them. Git ignores both files.

    python3 tools/get_autohotkey.py
"""
import hashlib
import io
import sys
import urllib.request
import zipfile
from pathlib import Path

URL = "https://github.com/AutoHotkey/AutoHotkey/releases/download/v2.0.31/AutoHotkey_2.0.31.zip"
ZIP_SHA256 = "ca1a595aca4528755d8d4cd7fed23d497a37bd9a0b6892072612d68dee1bd00a"
EXE_SHA256 = "5073ee85da091653c7c6ce32cacda3a0b4bfb51649823c10015ba0bd71acb73c"
TOOLS = Path(__file__).resolve().parent
EXE = TOOLS / "AutoHotkey64.exe"
LICENSE = TOOLS / "AutoHotkey-license.txt"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main():
    if EXE.is_file() and LICENSE.is_file() and sha256(EXE.read_bytes()) == EXE_SHA256:
        print(f"already there: {EXE}")
        return
    with urllib.request.urlopen(URL, timeout=60) as answer:
        data = answer.read()
    if sha256(data) != ZIP_SHA256:
        sys.exit(f"the download from {URL} is not the expected file; nothing was saved")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        exe = z.read("AutoHotkey64.exe")
        if sha256(exe) != EXE_SHA256:
            sys.exit("AutoHotkey64.exe in the download is not the expected file; nothing was saved")
        EXE.write_bytes(exe)
        LICENSE.write_bytes(z.read("license.txt"))
    print(f"saved {EXE}")


if __name__ == "__main__":
    main()
