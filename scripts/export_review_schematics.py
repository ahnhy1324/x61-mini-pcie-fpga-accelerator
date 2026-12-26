"""Export native KiCad PDFs and page previews with source hash provenance.

Run with the bundled Python (pypdf and Pillow). Poppler renders the actual PDF,
so preview page order and plotted geometry cannot diverge from the PDF link.
"""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import hashlib
import json
import re
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from pypdf import PdfReader
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[1]
CLI=Path('C:/Program Files/KiCad/9.0/bin/kicad-cli.exe')
POPPLER=Path('C:/Users/user/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin/pdftoppm.exe')
PROJECTS={
    'card':('hardware/x61_accel/x61_accel.kicad_sch','X61 가속카드','x61-accelerator'),
    'card-a3':('hardware/x61_accel_a3/x61_accel.kicad_sch','저상형 X61 가속카드','x61-accelerator-U2-low-profile'),
    'card-a3-spi':('hardware/x61_accel_a3/x61_accel.kicad_sch','A3 SPI 초도','x61-accelerator-spi'),
    'bench':('hardware/pcie_interface_bench/pcie_interface_bench.kicad_sch','PCIe 인터페이스 벤치','pcie-interface-bench'),
    'bench-b19':('hardware/b1-source-power-good/pcie_interface_bench.kicad_sch','PCIe 인터페이스 벤치','pcie-interface-bench'),
    'bench-b110':('hardware/b1-12v-monitor/pcie_interface_bench.kicad_sch','PCIe 인터페이스 벤치','pcie-interface-bench'),
    'bench-b111-combined':('hardware/b1-cem-release-timer/pcie_interface_bench.kicad_sch','통합 실장','pcie-interface-bench'),
    'bench-b111-trial':('hardware/b1-cem-release-timer/pcie_interface_bench.kicad_sch','Mini 시험 실장','pcie-interface-bench'),
}
PACKAGE_PLOTS={
    'card-a3': ('review/a3-direct-monitor/A3-FB3-FB5-60R-REVIEW-ONLY.zip',
                'Hardware/Card', 'review/a3-direct-monitor/A3-60R-schematic.pdf', 'A3 60 Ω 초도'),
    'card-a3-spi': ('review/a3-spi-bias/A3-SPI-FIRST-ARTICLE-RFQ.zip',
                    'Hardware/Card', 'review/a3-spi-bias/A3-SPI-bias-schematic.pdf', 'A3 SPI 초도'),
    'bench-b19': ('review/b1-source-power-good/B1.9-CEM-ENGINEERING.zip',
                  'Hardware/Bench', 'review/b1-source-power-good/B1.9-schematic.pdf', 'B1.9 초도'),
    'bench-b110': ('review/b1-12v-monitor/B1.10-CEM-ENGINEERING.zip',
                   'hardware/b1-12v-monitor', 'review/b1-12v-monitor/B1.10-schematic.pdf', 'B1.10 초도'),
    'bench-b111-combined': ('review/b1-cem-release-timer/B1.11-POPULATION-OPTIONS.zip',
                   'MINI-3V3-CEM-AUX/hardware/b1-cem-release-timer',
                   'review/b1-cem-release-timer/B1.11-combined.pdf', 'B1.11 통합 · C12 1.5 nF'),
    'bench-b111-trial': ('review/b1-cem-release-timer/B1.11-MINI-10NF-TRIAL.zip',
                   'hardware/b1-cem-release-timer',
                   'review/b1-cem-release-timer/B1.11-Mini-10nF.pdf', 'B1.11 시험 · C12 10 nF'),
}
DESCRIPTIONS={
    'x61_accel':('PCIe 인터페이스와 시트 안내','Mini PCIe 접점, FPGA SERDES, REFCLK·PERST 및 전체 회로도 시트 안내'),
    'power':('보호 입력과 DC/DC 전원','입력 전류 제한, IO·core·aux buck 및 구성 reset'),
    'configuration':('플래시 구성과 JTAG','FPGA–SPI 플래시, 1.8V JTAG, strap 및 측정 패드'),
    'fpga_supply':('FPGA 전원·GND 핀','381볼 패키지의 모든 전원·GND와 미사용 SERDES 전원 처리'),
    'filters':('전원 필터와 bulk 커패시터','아날로그 ferrite 필터 및 bank별 bulk 커패시터'),
    'decoupling':('FPGA 볼별 디커플링','FPGA 전원 볼에 대응하는 100nF 디커플링'),
    'unused_io':('미사용 FPGA I/O 1','의도적으로 미연결한 I/O와 개별 NC 표시'),
    'unused_io_2':('미사용 FPGA I/O 2','나머지 미사용 I/O·reserved·NC 핀'),
    'debug':('PWR·PG·DONE LED','감시 신호, Schmitt 버퍼와 open-drain LED 구동'),
    'source_selection':('슬롯·USB 전원 선택','CC 전류 광고와 USB 구성 상태로 제한하는 USB 전원, 슬롯 우선 역류 방지 mux'),
    'usb_port':('USB-C 포트와 보호','카드 외부 시험용 mid-mount USB-C, CC 감지·ESD·보조 3.3V'),
    'usb_bridge':('USB–JTAG 브리지','FT232HQ, 12MHz 발진자, 구성 EEPROM과 USB 버스 전력 제어'),
    'usb_jtag':('JTAG 전압 변환과 선택','1.8V 변환, 외부 JTAG/USB 경로 선택 및 전원 정상 상태 격리'),
    'power_sense_main':('입력·IO·core 전압 감시','TPS386000 정밀 전압 감시 및 전원 안정 지연'),
    'power_sense_analog':('아날로그 전압 감시','SERDES 및 보조 아날로그 전원의 정밀 저전압 감시'),
    'power_sequence':('전원 순서와 전체 정상 판정','전원 순서, U42/U44 열 보호, 전체 전원 정상 판정'),
    'power_kelvin':('부하 전압 감지 지점','구리 net-tie와 전용 전압 감지선'),
    'pcie_interface_bench':('벤치 구성과 시트 안내','Pi 5 호스트, 전원 OFF 상태의 FFC 경로 선택 및 전체 시트 안내'),
    'mini_socket':('Mini PCIe 시험 경로','JH1–JM1 lane·clock·sideband, WAKE# 버퍼·DET_WAKE, PERST# 게이트와 선택적 USB 데이터'),
    'pcie_socket':('일반 PCIe 시험 경로','JH2–JC1 lane 0·clock·WAKE# 버퍼·PERST# 게이트·presence 검출'),
    'unused_connectors':('미사용 커넥터 핀과 기구','미사용 lane의 개별 NC, 나머지 GND 핀 및 장착홀'),
    'bench_power':('DUT 전원과 전류 측정','외부 DC 입력, shunt의 Kelvin 측정점, 전원 bypass와 LED'),
    'cem_power_monitor':('일반 PCIe 전원 감시','3.3 V·12 V·선택형 AUX 전원 감시와 복귀 타이머'),
    'mini_power_monitor':('Mini PCIe 전원 감시','3.3 V·1.5 V 전원 감시, 옵션 스트랩과 복귀 타이머'),
    'cem_fast_reset':('일반 PCIe 고속 리셋','12 V·3.3 V LT1715와 AUX 비교기, 정밀 기준과 PERST# 구동'),
    'cem_source_power_good':('공급원 전원 정상 입력','JG1 보호와 히스테리시스, 슬롯 전원 감시와 리셋 결합'),
    'cem_12v_monitor':('일반 PCIe 12 V 저전압 감시','U18 전용 비교기, 12 V 감지점과 PERST# 차단 경로'),
}

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def end_expr(text,start):
    depth=0;quoted=False;escaped=False
    for i in range(start,len(text)):
        c=text[i]
        if escaped:escaped=False;continue
        if quoted and c=='\\':escaped=True;continue
        if c=='"':quoted=not quoted
        if not quoted:
            if c=='(':depth+=1
            elif c==')':
                depth-=1
                if depth==0:return i+1
    raise ValueError('Unclosed KiCad expression')

