# 통합 설계 검토 화면 안내

[설계 검토 화면](../review/index.html)은 가속카드 **A3**와 인터페이스 벤치 **B1**의 회로도·실제 3D·Gerber 재읽기·기구 조립 자료를 모은 로컬 검토 화면입니다. 저장소를 받은 뒤 `review/index.html`을 브라우저에서 엽니다. 다른 컴퓨터로 옮길 때 `review`, `docs`, `hardware`의 상대 위치를 유지합니다. 외부 출처 링크만 인터넷 연결이 필요합니다.

첫 화면의 A3 SPI 초도판에는 17장 회로도와 레이어별 아트웍이 있습니다. PCB의 ERC·DRC·미연결·회로도 대조는 모두 0건입니다. 초도 ZIP에는 최신 KiCad 원본, 전체 조립 STEP, 드릴, 넷리스트와 BOM/CPL이 있습니다. [A3 SPI 초도판 화면](../review/index.html#current-a3) · [KiCad·제조·견적 ZIP](../review/a3-spi-bias/A3-SPI-FIRST-ARTICLE-RFQ.zip) · [P0–P2 항목별 결과](a3-review-findings.md)

[B1.11 리셋 비교판](../review/index.html#b1-11-cem-release)에서 10장 회로도와 타이머 주변의 Gerber, 기본형과 세 가지 실장 조합의 제조 파일, 두 Pi 위치의 통합 실장 STEP과 제작비 추정을 엽니다. B1.10의 검토 화면에는 U18·C27, U13과 TP5의 CAM 확대, Mini·CEM 전체 조립 STEP이 있습니다. [B1.11 전원 실장표](manufacturing/b1-11-populations.md) · [B1.10 검토](../review/index.html#b1-12v-monitor) · [B1.10 전체 조립](bench-mechanical-design.md#b110-전체-조립)

[B1.2 기준 벤치 항목](../review/index.html#overview)에서 [제작·조립 검토 ZIP](../review/b1-cam-assembly-rfq.zip)과 Mini·일반 PCIe 조립 STEP을 엽니다. 캐리어 ZIP에는 43개 구매 BOM과 SMT·관통홀 실장 좌표, 같은 PCB의 제조·검사 원본이 들어 있습니다. [REFCLK 위치 확대](../review/assets/artwork/bench/b1-refclk-probe-locations.png)

## 화면에서 확인하는 순서

1. 전체 현황의 보드 리비전, DRC와 미연결 결과를 읽습니다. DRC 0과 배선 완료는 서로 다른 검사입니다.
2. A3와 B1의 회로도 시트를 고릅니다. 저상형 A3의 층별 Gerber와 STEP은 A3 검토 ZIP에서 엽니다. 화면에서 B1의 CAM 층과 3D 방향을 바꿀 수 있습니다.
3. 3D 모델 목록에서 `stock`, `package_match`, `vendor`, 미확보·비대상·DNP 상태를 구분합니다. 미확보 모델을 실제 부품 형상처럼 표시하지 않습니다. 정밀 회전·치수 검토에는 연결된 STEP을 사용합니다.
4. Gerber와 KiCad CAD 층을 비교합니다. mask는 개구, copper는 도체이며 paste·silk·drill도 각각 의미가 다릅니다.
5. A3 NTC 18장과 B1.11 10장의 벡터 회로도에서 필요한 시트를 엽니다. B1.11은 8쪽에 U22 리셋 타이머, 10쪽에 U18·C27과 12 V 전용 기준이 있습니다. [A3 NTC 회로도](../review/a3-ntc-push-pull/A3-NTC-schematics.pdf) · [A3 NTC P2 발췌](../review/a3-ntc-push-pull/A3-NTC-P2-sheets.pdf) · [B1.11 회로도](../review/b1-cem-release-timer/B1.11-schematic.pdf)
6. 기구 자료의 MINI/CEM 두 Pi 고정 위치와 카드 지지·케이블 경로를 확인합니다. 파란 FFC와 반투명 CEM 카드는 명시된 공간 모델이며 실제 선정 케이블·DUT CAD와 구분합니다.
7. 남은 항목과 검토 파일의 원본 보고서를 읽습니다. 화면은 제조 승인이나 실제 링크 성공 보고서가 아닙니다.

## 첫 페이지와 실제 회로

가속카드 첫 페이지는 PCIe lane·REFCLK·PERST의 실제 연결과 **2–17페이지의 하위 시트 안내 16개**를 포함합니다. 안내 상자가 뒤 시트를 가리키고, 시트 사이의 같은 global net label은 전기적으로 연결됩니다. 하위 시트 안내에 핀이 없다는 이유로 실제 회로가 NC인 것은 아닙니다.

| PDF | 내용 |
|---|---|
| [A3 SPI 초도](../review/a3-spi-bias/A3-SPI-bias-schematic.pdf) | 1 PCIe·안내, 2 전원, 3 플래시·JTAG, 4 FPGA 전원, 5 필터, 6 디커플링, 7–8 미사용 I/O, 9 LED, 10 전원 선택, 11 USB-C·CC·보호, 12 USB 브리지, 13 JTAG 격리, 14–15 정밀 전압 감시, 16 전원 순서, 17 부하 전압 감지 |
| [벤치 B1.10](../review/b1-12v-monitor/B1.10-schematic.pdf) | 1–5 호스트·소켓·기구·전원, 6 CEM 저속 감시, 7 Mini 저속 감시, 8 CEM 고속 리셋, 9 공급원 전원 정상 입력, 10 12 V 전용 비교기 |
| [벤치 B1.11](../review/b1-cem-release-timer/B1.11-schematic.pdf) | 8 CEM 리셋 해제 타이머. 나머지 시트는 B1.10과 같은 구성. |
| [벤치 B1.2](schematics/history/pcie-interface-bench-B1.2-review.pdf) | 1 구성·안내, 2 Mini PCIe, 3 일반 PCIe, 4 미사용 핀·기구, 5 DUT 전원·측정 |

[회로도·파일 안내](schematic-review.md#첫-페이지와-파일을-읽는-방법)에서 편집 정본을 대응합니다. 과거 A2/B0.1 PDF는 설계 이력이며 현재 22장 구조와 혼동하지 않습니다.

## 모델과 기구의 범위

U1은 DigiKey/Ultra Librarian에서 취득한 동일 BG381 패키지의 모델이며 전기 품번은 `LFE5UM-25F-8BG381C`를 유지합니다. J3은 Hirose, JM1은 TE, JC1은 Samtec의 실제 제조사 모델입니다. A3 추가 IC의 모델은 유통사 패키지 CAD 또는 제조사 도면 기반 STEP입니다. 카드의 기계 검토에는 사용한 모델의 종류와 치수 범위를 함께 확인합니다. 현재 reference별 상태와 DNP·회전·offset은 [TPS2553 기준판 높이·모델 대조](data/a3-x61-fit.json)와 [B1·이전 A3 모델 목록](../review/data/models.json)를 확인합니다.

[벤치 기구 M1](bench-mechanical-design.md)은 공식 Pi 5 모델, 실제 KiCad 보드, 베이스플레이트·지지대·슬라이딩 jaw와 명목 spacer를 조립했습니다. B1.10 Mini STEP과 렌더에는 A3 NTC 초도판의 실장품 286개가 들어갑니다. H1/H2 M2 체결 공간, 열 보호 부품의 간격과 JM1 접점부 모델의 겹침을 측정했습니다. STEP·DXF와 FFC 길이 계산을 함께 제공하며 실제 삽입·체결·케이블 공차는 시험 조립에서 확인합니다. [모델 근거와 높이 한계](3d-review.md) · [B1.10 장착 검토](../review/index.html#b1-12v-monitor)

## 전기·제조 상태를 읽는 기준

카드 내 USB-C는 이미 상세 CAD에 구현되어 있습니다. X61에서 분리한 카드의 시험용이며 기본 전류/A-to-C에서는 브리지 전용입니다. USB FPGA 주전원은 CC 고전류 광고와 USB configured 상태를 함께 요구합니다. [USB 하드웨어](usb-c-hardware-design.md), [전원 선택](card-source-selection.md).

A3는 과거 raw PG만 사용하던 전원 사슬을 정밀 감시기와 별도 논리로 보완했습니다. `ALL_RAILS_OK`는 FPGA의 7개 rail과 입력 감시를 통과한 신호이며 LED·reset·JTAG 허용에 사용합니다. 동적 고장·리플·기동 파형은 실측 대상입니다. [전원 설계와 계산 범위](card-power-design.md).

가속카드는 맞춤 8층 단면과 접점 완성 두께 1.00±0.10 mm를 요청합니다. 벤치는 JLC04161H-3313 4층/nominal 1.6 mm를 사용합니다. [카드 제조 조건](card-fabrication-requirements.md) 벤치의 차동·귀환·전압강하 검사도 완료된 상태입니다. 최종 공정·임피던스 쿠폰·SI/PI·DFM 및 실물 시험을 별도로 확인합니다. [B1 배선](bench-routing.md), [CAM 검토](artwork-review.md).

## 산출물과 정본

이 브랜치의 A3 편집 원본과 검토본에는 TPS259470A · TMP303C · TPS3898A가 들어 있다. 처음의 TMP302 판본과 Q1 중간 시험판은 변경 이력에서 확인할 수 있다. [저상형 판본별 회로·BOM·CAM·STEP](a3-u2-low-profile.md) · [저상형 A3 제작·조립 견적](manufacturing/a3-tps3898-rfq.md)

| 위치 | 용도 |
|---|---|
| `hardware/x61_accel_a3/`, `hardware/b1-12v-monitor/` | 저상형 A3 공통 원본 및 현행 B1.10 KiCad |
| `hardware/pcie_interface_bench/` | B1.2 이전 기준판 KiCad |
| `hardware/x61_accel/`, `docs/schematics/history/`, `docs/archive/a3-baseline/` | 이전 A3 기준판, 당시 회로도와 CAM |
| `review/data/schematics.json` | PDF·페이지·이미지·KiCad 원본 연결 |
| `review/data/models.json` | B1·이전 A3 모델 분류·경로·변환·DNP |
| `review/data/fabrication.json` | B1·이전 A3의 CAD 통계·DRC·CAM 재읽기 |
| 현행 A3·B1 검토 ZIP | A3 SPI 초도판은 초도 견적 ZIP의 `Checks/A3-SPI-bias-verification.json`과 `Checks/A3-first-article-fit.json`, B1.10은 벤치 ZIP의 `Verification/CAM-and-STEP-checks.json` |
| `review/data/review.json` | B1 비교 화면과 이전 기준판의 데이터 |
| `review/3d/bench-mechanics/mechanics.json` | 기구 좌표·부품·FFC 계산·입력 모델 |
| `docs/schematics/history/` | 이전 회로도 및 120 Ω 비교 기준. 현행 PDF는 A3·B1.10 제조 검토 ZIP과 검토 화면에서 확인 |
| `review/3d/`, `review/fabrication/` | B1 STEP·CAM과 이전 A3 기준판 자료. 이 경로의 `card-assembly.step`과 `card-review-*`는 기준판의 검증 재현에 사용 |
| `review/assets/` | PDF 페이지, 실제 3D, CAM 재읽기·CAD 비교 이미지 |

`hardware/x61_accel_a3`에서 A3를 편집하고 `hardware/b1-12v-monitor`에서 B1.10을 편집합니다. 이전 설계의 변경 이유와 원본은 Git 이력과 해당 시점의 검토 문서에서 볼 수 있습니다. `A3-8L-ROUTED-REVIEW-ONLY.zip` 및 연결된 기존 CAM·3D 데이터는 메인 브랜치의 TPS2553 A3 자료입니다.

## 재생성

일반 Python과 `pcbnew`를 제공하는 KiCad Python을 구분합니다. 다음 경로는 이 작업 환경의 예이며 다른 환경에서는 실행 파일을 바꿉니다. FPGA 소프트웨어는 실행하지 않습니다.

```powershell
$ReviewPython = 'C:\Users\user\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
./scripts/validate.ps1
./scripts/validate_interface_bench.ps1
& $ReviewPython scripts/export_review_schematics.py --project card-a3
& $ReviewPython scripts/export_review_schematics.py --project bench-b19
& 'C:\Program Files\KiCad\9.0\bin\python.exe' scripts/export_assembly_map.py
& 'C:\Program Files\KiCad\9.0\bin\python.exe' scripts/audit_3d.py --render
& $ReviewPython scripts/audit_fabrication.py --kicad-cli 'C:\Program Files\KiCad\9.0\bin\kicad-cli.exe' --kicad-python 'C:\Program Files\KiCad\9.0\bin\python.exe'
& $ReviewPython scripts/check_a3_usb_probes.py
& $ReviewPython scripts/build_review.py --refresh-index
```

`validate.ps1`은 현행 `hardware/x61_accel_a3/x61_accel.kicad_sch`와 같은 프로젝트의 8층 PCB를 검사합니다. ERC, PCB DRC·회로도 대조 및 XML 넷리스트는 `build/a3-validation/`에 출력합니다. 이전 A3 기준판 검사를 재현할 때는 `validate.ps1 -Baseline`을 사용합니다.

CAM 의존성 `gerbonara==1.5.0`, `resvg-py`, `Pillow`는 최초 한 번 `build/fabrication-deps`에 설치합니다. 저상형 A3의 PDF와 시트 미리보기는 검토 ZIP의 `Evidence/sheets.pdf`에서 내보냅니다. B1은 KiCad PDF로 다시 출력하고 변경된 PDF를 B1 검토 ZIP에도 넣습니다.

저상형 A3 변경 뒤에는 `audit_fabrication.py --board card --pcb hardware/x61_accel_a3/x61_accel.kicad_pcb --output-root build/a3-validation/cam`으로 전용 CAM을 생성합니다. 상·하면 대조 PNG, 레이어별 Gerber PNG, PTH·NPTH 드릴 맵을 `review/assets/artwork/card-tps3898/`에 갱신합니다. 현행 PCB의 환경 기하는 `audit_card_environment.py --candidate hardware/x61_accel_a3/x61_accel.kicad_pcb`로 다시 측정하고 `build_environment_review.py`로 화면을 생성합니다.

USB 전원 프로브 지도는 현행 A3 SPI 초도 ZIP의 Gerber·넷리스트·CPL과 조립 STEP으로 생성합니다. 견적 ZIP을 다시 만든 뒤 `check_a3_usb_probes.py --check`로 ZIP에서 같은 위치와 지도가 나오는지 확인합니다. [프로브 위치와 파형 판정](manufacturing/a3-usb-first-article.md#power-startup-and-shutdown)

R131 비교 회로와 제조 대조 자료는 KiCad Python에서 `scripts/stage_a3_first_article_sourcing.py build/a3-usb-rework --usb-only --kicad-cli <경로>`로 만듭니다. 표준 초도 ZIP의 `Checks/net.xml`을 기준으로 일반 Python에서 `check_a3_usb_startup.py <넷리스트> docs/data/a3-usb-startup.json --overlap-output docs/data/a3-usb-charge-overlap.json`과 `render_a3_usb_charge_overlap.py <넷리스트> review/assets/manufacturing/a3-usb-charge-overlap.svg`를 실행한 뒤 견적 ZIP을 갱신합니다. [R131 비교 시험](manufacturing/a3-usb-r131-rework.md)

기구 모델이나 보드 배치가 바뀌면 `cadquery-ocp==7.9.3.1.1`, `vtk==9.6.2` 환경에서 아래 명령을 사용합니다. B1.11 통합 실장과 A3 NTC의 공개 패키지 안에 있는 STEP을 직접 불러옵니다. 생성한 `assembly-*.png`, `assembly-*.step.zip`, `mechanics.json`을 `review/b1-cem-release-timer/mechanics`에 반영한 뒤 통합 화면을 갱신합니다. [B1.11 통합 조립 및 기구 수치](bench-mechanical-design.md#b111-통합-실장-전체-조립)

```sh
python scripts/build_bench_mechanics.py \
  --carrier-pcb hardware/b1-cem-release-timer/pcie_interface_bench.kicad_pcb \
  --carrier-rfq review/b1-cem-release-timer/B1.11-POPULATION-OPTIONS.zip \
  --carrier-population MINI-3V3-CEM-AUX \
  --card-rfq review/a3-ntc-push-pull/A3-NTC-FIRST-ARTICLE-RFQ.zip \
  --output build/b1-11-full-assembly
```

두 제품의 커넥터·전원 핀 대조는 KiCad Python으로 `scripts/check_a3_ntc_b1_interface.py --output docs/data/a3-ntc-b1-10-interface.json`을 실행합니다.

`audit_3d.py --apply-models`는 모델 블록을 바꾸는 별도 작업입니다. 단순 검토 출력에는 넣지 않습니다. `audit_fabrication.py --board card` 또는 `--board bench`로 한 보드만 출력할 수 있습니다. `build_review.py`는 준비된 자료를 통합하며 회로도·3D·CAM 자체를 다시 내보내지 않습니다. A3 초도 미리보기와 B1.10 벡터 PDF를 갱신한 뒤 `build_review.py --refresh-index`를 실행합니다.

CAD 생성·배치·라우팅 스크립트는 편집 정본을 바꾸므로 단순 미리보기 갱신에 실행하지 않습니다.
