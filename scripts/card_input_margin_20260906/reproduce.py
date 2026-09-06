"""Reproduce the frozen 2026-09-06 input-margin study using KiCad Python.

All generated files stay in build/. The native PCB and BOM are never changed.
The historical source must exist in local Git; this script does not fetch it.
"""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys

PACKAGE=Path(__file__).resolve().parent
ROOT=PACKAGE.parents[1]
OUT=ROOT/'build/card-input-margin-reproduced'
digest=lambda data:hashlib.sha256(data).hexdigest()

def main():
    manifest=json.loads((PACKAGE/'repro-manifest.json').read_text(encoding='utf8'))
    source=manifest['canonical_input']
    historical=subprocess.run(['git','show',source['git_commit']+':'+source['path']],cwd=ROOT,check=True,stdout=subprocess.PIPE).stdout
    assert digest(historical)==source['sha256'],'Historical PCB differs from the reviewed input'
    restored=historical.replace(b'\n',b'\r\n')
    assert digest(restored)==source['expected_restored_sha256'],'Historical CRLF reconstruction failed'
    OUT.mkdir(parents=True,exist_ok=True)
    # The current design may change resistor values or part selections. Restore
    # the study's own code as well as its PCB into an isolated build root.
    for dep in manifest['repository_dependencies']:
        historical_code=subprocess.run(['git','show',source['git_commit']+':'+dep['path']],cwd=ROOT,check=True,stdout=subprocess.PIPE).stdout
        assert digest(historical_code)==dep['sha256'], ('Historical calculation dependency differs',dep['path'])
        destination=OUT/dep['path'];destination.parent.mkdir(parents=True,exist_ok=True)
        destination.write_bytes(historical_code)
    for name in manifest['package_files']:
        if name!='reproduce.py':shutil.copyfile(PACKAGE/name,OUT/name)
    shutil.copyfile(ROOT/'docs/card-input-margin-20260906.md',OUT/'README.md')
    (OUT/'canonical-input.kicad_pcb').write_bytes(historical)
    (OUT/'input.kicad_pcb').write_bytes(restored)
    for script in ('calculate.py','calculate_budget.py','verify.py','make_summary.py'):
        print('Running '+script,flush=True)
        with (OUT/(script.removesuffix('.py')+'-console.txt')).open('w',encoding='utf8') as log:
            bootstrap='import sys,runpy;sys.path.insert(0,'+repr(str(ROOT/'build/routing-deps'))+');runpy.run_path('+repr(str(OUT/script))+',run_name="__main__")'
            subprocess.run([sys.executable,'-c',bootstrap],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
    assert digest((OUT/'input.kicad_pcb').read_bytes())==source['expected_restored_sha256']
    print('Verified frozen calculation: '+str(OUT/'verification.json'),flush=True)

if __name__=='__main__':main()
