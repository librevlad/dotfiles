# Flow Launcher (Win+S) set up like the old rofi (combi-modi: window,run; i3bar colours, Fira Code, 5 lines):
#  - typing always starts in the English layout (Flow switches it while open and puts yours back on close);
#    a query typed in the wrong layout anyway ("ыгидшеу") gets a line "sublite" - Enter searches that;
#  - open windows (plugin Rofi, via GlazeWM): Enter goes to the window on its workspace instead of starting the app again;
#  - every program in PATH (scoop shims, ~\.local\bin, npm...) besides the Start menu, like rofi run;
#  - "> command" runs in PowerShell 7, not elevated, the window waits for a key.
# Run on its own (pwsh -File windows\flow-launcher\configure.ps1) or from windows\setup.ps1.
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$ud = "$HOME\scoop\persist\flow-launcher\UserData"
$exe = "$HOME\scoop\apps\flow-launcher\current\Flow.Launcher.exe"
$pyw = "$HOME\AppData\Local\Programs\Python\Python313\pythonw.exe"   # the same Python GlazeWM scripts use
if (-not (Test-Path $pyw)) { $pyw = (Get-Command pythonw -ErrorAction SilentlyContinue).Source }

function Save-Json($path, $obj) {
    New-Item -ItemType Directory -Force (Split-Path $path -Parent) | Out-Null
    [IO.File]::WriteAllText($path, ($obj | ConvertTo-Json -Depth 50), (New-Object Text.UTF8Encoding($false)))
}
function Read-Json($path) { if (Test-Path $path) { Get-Content $path -Raw -Encoding UTF8 | ConvertFrom-Json } else { [pscustomobject]@{} } }
function Set-Props($obj, [hashtable]$values) { foreach ($k in $values.Keys) { $obj | Add-Member -NotePropertyName $k -NotePropertyValue $values[$k] -Force } }

$fs = "$ud\Settings\Settings.json"
if (-not (Test-Path $fs) -and (Test-Path $exe)) {        # first run: let Flow write its defaults, then edit them
    Start-Process $exe; Start-Sleep -Seconds 8
}
# Flow rewrites its settings on exit, so it is closed first and started again at the end
$wasRunning = [bool](Get-Process Flow.Launcher -ErrorAction SilentlyContinue)
Get-Process Flow.Launcher -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 1

New-Item -ItemType Directory -Force "$ud\Themes", "$ud\Plugins" | Out-Null
Copy-Item -LiteralPath "$here\i3bar.xaml" -Destination "$ud\Themes\i3bar.xaml" -Force
Remove-Item -LiteralPath "$ud\Plugins\Rofi" -Recurse -Force -ErrorAction SilentlyContinue
Copy-Item -LiteralPath "$here\plugins\Rofi" -Destination "$ud\Plugins\Rofi" -Recurse -Force

if (Test-Path $fs) {
    $j = Read-Json $fs
    Set-Props $j @{ Theme = 'i3bar'; ColorScheme = 'Dark'; MaxResultsToShow = 5     # rofi.lines: 5
                    QueryBoxFont = 'FiraCode Nerd Font'; ResultFont = 'FiraCode Nerd Font'; ResultSubFont = 'FiraCode Nerd Font'
                    AlwaysStartEn = $true }                                          # English layout while typing
    if ($pyw) { Set-Props $j.PluginSettings @{ PythonExecutablePath = $pyw } }       # for the Rofi plugin
    Save-Json $fs $j
}

$pp = "$ud\Settings\Plugins\Flow.Launcher.Plugin.Program\Settings.json"
$p = Read-Json $pp; Set-Props $p @{ EnablePathSource = $true }; Save-Json $pp $p    # rofi run: everything in PATH

$sp = "$ud\Settings\Plugins\Flow.Launcher.Plugin.Shell\Settings.json"
$s = Read-Json $sp
Set-Props $s @{ Shell = 3; RunAsAdministrator = $false; CloseShellAfterPress = $true; LeaveShellOpen = $false }  # 3 = pwsh
Save-Json $sp $s

if ($wasRunning -and (Test-Path $exe)) { Start-Process $exe }
Write-Host 'Flow Launcher: rofi-like settings applied.'
