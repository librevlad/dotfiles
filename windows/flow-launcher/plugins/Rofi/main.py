# Flow Launcher plugin = rofi "combi-modi: window,run" (the run half is Flow's Program plugin with the PATH source on).
# Shows the windows GlazeWM manages (title, app, workspace); Enter focuses the window on its workspace,
# restoring it if it is minimized, so an open app is switched to instead of being started again. A query typed in the wrong keyboard layout
# ("ыгидшеу", "сркщьу") also matches, and one extra line offers the same query in the other layout.
# JSON-RPC v1: Flow runs `python main.py '{"method": ..., "parameters": [...]}'` and reads JSON from stdout.
import ctypes
import json
import os
import subprocess
import sys
from ctypes import wintypes

GLAZEWM = os.path.expandvars(r"%USERPROFILE%\scoop\apps\glazewm\current\cli\glazewm.exe")  # the CLI (main exe asks for elevation)
CREATE_NO_WINDOW = 0x08000000
HERE = os.path.dirname(os.path.abspath(__file__))
ICON = os.path.join(HERE, "icon.png")

# The same keys in the US and the Russian / Ukrainian layouts (position by position).
EN = "`qwertyuiop[]asdfghjkl;'zxcvbnm,./~QWERTYUIOP{}ASDFGHJKL:\"ZXCVBNM<>?"
RU = "ёйцукенгшщзхъфывапролджэячсмитьбю.ЁЙЦУКЕНГШЩЗХЪФЫВАПРОЛДЖЭЯЧСМИТЬБЮ,"
UK_EXTRA = {"і": "s", "ї": "]", "є": "'", "ґ": "`", "І": "S", "Ї": "}", "Є": '"', "Ґ": "~"}
TO_EN = {r: e for e, r in zip(EN, RU)}
TO_EN.update(UK_EXTRA)
TO_RU = {e: r for e, r in zip(EN, RU)}


def flip(text):
    """The query re-typed in the other layout: Cyrillic -> Latin, otherwise Latin -> Russian."""
    if any(c in TO_EN and not c.isascii() for c in text):
        return "".join(TO_EN.get(c, c) for c in text)
    return "".join(TO_RU.get(c, c) for c in text)


def score(query, text):
    """0 = no match; substring beats a word start beats letters in order (rofi fuzzy)."""
    q, t = query.lower(), text.lower()
    if not q:
        return 1
    i = t.find(q)
    if i == 0:
        return 100
    if i > 0:
        return 90 if not t[i - 1].isalnum() else 80
    pos = 0
    for ch in q:
        pos = t.find(ch, pos)
        if pos < 0:
            return 0
        pos += 1
    return 40


def exe_path(hwnd):
    """Full path of the window's process, for its icon."""
    try:
        user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(wintypes.HWND(hwnd), ctypes.byref(pid))
        h = kernel32.OpenProcess(0x1000, False, pid.value)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return None
        try:
            buf = ctypes.create_unicode_buffer(1024)
            size = wintypes.DWORD(len(buf))
            if kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
                return buf.value
        finally:
            kernel32.CloseHandle(h)
    except Exception:
        pass
    return None


def glazewm(*args):
    out = subprocess.run([GLAZEWM, *args], capture_output=True, timeout=5, creationflags=CREATE_NO_WINDOW)
    return json.loads(out.stdout.decode("utf-8", "replace"))


def windows():
    """(workspace name, window) for every window GlazeWM manages."""
    found = []

    def walk(node, ws):
        if node.get("type") == "window":
            found.append((ws, node))
        for child in node.get("children", []):
            walk(child, ws)

    for ws in glazewm("query", "workspaces")["data"]["workspaces"]:
        walk(ws, ws.get("displayName") or ws.get("name") or "")
    return found


def query(text):
    text = text.strip()
    other = flip(text) if text else ""
    results = []
    try:
        wins = windows()
    except Exception as e:
        return [{"Title": "GlazeWM не отвечает", "SubTitle": str(e)[:200], "IcoPath": ICON, "Score": 0}]
    for ws, w in wins:
        title = w.get("title") or ""
        proc = w.get("processName") or ""
        hay = f"{title} {proc}"
        s = max(score(text, title), score(text, proc), score(text, hay),
                *(score(other, x) - 5 for x in (title, proc, hay) if other and other != text))
        if text and s <= 0:
            continue
        state = (w.get("state") or {}).get("type") or ""
        results.append({
            "Title": title or proc,
            "SubTitle": f"окно · {proc} · стол {ws}" + (" · свёрнуто" if state == "minimized" else "")
                        + (" · сейчас в фокусе" if w.get("hasFocus") else ""),
            "IcoPath": exe_path(w.get("handle") or 0) or ICON,
            # a real match goes above programs (an open app is switched to, not started again);
            # letters-in-order matches stay below them, so short queries are not flooded with windows
            "Score": 300 + s if s >= 75 and len(text) > 1 else s,
            "JsonRPCAction": {"method": "focus", "parameters": [w["id"], state, w.get("handle") or 0],
                              "dontHideAfterAction": False},
        })
    # "ыгидшеу" -> "sublite": only when the flipped text looks like a word (",kjryjn" from "блокнот" does not),
    # low score: an intended Cyrillic query keeps its own results on top
    if (text and other and other != text and any(not c.isascii() for c in text)
            and all(c.isascii() and (c.isalnum() or c in " -_.") for c in other)):
        results.append({
            "Title": f"{other}",
            "SubTitle": f"«{text}» набрано не в той раскладке — Enter: искать «{other}»",
            "IcoPath": ICON,
            "Score": 10,
            "JsonRPCAction": {"method": "Flow.Launcher.ChangeQuery", "parameters": [other, True],
                              "dontHideAfterAction": True},
        })
    return results


def focus(container_id, state="", hwnd=0):
    """Switch to the window: a minimized one is restored first (GlazeWM's focus alone leaves it minimized)."""
    def run(*args):
        subprocess.run([GLAZEWM, *args], capture_output=True, timeout=5, creationflags=CREATE_NO_WINDOW)

    if state == "minimized":
        run("command", "--id", container_id, "toggle-minimized")
    elif hwnd and ctypes.windll.user32.IsIconic(wintypes.HWND(hwnd)):
        # GlazeWM thinks it is shown while Windows keeps it minimized (stock 3.10.1 does that to a window
        # restored into non-maximized fullscreen): restore it natively
        ctypes.windll.user32.ShowWindow(wintypes.HWND(hwnd), 9)  # SW_RESTORE
    run("command", "focus", "--container-id", container_id)


def main():
    request = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {"method": "query", "parameters": [""]}
    method, params = request.get("method"), request.get("parameters") or []
    if method == "query":
        out = {"result": query(params[0] if params else "")}
    elif method == "focus":
        focus(*params[:3])
        out = {"result": []}
    else:
        out = {"result": []}
    sys.stdout.buffer.write(json.dumps(out, ensure_ascii=True).encode("ascii"))


if __name__ == "__main__":
    main()
