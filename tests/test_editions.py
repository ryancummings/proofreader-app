"""The two editions are one script: the packager changes only the PR_EDITION default."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import package  # noqa: E402

from ahk import SCRIPT  # noqa: E402


def test_the_generic_zip_differs_from_the_script_in_its_edition_line_only():
    script = Path(SCRIPT).read_text(encoding="utf-8")
    generic = package.edition_script(script, "Generic")
    changed = [(a, b) for a, b in zip(script.splitlines(), generic.splitlines()) if a != b]
    assert changed == [('    PR_EDITION := "PowerScribe"', '    PR_EDITION := "Generic"')]
