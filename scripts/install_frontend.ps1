$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$frontendPath=Join-Path $root 'frontend'
$node=Get-Command node -ErrorAction SilentlyContinue
$npm=Get-Command npm.cmd -ErrorAction SilentlyContinue
if (-not $node -or -not $npm) { throw 'Node.js et npm doivent être installés.' }
$nodeVersion=[version]((& node --version).TrimStart('v'))
if ($nodeVersion.Major -lt 20) { throw "Node.js 20+ requis; version détectée $nodeVersion." }
Write-Host "Node.js $nodeVersion; npm $(& npm --version)"
Push-Location $frontendPath
try {
  if (Test-Path 'package-lock.json') { & npm ci --prefix $frontendPath } else { & npm install --prefix $frontendPath }
  if ($LASTEXITCODE -ne 0) { throw 'Installation npm échouée.' }
  if (-not (Test-Path '.env')) { Copy-Item '.env.example' '.env' } else { Write-Host '.env frontend existant conservé.' }
} finally { Pop-Location }
Write-Host 'Installation frontend terminée.'
