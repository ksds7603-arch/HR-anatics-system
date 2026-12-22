# Fresh Machine Setup Script (Windows) — HR Analytics Employee Performance and Diversity Dashboard
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path

function Find-Python {
    foreach ($cmd in @("python", "python3")) {
        $exe = Get-Command $cmd -ErrorAction SilentlyContinue
        if ($exe -and $exe.Source -notlike "*WindowsApps*") { return $exe.Source }
    }
    if (Get-Command py -ErrorAction SilentlyContinue) {
        $p = (& py -3 -c "import sys; print(sys.executable)" 2>$null)
        if ($p) { return $p.Trim() }
    }
    $localPy = Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python*\python.exe" -ErrorAction SilentlyContinue | Sort-Object FullName -Descending | Select-Object -First 1
    if ($localPy) { return $localPy.FullName }
    throw "Python 3.11-3.13 not found. Install Python from https://www.python.org/downloads/ and retry."
}

if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    throw "Node.js / npm not found. Install Node.js 20+ from https://nodejs.org/ and retry."
}

$PythonExe = Find-Python
Write-Host "Using Python: $PythonExe" -ForegroundColor Cyan

if (-not (Test-Path "$Root\.env")) {
    Copy-Item "$Root\.env.example" "$Root\.env"
    Write-Host "Created .env from .env.example" -ForegroundColor Green
}

Push-Location "$Root\backend"
if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Creating Python virtual environment..." -ForegroundColor Cyan
    & $PythonExe -m venv .venv
}
Write-Host "Installing backend Python dependencies..." -ForegroundColor Cyan
& ".\.venv\Scripts\python.exe" -m pip install --upgrade pip
& ".\.venv\Scripts\pip.exe" install -r requirements.txt

Write-Host "Running database migrations..." -ForegroundColor Cyan
& ".\.venv\Scripts\alembic.exe" upgrade head
Pop-Location

Push-Location "$Root\frontend"
Write-Host "Installing frontend Node.js dependencies..." -ForegroundColor Cyan
npm install
Write-Host "Building React production bundle..." -ForegroundColor Cyan
npm run build
Pop-Location

Write-Host "`nSetup complete! Run .\start_local.ps1 or double-click start_local.bat to launch." -ForegroundColor Green
