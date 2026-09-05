param([string]$KiCadCli = 'C:\Program Files\KiCad\9.0\bin\kicad-cli.exe')
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$cadRoot = Join-Path $projectRoot 'hardware\x61_accel'
$buildRoot = Join-Path $projectRoot 'build'
New-Item -ItemType Directory -Force -Path $buildRoot | Out-Null
function Invoke-Cad([string[]]$CliArgs) {
    & $KiCadCli @CliArgs
    if ($LASTEXITCODE -ne 0) { throw "KiCad command failed ($LASTEXITCODE): $CliArgs" }
}
Invoke-Cad @('version')
Invoke-Cad @('sch','export','svg','-o',(Join-Path $buildRoot 'schematic'),(Join-Path $cadRoot 'x61_accel.kicad_sch'))
Invoke-Cad @('sch','export','netlist','-o',(Join-Path $buildRoot 'x61_accel.net'),(Join-Path $cadRoot 'x61_accel.kicad_sch'))
Invoke-Cad @('sch','erc','-o',(Join-Path $buildRoot 'erc.rpt'),(Join-Path $cadRoot 'x61_accel.kicad_sch'))
Invoke-Cad @('pcb','export','svg','--layers','Edge.Cuts,Dwgs.User','--mode-single','--fit-page-to-board','-o',(Join-Path $buildRoot 'pcb.svg'),(Join-Path $cadRoot 'x61_accel.kicad_pcb'))
Invoke-Cad @('pcb','drc','-o',(Join-Path $buildRoot 'drc.rpt'),(Join-Path $cadRoot 'x61_accel.kicad_pcb'))
Write-Output 'A0 parse/export checks complete. Read ERC/DRC reports; this is NOT fabrication sign-off.'
