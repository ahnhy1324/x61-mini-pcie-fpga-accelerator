param(
    [string]$KiCadCli = 'C:\Program Files\KiCad\9.0\bin\kicad-cli.exe',
    [switch]$Baseline
)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$cadRoot = Join-Path $projectRoot 'hardware\x61_accel_a3'
$buildRoot = Join-Path $projectRoot 'build'
if ($Baseline) {
    $cadRoot = Join-Path $projectRoot 'hardware\x61_accel'
} else {
    $buildRoot = Join-Path $buildRoot 'a3-validation'
}
$schematic = Join-Path $cadRoot 'x61_accel.kicad_sch'
$board = Join-Path $cadRoot 'x61_accel.kicad_pcb'
$netlist = Join-Path $buildRoot 'x61_accel.xml'
New-Item -ItemType Directory -Force -Path $buildRoot | Out-Null
function Invoke-Cad([string[]]$CliArgs) {
    & $KiCadCli @CliArgs
    if ($LASTEXITCODE -ne 0) { throw "KiCad command failed ($LASTEXITCODE): $CliArgs" }
}
Invoke-Cad @('version')
if (-not $Baseline) {
    Write-Output "Validating current A3 project at $cadRoot"
    Invoke-Cad @('sch','erc','--severity-all','--exit-code-violations','--format','json','-o',(Join-Path $buildRoot 'erc.json'),$schematic)
    Invoke-Cad @('sch','export','netlist','--format','kicadxml','-o',$netlist,$schematic)
    Invoke-Cad @('pcb','drc','--severity-all','--all-track-errors','--schematic-parity','--exit-code-violations',
        '--format','json','-o',(Join-Path $buildRoot 'drc.json'),$board)
    $cadPython = Join-Path (Split-Path -Parent $KiCadCli) 'python.exe'
    & $cadPython (Join-Path $PSScriptRoot 'check_card_geometry.py') --board $board
    if ($LASTEXITCODE -ne 0) { throw 'Current A3 geometry check failed.' }
    & $cadPython (Join-Path $PSScriptRoot 'check_a3_usb_shell_slots.py') $board --minimum-gap-mm 0.15 --output (Join-Path $buildRoot 'usb-shell-slots.json')
    if ($LASTEXITCODE -ne 0) { throw 'Current A3 USB shell slot clearance check failed.' }
    Write-Output 'Current A3 ERC, DRC, schematic parity, and board geometry checks passed.'
    return
}

Write-Output "Validating historical A3 baseline at $cadRoot"
$board = Join-Path $cadRoot 'x61_accel-manual-review.kicad_pcb'
Invoke-Cad @('sch','export','svg','-o',(Join-Path $buildRoot 'schematic'),$schematic)
Invoke-Cad @('sch','export','netlist','-o',(Join-Path $buildRoot 'x61_accel.net'),$schematic)
Invoke-Cad @('sch','export','netlist','--format','kicadxml','-o',$netlist,$schematic)
Invoke-Cad @('sch','erc','--severity-all','--exit-code-violations','-o',(Join-Path $buildRoot 'erc.rpt'),$schematic)
Invoke-Cad @('pcb','export','svg','--layers','F.Cu,B.Cu,Edge.Cuts,Dwgs.User','--mode-single','--fit-page-to-board','-o',(Join-Path $buildRoot 'pcb.svg'),$board)

# KiCad parity requires the PCB and root schematic to share a basename.
# Stage the current routed PCB with the live hierarchy and its local libraries.
$parityRoot = Join-Path $buildRoot 'validation-card-parity'
New-Item -ItemType Directory -Force -Path $parityRoot | Out-Null
foreach ($filter in @('*.kicad_sch','*.kicad_sym','fp-lib-table','sym-lib-table','x61.pretty')) {
    Get-ChildItem -LiteralPath $cadRoot -Filter $filter | Copy-Item -Destination $parityRoot -Recurse -Force
}
foreach ($suffix in @('kicad_pcb','kicad_pro','kicad_dru')) {
    Copy-Item -LiteralPath (Join-Path $cadRoot "x61_accel-manual-review.$suffix") -Destination (Join-Path $parityRoot "x61_accel.$suffix") -Force
}
Invoke-Cad @('pcb','drc','--severity-all','--all-track-errors','--schematic-parity','--exit-code-violations',
    '-o',(Join-Path $buildRoot 'drc.rpt'),(Join-Path $parityRoot 'x61_accel.kicad_pcb'))
$symbolReview = Join-Path $buildRoot 'fpga-review.kicad_sym'
if (Test-Path -LiteralPath $symbolReview) { Remove-Item -LiteralPath $symbolReview }
Invoke-Cad @('sym','upgrade','--force','-o',$symbolReview,(Join-Path $cadRoot 'x61_fpga.kicad_sym'))
$cadPython = Join-Path (Split-Path -Parent $KiCadCli) 'python.exe'
& $cadPython (Join-Path $PSScriptRoot 'check_card_geometry.py') --board $board
if ($LASTEXITCODE -ne 0) { throw 'Card geometry check failed.' }
& $cadPython (Join-Path $PSScriptRoot 'check_pcb_a2.py') --board $board --netlist $netlist
if ($LASTEXITCODE -ne 0) { throw 'Netlist / PCB consistency check failed.' }
& $cadPython (Join-Path $PSScriptRoot 'check_card_capacitors.py')
if ($LASTEXITCODE -ne 0) { throw 'Capacitor sizing calculation failed.' }
Write-Output 'CAD parse/export/geometry checks complete. Read ERC/DRC reports; this is NOT fabrication sign-off.'
