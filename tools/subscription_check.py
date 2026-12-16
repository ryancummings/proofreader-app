#!/usr/bin/env python3
"""Proofreads a few synthetic reports with planted errors through Proofreader.ahk's own check (under
Wine, or natively on Windows) against the subscription stand-in (tools/subscription_openrouter.py), and
says which planted errors came back and what else did. No OpenRouter credit is used.

    python3 tools/subscription_check.py [--model anthropic/claude-opus-5.5]
"""
import argparse
import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from ahk import harness, run  # noqa: E402
from fake import ahk_string  # noqa: E402

# (name, report, the words a planted error's quote must contain, or None for a clean report)
CASES = [
    ("misheard", "EXAM: CT ABDOMEN AND PELVIS WITH CONTRAST\nFINDINGS:\nLiver: Know focal hepatic lesion. Normal contour.\n"
     "Gallbladder: Unremarkable.\nKidneys: No hydronephrosis.\nIMPRESSION:\nNo acute abnormality.", "Know"),
    ("side", "EXAM: CT ABDOMEN AND PELVIS WITHOUT CONTRAST\nINDICATION: Right flank pain.\nFINDINGS:\n"
     "Kidneys: 6 mm obstructing calculus at the right ureterovesical junction with moderate right hydronephrosis. "
     "Left kidney unremarkable.\nIMPRESSION:\n1. 6 mm obstructing left ureterovesical junction calculus with moderate hydronephrosis.", "left"),
    ("measurement", "EXAM: CT CHEST WITHOUT CONTRAST\nFINDINGS:\nLungs: 6 mm solid nodule in the right upper lobe. No consolidation.\n"
     "Pleura: No effusion.\nIMPRESSION:\n1. 6 cm solid right upper lobe nodule. Follow-up CT in 6-12 months per Fleischner guidelines.", "6 cm"),
    ("sex", "EXAM: CT PELVIS WITH CONTRAST\nINDICATION: Male, 64, pelvic pain.\nFINDINGS:\nThe prostate is enlarged, 5.2 cm. "
     "The uterus is unremarkable. Bladder is normal.\nIMPRESSION:\n1. Prostatomegaly.", "uterus"),
    ("clean", "EXAM: XR CHEST 2 VIEWS\nINDICATION: Cough.\nFINDINGS:\nThe lungs are clear. No pleural effusion or pneumothorax. "
     "Heart size is normal.\nIMPRESSION:\nNo acute cardiopulmonary abnormality.", None),
]


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="anthropic/claude-opus-5.5")
    args = parser.parse_args()
    port = free_port()
    server = subprocess.Popen([sys.executable, str(ROOT / "tools/subscription_openrouter.py"), "--port", str(port)],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(1)
        body = ""
        for name, report, _ in CASES:
            body += (f'r := PrCheck({ahk_string(report)})\nOut("{name}", r.outcome . " " . r.why . " " . Round(r.ms / 1000, 1) . "s")\n'
                     f'for i in r.issues\n    Out("{name}-issue", i["kind"] . ": " . i["quote"] . " => " . i["fix"])\n')
        before = (f'global PR_TEST_SETTINGS := Map("ApiBase", "http://127.0.0.1:{port}/api/v1", "ApiKey", "subscription",'
                  f' "Model", "{args.model}", "TimeoutSec", 180)')
        out = run(harness(body, before=before), timeout=1200)
    finally:
        server.terminate()
    found = 0
    for name, _, planted in CASES:
        issues = out.get(f"{name}-issue*", [])
        hit = (not issues and out[name].startswith("clean")) if planted is None else any(planted in i.split(" => ")[0] for i in issues)
        found += hit
        print(f"{'OK  ' if hit else 'MISS'} {name}: {out[name]}")
        for i in issues:
            print(f"       {i}")
    print(f"{found}/{len(CASES)} as planted")
    return 0 if found == len(CASES) else 1


if __name__ == "__main__":
    sys.exit(main())
