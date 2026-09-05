# 통합 설계 검토 화면 안내

[설계 검토 화면 열기](../review/index.html)

[전체 현황 미리보기](../review/overview.png) · [도면·3D 비교 미리보기](../review/comparison.png) · [브라우저 검토 기록](../review/data/ui-review.json)

이 화면은 가속카드 A2와 인터페이스 벤치 B0.1의 **실제 회로도·PCB 3D 렌더·Gerber 재읽기 결과**를 함께 보는 로컬 검토 자료다. 저장소를 받은 뒤 `review/index.html`을 브라우저에서 연다. HTML에 검사 데이터를 넣고 이미지·PDF·STEP을 상대 경로로 연결하므로 웹 서버나 인터넷 연결 없이 화면을 사용할 수 있다. 출처 웹사이트 링크는 인터넷 연결이 필요하다. 다른 컴퓨터로 옮길 때는 HTML 하나만 복사하지 말고 `review`, `docs`, `hardware`의 상대 위치를 유지한다.

**현재 출력은 REVIEW_ONLY / NOT_FOR_FABRICATION이다.** 가속카드는 미배선 456건, 벤치는 124건이며 두 보드 모두 PCIe·REFCLK 트랙이 0개다. 표시된 Gerber와 ZIP은 검토용이고 제작·발주 파일이 아니다.

## 화면에서 확인하는 순서

1. **전체 현황**에서 두 보드의 부품 수, 층 수, 미배선 수와 현재 배선 규모를 읽는다. DRC 위반 0과 미배선 0은 다른 판정이다.
2. **도면·3D 비교**에서 가속카드 또는 벤치를 선택한다. 3D 시점, Gerber 층, 회로도 페이지를 같은 화면에서 바꿔 본다. 이미지를 누르면 확대 창이 열리고 `＋`, `−`, `맞춤`, `원본`으로 세부를 확인할 수 있다.
3. **3D·기구**에서 앞·뒤·사시 렌더를 비교한다. 화면은 KiCad가 만든 세 시점의 이미지이며 자유 회전 CAD 뷰어는 아니다. 상세 형상 회전·치수 검토가 필요하면 연결된 STEP을 CAD 뷰어에서 연다.
4. **거버·아트웍**에서 앞뒤 합성도 또는 동박·mask·silk·paste·외곽·드릴 층을 선택한다. 대응하는 층은 `거버 출력`과 `KiCad 원본`을 전환해 비교한다. mask는 개구부이고 copper는 도체이므로 같은 검은 도형처럼 보이더라도 의미가 다르다.
5. **회로도**에서 페이지를 선택하고 역할 설명을 읽는다. 가속카드 9장과 벤치 5장, 총 14장이 있다. PDF 링크는 전체 회로도를 연다.
6. **발견 사항**에서 제작을 막는 항목과 추가 확인 사항을 읽는다. **부품별 모델 목록**은 reference·모델 검색과 분류 필터를 제공한다. 마지막 **검토 파일**에서 KiCad, PDF, STEP, 검토용 CAM ZIP과 개별 보고서를 연다.

## 첫 페이지의 상자와 실제 회로

가속카드 첫 페이지에는 실제 PCIe·REFCLK·PERST 회로와 하위 시트 안내가 있다. 8개 상자는 뒤 페이지의 회로를 가리키며 상자 안의 `02`–`09`가 PDF 페이지 번호다. 같은 global net label은 시트 사이에서 연결된다. 안내 상자에 외부 선이나 핀이 없다는 이유로 해당 회로의 연결이 없다고 해석하지 않는다.

| PDF | 페이지별 내용 |
|---|---|
| 가속카드 A2 | 1 PCIe·시트 안내, 2 전원, 3 플래시·JTAG, 4 FPGA 전원·GND, 5 필터, 6 디커플링, 7–8 미사용 I/O·NC, 9 LED |
| 벤치 B0.1 | 1 구성·시트 안내, 2 Mini PCIe, 3 일반 PCIe, 4 미사용 핀·GND·기구, 5 DUT 전원·측정 |

