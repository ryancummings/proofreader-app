<div align="center">

# Proofreader

**Bring-your-own-API-key AI proofreading for radiology reports.**

An open-source AutoHotkey script that finds dictation errors before you sign.<br>
One version is optimized for PowerScribe 360, and one works with any text-based dictation software on Windows.

[![Version 1.1](https://img.shields.io/badge/version-1.1-0B5CAD)](https://github.com/ryancummings/proofreader-app/releases)
[![Tests](https://img.shields.io/github/actions/workflow/status/ryancummings/proofreader-app/tests.yml?branch=main&label=tests)](https://github.com/ryancummings/proofreader-app/actions/workflows/tests.yml)
![Windows](https://img.shields.io/badge/platform-Windows-0078D6)
[![AutoHotkey v2](https://img.shields.io/badge/AutoHotkey-v2-334455)](https://www.autohotkey.com)
[![Open source](https://img.shields.io/badge/open%20source-one%20.ahk%20file-F2A93B)](Proofreader.ahk)
![Bring your own key](https://img.shields.io/badge/API%20key-bring%20your%20own-5EC47E)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

[Download for PowerScribe 360](https://github.com/ryancummings/proofreader-app/releases/tag/powerscribe-v1.1) ·
[Download for any dictation software](https://github.com/ryancummings/proofreader-app/releases/tag/any-program-v1.0) ·
[Install](#install) ·
[Privacy](#privacy) ·
[Read the source](Proofreader.ahk) ·
[Contribute](CONTRIBUTING.md) ·
[Author](#author)

![Proofreader's window lists dictation errors in a radiology report, each with its fix](docs/feature.png)

</div>

Proofreader is a free, open-source AutoHotkey script for radiologists who dictate reports. The whole
program is one plain-text file, [`Proofreader.ahk`](Proofreader.ahk), under the MIT license. The
download includes the standard AutoHotkey v2 program, so you install nothing else.

A language model reads the report and finds dictation errors: a word that sounds the same, left for
right, a missing "no", a wrong number or unit. A window shows each possible error and its fix.

## Bring your own API key

Proofreader has no account, no subscription and no server of its own. You paste your own
[OpenRouter](https://openrouter.ai) key, and the program sends the report from your computer to the
model that you choose. You pay OpenRouter directly, about 1 to 2 cents a report. You can set a
monthly limit on the key.

## Two versions

There is a version optimized for PowerScribe 360, and a version for any text-based dictation software.

| | Proofreader for PowerScribe 360 | Proofreader for any program |
|---|---|---|
| Works in | PowerScribe 360, optimized for it | Any text-based dictation software |
| You press | Ctrl+F12 instead of F12 | Ctrl+F12 in the report |
| No error found | The report signs | A green message shows |
| A fix | Goes in place of the words, in the report | The report is pasted back with the fixes |
| Template fields and formatting | Kept | Lost: the pasted text is plain |
| Download | [Proofreader for PowerScribe 360](https://github.com/ryancummings/proofreader-app/releases/tag/powerscribe-v1.1) | [Proofreader for any program](https://github.com/ryancummings/proofreader-app/releases/tag/any-program-v1.0) |

## Proofreader for PowerScribe 360

![In PowerScribe, Proofreader finds two dictation errors, puts in the fixes and signs the report](docs/demo.gif)

1. Press Ctrl+F12 in PowerScribe instead of F12.
2. If the model finds no error, the program presses F12, and PowerScribe signs the report.
3. If the model finds a possible error, the report stays open, and a window lists each error.

Apply puts one fix in the report. Select highlights the words, so that you can dictate over them.
Press Ctrl+F12 again to sign. If the report did not change, it signs without a new check.

To proofread without signing, press Ctrl+Shift+F12. The check and the window are the same, but the
program never presses F12. If you then press Ctrl+F12 with the report unchanged, it signs without a
new check.

Apply keeps your template fields. It selects only the words of the fix and replaces them. A fix
inside a field stays inside that field, and Tab still moves from field to field. The rest of the
report and its formatting do not change. A test with PowerScribe's own editor control shows this.

## Proofreader for any program

![In Notepad, Proofreader copies the report, finds two errors and pastes the report back with the fixes](docs/demo-other.gif)

1. Click in the report and press Ctrl+F12. The program copies the report with Ctrl+A and Ctrl+C.
2. A window lists each possible error. Click Use fix on the fixes that you want.
3. Click Replace report. The program pastes the report back with Ctrl+A and Ctrl+V.

The program never signs. After each copy and paste, the program puts your clipboard back. If the
report changed after the check, the program does not replace it. If Ctrl+A does not select the
report, copy the report yourself and click "Check copied text". The program then puts the fixed text
on the clipboard.

## Install

1. Download the zip for your version from the
   [Releases page](https://github.com/ryancummings/proofreader-app/releases), and unzip it.
2. Double-click `Proofreader.exe`.
3. Get a key at [openrouter.ai/keys](https://openrouter.ai/keys). OpenRouter gives one key access to
   many language models. Add a few dollars of credit.
4. Copy the key. In the Proofreader window, click Paste key, then Test.

To use another hotkey, click the Hotkey box in the Proofreader window and press the keys. Use Ctrl,
Alt or Shift with a key, or an F key alone (F1 to F24). The Proofread only box sets the hotkey that
checks without signing.

To start the program with Windows, put a shortcut to `Proofreader.exe` in the `shell:startup`
folder (Win+R, type `shell:startup`, Enter).

## Cost

One check costs about 1 to 2 cents with Claude Opus 5.5, and half as much with Claude Sonnet 5.5.
100 reports cost about $1 to $2. You can also choose any other model on OpenRouter.

## Privacy

Ask your department before you use the program with patient reports.

- Before the report leaves the computer, the program replaces names, dates, record numbers,
  addresses, phone numbers and the signature line with placeholders such as `[NAME]`. These rules
  can miss an identifier.
- OpenRouter must send the report only to providers that keep no copy. If none is available, the
  check fails.
- A personal OpenRouter account has no HIPAA business associate agreement (BAA). Ask your
  department first.
- Windows encrypts your key for your account. The log contains times and counts, not report text.

This program is not a medical device. The model can miss errors. You are responsible for the
reports that you sign.

## Change it

The whole program is one text file, `Proofreader.ahk`, for AutoHotkey v2. A guide to its parts is
at the top, and the instructions to the model are plain text at the end. Open it in Notepad, or give
it to an AI assistant and ask for the change that you want. To report a problem or run the tests,
read [CONTRIBUTING.md](CONTRIBUTING.md).

## Author

I am Ryan Cummings, MD, a radiologist, and I wrote Proofreader. My other work:

- [rcummings.com](https://rcummings.com): highlights of my personal projects
- [rads.icu](https://www.rads.icu): quick radiology references and tools
- [oneradstudio.com](https://oneradstudio.com): nontechnical applications
- [qmk-dictation-hid](https://github.com/ryancummings/qmk-dictation-hid): how to emulate a PowerMic with your own keyboard or macro pad

## License

MIT. Read [LICENSE](LICENSE). `Proofreader.exe` is the unchanged AutoHotkey program, free software
under the GNU GPL v2 ([source](https://github.com/AutoHotkey/AutoHotkey)). PowerScribe is a
trademark of its owners. This project has no connection to them.
