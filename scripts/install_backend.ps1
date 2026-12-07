$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$pythonCmd=Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCmd) { throw 'Python absent. Installer Python 3.12+ puis relancer.' }
$version=& python --version 2>&1
Write-Host $version
$venv=Join-Path $root 'backend/.venv'
if (-not (Test-Path $venv)) { & python -m venv $venv; if ($LASTEXITCODE -ne 0) { throw 'Création .venv échouée.' } } else { Write-Host 'Environnement existant conservé.' }
$python=Join-Path $venv 'Scripts/python.exe'
& $python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw 'Mise à niveau pip échouée.' }
& $python -m pip install -e (Join-Path $root 'backend')
if ($LASTEXITCODE -ne 0) { throw 'Installation des dépendances backend échouée.' }
& $python -m pip freeze > (Join-Path $root 'backend/requirements.txt')
$envFile=Join-Path $root 'backend/.env'
if (-not (Test-Path $envFile)) { Copy-Item (Join-Path $root 'backend/.env.example') $envFile; Write-Host 'Fichier backend/.env initialisé : remplacer le secret de base de données avant usage.' } else { Write-Host 'backend/.env existant conservé.' }
$pg='C:\Program Files\PostgreSQL\17\bin\pg_isready.exe'
if (Test-Path $pg) { & $pg -h 127.0.0.1 -p 5432 }
Write-Host 'Installation backend terminée. Appliquer la procédure de base PostgreSQL documentée avant toute fonctionnalité persistante.'
