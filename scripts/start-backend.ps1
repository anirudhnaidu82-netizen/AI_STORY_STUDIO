$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..\backend")
& ".\.venv-py314\Scripts\python.exe" -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
