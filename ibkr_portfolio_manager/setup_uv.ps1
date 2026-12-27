# setup_uv.ps1
# Script to set up the project environment using uv

Write-Host "[INFO] Setting up project with uv..."

# 1. Check if uv is installed
if (!(Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Host "[WARN] uv not found. Checking if available via python -m uv..."
    python -m uv --version
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[INFO] Installing uv via pip..."
        python -m pip install uv
        if ($LASTEXITCODE -ne 0) {
            Write-Host "[ERROR] Failed to install uv. Please install it manually: https://github.com/astral-sh/uv"
            exit 1
        }
    }
}

# 2. Sync dependencies
Write-Host "[INFO] Syncing dependencies..."
# Try 'uv sync' first, then 'python -m uv sync'
if (Get-Command uv -ErrorAction SilentlyContinue) {
    uv sync
} else {
    python -m uv sync
}

if ($LASTEXITCODE -eq 0) {
    Write-Host "[SUCCESS] Setup complete! Virtual environment created in .venv"
    Write-Host ""
    Write-Host "To use the environment:"
    Write-Host "  - Run scripts with: python -m uv run python filename.py"
    Write-Host "  - Activate venv with: .venv\Scripts\activate"
} else {
    Write-Host "[ERROR] uv sync failed."
    exit 1
}
