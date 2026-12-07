$ErrorActionPreference='Continue'
Write-Host 'Vérification de l’environnement MikroTik Manager' -ForegroundColor Cyan
if (Get-Command py -ErrorAction SilentlyContinue) { py -0p } else { Write-Warning 'Python Launcher absent. Installer Python 3.12+.' }
node --version
npm --version
$pg='C:\Program Files\PostgreSQL\17\bin\pg_isready.exe'
if (Test-Path $pg) { & $pg -h 127.0.0.1 -p 5432 } else { Write-Warning 'pg_isready introuvable.' }
Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | Where-Object LocalPort -in 5432,8000,5173 | Select-Object LocalAddress,LocalPort,OwningProcess
