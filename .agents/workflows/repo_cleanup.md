---
description: Clean up the repository and remove temporary files, caches, and test outputs
---
// turbo-all

1. Remove Python cache directories (`__pycache__`):
`Get-ChildItem -Path . -Include __pycache__ -Recurse -Force | Remove-Item -Recurse -Force`

2. Remove compiled Python files (`*.pyc`):
`Get-ChildItem -Path . -Include *.pyc -Recurse -Force | Remove-Item -Force`

3. Remove the pytest cache directory:
`if (Test-Path .pytest_cache) { Remove-Item -Recurse -Force .pytest_cache }`

4. Remove test PDF outputs or temporary reports:
`Get-ChildItem -Path . -Include *test*.pdf -Recurse -Force | Remove-Item -Force`

5. Run the Antigravity maintenance cleanup script (clears old recordings, scratch, and playground files):
`.\maintenance\cleanup_antigravity.ps1 -Quiet`

6. (Optional) Review and clean up any mock data/stray files leftover in your `tests/data/` or root directory.
