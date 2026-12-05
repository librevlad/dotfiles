# Portable aliases. No package installation or policy changes.
function gs { git status @args }
function gco { git checkout @args }
function gl { git log --oneline --graph --decorate @args }
function mkcd([string]$Path) {
    if ([string]::IsNullOrWhiteSpace($Path)) { throw 'Path is required' }
    New-Item -ItemType Directory -Path $Path -Force | Out-Null
    Set-Location -LiteralPath $Path
}
