; A fake PowerScribe for the tests, run by a copy of AutoHotkey named Nuance.PowerScribe360.exe:
;   Nuance.PowerScribe360.exe FakePowerScribe.ahk REPORT_FILE LOG_FILE [OPTIONS]
; A draft report in an editable RichEdit named rtbReport, a larger read-only prior report beside it
; (which must never be chosen), and PowerScribe's speech bar (lblLength and lblPosition in
; toolBarSpeech). Each control answers WM_GETCONTROLNAME with its Windows Forms Name, as
; PowerScribe's do. Each F12 the draft receives is logged as "sign<TAB>the report's text" (line
; breaks as \r). OPTIONS: "dictating" makes the recording length tick every 300 ms; "nonames"
; answers no Name; "showsign" shows "Report signed" under the draft after an F12 (for the demo video).
#Requires AutoHotkey v2.0
#SingleInstance Off
#NoTrayIcon
Persistent()

report := FileRead(A_Args[1], "UTF-8"), logFile := A_Args[2], options := A_Args.Length >= 3 ? A_Args[3] : ""
DllCall("LoadLibrary", "Str", "msftedit.dll")

g := Gui("+Resize", "PowerScribe 360 | Reporting")
g.SetFont("s10", "Arial")
speech := g.Add("Text", "x10 y8 w300 h24")                          ; toolBarSpeech
length := g.Add("Text", "x20 y12 w60 h16 0x0", "0:00")              ; lblLength
position := g.Add("Text", "x90 y12 w60 h16 0x0", "0:00")            ; lblPosition
draft := g.Add("Custom", "ClassRICHEDIT50W x10 y40 w600 h500 +0x1004 +0x200000 +Border")  ; multiline, want return, scroll
prior := g.Add("Custom", "ClassRICHEDIT50W x620 y40 w700 h600 +0x1804 +0x200000 +Border")  ; read-only
signed := g.Add("Text", "x10 y550 w600 h40 Hidden Center 0x200 BackgroundC8E6C9", "")
signed.SetFont("s14 w600 c15803D")
SendMessage(0x0C, 0, StrPtr(report), draft)                         ; WM_SETTEXT
SendMessage(0x0C, 0, StrPtr("PRIOR REPORT (read-only)`r`nNo change."), prior)

global NAMES := Map(draft.Hwnd, "rtbReport", prior.Hwnd, "", speech.Hwnd, "toolBarSpeech"
    , length.Hwnd, "lblLength", position.Hwnd, "lblPosition")
; The labels sit in the speech bar, as in PowerScribe.
DllCall("SetParent", "Ptr", length.Hwnd, "Ptr", speech.Hwnd)
DllCall("SetParent", "Ptr", position.Hwnd, "Ptr", speech.Hwnd)
ControlMove(10, 4, 60, 16, length), ControlMove(80, 4, 60, 16, position)

; A message sent to a control goes straight to its window procedure (OnMessage never sees it), so
; each named control is subclassed to answer WM_GETCONTROLNAME, as Windows Forms does.
global GETNAME := DllCall("RegisterWindowMessage", "Str", "WM_GETCONTROLNAME", "UInt"), ORIGINAL := Map()
if !InStr(options, "nonames")
    for hwnd in NAMES
        ORIGINAL[hwnd] := DllCall(A_PtrSize = 8 ? "SetWindowLongPtrW" : "SetWindowLongW", "Ptr", hwnd, "Int", -4
            , "Ptr", CallbackCreate(NamedProc, "F", 4), "Ptr")  ; GWLP_WNDPROC
OnMessage(0x100, KeyDown)  ; WM_KEYDOWN
if InStr(options, "dictating")
    SetTimer(Tick, 300)

g.Show("x0 y0 w1340 h660")
ControlFocus(draft)
SendMessage(0xB1, 0, 0, draft)  ; caret at the start

NamedProc(hwnd, msg, wParam, lParam) {
    if (msg = GETNAME) {
        StrPut(NAMES[hwnd], lParam, wParam, "UTF-16")
        return StrLen(NAMES[hwnd])
    }
    return DllCall("CallWindowProcW", "Ptr", ORIGINAL[hwnd], "Ptr", hwnd, "UInt", msg, "Ptr", wParam, "Ptr", lParam, "Ptr")
}

KeyDown(wParam, lParam, msg, hwnd) {
    if (wParam = 0x7B && hwnd = draft.Hwnd) {  ; F12
        text := StrReplace(StrReplace(ControlGetText(draft), "`r`n", "\r"), "`r", "\r")
        FileAppend("sign`t" . text . "`n", logFile, "UTF-8")
        if InStr(options, "showsign")
            signed.Text := "✓ Report signed", signed.Visible := true
        return 0
    }
}

Tick() {
    static seconds := 0
    seconds += 1
    length.Text := Format("{}:{:02}", seconds // 60, Mod(seconds, 60))
}
