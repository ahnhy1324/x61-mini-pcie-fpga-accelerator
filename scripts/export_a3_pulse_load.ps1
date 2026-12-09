param(
    [string]$KiCadCli = "kicad-cli",
    [string]$Output = "build/a3-pulse-load"
)

$repo = Split-Path -Parent $PSScriptRoot
$source = Join-Path $repo "hardware/a3_pulse_load"
$stage = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Output)
$cam = Join-Path $stage "CAM"
$checks = Join-Path $stage "Checks"
$preview = Join-Path $stage "Preview"
New-Item -ItemType Directory -Path $cam,$checks,$preview -Force | Out-Null
$sch = Join-Path $source "a3_pulse_load.kicad_sch"
$pcb = Join-Path $source "a3_pulse_load.kicad_pcb"

function Invoke-KiCad {
    & $KiCadCli @args
    if ($LASTEXITCODE -ne 0) {
        throw "KiCad command failed with status $LASTEXITCODE."
    }
}

Invoke-KiCad sch erc --severity-all --exit-code-violations --format json -o (Join-Path $checks "ERC.json") $sch
Invoke-KiCad sch export netlist --format kicadxml -o (Join-Path $checks "Netlist.xml") $sch
Invoke-KiCad sch export bom --exclude-dnp --fields "Reference,Value,Footprint,MPN" -o (Join-Path $checks "BOM.csv") $sch
Invoke-KiCad sch export pdf -o (Join-Path $preview "L1-schematic.pdf") $sch
Invoke-KiCad pcb drc --severity-all --all-track-errors --schematic-parity --exit-code-violations --format json -o (Join-Path $checks "DRC.json") $pcb
Invoke-KiCad pcb export pos --format csv --units mm -o (Join-Path $checks "CPL.csv") $pcb
Invoke-KiCad pcb export gerbers --no-protel-ext --precision 6 --subtract-soldermask --layers "F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,F.Silkscreen,Edge.Cuts" -o "$cam/" $pcb
Invoke-KiCad pcb export drill --format excellon --excellon-units mm --excellon-separate-th -o "$cam/" $pcb
Invoke-KiCad pcb export step --force --subst-models --cut-vias-in-body --user-origin 100x100mm -o (Join-Path $preview "L1-assembly.step") $pcb
Invoke-KiCad pcb render --width 1150 --height 830 --zoom .9 --side top -o (Join-Path $preview "L1-top.png") $pcb
