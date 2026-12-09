# Windows

The same habits on Windows (Excel keeps it there): `pwsh -File windows\setup.ps1`.

| What | Where it comes from |
|---|---|
| GlazeWM = i3 (`$mod` = Win, h/j/k/l, workspaces 1..0 on the primary monitor, L1/L2 on the left one, R1/R2 on the right one, TV1..0, resize mode; `monitor_watch.py` re-binds them when monitors are plugged in or out) | `glazewm/gen_config.py` (encodes `roles/linux-desktop/files/i3/config`) |
| Zebar bar = i3bar colours, `CPU / RAM / battery / dd.mm.yyyy HH:mm:ss`, plus what the taskbar gave: tray icons (clicks as on the taskbar), volume (wheel / click = mute), Wi-Fi (click = network list), now playing (click = pause), date click = notifications, CPU/RAM click = Task Manager (red above 85%) | `zebar/i3bar` |
| Flow Launcher (Win+S) = rofi `combi-modi: window,run`: open windows first (Enter goes to the window on its workspace instead of starting the app again), then the Start menu and everything in PATH (scoop shims, `~\.local\bin`); typing starts in the English layout (yours comes back on close), a query typed in the wrong layout anyway (`ыгидшеу`) gets a line `sublite` (Enter searches that); `> command` = PowerShell 7, not elevated | `flow-launcher/configure.ps1`, plugin `flow-launcher/plugins/Rofi` |
| Flow Launcher and CopyQ (Win+Shift+V) in the i3bar colours | `flow-launcher/i3bar.xaml`, `copyq/i3bar.ini` |
| AltSnap: Win + left mouse drags a window, Win + right mouse resizes it (i3 `floating_modifier`) | `setup.ps1` (`Hotkeys=5B 5C`) |
| PowerShell 7: starship (fish colours), zoxide, fzf Ctrl+R/T, the fish functions (ga gs gc gl push nah c up down k rf n pa ...) | `powershell/`, `starship.toml` |
| Windows Terminal: Terminator palette, Fira Code | `terminal/scheme.json` |
| vim: `roles/linux-base/files/.vim` + Windows fixes | `vim/_vimrc` |
| Espanso: `:date`, `:time` in any keyboard layout | `espanso/` (work snippets: `match/private.yml`, kept out of git) |
| Projects: `C:\work` = `/work` in Ubuntu (`cdw` in PowerShell and fish) | `powershell/`, `../wsl.yml` |
| WSL2: mirrored localhost | `wslconfig`; Ubuntu itself: `../wsl.yml` |

Look: gaps 20, Windows 11 rounded corners with the system window shadows (i3 had square ones).

Tabs (i3 `layout tabbed`, Win+W): stock GlazeWM has none. `C:\work\glazewm`, branch `tabs` = GlazeWM 3.10.1 + the
accordion layout of glzr-io/glazewm PR #1410 (closed unmerged; the open follow-up is PR #1459), with no padding =
tabs, titles in the Zebar bar (click = that window). `glazewm\tabs-build.ps1` installs it into `~\.glzr\glazewm-tabs` and restarts GlazeWM on it
(`-Stock` = back), putting every window back on its workspace and each workspace's tabs back on; `gen_config.py`
adds Win+W only when that build is installed. It is unsigned: no UIAccess, elevated windows are not tiled. Fixes of
ours on top: stock 3.10.1 leaves the windows of hidden workspaces cloaked (invisible, and skipped by the next GlazeWM)
when it exits; the build uncloaks them on exit, and `glazewm-uncloak.exe <hwnd>...` (built with it) shows windows a
stock GlazeWM left so. Zebar 3.3.1 does not know the build's `tiling_layout_changed` event and re-reads the
workspaces only on events it knows, so the bar kept the old layout until the next focus change; the build also sends
`workspace_updated` on Win+W. The tab strip shows tiled windows only: minimized ones are not tabs. Stock 3.10.1 also
restores a minimized window whose previous state was fullscreen (Win+F, `maximized: false`) into "fullscreen" while
Windows keeps it minimized: invisible, and Win+- skips it; the build restores it. Picking a minimized window in Flow
restores it (the Rofi plugin), which GlazeWM's focus alone does not.

Differences from i3: Win+L is the Windows lock (focus right is also Win+Right), Win+Space switches
the keyboard layout, no i3 `assign`: every window opens on the workspace you are on (tying apps to workspaces made
some of them seem to vanish). Extras not in i3: Win+Shift+V clipboard history (CopyQ); standard Windows dialogs are
left alone (moving them between monitors of different scale cut them off). Win+Alt+E = File Explorer (Win+E is
workspace R1, as in i3). Win+Shift+Enter = terminal in WSL
Ubuntu. Win+` = drop-down terminal (i3 scratchpad style, `glazewm/quake.py`): one floating Windows Terminal window
titled "Quake" at the top of the focused monitor; the key brings it to the current workspace or hides it.
Win+- = minimized windows back (i3 "scratchpad show", `glazewm/unminimize.py`): GlazeWM drops a minimized window
from the layout and there is no taskbar to click, so the key restores the minimized windows of the current
workspace, or, if there are none, brings the minimized windows of other workspaces here.

Win never opens Start: GlazeWM swallows the key of its Win+key bindings, so Windows saw a lone Win press and opened
Start on release (glzr-io/glazewm#1215; always with Win+`). `glazewm/no-start-menu.ahk` (AutoHotkey v2, from
shell:startup) sends a dummy key the moment Win goes down. Start: Ctrl+Esc; apps: Win+S.

## WSL

```
wsl --install -d Ubuntu-24.04        # then create the user librevlad
wsl -u root -- bash -lc "apt-get install -y ansible-core git && git clone <this repo> /home/librevlad/dotfiles && cd /home/librevlad/dotfiles && ansible-playbook -i localhost, -c local wsl.yml -e user=librevlad"
```

`wsl.yml` = role `linux-base` for WSL (no `velociraptor` user, broken fisherman symlinks skipped, fzf/z from packages),
plus `--tags extras`: ranger config, `wsl/tmux.conf` (tmux 3.x version), `~/docs` -> Windows documents.

## Without the taskbar

Settings -> Personalization -> Taskbar -> Taskbar behaviors -> Automatically hide the taskbar. The bar sits at the bottom like i3bar (the hidden taskbar shows up over it only when the mouse touches the very edge). Windows by name: PowerToys Command Palette, Win+Alt+Space. In PowerToys turn FancyZones off (it fights GlazeWM); Text Extractor = Win+Shift+T.

Optional, stronger shadows: Windhawk + mod "Windows Shadows Tuner" (native-shadow-tuner). It hooks dwm.exe, so add
`dwm.exe` to Windhawk -> Settings -> Advanced settings -> More advanced settings (registry:
`HKLM\SOFTWARE\Windhawk\Engine\Settings`, `Include`, pipe-separated). Shadows hardly show on a dark wallpaper.

Windows' own Win+letter shortcuts that the i3 bindings use (otherwise Win+S also opens Start):
`HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced`, `DisabledHotkeys` = `SCTQAEDBVHKF`, then restart Explorer.
