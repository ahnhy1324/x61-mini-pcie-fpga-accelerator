$ErrorActionPreference = 'Stop'
$benchProjectRoot = Split-Path -Parent $PSScriptRoot
$benchCad = Join-Path $benchProjectRoot 'hardware/pcie_interface_bench/pcie_interface_bench'
$benchBuild = Join-Path $benchProjectRoot 'build/bench'
$benchCli = 'C:/Program Files/KiCad/9.0/bin/kicad-cli.exe'
New-Item -ItemType Directory -Force -Path $benchBuild | Out-Null
function Invoke-BenchCad([string[]]$CliArgs) {
    & $benchCli @CliArgs
    if ($LASTEXITCODE -ne 0) { throw "KiCad failed: $CliArgs" }
}
Invoke-BenchCad @('sch','export','netlist','--format','kicadxml','-o',"$benchBuild/net.xml","$benchCad.kicad_sch")
Invoke-BenchCad @('sch','export','svg','-o',"$benchBuild/schematic","$benchCad.kicad_sch")
Invoke-BenchCad @('sch','erc','--severity-all','--exit-code-violations','-o',"$benchBuild/erc.rpt","$benchCad.kicad_sch")
Invoke-BenchCad @('pcb','drc','--severity-all','--all-track-errors','--schematic-parity','--exit-code-violations',
    '-o',"$benchBuild/drc.rpt","$benchCad.kicad_pcb")
& 'C:/Program Files/KiCad/9.0/bin/python.exe' (Join-Path $PSScriptRoot 'check_interface_bench.py')
if ($LASTEXITCODE -ne 0) { throw 'Bench connector/netlist readback failed.' }
Write-Output 'B1 CAD checks passed. As-built channel, load and manufacturing qualification remain open.'
