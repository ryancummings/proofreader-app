# Agent guidance

`Proofreader.ahk` is the product: one self-contained AutoHotkey v2 file that radiologists read and
change with their own AI assistant.

- Keep it one file, with the guide at the top and the prompt at the end, in plain English.
- It must load under AutoHotkey 2.0.11 and 2.0.31:
  - no `cond && Call()` statements;
  - put braces around an `if` whose body is a one-line `try` when an `else` follows;
  - no local variable that shares a name (case-insensitively) with a built-in function.
- Take care with the POWERSCRIBE part and the sign: they keep a fix in the right report and the
  sign from going early. Take care with the de-identification rules: they decide what leaves the
  computer.
- A behavior change adds or adjusts a case at one of the four test seams:
  - `tests/test_check.py`: the check and de-identification;
  - `tests/test_press.py`: the press;
  - `tests/test_fix.py`: the fix;
  - `tests/test_settings.py`: settings.

  Run them with Docker or natively (see CONTRIBUTING.md). Do not test layout, log wording or the
  prompt text.
- Live OpenRouter calls cost money: use the stub, or `tools/subscription_check.py`.
- Reports in tests and tools are synthetic. Never commit `Proofreader.ini`, `Proofreader.log`, keys
  or report text from a workstation.
