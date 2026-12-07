$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$npm=Get-Command npm.cmd -ErrorAction SilentlyContinue
if (-not $npm) { throw 'npm.cmd introuvable.' }
if ($owner=Get-NetTCPConnection -State Listen -LocalPort 5173 -ErrorAction SilentlyContinue) { throw "Port 5173 occupé par PID $($owner[0].OwningProcess); aucun processus arrêté." }
$run=Join-Path $root 'infrastructure/run'; $logs=Join-Path $root 'infrastructure/logs'
New-Item -ItemType Directory -Force -Path $run,$logs | Out-Null
$p=Start-Process $npm.Source -ArgumentList @('run','dev') -WorkingDirectory (Join-Path $root 'frontend') -RedirectStandardOutput (Join-Path $logs 'frontend.out.log') -RedirectStandardError (Join-Path $logs 'frontend.err.log') -PassThru -WindowStyle Hidden
$p.Id | Set-Content (Join-Path $run 'frontend.pid')
Write-Host "Frontend démarré PID $($p.Id), http://127.0.0.1:5173"
