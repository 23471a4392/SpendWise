# Local verification script for SpendWise (Windows PowerShell)
$ErrorActionPreference = "Stop"

Write-Host "==> 1. Python syntax check..." -ForegroundColor Cyan
.\backend\.venv\Scripts\python.exe -m compileall -q backend

Write-Host "==> 2. Running backend pytest suite..." -ForegroundColor Cyan
.\backend\.venv\Scripts\pytest.exe -v backend\tests

Write-Host "==> 3. Building frontend production bundle..." -ForegroundColor Cyan
npm --prefix frontend run build

Write-Host "==> All SpendWise checks passed!" -ForegroundColor Green
