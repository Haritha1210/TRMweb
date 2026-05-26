# TRMS local startup (no Docker required)
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot

Write-Host "Starting TRMS..." -ForegroundColor Cyan

# Refresh PATH for newly installed Python
$env:Path = [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path", "User")

# Backend setup
Set-Location "$root\backend"
if (-not (Test-Path "venv")) {
    Write-Host "Creating Python virtual environment..."
    python -m venv venv
}
& .\venv\Scripts\Activate.ps1
pip install -q -r requirements.txt
if (-not (Test-Path "trms_local.db")) {
    Write-Host "Seeding database..."
    python scripts\seed_data.py
}

# Start backend
Write-Host "Starting API on http://localhost:8000" -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\backend'; .\venv\Scripts\Activate.ps1; uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"

# Frontend setup
Set-Location "$root\frontend"
if (-not (Test-Path "node_modules")) {
    Write-Host "Installing frontend dependencies..."
    npm install
}

# Start frontend
Write-Host "Starting web app on http://localhost:3000" -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\frontend'; npm run dev"

Write-Host ""
Write-Host "TRMS is starting!" -ForegroundColor Cyan
Write-Host "  Web:  http://localhost:3000"
Write-Host "  API:  http://localhost:8000/docs"
Write-Host "  Login: hr@trms.com / Hr@123456"
Write-Host ""
Write-Host "Wait ~30 seconds for servers to boot, then open http://localhost:3000"
