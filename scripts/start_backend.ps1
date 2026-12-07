$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$python=Join-Path $root 'backend/.venv/Scripts/python.exe'
if (-not (Test-Path $python)) { throw 'Python .venv absent. Suivre docs/installation/locale.md.' }
if ($owner=Get-NetTCPConnection -State Listen -LocalPort 8000 -ErrorAction SilentlyContinue) { throw "Port 8000 occupé par PID $($owner[0].OwningProcess); aucun processus arrêté." }
$run=Join-Path $root 'infrastructure/run'; $logs=Join-Path $root 'infrastructure/logs'
New-Item -ItemType Directory -Force -Path $run,$logs | Out-Null
$p=Start-Process $python -ArgumentList @('-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8000') -WorkingDirectory (Join-Path $root 'backend') -RedirectStandardOutput (Join-Path $logs 'backend.out.log') -RedirectStandardError (Join-Path $logs 'backend.err.log') -PassThru -WindowStyle Hidden
$p.Id | Set-Content (Join-Path $run 'backend.pid')
Write-Host "Backend démarré PID $($p.Id), http://127.0.0.1:8000"
