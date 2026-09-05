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
Invoke-Cad @('sch','export','netlist','--format','kicadxml','-o',(Join-Path $buildRoot 'x61_accel.xml'),(Join-Path $cadRoot 'x61_accel.kicad_sch'))
Invoke-Cad @('sch','erc','-o',(Join-Path $buildRoot 'erc.rpt'),(Join-Path $cadRoot 'x61_accel.kicad_sch'))
Invoke-Cad @('pcb','export','svg','--layers','F.Cu,B.Cu,Edge.Cuts,Dwgs.User','--mode-single','--fit-page-to-board','-o',(Join-Path $buildRoot 'pcb.svg'),(Join-Path $cadRoot 'x61_accel.kicad_pcb'))
Invoke-Cad @('pcb','drc','--severity-all','--schematic-parity','-o',(Join-Path $buildRoot 'drc.rpt'),(Join-Path $cadRoot 'x61_accel.kicad_pcb'))
$symbolReview = Join-Path $buildRoot 'fpga-review.kicad_sym'
if (Test-Path -LiteralPath $symbolReview) { Remove-Item -LiteralPath $symbolReview }
Invoke-Cad @('sym','upgrade','--force','-o',$symbolReview,(Join-Path $cadRoot 'x61_fpga.kicad_sym'))
$cadPython = Join-Path (Split-Path -Parent $KiCadCli) 'python.exe'
& $cadPython (Join-Path $PSScriptRoot 'check_card_geometry.py')
if ($LASTEXITCODE -ne 0) { throw 'Card geometry check failed.' }
& $cadPython (Join-Path $PSScriptRoot 'check_pcb_a2.py')
if ($LASTEXITCODE -ne 0) { throw 'Netlist / PCB consistency check failed.' }
& $cadPython (Join-Path $PSScriptRoot 'check_card_capacitors.py')
if ($LASTEXITCODE -ne 0) { throw 'Capacitor sizing calculation failed.' }
Write-Output 'CAD parse/export/geometry checks complete. Read ERC/DRC reports; this is NOT fabrication sign-off.'