def sheet_pages(source):
    text=source.read_text(encoding='utf-8')
    sheets=[(1,source)]
    for m in re.finditer(r'\(sheet\s',text):
        block=text[m.start():end_expr(text,m.start())]
        file=re.search(r'\(property "Sheetfile" "([^"]+)"',block)[1]
        page=int(re.search(r'\(page "(\d+)"\)',block)[1])
        sheets.append((page,source.parent/file))
    return sorted(sheets)

def export(key):
    file,title,prefix=PROJECTS[key]
    if key in PACKAGE_PLOTS:
        package, directory, plot, title = PACKAGE_PLOTS[key]
        pdf = ROOT / plot
        with TemporaryDirectory() as temp, ZipFile(ROOT / package) as archive:
            if key.startswith('bench-b111-'):
                prefix = directory.split('hardware/')[0]
                pdf.write_bytes(archive.read(prefix+'Review/B1.11-schematic.pdf'))
            for member in archive.namelist():
                if member.startswith(directory + '/') and member.endswith('.kicad_sch'):
                    archive.extract(member, temp)
            source = Path(temp, directory, Path(file).name)
            pdf_folder = 'Assembly/' if key == 'card-a3-spi' else 'Review/'
            if not key.startswith('bench-b111-') and pdf.read_bytes() != archive.read(pdf_folder + pdf.name):
                raise ValueError(f'PDF and KiCad package disagree for {key}')
            return render(key, source, pdf, title, '../' + package,
                          '통합 실장 ZIP' if key.endswith('combined') else '시험 실장 ZIP' if key.endswith('trial') else '초도 KiCad ZIP')

    source=ROOT/file
    rev=re.search(r'\(rev "([^"]+)"',source.read_text(encoding='utf-8'))[1]
    pdf=ROOT/f'docs/schematics/history/{prefix}-{rev}-review.pdf'
    if key=='card':
        pdf=ROOT/f'docs/schematics/history/{prefix}-{rev}-baseline.pdf'
    subprocess.run([str(CLI),'sch','export','pdf','--output',str(pdf),str(source)],check=True)
    return render(key,source,pdf,f'{title} {rev} 기준판','../'+file,'기준판 KiCad')


