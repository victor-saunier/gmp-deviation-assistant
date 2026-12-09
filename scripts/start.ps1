# Start the review app on Windows: the API in a second PowerShell window, the UI in this one.
#   .\scripts\start.ps1
# Then open http://localhost:5173 . Close both windows (or Ctrl+C) to stop.
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Start-Process powershell -ArgumentList '-NoExit', '-Command',
  "Set-Location '$root'; .\.venv\Scripts\python -m uvicorn backend.api:create_app --factory --port 8000"

Set-Location "$root\frontend"
if (-not (Test-Path node_modules)) { npm install }
npm run dev