편집 파일과 페이지를 일대일로 대응한 목록은 [회로도·파일 안내](schematic-review.md#첫-페이지와-파일을-읽는-방법)에 있다. 14개 이미지는 실제 PDF에서 렌더했고 페이지 수·파일명·이미지 존재를 확인했다. 가속카드의 시트 안내만 수정한 뒤 153개 부품·311개 net·772개 핀 연결이 이전과 같았고 ERC 오류·경고는 0건이었다.

## 실제로 확인한 것과 남은 것

| 검토 자료 | 확인한 범위 | 이 자료만으로 확인할 수 없는 것 |
|---|---|---|
| 회로도·넷리스트 | 시트 존재, 핀 연결, NC, ERC 및 PCB와 연결 대조 | 전원 기동 파형, FPGA 구성·PCIe 열거·실제 동작 |
| 3D 렌더·STEP | PCB·패드·실크·홀, 모델 경로·장착면·좌표계와 대략적인 외형 | 모든 부품 쌍의 정밀 충돌, 실장 공차, X61 내부 및 벤치 전체 조립 |
| Gerber·Excellon 재읽기 | 실제 CAM의 층·도형·외곽·홀 수, CAD와의 외곽 크기 및 드릴 수 비교 | 전기적 완결성, 임피던스·SI/PI, 제조사 DFM·실제 조립 품질 |
| 화면의 층 구성 | A2 6층/nominal 1.0mm, B0.1 4층/nominal 1.6mm 및 저장된 층 순서 | 제조사 dielectric·동박 두께·재료가 확정된 적층 구조 |

FPGA U1은 DigiKey/Ultra Librarian에서 취득한 동일 BG381 패키지의 `LFE5U-25F-8BG381C`용 STEP을 쓴다. 실제 전기 품번 `LFE5UM-25F-8BG381C`와 구분해 **패키지 대응 제3자 모델(`package_match`)**로 표시한다. 정확한 UM 품번용 STEP 제공 여부는 아직 확정하지 않았다. [유통사 라이브러리 조사와 공통 패키지 근거](library-sources.md).

벤치 JM1은 TE, JC1은 Samtec/CADENAS의 실제 STEP을 사용한다. JC1의 164개 접점 중심과 위치결정 핀을 PCB에 대조했으며, 모델과 고객 도면 사이의 일부 외곽 치수 차이는 검토 항목으로 남겼다. A2 모델 분류는 stock 139개·package_match 1개·비대상 13개, 벤치는 stock 27개·제조사 2개·비대상 24개다. KiCad stock 모델은 풋프린트에 대응하는 패키지 형상이며 정확한 구매 MPN의 공차를 인증하지 않는다. A2 R1/R2는 DNP이므로 조립 렌더·STEP에서 제외한다. 패드와 홀은 별도 실장 모델 비대상으로 분류한다. FPGA 모델의 출처·적용 범위와 제조사 모델별 치수 대조는 [모델별 근거와 기구 한계](3d-review.md)에서 확인한다.

현재 모델 파일 누락은 두 보드 모두 0개지만 전체 조립 모델이 완성된 것은 아니다. X61 섀시, Pi 5, FFC, 삽입 DUT, 베이스플레이트, 나사·지지대는 이번 보드 STEP에 없다. 카드 삽입·고정과 케이블 굽힘 공간은 추가 검토해야 한다.

Gerber는 KiCad에서 내보낸 후 **Gerbonara로 다시 읽어** 표시했다. 별도 KiCad SVG를 Gerber 결과로 바꿔 부르지 않는다. 외곽 경계는 CAD와 0.01mm 이내로 맞고 드릴 개수도 일치하지만, 미배선·PCIe 배선 제약·제조사 적층 구조가 남아 있다. Default netclass의 구리 clearance 0.2mm는 존재하며, 별도의 PCIe netclass 배정·길이·skew 규칙은 없다. [CAM 확인 범위와 제조 보류 이유](artwork-review.md).

카드 내 USB-C 프로그래밍 포트는 [설계 검토안](debug-and-usbc.md)이며 아직 상세 CAD에 구현하지 않았다. PG 사슬도 FPGA 전체 동작 전압 범위의 brownout 보호를 보장하지 않는다. 이번 검토로 이 항목들을 완료 처리하지 않았다.

## 산출물과 정본

| 위치 | 용도 |
|---|---|
| `hardware/x61_accel/`, `hardware/pcie_interface_bench/` | 회로·PCB 편집 정본 |
| `review/index.html` | 검사 JSON을 포함한 오프라인 통합 화면 |
| `review/data/schematics.json` | 14개 페이지 제목·역할·이미지·원본 경로 |
| `review/data/models.json` | 모델별 분류·경로·변환·DNP와 원본 PCB hash |
| `review/data/fabrication.json` | CAD 통계·DRC·CAM 재읽기·출력 옵션·원본 및 출력 hash |
| `review/data/review.json` | 화면용 통합 데이터와 파일 존재 검사 결과 |
| `review/assets/schematic/`, `review/assets/3d/`, `review/assets/artwork/` | PDF 렌더, 실제 3D 렌더, CAM 재읽기 및 CAD 비교 이미지 |
| `docs/schematics/`, `review/3d/`, `review/fabrication/` | 전체 PDF, STEP·모델 근거, 검토용 Gerber·Excellon·검사 로그 |

보고서의 원본 SHA-256과 현재 PCB가 다르면 이전 출력을 최신본으로 취급하지 않는다. 3D 모델 메타데이터만 바뀌어도 PCB hash는 바뀌므로 해당 보고서·출력을 갱신한 뒤 통합 화면을 다시 만든다. SHA 일치와 자산 존재 검사는 파일의 대응성을 확인할 뿐 제조 승인을 뜻하지 않는다.

## 재생성

저장소 루트의 PowerShell에서 실행한다. 일반 Python과 `pcbnew`를 제공하는 KiCad Python을 구분한다. 아래 `$ReviewPython`은 이 작업에서 실제 사용한 일반 Python 경로다. 다른 컴퓨터에서는 설치된 Python 실행 파일 경로로 바꾼다. Windows의 `python`이 Microsoft Store 별칭인 경우를 피하도록 실행 파일을 지정했다. 아래 도구는 FPGA 소프트웨어를 실행하지 않는다.

```powershell
$ReviewPython = 'C:\Users\user\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
./scripts/validate.ps1
./scripts/validate_interface_bench.ps1
& 'C:\Program Files\KiCad\9.0\bin\python.exe' scripts/audit_3d.py --render
& $ReviewPython -m pip install --target build/fabrication-deps gerbonara==1.5.0 resvg-py Pillow
& $ReviewPython scripts/audit_fabrication.py --kicad-cli 'C:\Program Files\KiCad\9.0\bin\kicad-cli.exe' --kicad-python 'C:\Program Files\KiCad\9.0\bin\python.exe'
& $ReviewPython scripts/build_review.py
```

CAM 의존성 설치는 해당 환경에서 처음 준비할 때만 필요하다. `audit_3d.py`에 옵션을 주지 않으면 모델 검사·JSON을 갱신하고, `--render`를 주면 렌더 6개와 STEP 2개도 출력한다. 모델 변경을 적용하는 `--apply-models`는 PCB 모델 블록을 수정하는 별도 옵션이므로 단순 재검토 명령에는 넣지 않았다. `audit_fabrication.py --board card` 또는 `--board bench`로 한 보드만 갱신할 수 있다. CAM 감사는 원본을 저장하거나 zone을 재충전하지 않고 보드 복사본에서 출력한다.

`build_review.py`는 준비된 PDF·이미지·STEP·검사 JSON을 통합하고 HTML·통합 JSON·검토용 CAM ZIP을 만든다. 이 명령이 회로도·3D·Gerber를 직접 다시 내보내지는 않는다. 일반 실행은 PCB hash가 오래됐거나 필요한 파일이 없으면 중단한다. `--draft`는 화면 개발 중 오래된 출력 등을 허용하는 옵션이며 최신 검토본 생성에는 사용하지 않는다.

회로도를 변경했으면 PDF와 페이지별 PNG도 다시 만들고 `schematics.json`의 페이지 번호·원본 파일명을 대조해야 한다. 현재 페이지 제목 목록은 JSON에 유지되며 이를 자동으로 추론하는 기능은 없다. PDF/이미지 갱신 후 마지막 `build_review.py`를 다시 실행한다.

```powershell
& 'C:\Program Files\KiCad\9.0\bin\kicad-cli.exe' sch export pdf -o docs/schematics/x61-accelerator-A2-review.pdf hardware/x61_accel/x61_accel.kicad_sch
& 'C:\Program Files\KiCad\9.0\bin\kicad-cli.exe' sch export pdf -o docs/schematics/pcie-interface-bench-B0.1-review.pdf hardware/pcie_interface_bench/pcie_interface_bench.kicad_sch
New-Item -ItemType Directory -Force -Path build/review-schematics | Out-Null
pdftoppm -png -scale-to-x 4200 -scale-to-y -1 docs/schematics/x61-accelerator-A2-review.pdf build/review-schematics/card
pdftoppm -png -scale-to-x 4200 -scale-to-y -1 docs/schematics/pcie-interface-bench-B0.1-review.pdf build/review-schematics/bench
foreach ($page in 1..9) {
    Copy-Item -LiteralPath "build/review-schematics/card-$page.png" -Destination ('review/assets/schematic/card-{0:D2}.png' -f $page)
}
foreach ($page in 1..5) {
    Copy-Item -LiteralPath "build/review-schematics/bench-$page.png" -Destination ('review/assets/schematic/bench-{0:D2}.png' -f $page)
}
Copy-Item -LiteralPath review/assets/schematic/card-01.png -Destination docs/previews/schematic.png
& $ReviewPython scripts/build_review.py
```

위 페이지 복사 범위는 현재의 9장/5장 구조에 맞는다. 시트를 추가·삭제·재정렬했다면 개수와 JSON을 먼저 수정한다. 자동 생성기 `build_pcb_a2.py`나 `redraw_bench_schematic.py`는 CAD 자체를 생성·재배치하는 도구이므로 단순 검토 출력 갱신을 위해 실행하지 않는다.
