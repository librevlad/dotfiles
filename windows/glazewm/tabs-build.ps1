# Switch between stock GlazeWM (scoop) and the build with tabs (i3 "layout tabbed" = Win+W).
# The build: C:\work\glazewm, branch tabs = v3.10.1 + glzr-io/glazewm PR #1410 (accordion layout, closed unmerged;
#   the open follow-up is PR #1459);
#   plus fixes of ours on top: GlazeWM uncloaks windows on exit; glazewm-uncloak.exe (wm-watcher package); Win+W also
#   sends workspace_updated, so Zebar 3.3.1 (which does not know tiling_layout_changed) redraws the tab strip at once;
#   a minimized window restored into non-maximized fullscreen is un-minimized (stock leaves it minimized, invisible);
#   cargo build --release -p wm -p wm-cli -p wm-watcher   (rust-toolchain.toml asks for nightly; rustup installs it)
#   pwsh -File windows\glazewm\tabs-build.ps1            -> install it into ~\.glzr\glazewm-tabs and restart GlazeWM on it
#   pwsh -File windows\glazewm\tabs-build.ps1 -Stock     -> back to scoop's GlazeWM
# Restarting GlazeWM gathers the open windows onto the current workspace (GlazeWM forgets where they were);
# this script notes where each window was and moves it back, with each workspace's tabs (Win+W) on or off
# (splits inside a workspace are not kept).
# The build is unsigned, so it runs without UIAccess: elevated windows (Task Manager, admin consoles) are not tiled.
param([switch]$Stock, [string]$Build = 'C:\work\glazewm\target\release')
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$dst = "$HOME\.glzr\glazewm-tabs"
$stockExe = "$HOME\scoop\apps\glazewm\current\glazewm.exe"
# Either CLI talks to whichever GlazeWM is running, but the stock one re-serializes replies with its own types and
# drops `tilingLayout`, so the build's CLI goes first.
function Get-Cli { @("$dst\cli\glazewm.exe", "$HOME\scoop\apps\glazewm\current\cli\glazewm.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1 }
$cli = Get-Cli
$pyw = "$HOME\AppData\Local\Programs\Python\Python313\python.exe"

# Which workspace each window is on (by window handle: GlazeWM's container ids change on restart), and the focused one.
function Get-Windows($node, $ws) {
    foreach ($c in $node.children) {
        if ($c.type -eq 'window') { [pscustomobject]@{ Ws = $ws; Handle = [string]$c.handle; Id = $c.id } } else { Get-Windows $c $ws }
    }
}
function Get-Layout {
    try { $r = & $cli query workspaces 2>$null | ConvertFrom-Json } catch { return }
    if (-not $r.success) { return }
    $wss = @{}; foreach ($w in $r.data.workspaces) { $wss[$w.name] = [pscustomobject]@{ Id = $w.id; Layout = $w.tilingLayout } }
    @{ Focused = ($r.data.workspaces | Where-Object hasFocus | Select-Object -First 1).name
       Windows = @($r.data.workspaces | ForEach-Object { Get-Windows $_ $_.name })
       Workspaces = $wss }      # Layout: tiles / accordion (Win+W) in the tabs build, empty in stock GlazeWM
}

# The window manager itself, not `glazewm.exe` CLI clients such as monitor_watch.py's `sub`.
function Get-Wm { Get-CimInstance Win32_Process -Filter "Name = 'glazewm.exe'" | Where-Object ExecutablePath -notlike '*\cli\*' }

# 1. Stop the running GlazeWM, then its watcher.
$before = $null
if (Get-Wm) {
    $before = Get-Layout
    & $cli command wm-exit 2>$null | Out-Null
    for ($i = 0; $i -lt 20 -and (Get-Wm); $i++) { Start-Sleep -Milliseconds 500 }
    Get-Wm | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    Get-Process glazewm-watcher -ErrorAction SilentlyContinue | Stop-Process -Force
    # GlazeWM 3.10.1 hides the windows of the other workspaces by cloaking them and on exit does not uncloak them:
    # they would stay invisible and the next GlazeWM would skip them. glazewm-uncloak (built with the tabs build;
    # the build itself uncloaks on exit) shows them again.
    $uncloak = @("$Build\glazewm-uncloak.exe", "$dst\glazewm-uncloak.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
    if ($before -and $before.Windows.Count) {
        if ($uncloak) { Start-Process $uncloak -ArgumentList $before.Windows.Handle -Wait }
        else { Write-Warning 'No glazewm-uncloak.exe: windows of hidden workspaces may stay invisible.' }
    }
}

# 2. Put the build in place (or take it away).
if ($Stock) {
    Remove-Item -LiteralPath $dst -Recurse -Force -ErrorAction SilentlyContinue
    $exe = $stockExe
} else {
    foreach ($f in 'glazewm.exe', 'glazewm-watcher.exe', 'glazewm-uncloak.exe', 'glazewm-cli.exe') {
        if (-not (Test-Path "$Build\$f")) { throw "No $Build\$f - build it first (see the top of this script)." }
    }
    New-Item -ItemType Directory -Force "$dst\cli" | Out-Null
    Copy-Item "$Build\glazewm.exe", "$Build\glazewm-watcher.exe", "$Build\glazewm-uncloak.exe" $dst -Force
    Copy-Item "$Build\glazewm-cli.exe" "$dst\cli\glazewm.exe" -Force
    $exe = "$dst\glazewm.exe"
}
$cli = Get-Cli

# 3. Config: gen_config.py writes the tab keys only when ~\.glzr\glazewm-tabs\glazewm.exe exists;
#    the bar with the tab strip comes along (GlazeWM restarts Zebar on start).
Copy-Item "$here\gen_config.py" "$HOME\.glzr\glazewm\gen_config.py" -Force
New-Item -ItemType Directory -Force "$HOME\.glzr\zebar\i3bar" | Out-Null
Copy-Item "$here\..\zebar\i3bar\*" "$HOME\.glzr\zebar\i3bar\" -Recurse -Force
& $pyw "$HOME\.glzr\glazewm\gen_config.py"
if ($LASTEXITCODE) { throw 'gen_config.py failed' }

# 4. Start with Windows, then now.
$ws = New-Object -ComObject WScript.Shell
$lnk = $ws.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Startup')) 'GlazeWM.lnk'))
$lnk.TargetPath = $exe; $lnk.WorkingDirectory = Split-Path $exe -Parent; $lnk.Save()
Start-Process $exe -WorkingDirectory (Split-Path $exe -Parent)
Write-Host "GlazeWM: $exe"

# 5. Windows back to their workspaces, focus back where it was.
if ($before -and $before.Windows.Count) {
    $after = $null; $count = -1
    for ($i = 0; $i -lt 30; $i++) {              # until GlazeWM answers and has taken up every window (up to 15 s)
        Start-Sleep -Milliseconds 500
        $l = Get-Layout
        if ($l -and $l.Windows.Count -gt 0 -and $l.Windows.Count -eq $count) { $after = $l; break }
        if ($l) { $count = $l.Windows.Count }
    }
    if ($after) {
        $now = @{}; foreach ($w in $after.Windows) { $now[$w.Handle] = $w }
        $moved = 0
        foreach ($w in $before.Windows) {
            $n = $now[$w.Handle]
            if ($n -and $n.Ws -ne $w.Ws) { & $cli command --id $n.Id move --workspace $w.Ws | Out-Null; $moved++ }
        }
        # Tabs (Win+W) of each workspace back on, when both GlazeWMs know layouts (nested splits are not kept).
        $wsNow = (Get-Layout).Workspaces
        foreach ($name in $before.Workspaces.Keys) {
            $was = $before.Workspaces[$name].Layout; $t = $wsNow[$name]
            if ($was -and $t -and $t.Layout -and $t.Layout -ne $was) { & $cli command --id $t.Id set-tiling-layout $was | Out-Null }
        }
        # toggle_workspace_on_refocus: focusing the workspace you are on would jump away, so only when it differs
        $cur = (Get-Layout).Focused
        if ($before.Focused -and $cur -ne $before.Focused) { & $cli command focus --workspace $before.Focused | Out-Null }
        Write-Host "Windows put back on their workspaces: $moved of $($before.Windows.Count)"
    } else { Write-Warning 'GlazeWM did not answer: windows stay where it put them.' }
}
