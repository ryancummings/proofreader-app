# Contributing

You can report a problem, suggest a change, or send a change that you made.

## Patient information

Do not put patient information on GitHub. This includes report text, accession numbers, names,
and screenshots of PowerScribe or PACS. If you must show a report, write a made-up report that
shows the same problem.

If you find a way that patient information can leave the computer, do not open a public issue.
Report it privately: open the Security tab of this repository and click Report a vulnerability.

## Report a problem

1. Open an issue on GitHub.
2. Write the version of the program. It is at the bottom of the Proofreader window.
3. Write what you did, what you expected, and what you saw.
4. If the window showed a message, copy the message.

The log file, `Proofreader.log`, can help. It contains times, counts and codes, not report text.
Read the lines before you copy them into an issue.

## Send a change

1. Fork the repository and make your change.
2. Add or change a test for each change in what the program does (see below).
3. Run the tests.
4. Open a pull request. Tell us what changes for the radiologist, and what you tested on a real
   workstation.

GitHub runs the tests for each pull request.

Follow these rules:

- Keep the program in one file, `Proofreader.ahk`, in plain English, with the guide at the top and
  the prompt at the end.
- The file must load in AutoHotkey 2.0.11 and in 2.0.31. Older versions stop on some patterns.
  Do not write `cond && Call()` as a statement. Put braces around an `if` when its body is a
  one-line `try` and an `else` follows. Do not give a local variable the name of a built-in
  function.
- Use only made-up reports in tests and examples.
- Do not commit `Proofreader.ini`, `Proofreader.log`, or a key.
- Be careful with the parts that put a fix in the report, that sign, and that remove identifiers.
  A mistake there can change the wrong report, sign too early, or send patient information.

## Tests

The tests run the real `Proofreader.ahk`. A small local server takes the place of OpenRouter. A test
window takes the place of PowerScribe. No test uses a real key or real credit.

Each test file covers one part:

- `tests/test_check.py`: the check, the removal of identifiers, and the filter.
- `tests/test_press.py`: what Ctrl+F12 does.
- `tests/test_fix.py`: Apply, Apply all and Select.
- `tests/test_copy.py`: copy and paste in other programs, and copied text.
- `tests/test_settings.py`: the Proofreader window, the key and Test.

Do not write tests for the layout, the log text or the prompt text.

### Run the tests with Docker

Docker runs the tests in a container with Wine, a virtual screen and AutoHotkey. This works on
Linux, on Windows, and on a Mac. On a Mac with Apple silicon, the tests run slowly.

```
docker build -t proofreader-tests .
docker run --rm proofreader-tests
```

The first run makes the Wine setup, so it takes a minute longer. If the tests stop with
`wine: socket : Function not implemented`, your Docker blocks a system call that Wine needs. Add
`--security-opt seccomp=unconfined` after `--rm`. GitHub needs this, too.

To run some of the tests, add a name filter:

```
docker run --rm proofreader-tests python3 -m pytest -q -k select
```

### Run the tests on Windows without Docker

You need Python 3.

```
python tools/get_autohotkey.py
python -m pip install pytest
python -m pytest -q
```

`tools/get_autohotkey.py` downloads AutoHotkey 2.0.31 from its GitHub release, makes sure that the
file is correct, and puts it in `tools/`.

### What the tests cannot show

Wine and the test window are not Windows and PowerScribe. The tests show the logic, but they cannot
show all the behavior of window focus, of the clipboard, or of Apply while PowerScribe is behind
PACS. If your change touches these areas, test it on a real workstation with a made-up report, and
write what you saw in the pull request.

## Try a prompt change without OpenRouter credit

If you have a Claude subscription and the Claude Code command line, you can try the prompt on
made-up reports without OpenRouter credit:

```
python3 tools/subscription_check.py
```

It starts `tools/subscription_openrouter.py`, a local server that answers like OpenRouter through
your subscription. Then it checks a few made-up reports that contain planted errors. Use only
made-up reports with it, because it does not use zero data retention.

## Build the zip

```
python3 tools/get_autohotkey.py
python3 tools/package.py   # builds both editions into dist/
```

The zip is in `dist/`. It contains `Proofreader.ahk`, `START HERE.txt`, AutoHotkey renamed to
`Proofreader.exe`, and the AutoHotkey license.
