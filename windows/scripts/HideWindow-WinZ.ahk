#Requires AutoHotkey v2.0
#SingleInstance Force
DetectHiddenWindows true

; ============================================================
;  Hide / show the active window by hotkey  ("boss key")
;
;  Win+Z        empty stack  -> hide the active window
;               something hidden -> restore the last hidden one
;  Win+Shift+Z  always hide the active window (lets you stack several)
;  Win+Ctrl+Z   restore ALL hidden windows at once
;
;  28.11.2026: moved from Win+T to Win+Z at the owner's request (Win+T was
;  the GlazeWM lock binding, now removed; Win+Shift+R is GlazeWM's resize
;  mode, so "restore all" is Win+Ctrl+Z). Started from shell:startup
;  (HideWindow-WinZ.lnk).
;
;  A window hidden this way disappears from the screen, the
;  taskbar and Alt+Tab. The script remembers every window it
;  hid and restores them all when it exits, so nothing is ever
;  left hidden and unreachable. The tray icon menu also has
;  "Restore all hidden windows".
; ============================================================

hidden := []                 ; LIFO stack of hidden window handles (HWND)

A_TrayMenu.Add("Restore all hidden windows", (*) => RestoreAll())
A_TrayMenu.Add()
A_IconTip := "Win+Z: hide / show active window"

#z:: {
    global hidden
    if (hidden.Length > 0)
        RestoreLast()
    else
        HideActive()
}

#+z:: HideActive()
#^z:: RestoreAll()

HideActive() {
    global hidden
    hwnd := WinExist("A")
    if !hwnd {
        Flash("No active window")
        return
    }
    cls := ""
    try cls := WinGetClass("ahk_id " hwnd)
    if (cls = "" || cls = "Shell_TrayWnd" || cls = "Shell_SecondaryTrayWnd" || cls = "Progman" || cls = "WorkerW") {
        Flash("Won't hide the desktop or taskbar")
        return
    }
    try {
        WinHide("ahk_id " hwnd)
    } catch {
        Flash("Can't hide this window (try running the script as admin)")
        return
    }
    hidden.Push(hwnd)
    Flash("Hidden (" hidden.Length " now hidden)")
}

RestoreLast() {
    global hidden
    while (hidden.Length > 0) {
        hwnd := hidden.Pop()
        if WinExist("ahk_id " hwnd) {
            WinShow("ahk_id " hwnd)
            try WinActivate("ahk_id " hwnd)
            Flash("Restored (" hidden.Length " still hidden)")
            return
        }
    }
    Flash("Nothing left to restore")
}

RestoreAll() {
    global hidden
    n := 0
    for hwnd in hidden {
        if WinExist("ahk_id " hwnd) {
            try {
                WinShow("ahk_id " hwnd)
                n += 1
            }
        }
    }
    hidden := []
    Flash("Restored all (" n ")")
}

Flash(msg) {
    ToolTip(msg)
    SetTimer(() => ToolTip(), -1000)
}

; ---- Safety net: restore everything if the script is reloaded or closed ----
OnExit((*) => RestoreAllSilent())
RestoreAllSilent() {
    global hidden
    for hwnd in hidden {
        if WinExist("ahk_id " hwnd)
            try WinShow("ahk_id " hwnd)
    }
}
