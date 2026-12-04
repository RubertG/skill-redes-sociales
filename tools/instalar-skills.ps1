# Instala las skills de este repo en Claude Code creando enlaces (junctions)
# en %USERPROFILE%\.claude\skills. Es idempotente y no pisa nada existente.
# Uso (PowerShell, desde cualquier carpeta):
#   powershell -ExecutionPolicy Bypass -File .\tools\instalar-skills.ps1
$ErrorActionPreference = "Stop"

$repo = Split-Path -Parent $PSScriptRoot
$src  = Join-Path $repo "skills"
$dst  = Join-Path $env:USERPROFILE ".claude\skills"

if (-not (Test-Path $src)) { throw "No encuentro la carpeta de skills: $src" }
if (-not (Test-Path $dst)) { New-Item -ItemType Directory -Path $dst | Out-Null }

$creados = @(); $yaEstaban = @(); $omitidos = @()
foreach ($d in Get-ChildItem $src -Directory) {
  if (-not (Test-Path (Join-Path $d.FullName "SKILL.md"))) { continue }
  $enlace = Join-Path $dst $d.Name
  $actual = Get-Item $enlace -Force -ErrorAction SilentlyContinue
  if ($null -eq $actual) {
    New-Item -ItemType Junction -Path $enlace -Target $d.FullName | Out-Null
    $creados += $d.Name
  } elseif ($actual.LinkType -eq "Junction" -and ($actual.Target -contains $d.FullName)) {
    $yaEstaban += $d.Name
  } else {
    $omitidos += $d.Name
  }
}

Write-Host ""
Write-Host "Creados:    $($creados.Count)  $($creados -join ', ')"
Write-Host "Ya estaban: $($yaEstaban.Count)"
if ($omitidos.Count -gt 0) {
  Write-Host "Omitidos (ya existe algo con ese nombre que no es el enlace de este repo): $($omitidos -join ', ')" -ForegroundColor Yellow
}
Write-Host ""
Get-ChildItem $dst -Force | Where-Object { $_.LinkType -eq "Junction" -and ($_.Target -like "$src*") } |
  Select-Object Name, Target | Format-Table -AutoSize
Write-Host "Cierra Claude Code y abre una sesion nueva: las skills se leen al arrancar."
