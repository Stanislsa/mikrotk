$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$run=Join-Path $root 'infrastructure/run'
foreach ($name in @('backend','frontend')) {
 $file=Join-Path $run "$name.pid"
 if (-not (Test-Path $file)) { Write-Host "${name}: aucun PID géré."; continue }
 $id=[int](Get-Content -LiteralPath $file -Raw).Trim()
 $proc=Get-Process -Id $id -ErrorAction SilentlyContinue
 if (-not $proc) { Remove-Item -LiteralPath $file; Write-Host "${name}: déjà arrêté."; continue }
 $path=(Get-CimInstance Win32_Process -Filter "ProcessId = $id").ExecutablePath
 if ($name -eq 'backend' -and $path -notlike '*backend\.venv\Scripts\python.exe') { throw "PID $id non reconnu, arrêt annulé." }
 if ($name -eq 'frontend' -and $path -notlike '*node.exe') { throw "PID $id non reconnu, arrêt annulé." }
 Stop-Process -Id $id; Remove-Item -LiteralPath $file; Write-Host "${name} arrêté (PID $id)."
}
