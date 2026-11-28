"""Keeps GlazeWM workspaces on their i3 outputs: 1..0 on the centre (primary) monitor, L1/L2 on the left one,
R1/R2 on the right one, TV* on a further one. Started by GlazeWM (startup_commands); on start and on every
monitor_added / monitor_removed / monitor_updated it regenerates config.yaml (gen_config.py), reloads it and moves
active workspaces that sit on the wrong monitor. After a real monitor change it also restarts Zebar: on 27.11.2026
the bars stayed in place but went blank after the monitors were plugged in, and only a restart brought them back.
Passes run one at a time and the restart checks that the bars really came up: on 28.11.2026 two passes ran at once
(events kept coming while the first one was busy), both moved the workspaces from the same stale snapshot and both
killed and started Zebar in the same second; Zebar survived without a single bar and workspace 2 ended up on the left
monitor. Exits when GlazeWM exits.
    python monitor_watch.py --once     just do one pass (for testing)
"""
import ctypes
import json
import os
import subprocess
import sys
import threading
import time
from ctypes import wintypes

HERE = os.path.dirname(os.path.abspath(__file__))
G = os.path.expanduser(r"~\scoop\apps\glazewm\current\cli\glazewm.exe")
GEN = os.path.join(HERE, "gen_config.py")
LOG = os.path.join(HERE, "monitor_watch.log")
ZEBAR = os.path.expanduser(r"~\scoop\apps\zebar\current\zebar.exe")
ZEBAR_SETTINGS = os.path.expanduser(r"~\.glzr\zebar\settings.json")
NOWIN = 0x08000000  # CREATE_NO_WINDOW
DETACHED = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP: Zebar outlives this watcher
PASS_LOCK = threading.Lock()  # one relocate + Zebar restart at a time


def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(time.strftime("%d.%m %H:%M:%S ") + msg + "\n")


def run(*args):
    # errors="replace": tasklist/taskkill answer in the console code page (cp866 here, with 0xFF as the thousands
    # separator), and a strict UTF-8 decode left stdout as None (28.11.2026)
    return subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=NOWIN)


def query(kind):
    return json.loads(run(G, "query", kind).stdout)["data"]


def monitor_signature():
    """What matters for workspace placement: the set of monitors and their geometry."""
    try:
        return tuple(sorted((m["x"], m["y"], m["width"], m["height"]) for m in query("monitors")["monitors"]))
    except Exception:
        return None


def focused_workspace():
    try:
        return next((w["name"] for m in query("monitors")["monitors"] for w in m["children"] if w.get("hasFocus")), None)
    except Exception:
        return None


def relocate():
    gen = run(sys.executable, GEN)
    log("gen: " + " | ".join(l for l in gen.stdout.splitlines() if l.startswith("monitors")) + (gen.stderr.strip()[:300]))
    run(G, "command", "wm-reload-config")
    time.sleep(1)
    import yaml
    with open(os.path.join(HERE, "config.yaml"), encoding="utf-8") as f:
        bound = {w["name"]: w.get("bind_to_monitor") for w in yaml.safe_load(f)["workspaces"]}
    monitors = sorted(query("monitors")["monitors"], key=lambda m: (m["x"], m["y"]))
    focused = next((w["name"] for m in monitors for w in m["children"] if w.get("hasFocus")), None)
    moved = []
    for idx, m in enumerate(monitors):
        for w in m["children"]:
            target = bound.get(w["name"])
            if target is None or target == idx or target >= len(monitors):
                continue
            # move-workspace moves the focused workspace. Focus it only if it is not focused already: with
            # toggle_workspace_on_refocus, focusing the focused workspace jumps to the previous one, and that one got
            # moved instead (28.11.2026: "moved 2: 0->1" carried workspace 1 to the right monitor, 2 stayed put)
            if focused_workspace() != w["name"]:
                run(G, "command", "focus", "--workspace", w["name"])
            direction = "right" if target > idx else "left"
            for _ in range(abs(target - idx)):
                run(G, "command", "move-workspace", "--direction", direction)
            moved.append(f"{w['name']}: {idx}->{target}")
    # Give the focus back only if a move took it away: with toggle_workspace_on_refocus (i3 back_and_forth)
    # focusing the workspace that already has the focus jumps to the PREVIOUS one. Monitors that sleep send
    # monitor_updated every ~30 s, and refocusing on each pass flipped the screen between two workspaces
    # (23.11.2026: 2 <-> 6 for an hour while the user was away).
    if focused and focused_workspace() != focused:
        run(G, "command", "focus", "--workspace", focused)
    log("moved: " + (", ".join(moved) or "nothing"))
    if moved:
        wrong = misplaced(bound)
        if wrong:
            log("still misplaced: " + ", ".join(wrong))


