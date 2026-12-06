# Switch between stock GlazeWM (scoop) and the build with tabs (i3 "layout tabbed" = Win+W).
# The build: C:\work\glazewm, branch tabs = v3.10.1 + glzr-io/glazewm PR #1410 (accordion layout, closed unmerged;
#   the open follow-up is PR #1459);
#   cargo build --release -p wm -p wm-cli -p wm-watcher   (rust-toolchain.toml asks for nightly; rustup installs it)
#   pwsh -File windows\glazewm\tabs-build.ps1            -> install it into ~\.glzr\glazewm-tabs and restart GlazeWM on it
#   pwsh -File windows\glazewm\tabs-build.ps1 -Stock     -> back to scoop's GlazeWM
# Restarting GlazeWM gathers the open windows onto the current workspace (GlazeWM forgets where they were).
# The build is unsigned, so it runs without UIAccess: elevated windows (Task Manager, admin consoles) are not tiled.
param([switch]$Stock, [string]$Build = 'C:\work\glazewm\target\release')
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$dst = "$HOME\.glzr\glazewm-tabs"
$stockExe = "$HOME\scoop\apps\glazewm\current\glazewm.exe"
$cli = "$HOME\scoop\apps\glazewm\current\cli\glazewm.exe"     # talks to whichever GlazeWM is running
$pyw = "$HOME\AppData\Local\Programs\Python\Python313\python.exe"

# 1. Stop the running GlazeWM properly (it shows every window it hid), then its watcher.
if (Get-Process glazewm -ErrorAction SilentlyContinue) {
    & $cli command wm-exit 2>$null
    for ($i = 0; $i -lt 20 -and (Get-Process glazewm -ErrorAction SilentlyContinue); $i++) { Start-Sleep -Milliseconds 500 }
    Get-Process glazewm, glazewm-watcher -ErrorAction SilentlyContinue | Stop-Process -Force
}

# 2. Put the build in place (or take it away).
if ($Stock) {
    Remove-Item -LiteralPath $dst -Recurse -Force -ErrorAction SilentlyContinue
    $exe = $stockExe
} else {
    foreach ($f in 'glazewm.exe', 'glazewm-watcher.exe', 'glazewm-cli.exe') {
        if (-not (Test-Path "$Build\$f")) { throw "No $Build\$f - build it first (see the top of this script)." }
    }
    New-Item -ItemType Directory -Force "$dst\cli" | Out-Null
    Copy-Item "$Build\glazewm.exe", "$Build\glazewm-watcher.exe" $dst -Force
    Copy-Item "$Build\glazewm-cli.exe" "$dst\cli\glazewm.exe" -Force
    $exe = "$dst\glazewm.exe"
}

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
