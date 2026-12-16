"""Seam 1, the check: report text in, Issues out, with OpenRouter stood in for by a local stub that
records exactly what left the computer."""
import json

import pytest

from ahk import harness, run
from stub_openrouter import StubOpenRouter, issue

REPORT = (
    "EXAM: CT ABDOMEN AND PELVIS WITH CONTRAST\n"
    "MRN: 48213377\n"
    "Accession: XRAD20261214001\n"
    "INDICATION: Right flank pain.\n"
    "FINDINGS:\n"
    "Liver: Know focal hepatic lesion. Normal contour.\n"
    "Kidneys: 9 mm nonobstructing right renal calculus.\n"
    "IMPRESSION:\n"
    "1. 9 mm nonobstructing right renal calculus.\n"
    "Electronically signed by: Jane Q Doe, MD on 12/14/2026 3:41 PM\n"
)


def check(stub, report=REPORT, before=""):
    """Runs one check of report against stub; the results are the outcome and each Issue."""
    body = f"""
r := PrCheck({ahk_string(report)})
Out("outcome", r.outcome)
Out("why", r.why)
Out("message", r.message)
for i in r.issues
    Out("issue", i["quote"] . " => " . i["fix"] . " | " . i["category"])
"""
    return run(harness(body, before=f'global PR_TEST_SETTINGS := Map("ApiBase", "{stub.base}", "ApiKey", "sk-or-test-key")\n' + before))


def ahk_string(s: str) -> str:
    return '"' + s.replace("`", "``").replace('"', '`"').replace("\n", "`n") + '"'


def test_the_report_leaves_de_identified_and_its_issue_comes_back():
    with StubOpenRouter() as stub:
        stub.reply(issues=[issue("Know focal hepatic lesion", "No focal hepatic lesion")])
        out = check(stub)
    assert out["outcome"] == "issues"
    assert out["issue*"] == ["Know focal hepatic lesion => No focal hepatic lesion | misheard_word"]
    sent = stub.requests[0]
    assert sent["path"] == "/api/v1/chat/completions"
    assert sent["headers"]["Authorization"] == "Bearer sk-or-test-key"
    text = json.dumps(sent["body"])
    for identifier in ("48213377", "XRAD20261214001", "Jane", "Doe", "12/14/2026"):
        assert identifier not in text
    assert "Know focal hepatic lesion" in text
    body = sent["body"]
    assert body["model"] == "anthropic/claude-opus-5.5"
    assert body["reasoning"] == {"effort": "low", "exclude": True}
    assert body["provider"]["zdr"] is True and body["provider"]["data_collection"] == "deny"
    assert body["response_format"]["type"] == "json_schema"


def test_only_sure_small_fixes_of_words_in_the_report_are_shown():
    report = REPORT.replace("INDICATION:", "TECHNIQUE: Axial images of the left abdomen.\nINDICATION:")
    with StubOpenRouter() as stub:
        stub.reply(issues=[
            issue("Know focal hepatic lesion", "No focal hepatic lesion"),
            issue("Normal contour", "Normal contour.", category="other_transcription"),   # punctuation only
            issue("9 mm nonobstructing", "9 mm obstructing", confidence="medium"),        # not sure
            issue("Spleen is enlarged", "Spleen is normal"),                               # not in the report
            issue("Kidneys: 9 mm nonobstructing right renal calculus.",
                  "Kidneys: there is a small stone in the lower pole of the left kidney."),  # a rewrite
            issue("Axial images", "Axial imaging"),                                        # technique section
            issue("Know focal hepatic lesion", "No focal hepatic lesion"),                 # repeated
        ])
        out = check(stub, report)
    assert out["outcome"] == "issues"
    assert out["issue*"] == ["Know focal hepatic lesion => No focal hepatic lesion | misheard_word"]


def test_left_and_right_in_the_technique_section_are_still_checked():
    report = REPORT.replace("INDICATION:", "TECHNIQUE: Axial images of the left abdomen.\nINDICATION:")
    with StubOpenRouter() as stub:
        stub.reply(issues=[issue("the left abdomen", "the right abdomen", category="laterality")])
        out = check(stub, report)
    assert out["issue*"] == ["the left abdomen => the right abdomen | laterality"]


def test_nothing_found_is_clean():
    with StubOpenRouter() as stub:
        stub.reply(issues=[])
        out = check(stub)
    assert out["outcome"] == "clean"


