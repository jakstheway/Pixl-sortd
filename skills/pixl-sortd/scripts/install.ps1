# Pixl-Sortd installer for Windows PowerShell.
#   powershell -ExecutionPolicy Bypass -File skills\pixl-sortd\scripts\install.ps1 [-Full]
param([switch]$Full)
$ErrorActionPreference = "Stop"
$Skill = Split-Path -Parent $PSScriptRoot
$Engine = Join-Path $Skill "remotion"
Write-Host "`nPixl-Sortd setup`n" -ForegroundColor Green
$py = (Get-Command python -ErrorAction SilentlyContinue) ?? (Get-Command py -ErrorAction SilentlyContinue)
if (-not $py) { Write-Host "Python 3.9+ not found: https://www.python.org/downloads/" -ForegroundColor Red; exit 1 }
& $py.Source -m pip install --user --quiet -r (Join-Path $Skill "requirements.txt")
if ($Full) { & $py.Source -m pip install --user --quiet -r (Join-Path $Skill "requirements-extras.txt") }
if (Get-Command node -ErrorAction SilentlyContinue) {
  Push-Location $Engine; npm install --no-audit --no-fund --loglevel=error; Pop-Location
  Write-Host "Remotion engine installed." -ForegroundColor Green
} else {
  Write-Host "Node.js 18+ not found: https://nodejs.org (analysis will fall back to system ffmpeg)" -ForegroundColor Red
}
New-Item -ItemType File -Force -Path (Join-Path $Skill ".pixl-ready") | Out-Null
Write-Host "`nReady. Tell your AI agent: 'Sort this footage: <link or folder>'`n" -ForegroundColor Green
