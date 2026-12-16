"""Runs AutoHotkey scripts for the tests: under Wine and a private Xvfb on Linux, natively on
Windows. Every captured stream goes to a file, never a pipe (Wine's services can hold a pipe open
after the script ends), and the wineserver is stopped before and after each run.

    from ahk import harness, run
    results = run(harness(BODY))   # {key: value} from the lines the script writes

A harness is a script that sets PR_EMBEDDED (so Proofreader.ahk starts nothing), includes
Proofreader.ahk, and runs BODY, which calls Out(key, value) for each result. A runtime error is
written as ERROR and ends the script, so a broken case fails at once instead of waiting.
"""
import contextlib
import ctypes
import os
import secrets
import shutil
import signal
import subprocess
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "Proofreader.ahk"
NATIVE = os.name == "nt"
# Stock AutoHotkey v2.0.31 (64-bit), the interpreter the zip ships: AUTOHOTKEY_EXE, or
# tools/AutoHotkey64.exe, which tools/get_autohotkey.py downloads and Git ignores.
INTERPRETER = Path(os.environ.get("AUTOHOTKEY_EXE") or ROOT / "tools" / "AutoHotkey64.exe")
PREFIX = os.environ.get("PSP_WINEPREFIX") or str(Path.home() / ".local/share/psp-wine")


class HarnessFailed(AssertionError):
    pass


def windows(path) -> str:
    """path as the script sees it: itself on Windows, on Wine's Z: drive otherwise."""
    return str(path) if NATIVE else "Z:" + str(path).replace("/", "\\")


def harness(body: str, before: str = "") -> str:
    """A test script: before runs ahead of the include (globals the test sets), body after it."""
    return f"""#Requires AutoHotkey v2.0
#Warn All, StdOut
#SingleInstance Off
global PR_EMBEDDED := true
global PR_RESULTS := A_Args[1]
{before}
#Include %A_ScriptDir%\\Proofreader.ahk
OnError(HarnessError)
HarnessError(err, *) {{
    Out("ERROR", err.Message . " | " . err.What . " | line " . err.Line . " | " . err.Extra)
    ExitApp(3)
}}
Out(key, value) {{
    FileAppend(key . "=" . StrReplace(StrReplace(String(value), "`r", "\\r"), "`n", "\\n") . "`n", PR_RESULTS, "UTF-8")
}}
{body}
ExitApp(0)
"""


def run(script: str, timeout: int = 90, env: dict | None = None, folder=None) -> dict:
    """Runs script and returns its results as {key: value} (the last value for a repeated key, and
    every value under key + "*" as a list). Raises HarnessFailed with what AutoHotkey printed when
    the script wrote no results or recorded ERROR. The script includes a copy of Proofreader.ahk in
    folder (a new temporary one by default), so Proofreader.ini and .log are written there."""
    with contextlib.ExitStack() as stack:
        tmp = folder or stack.enter_context(tempfile.TemporaryDirectory(prefix="psp-"))
        shutil.copy(SCRIPT, Path(tmp) / "Proofreader.ahk")
        path = Path(tmp) / "harness.ahk"
        path.write_text(script, encoding="utf-8-sig")
        results = Path(tmp) / "results.txt"
        results.unlink(missing_ok=True)
        done = run_ahk([path, results], timeout=timeout, env=env)
        lines = results.read_text(encoding="utf-8-sig").splitlines() if results.exists() else []
    out: dict = {}
    for line in lines:
        key, _, value = line.partition("=")
        value = value.replace("\\n", "\n").replace("\\r", "\r")
        out[key] = value
        out.setdefault(key + "*", []).append(value)
    if "ERROR" in out or not lines:
        raise HarnessFailed(f"exit={done.returncode} results={out}\nstdout:\n{done.stdout}\nstderr:\n{done.stderr}")
    return out


def run_ahk(args, timeout=90, env=None) -> subprocess.CompletedProcess:
    args = [str(a) for a in args]
    if NATIVE:
        return subprocess.run([str(INTERPRETER), "/ErrorStdOut", *args], timeout=timeout,
                              capture_output=True, text=True, errors="replace")
    env = dict(os.environ, **(env or {}))
    env.update(WINEPREFIX=PREFIX, WINEARCH="win64", WINEDEBUG=env.get("WINEDEBUG", "-all"),
               WINEDLLOVERRIDES="winemenubuilder.exe=d;mshtml=")
    kill = dict(check=False, stderr=subprocess.DEVNULL, env=env)
    subprocess.run(["wineserver", "-k"], **kill)
    with virtual_display() as display:
        try:
            argv = ["wine", windows(INTERPRETER), "/ErrorStdOut", *[windows(a) if Path(a).exists() else a for a in args]]
            return _run_to_files(argv, env=dict(env, **display), timeout=timeout)
        finally:
            subprocess.run(["wineserver", "-k"], **kill)


def _run_to_files(argv, env, timeout):
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        try:
            done = subprocess.run(argv, stdout=out, stderr=err, stdin=subprocess.DEVNULL, env=env, timeout=timeout)
            code = done.returncode
        except subprocess.TimeoutExpired:
            code = "timeout"
        out.seek(0), err.seek(0)
        return subprocess.CompletedProcess(argv, code, out.read().decode("utf-8", "replace"),
                                           err.read().decode("utf-8", "replace"))


def _stop_with_parent():
    ctypes.CDLL(None, use_errno=True).prctl(1, signal.SIGTERM)  # PR_SET_PDEATHSIG


def _display_taken(number) -> bool:
    return any(Path(p).exists() or Path(p).is_symlink() for p in (f"/tmp/.X{number}-lock", f"/tmp/.X11-unix/X{number}"))


@contextlib.contextmanager
def virtual_display(size="1920x1080x24"):
    """A private Xvfb for one run (never :0, never left running)."""
    with tempfile.TemporaryDirectory(prefix="psp-xvfb-") as tmp:
        auth = str(Path(tmp) / "Xauthority")
        Path(auth).touch(mode=0o600)
        cookie = secrets.token_hex(16)
        server = None
        for number in range(150, 250):
            if _display_taken(number):
                continue
            subprocess.run(["xauth", "-q", "-f", auth, "add", f":{number}", ".", cookie], check=True)
            read_fd, write_fd = os.pipe()
            try:
                server = subprocess.Popen(["Xvfb", f":{number}", "-displayfd", str(write_fd), "-screen", "0", size,
                                           "-nolisten", "tcp", "-auth", auth], pass_fds=(write_fd,),
                                          stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                          stderr=subprocess.DEVNULL, preexec_fn=_stop_with_parent)
            finally:
                os.close(write_fd)
            with os.fdopen(read_fd) as ready:
                if ready.readline().strip():
                    break
            server.wait()
            server = None
        if not server:
            raise RuntimeError("no free X display")
        try:
            yield {"DISPLAY": f":{number}", "XAUTHORITY": auth}
        finally:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
