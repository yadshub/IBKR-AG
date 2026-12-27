@echo off
echo Starting IBKR Dashboard in PAPER TRADING mode (Safe)
echo =====================================================
echo Port: 7497 (TWS Paper Trading)
echo Safety: All trades are simulated
echo =====================================================

:: Set environment variables for paper trading
set IBKR_PORT=7497
set TRADING_MODE=paper

:: Change to the correct directory
cd /d "%~dp0"

:: Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ and try again
    pause
    exit /b 1
)

:: Check if the production dashboard file exists
if not exist "production_dashboard.py" (
    echo ERROR: production_dashboard.py not found
    echo Make sure you are in the correct directory
    pause
    exit /b 1
)

echo.
echo =====================================================
echo Starting Production Dashboard...
echo Dashboard URL: http://localhost:5000
echo =====================================================
echo.

:: Start the production dashboard
python production_dashboard.py

pause