def render(key, source, pdf, title, source_link, source_label):
    rev=re.search(r'\(rev "([^"]+)"',source.read_text(encoding='utf-8'))[1]
    sheets=sheet_pages(source)
    assert [p for p,_ in sheets]==list(range(1,len(sheets)+1))
    snapshots={f:sha(f) for _,f in sheets}
    reader=PdfReader(pdf)
    assert len(reader.pages)==len(sheets),(len(reader.pages),len(sheets))
    out=ROOT/'review/assets/schematic';out.mkdir(parents=True,exist_ok=True)
    pages=[]
    package_digest=sha(ROOT / PACKAGE_PLOTS[key][0]) if key in PACKAGE_PLOTS else None
    for number,path in sheets:
        imagepath=out/f'{key}-{number:02d}.png'
        subprocess.run([str(POPPLER) if POPPLER.is_file() else 'pdftoppm','-f',str(number),'-l',str(number),'-singlefile','-r','110','-png',str(pdf),str(imagepath.with_suffix(''))],check=True,capture_output=True)
        if key == 'card-a3-spi':
            prior_image = out / f'card-a3-{number:02d}.png'
            if prior_image.is_file() and prior_image.read_bytes() == imagepath.read_bytes():
                imagepath.unlink()
                imagepath = prior_image
        text=reader.pages[number-1].extract_text()
        assert text.strip(),f'Blank PDF page {key}/{number}'
        title_text,role=DESCRIPTIONS[path.stem]
        if key.startswith('bench-b111-'):
            assert path.name in ''.join(text.split()), (number, path.name)
            if number == 7:
                assert ('1500pF' if key.endswith('combined') else '10nF') in text
            role = {2:'JH1과 JM1의 lane 0, REFCLK 및 U3의 세 입력과 TP2',
                    6:'JC1의 3.3 V, 12 V, 3.3 Vaux 감시와 복귀 타이머',
                    7:'Mini 3.3 V 전용 실장 · R30 미실장, R32 10 kΩ · '+title,
                    8:'U12와 U22의 CEM 리셋 해제 지연과 U14의 고속 차단'}.get(number, role)
            if key.endswith('trial') and number not in (1,2,7):
                shared = out/f'bench-b111-combined-{number:02d}.png'
                if shared.exists() and shared.read_bytes() == imagepath.read_bytes():
                    imagepath.unlink()
                    imagepath = shared
        pages.append({'page':number,'title':title_text,'role':role,'path':imagepath.relative_to(ROOT/'review').as_posix(),
                      'source':source_link if key in PACKAGE_PLOTS else '../'+path.relative_to(ROOT).as_posix(),
                      'sourceLabel':source_label,'sheet':path.name,
                      'source_sha256':package_digest if package_digest else snapshots[path],
                      'preview_sha256':sha(imagepath),'pdf_text_characters':len(text)})
    for path,value in snapshots.items():assert sha(path)==value,'Schematic changed during export: '+str(path)
    if key.startswith('bench-b111-'):
        return {'id':key, 'title':title, 'revision':rev, 'pdf':'../'+pdf.relative_to(ROOT).as_posix(),
                'schematic':source_link, 'pages':pages}
    # A contact sheet is only a QA navigation aid; full-size PNGs remain linked.
    cell_w,cell_h=780,580
    sheet=Image.new('RGB',(cell_w*2,cell_h*((len(pages)+1)//2)),'#e8eef1')
    draw=ImageDraw.Draw(sheet);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22)
    for i,page in enumerate(pages):
        x=(i%2)*cell_w;y=(i//2)*cell_h
        picture=Image.open(ROOT/'review'/page['path']).convert('RGB');picture.thumbnail((cell_w-24,cell_h-52))
        sheet.paste(picture,(x+(cell_w-picture.width)//2,y+45+(cell_h-52-picture.height)//2))
        draw.text((x+15,y+10),f"{key.upper()} {rev} / {page['page']:02d} / {Path(page['sheet']).stem}",font=font,fill='#122e40')
    contact=out/f'{key}-contact-sheet.png';sheet.save(contact)
    return {'id':key,'title':title,'revision':rev,'pdf':'../'+pdf.relative_to(ROOT).as_posix(),
            'pdf_sha256':sha(pdf),'schematic':source_link,'pages':pages,'contactSheet':contact.relative_to(ROOT/'review').as_posix()}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--project',choices=['all',*PROJECTS],default='all');args=parser.parse_args()
    target=ROOT/'review/data/schematics.json'
    old=json.loads(target.read_text(encoding='utf-8')) if target.exists() else {'projects':[]}
    results={p['id']:p for p in old['projects'] if p['id'] in PROJECTS}
    for key in PROJECTS:
        if args.project in ('all',key):results[key]=export(key)
    target.write_text(json.dumps({'version':2,'generatedAt':datetime.now(timezone.utc).isoformat(),'projects':list(results.values())},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({key:len(p['pages']) for key,p in results.items()}))
