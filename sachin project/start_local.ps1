# Local Startup Script — HR Analytics Employee Performance and Diversity Dashboard
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "1. Building React frontend..." -ForegroundColor Cyan
Push-Location "$Root\frontend"
npm run build
Pop-Location

Write-Host "2. Running local database migrations..." -ForegroundColor Cyan
Push-Location "$Root\backend"
& ".\.venv\Scripts\alembic.exe" upgrade head

Write-Host "Local DB: $Root\backend\hr_analytics_local.db" -ForegroundColor Yellow
Write-Host "Local File Storage: $Root\backend\storage" -ForegroundColor Yellow
Write-Host "Sample Excel File: $Root\sample_data\sample_daily_tasks.xlsx" -ForegroundColor Yellow
Write-Host "3. Starting local server at http://127.0.0.1:8000 ..." -ForegroundColor Green
Start-Job -ScriptBlock { Start-Sleep -Seconds 2; Start-Process "http://127.0.0.1:8000" } | Out-Null
& ".\.venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
Pop-Location
