# Start IBKR Dashboard in Live Trading Mode
Write-Host "=====================================================" -ForegroundColor Red
Write-Host "WARNING: LIVE TRADING MODE - REAL MONEY!" -ForegroundColor Red
Write-Host "=====================================================" -ForegroundColor Red
Write-Host "This will connect to live TWS/Gateway (port 7496)"
Write-Host "All trades will use REAL MONEY" -ForegroundColor Red
Write-Host "=====================================================" -ForegroundColor Red
Write-Host ""

$confirm = Read-Host "Type 'I UNDERSTAND' to continue"
if ($confirm -ne "I UNDERSTAND") {
    Write-Host "Live trading cancelled. Use start_paper.ps1 instead." -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host "Starting IBKR Dashboard in LIVE TRADING mode" -ForegroundColor Green
Write-Host "Port: 7496 (TWS Live Trading)"
Write-Host "Safety: DISABLED - Real money trades enabled" -ForegroundColor Red

# Set environment variables for live trading
$env:IBKR_PORT = "7496"
$env:TRADING_MODE = "live"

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