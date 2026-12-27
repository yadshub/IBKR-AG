---
description: Manage project dependencies using uv (Sync, Add, Remove, Update)
---
// turbo-all

1. **Environment Setup & Sync**:
Run the automated setup script to ensure uv is installed and the virtual environment is synchronized with `pyproject.toml`.
`powershell -ExecutionPolicy Bypass -File .\ibkr_portfolio_manager\setup_uv.ps1`

2. **Add a New Dependency**:
If the user wants to add a package, use the following command (replace `<package>`):
`python -m uv add <package> --project .\ibkr_portfolio_manager\`

3. **Remove a Dependency**:
If the user wants to remove a package:
`python -m uv remove <package> --project .\ibkr_portfolio_manager\`

4. **Update All Dependencies**:
Update all packages to their latest allowed versions according to `pyproject.toml`.
`python -m uv lock --upgrade --project .\ibkr_portfolio_manager\`
`python -m uv sync --project .\ibkr_portfolio_manager\`

5. **List Installed Packages**:
Check the current state of the virtual environment.
`python -m uv pip list`
