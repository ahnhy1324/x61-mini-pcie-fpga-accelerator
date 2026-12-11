"""Check the B1.10 STEP assembly and package the engineering review files."""


import json
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
from audit_b1_perst_release import audit as audit_release
from check_cn10_probe_step import Bnd_Box,BRepBndLib,BRepCheck_Analyzer,IFSelect_RetDone,STEPControl_Reader,TopAbs_SOLID,faces
def main():
    root=Path(__file__).resolve().parents[1]
    build=root/'build/b1-12v-monitor'
    review=root/'review/b1-12v-monitor'
    report=root/'docs/data/b1-12v-monitor-checks.json'
    release_report=root/'docs/data/b1-10-perst-release.json'
    assert audit_release(review/'net.xml', root/'docs/data') == json.loads(release_report.read_bytes())
    reader=STEPControl_Reader()
    assert reader.ReadFile(str(build/'B1.10-assembly.step'))==IFSelect_RetDone
    assert reader.TransferRoots()==1
    shape=reader.OneShape()
    solids=list(faces(shape,TopAbs_SOLID))
    assert len(solids)==130 and all(BRepCheck_Analyzer(solid).IsValid() for solid in solids)
    box=Bnd_Box()
    BRepBndLib.AddOptimal_s(shape,box,False,False)
    bounds=[round(x,5) for x in box.Get()]
    assert bounds == [60.0,-168.0,-3.8056,210.0,-60.0,15.3792],bounds
    data=json.loads(report.read_text(encoding='utf-8'))
    data['step']={'reader':'Open CASCADE STEPControl','valid_solids':len(solids),
                  'same_bounds_as_B1p9':True,'bounds_mm':bounds}
    report.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8',newline='\n')

    cad=root/'hardware/b1-12v-monitor'
    names=('B1.10-schematic.pdf','B1.10-top.png','B1.10-bottom.png','B1.10-CAM-F.png','B1.10-CAM-B.png',
           'B1.10-CAM-PERST.png','B1.10-CAM-U13.png','B1.10-CAM-supervisors.png','B1.10-CAM-U21.png',
           'B1.10-CAM-12V-probes.png','B1.10-channel-map.png')
    repo = b'https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/'
    output=review/'B1.10-CEM-ENGINEERING.zip'
    with ZipFile(output,'w',ZIP_DEFLATED,compresslevel=9) as z:
        monitor_guide = (root/'docs/manufacturing/b1-12v-monitor.md').read_bytes()
        assembly_page = (b'https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/'
                         b'tree/a3-u2-low-profile/review/b1-12v-monitor/mechanics')
        monitor_guide = monitor_guide.replace(
            '기구 검증](../../review/index.html#b1-12v-monitor)'.encode(),
            '기구 검증]('.encode() + assembly_page + b')')
        for name in names:
            monitor_guide = monitor_guide.replace(
                ('../../review/b1-12v-monitor/' + name).encode(), ('../../Review/' + name).encode())
        for source, target in (
            ('../../review/b1-12v-monitor/', '../../Verification/'),
            ('../../review/index.html#b1-12v-monitor', '../../Review/'),
            ('../../review/b1-12v-monitor/B1.10-CEM-ENGINEERING.zip', '../../'),
            ('../data/b1-12v-monitor-timing.json', '../../Verification/Timing.json'),
            ('../data/b1-12v-monitor-checks.json', '../../Verification/CAM-and-STEP-checks.json'),
        ):
            # Include the closing delimiter to distinguish files from directories.
            monitor_guide = monitor_guide.replace((source + ')').encode(), (target + ')').encode())
        for source, target in (
            (b'b1-cem-power-probe-p2.md', b'docs/manufacturing/b1-cem-power-probe-p2.md'),
            (b'b1-source-power-good.md', b'docs/manufacturing/b1-source-power-good.md'),
            (b'../a3-b1-bring-up.md', b'docs/a3-b1-bring-up.md'),
            (b'../bench-mechanical-design.md', b'docs/bench-mechanical-design.md'),
            (b'../../review/b1-12v-monitor/B1.10-POPULATION-OPTIONS.zip',
             b'review/b1-12v-monitor/B1.10-POPULATION-OPTIONS.zip'),
            (b'../../scripts/check_b1_12v_monitor.py', b'scripts/check_b1_12v_monitor.py'),
        ):
            monitor_guide = monitor_guide.replace(b'](' + source, b'](' + repo + target)
        z.write(root/'docs/manufacturing/b1-10-populations.md', 'docs/manufacturing/b1-10-populations.md')
        z.write(root/'docs/data/a3-ntc-b1-10-interface.json', 'docs/data/a3-ntc-b1-10-interface.json')
        z.writestr('docs/manufacturing/b1-12v-monitor.md', monitor_guide)
        release_guide = (root/'docs/manufacturing/b1-perst-release.md').read_bytes().replace(
            b'../../review/b1-12v-monitor/B1.10-schematic.pdf', b'../../Review/B1.10-schematic.pdf')
        for relative in (b'b1-cem-power-probe-p2.md', b'../interface-bench.md'):
            target = {b'b1-cem-power-probe-p2.md': b'docs/manufacturing/b1-cem-power-probe-p2.md',
                      b'../interface-bench.md': b'docs/interface-bench.md'}[relative]
            release_guide = release_guide.replace(b'](' + relative, b'](' + repo + target)
        z.writestr('docs/manufacturing/b1-perst-release.md',release_guide)
        z.write(release_report,'docs/data/b1-10-perst-release.json')
        for name in ('check_b1_perst_release.py', 'check_b1_cem_tfail.py', 'check_b19_power_loss.py',
                     'check_b1_10_local_12v.py', 'b1_12v_monitor_timing.py', 'b1_source_power_good_timing.py',
                     'b1_cem_low_overdrive_timing.py', 'b1_fast_reset_timing.py',
                     'b1_rail_reset_timing.py', 'b1_perst_output_margin.py'):
            z.write(root/'scripts'/name,'scripts/'+name)
        for path in cad.rglob('*'):
            if path.is_file() and (path.suffix in ('.kicad_pcb','.kicad_sch','.kicad_pro','.kicad_dru','.kicad_mod','.kicad_sym') or path.name.endswith('lib-table')):
                z.write(path,path.relative_to(root).as_posix())
        for name in ('PCIE-164-02-F-D-TH.stp','c-2041262-1-d-3d.stp','readme-and-terms-of-use-3d-cad-models.txt'):
            model = root/'review/3d/vendor'/name
            z.write(model,model.relative_to(root).as_posix())
        for path in (build/'final-cam').iterdir():
            if path.suffix in ('.gbr','.drl','.gbrjob','.ipc'):
                z.write(path,'CAM/'+path.name)
        for name in ('BOM.csv','CPL.csv'):
            z.write(review/name,'Assembly/'+name)
        z.write(build/'B1.10-assembly.step','Assembly/B1.10-assembly.step')
        for name in ('ERC.json','DRC.json','net.xml'):
            z.write(review/name,'Verification/'+name)
        z.write(report,'Verification/CAM-and-STEP-checks.json')
        z.write(root/'docs/data/b1-12v-monitor-timing.json','Verification/Timing.json')
        z.write(root/'docs/data/b1-12v-monitor-budget.json','docs/data/b1-12v-monitor-budget.json')
        for name in names:
            z.write(review/name,'Review/'+name)
    with ZipFile(output) as z:
        assert z.testzip() is None
        assert len([f for f in z.namelist() if f.endswith('.gbr')])==11
        assert len([f for f in z.namelist() if f.endswith('.drl')])==2
        ipc = z.read('CAM/B1.10.ipc').splitlines()
        assert sum(line[:3] in (b'317',b'327',b'367') for line in ipc) == data['ipc_d356']['records']
        via_codes = data['ipc_d356']['via_soldermask_codes_verified_against_gerber']
        assert sum(via_codes.values()) == data['ipc_d356']['by_type']['via']
        assert all(sum(line.startswith(b'317') and line[20:26].strip() == b'VIA' and
                       line[71:] == code.encode('ascii') for line in ipc) == count
                   for code, count in via_codes.items())
        assert len([f for f in z.namelist() if f.endswith('.kicad_sch')])==10
        for relative_name in ('review/3d/vendor/PCIE-164-02-F-D-TH.stp','review/3d/vendor/c-2041262-1-d-3d.stp'):
            assert len(z.read(relative_name)) > 0
        assert z.read('hardware/b1-12v-monitor/pcie_interface_bench.kicad_pcb')==(cad/'pcie_interface_bench.kicad_pcb').read_bytes()
        assert audit_release(BytesIO(z.read('Verification/net.xml')), root/'docs/data') == json.loads(
            z.read('docs/data/b1-10-perst-release.json'))
    print(output,output.stat().st_size)



if __name__ == '__main__':
    main()