@pytest.mark.parametrize("status, error, words", [
    (401, "No auth credentials found", "refused the key"),
    (402, "Insufficient credits", "out of credit"),
    (503, "No endpoints found that can handle the requested parameters and routing requirements",
     "No zero-data-retention provider"),
    (429, "Rate limit exceeded", "busy"),
])
def test_an_openrouter_refusal_says_what_to_do(status, error, words):
    with StubOpenRouter() as stub:
        stub.reply(status=status, error=error)
        out = check(stub)
    assert out["outcome"] == "unavailable"
    assert out["why"] == f"http-{status}"
    assert words in out["message"]


def test_an_answer_that_is_not_the_agreed_json_is_unavailable_not_clean():
    with StubOpenRouter() as stub:
        stub.reply(content="I found no problems with this report.")
        out = check(stub)
    assert (out["outcome"], out["why"]) == ("unavailable", "unreadable")


def test_without_a_key_nothing_is_sent():
    with StubOpenRouter() as stub:
        out = check(stub, before='PR_TEST_SETTINGS["ApiKey"] := ""\n')
    assert (out["outcome"], out["why"]) == ("unavailable", "no-key")
    assert stub.requests == []


def test_a_late_answer_is_a_timeout():
    with StubOpenRouter() as stub:
        stub.reply(delay=3, issues=[issue("Know focal hepatic lesion", "No focal hepatic lesion")])
        out = check(stub, before='PR_TEST_SETTINGS["TimeoutSec"] := 1\n')
    assert (out["outcome"], out["why"]) == ("unavailable", "timeout")


def test_identifier_shaped_codes_are_removed_and_clinical_codes_kept():
    codes = {"AB12C3456": True, "QHS-CR-2026-0042": True, "XRAD20261214001": True,
             "AB1234": True, "ABC-12345": True,
             "BIRADS4": False, "T12": False, "COVID19": False, "12X34X56": False, "HER2": False, "CYP2D6": False}
    body = "\n".join(f'Out("{c}", PrRedact("x {c} y"))' for c in codes)
    out = run(harness(body))
    for code, removed in codes.items():
        assert (code not in out[code]) == removed, (code, out[code])


# Each line: identifiers that must not leave (left) and clinical words that must (right).
REDACT = [
    ("Exam: CT HEAD  Patient: Jane Doe  DOB: 04/15/1960", ["Jane", "Doe", "04/15/1960"], ["CT HEAD"]),
    ("Seen with Referring Physician: John Roe in clinic.", ["Roe"], []),
    ("MR. JOHN DOE and MS. A. ROE were seen in follow-up.", ["JOHN", "DOE", "ROE"], ["were seen in follow-up"]),
    ("Per DR JOHN DOE, the study was protocoled.", ["JOHN", "DOE"], ["the study was protocoled"]),
    ("Per dr. Ann Lee and mrs. Kay Fox.", ["Ann", "Lee", "Kay", "Fox"], []),
    ("Per John Smith, PA", ["John", "Smith"], []),
    ("Mail to 123 Main St, Los Angeles, California 90210.", ["Main", "Los Angeles", "California", "90210"], []),
    ("Mail to P.O. Box 4471.", ["4471"], []),
    ("Compared with the prior from May 2024.", ["May 2024"], []),
    ("Results called to the ED physician Jane Smith at 3:15 PM.", ["Jane", "Smith"], ["called to the ED physician"]),
    ("Findings discussed with Jane Smith and John Doe.", ["Jane", "Smith", "John", "Doe"], ["discussed with"]),
    ("XR CHEST, PA AND LATERAL: Chest PA and lateral views. Bosniak 2F cyst. MS plaques.", [],
     ["XR CHEST, PA AND LATERAL", "Chest PA and lateral views", "Bosniak 2F cyst", "MS plaques"]),
    ("MR ANGIOGRAPHY HEAD WITHOUT CONTRAST. MR angiography and MRI brain per MR BRAIN protocol. TR 500 ms TE 20 ms.", [],
     ["MR ANGIOGRAPHY HEAD WITHOUT CONTRAST", "MR angiography and MRI brain", "per MR BRAIN protocol", "TR 500 ms TE 20 ms"]),
]


def test_names_titles_addresses_and_dates_are_removed_and_clinical_words_kept():
    out = run(harness("\n".join(f'Out("r{i}", PrRedact({ahk_string(text)}))' for i, (text, _, _) in enumerate(REDACT))))
    for i, (text, gone, kept) in enumerate(REDACT):
        sent = out[f"r{i}"]
        for word in gone:
            assert word not in sent, (text, sent)
        for words in kept:
            assert words in sent, (text, sent)
