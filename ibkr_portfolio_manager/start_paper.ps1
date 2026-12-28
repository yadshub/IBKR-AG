# Start IBKR Dashboard in Paper Trading Mode
Write-Host "Starting IBKR Dashboard in PAPER TRADING mode (Safe)" -ForegroundColor Green
Write-Host "=====================================================" -ForegroundColor Green
Write-Host "Port: 7497 (TWS Paper Trading)"
Write-Host "Safety: All trades are simulated" -ForegroundColor Green
Write-Host "=====================================================" -ForegroundColor Green

# Set environment variables for paper trading
$env:IBKR_PORT = "7497"
$env:TRADING_MODE = "paper"

# Change to script directory
Set-Location $PSScriptRoot

# Prefer .venv Python if created via setup_uv.ps1
$pythonExe = if (Test-Path ".venv\Scripts\python.exe") { ".venv\Scripts\python.exe" } else { "python" }

# Check if Python is available
try {
    $pythonVersion = & $pythonExe --version 2>&1
    Write-Host "Python executable: $pythonExe ($pythonVersion)" -ForegroundColor Green
} catch {
    Write-Host "ERROR: Python is not installed or not in PATH" -ForegroundColor Red
    Write-Host "Please install Python 3.10+ and try again"
    Read-Host "Press Enter to exit"
    exit 1
}

# Check if the production dashboard file exists
if (-not (Test-Path "production_dashboard.py")) {
    Write-Host "ERROR: production_dashboard.py not found" -ForegroundColor Red
    Write-Host "Make sure you are in the correct directory"
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host ""
Write-Host "=====================================================" -ForegroundColor Green
Write-Host "Starting Production Dashboard..." -ForegroundColor Green
Write-Host "Dashboard URL: http://localhost:5000" -ForegroundColor Cyan
Write-Host "=====================================================" -ForegroundColor Green
Write-Host ""

# Start the production dashboard
try {
    & $pythonExe production_dashboard.py
} catch {
    Write-Host "ERROR: Failed to start dashboard" -ForegroundColor Red
    Write-Host $_.Exception.Message
} finally {
    Read-Host "Press Enter to exit"
}