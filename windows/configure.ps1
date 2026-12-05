[CmdletBinding(SupportsShouldProcess)]
param([switch]$Apply)
$ErrorActionPreference='Stop'
$target=$PROFILE.CurrentUserAllHosts
$src=Join-Path $PSScriptRoot 'profile.ps1'
if(Test-Path -LiteralPath $target){
    Write-Host "Existing profile preserved: $target. Merge manually from $src."
    return
}
Write-Host "Profile: $target"
if($Apply -and $PSCmdlet.ShouldProcess($target,'Create current-user profile')){
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $target) | Out-Null
    [IO.File]::Copy($src,$target,$false)
}
