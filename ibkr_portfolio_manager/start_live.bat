@echo off
echo =====================================================
echo WARNING: LIVE TRADING MODE - REAL MONEY!
echo =====================================================
echo This will connect to live TWS/Gateway (port 7496)
echo All trades will use REAL MONEY
echo =====================================================

set /p confirm="Type 'I UNDERSTAND' to continue: "
if not "%confirm%"=="I UNDERSTAND" (
    echo Live trading cancelled. Use start_paper.bat instead.
    pause
    exit /b 1
)

echo Starting IBKR Dashboard in LIVE TRADING mode
echo Port: 7496 (TWS Live Trading)
echo Safety: DISABLED - Real money trades enabled

:: Set environment variables for live trading
set IBKR_PORT=7496
set TRADING_MODE=live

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
