# IBKR Portfolio Dashboard Launcher
Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host "  IBKR Portfolio Dashboard Launcher" -ForegroundColor Cyan
Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "1. Paper Trading (Safe - Simulated trades)" -ForegroundColor Green
Write-Host "2. Live Trading (REAL MONEY - USE WITH CAUTION)" -ForegroundColor Red
Write-Host "3. Exit" -ForegroundColor Yellow
Write-Host ""

$choice = Read-Host "Select mode (1-3)"

switch ($choice) {
    "1" {
        Write-Host "Starting Paper Trading mode..." -ForegroundColor Green
        & "$PSScriptRoot\start_paper.ps1"
    }
    "2" {
        Write-Host "Starting Live Trading mode..." -ForegroundColor Red
        & "$PSScriptRoot\start_live.ps1"
    }
    "3" {
        Write-Host "Goodbye!" -ForegroundColor Yellow
        exit 0
    }
    default {
        Write-Host "Invalid selection. Please run the script again." -ForegroundColor Red
        Read-Host "Press Enter to exit"
        exit 1
    }
}