def misplaced(bound):
    """Workspaces that still sit on a monitor other than their bound one, as "name: now->want"."""
    try:
        monitors = sorted(query("monitors")["monitors"], key=lambda m: (m["x"], m["y"]))
    except Exception:
        return []
    return [f"{w['name']}: {idx}->{bound[w['name']]}" for idx, m in enumerate(monitors) for w in m["children"]
            if bound.get(w["name"]) is not None and bound[w["name"]] != idx and bound[w["name"]] < len(monitors)]


def zebar_bars():
    """Titles of the visible Zebar widget windows ("Zebar - <pack> / <widget>"), one per widget per monitor."""
    user32 = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(hwnd, _):
        if user32.IsWindowVisible(hwnd):
            n = user32.GetWindowTextLengthW(hwnd)
            if n:
                buf = ctypes.create_unicode_buffer(n + 1)
                user32.GetWindowTextW(hwnd, buf, n + 1)
                if buf.value.startswith("Zebar - "):
                    found.append(buf.value)
        return True

    user32.EnumWindows(each, 0)
    return found


def zebar_alive():
    out = run("tasklist", "/FI", "IMAGENAME eq zebar.exe", "/FO", "CSV", "/NH").stdout or ""
    return '"zebar.exe"' in out.lower()


def start_detached(*args):
    subprocess.Popen([ZEBAR, *args], creationflags=DETACHED, close_fds=True,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def monitors_now():
    """Monitors Windows shows right now (SM_CMONITORS): Zebar's monitorSelection "all" puts a bar on each."""
    return max(1, ctypes.windll.user32.GetSystemMetrics(80))


def zebar_fresh():
    """Kill Zebar, wait until it is really gone, start one instance and wait for a bar on every monitor (counted at
    check time: a monitor may come or go meanwhile). True if they came up."""
    run("taskkill", "/IM", "zebar.exe", "/F")
    for _ in range(40):  # a second zebar.exe only hands its arguments to the running one and exits
        if not zebar_alive():
            break
        time.sleep(0.25)
    start_detached()
    for _ in range(30):
        time.sleep(0.5)
        if len(zebar_bars()) >= monitors_now():
            return True
    return False


def open_startup_widgets():
    """Ask the running Zebar to open the widgets from its settings.json (the bar) once more."""
    try:
        with open(ZEBAR_SETTINGS, encoding="utf-8") as f:
            configs = json.load(f).get("startupConfigs") or []
    except (OSError, ValueError):
        configs = []
    for c in configs:
        if c.get("pack") and c.get("widget") and c.get("preset"):
            start_detached("start-widget-preset", "--pack", c["pack"], "--widget-name", c["widget"], "--preset", c["preset"])


def restart_zebar():
    """Zebar keeps its bar windows after a monitor change but may leave them blank: start it afresh, and make sure
    there is a bar on every monitor afterwards."""
    if not os.path.exists(ZEBAR):
        log("zebar: not found, skipped")
        return
    for attempt in (1, 2):
        if zebar_fresh():
            log(f"zebar: restarted, bars {len(zebar_bars())}/{monitors_now()}" + (" (second try)" if attempt == 2 else ""))
            return
    if not zebar_bars():
        open_startup_widgets()
        time.sleep(5)
    log(f"zebar: restarted, but bars {len(zebar_bars())}/{monitors_now()}")


def main():
    if "--once" in sys.argv:
        relocate()
        return
    time.sleep(3)  # let GlazeWM finish starting
    relocate()
    last_sig = [monitor_signature()]
    sub = subprocess.Popen([G, "sub", "-e", "monitor_added", "monitor_removed", "monitor_updated"],
                           stdout=subprocess.PIPE, text=True, encoding="utf-8", creationflags=NOWIN)
    timer = None

    def pass_():
        # One pass at a time: a timer cannot be cancelled once it has fired, and events keep coming while a pass is
        # busy (monitors settling, our own reload). A pass that waited here compares with the signature the previous
        # pass ACTED ON, so a monitor that came or went during that pass gets its own pass.
        with PASS_LOCK:
            # monitor_updated also fires without any real change (sleeping monitors: every ~30 s, and our own reload,
            # workspace moves and Zebar restart): act only when the set of monitors or their geometry changed
            sig = monitor_signature()
            if sig is not None and sig == last_sig[0]:
                return
            relocate()
            restart_zebar()
            last_sig[0] = sig  # not a fresh read: a change during this pass must stay visible to the next one

    for line in sub.stdout:  # one JSON line per event; several arrive together when a monitor is plugged in
        # No quiet period after a pass: the signature check already makes our own events cheap no-ops, and a quiet
        # period only dropped real changes that came right after a pass (review 28.11.2026)
        if '"eventType":"monitor_' not in line:
            continue
        if timer:
            timer.cancel()
        timer = threading.Timer(2.0, pass_)
        timer.start()
    log("GlazeWM gone, watcher exits")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # never die silently
        log(f"error: {e!r}")
        raise
