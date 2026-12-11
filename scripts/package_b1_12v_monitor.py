"""Check the B1.10 STEP assembly and package the engineering review files."""


import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
from check_cn10_probe_step import Bnd_Box,BRepBndLib,BRepCheck_Analyzer,IFSelect_RetDone,STEPControl_Reader,TopAbs_SOLID,faces
def main():
    root=Path(__file__).resolve().parents[1]
    build=root/'build/b1-12v-monitor'
    review=root/'review/b1-12v-monitor'
    report=root/'docs/data/b1-12v-monitor-checks.json'
    reader=STEPControl_Reader()
    assert reader.ReadFile(str(build/'B1.10-assembly.step'))==IFSelect_RetDone
    assert reader.TransferRoots()==1
    shape=reader.OneShape()
    solids=list(faces(shape,TopAbs_SOLID))
    assert len(solids)==127 and all(BRepCheck_Analyzer(solid).IsValid() for solid in solids)
    box=Bnd_Box()
    BRepBndLib.AddOptimal_s(shape,box,False,False)
    bounds=[round(x,5) for x in box.Get()]
    assert bounds == [60.0,-168.0,-3.8056,210.0,-60.0,15.3792],bounds
    data=json.loads(report.read_text(encoding='utf-8'))
    data['step']={'reader':'Open CASCADE STEPControl','valid_solids':len(solids),
                  'same_bounds_as_B1p9':True,'bounds_mm':bounds}
    report.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8',newline='\n')

    cad=root/'hardware/b1-12v-monitor'
    names=('B1.10-schematic.pdf','B1.10-top.png','B1.10-bottom.png','B1.10-CAM-F.png','B1.10-CAM-B.png')
    output=review/'B1.10-CEM-ENGINEERING.zip'
    with ZipFile(output,'w',ZIP_DEFLATED,compresslevel=9) as z:
        z.write(root/'docs/manufacturing/b1-12v-monitor.md','docs/manufacturing/b1-12v-monitor.md')
        for path in cad.rglob('*'):
            if path.is_file() and (path.suffix in ('.kicad_pcb','.kicad_sch','.kicad_pro','.kicad_dru','.kicad_mod','.kicad_sym') or path.name.endswith('lib-table')):
                z.write(path,path.relative_to(root).as_posix())
        for name in ('PCIE-164-02-F-D-TH.stp','c-2041262-1-d-3d.stp','readme-and-terms-of-use-3d-cad-models.txt'):
            model = root/'review/3d/vendor'/name
            z.write(model,model.relative_to(root).as_posix())
        for path in (build/'CAM').iterdir():
            if path.suffix in ('.gbr','.drl','.gbrjob'):
                z.write(path,'CAM/'+path.name)
        for name in ('BOM.csv','CPL.csv'):
            z.write(review/name,'Assembly/'+name)
        z.write(build/'B1.10-assembly.step','Assembly/B1.10-assembly.step')
        for name in ('ERC.json','DRC.json','net.xml'):
            z.write(review/name,'Verification/'+name)
        z.write(report,'Verification/CAM-and-STEP-checks.json')
        z.write(root/'docs/data/b1-12v-monitor-timing.json','Verification/Timing.json')
        for name in names:
            z.write(review/name,'Review/'+name)
    with ZipFile(output) as z:
        assert z.testzip() is None
        assert len([f for f in z.namelist() if f.endswith('.gbr')])==11
        assert len([f for f in z.namelist() if f.endswith('.drl')])==2
        assert len([f for f in z.namelist() if f.endswith('.kicad_sch')])==10
        for relative_name in ('review/3d/vendor/PCIE-164-02-F-D-TH.stp','review/3d/vendor/c-2041262-1-d-3d.stp'):
            assert len(z.read(relative_name)) > 0
        assert z.read('hardware/b1-12v-monitor/pcie_interface_bench.kicad_pcb')==(cad/'pcie_interface_bench.kicad_pcb').read_bytes()
    print(output,output.stat().st_size)



if __name__ == '__main__':
    main()
