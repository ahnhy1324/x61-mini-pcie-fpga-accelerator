param([string]$Python = '')
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
if (-not $Python) { $Python = Join-Path $projectRoot 'build\venv\Scripts\python.exe' }
if (-not (Test-Path -LiteralPath $Python)) { throw 'Create a Python venv and install fpga/requirements.txt first.' }
Push-Location $projectRoot
try {
    & $Python -m pytest fpga/tests -q --junitxml=build/fpga/tests.xml
    if ($LASTEXITCODE -ne 0) { throw 'FPGA simulation failed.' }
    & $Python -m fpga.build
    if ($LASTEXITCODE -ne 0) { throw 'RTL export failed.' }
    $yosys = Join-Path (Split-Path -Parent $Python) 'yowasp-yosys.exe'
    & $yosys -Q -l build/fpga/synthesis.log -p 'read_rtlil build/fpga/x61_accel.il; synth_ecp5 -top x61_accel -json build/fpga/x61_accel_ecp5.json; check -assert; stat' |
        Set-Content -Encoding utf8 build/fpga/synthesis-console.txt
    if ($LASTEXITCODE -ne 0) { throw 'ECP5 synthesis failed.' }
    Write-Output 'Simulation and ECP5 logic synthesis passed. PCIe integration / timing / bitstream are not checked.'
} finally { Pop-Location }
