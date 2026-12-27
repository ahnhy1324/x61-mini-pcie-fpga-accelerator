# 통합 설계 검토 화면 안내

[E.1 전원과 장착](../review/index.html#p2e)에서 M1.2의 48번 위치, [E.1 리셋과 전원 계측점](../review/a3-ntc-push-pull/A3-P2E-probes.svg), 양면 검사 도면을 볼 수 있다. [기동과 복귀 판정 방법](manufacturing/a3-p2e-start.md)

[D.2 표시 신호와 전원면](../review/index.html#p2d-routing)에서 실제 거버의 In3와 In5 변경을 살펴본다. [P2D Artwork D.2의 IO0와 부팅](../review/index.html#p2d-spi)에서 전송 바이트와 클럭에 따라 달라지는 기동 시간 및 설정 여유를 함께 본다. [계측 방법](manufacturing/a3-p2d-spi.md)

저장소 루트에서 `python scripts/serve_review.py`를 실행하고 [현재 E.1 18장 회로도](http://127.0.0.1:8765/review/current/P2E.pdf) 또는 [비교판 P2D와 B1.14-M](http://127.0.0.1:8765/review/index.html#b1-14)을 연다. [회로도 선택표](schematic-review.md)에서 카드 18장과 지그 10장, [현재 지그의 장착과 계측 절차](manufacturing/b1-14-monitor.md)에서 온도 설정 및 전원 시험을 확인한다.

[전원부 실장 비교](../review/index.html#p2d-x5r)에서 실장과 충전 가정, U46 상승 지연을 선택한다. 500 mA는 지그 시험의 중지 기준이다. X5R 변경 3쪽과 전용 부품표, 측정표는 [카드 ZIP](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D.zip)의 `Assembly/X5R/`에 있다. [실장과 측정 기준](manufacturing/a3-p2d-x5r.md)

## 이전 시험판별 비교

[P2C와 B1.13 동시 검토](../review/index.html#p2-bench)에서 Mini·CEM 조립과 받침 높이, 호스트 시간 예산을 확인한다. [측정표 사용법](manufacturing/b1-13-mini-por.md)에서 카드와 지그의 TP 번호를 구분한다. Mini 리셋 회로 선택란에서 이전 B1.12와 비교한다. 2 mV/ms를 선택하면 U23 변경에 따른 링크 대기 여유 차이가 보인다. B1.13에는 1 mV/ms 조건과 R69.2의 도통 확인점이 추가됐다.

[열 차단과 복귀 위치도](../review/index.html#p2-thermal)에서 상면의 1번 측정점과 2번 모의 신호 단자를 구분한다. [전원을 유지한 시험](manufacturing/a3-reset-p2.md#동작-중-고온-차단과-복귀-시험)에는 7채널 양식을 쓴다.

[전원 출력의 용량과 충전 전류](../review/index.html#p2-x6s)에서 네 실장 위치와 두 기동 가정을 비교한다. [정확한 품번, 거버 대조 및 실측 절차](manufacturing/a3-p2c-x6s.md)는 P2 ZIP의 `Assembly/X6S`에도 들어 있다.

**R4.10-P2C 시험판**은 [회로도와 가공 파일](http://127.0.0.1:8765/review/index.html#reset-p2)에서 연다. P2의 18장 PDF, STEP, BOM·CPL, 양면 비교, 볼 정합과 개별 레이어 17장은 모두 P2 ZIP 한 벌에서 읽는다. [P2C 기동 지연과 TP39](../review/index.html#p2-gate), [X61 재기동과 유지 문턱](../review/index.html#p2-slot), [P2B의 C24와 기동 전류](../review/index.html#p2-filter), [체결부와 USB-C 시험점](../review/index.html#p2-interfaces), [배선 전후 비교](../review/index.html#p2-width), [켈빈 감시선과 접지 공백](../review/index.html#p2-monitors), [U4 출력 용량](../review/index.html#p2-io), [지그 기동](../review/index.html#p2-startup)을 함께 본다. R4.10 기준판은 별도다.

저장소 루트에서 `python scripts/serve_review.py`를 실행하고 [로컬 검토 화면](http://127.0.0.1:8765/review/index.html#ntc-r4)을 연다. 각 리비전의 회로도, R173 위치도, STEP은 각각의 설계 ZIP에서 직접 읽는다. [Q1 전후 거버](../review/index.html#r49-clkreq)에서 슬롯 요청선과 접지 비아를 확인한다. [U47 충전 간격](../review/index.html#r46-pg)에서 U5 상승 시간과 기동 지연을 선택해 R4.5와 비교한다. [X61 삽입부와 M1.2](../review/index.html#cn10-m1)에서 저항과 소켓의 간격을 본다. ‘R4.10 전체 기판’을 펼쳐 양면 CAD 대조, BGA 정합, 거버·드릴 레이어 17개를 선택하고 확대할 수 있다. [R171과 IO1 양면 비교](../review/index.html#r48-io1)에서 이동한 두 비아와 R23 주변 배선을 본다. [SPI 배선과 읽기 시간](../review/index.html#r43-spi)에서 클럭과 읽기 창을 바꾸고 양면 3D로 계측 위치를 확인한다. [입력 전류와 기동 시간](../review/index.html#r43-vin)에서 기본 820 pF, 이전 680 pF와 교체 시험용 1 nF를 비교한다. 바로 아래 [C167 하면 위치도](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-C167.svg)는 실장 STEP과 거버로 그렸다. 열 보호용 R173은 별도 조정 항목이다. 카드 회로도는 ZIP 안의 한 벌을 사용한다. 서버 없이 `review/index.html`을 열어도 비교 화면과 ZIP 다운로드는 사용할 수 있다. [구성 플래시 계산기](../review/index.html#r47-transfer)에서 19.4 MHz와 EBR 수를 바꿔 시간과 읽기 설정 여유를 따로 본다. 실측 클럭 수를 입력해도 전원과 초기화 지연은 계산값이다. 동기화한 파형은 [계측 절차](manufacturing/a3-ntc-r4.md#플래시-파형과-기동-기록의-대조)에 따라 ZIP 내 검사기로 대조한다.

[네 부품 교체 계산](../review/index.html#r49-four)에서 JP1 전압, R7 계측 오차, 지연 가정을 바꾼다. 전류 상한이 500 mA 미만이어도 C24 시험 후보는 실효용량 기준에 미달한다. [구성 전송량](../review/index.html#r47-transfer)에서 같은 실장 조합을 선택해 비교한다. 직접 입력은 바이트 수가 아닌 클럭 수다. [작업 위치도](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-four.svg)에서 주황색 C166은 비워 둔다.

[같은 기판에서 기동 시간 비교](../review/index.html#r46-trial)에서 기본 지그 전압 하한과 정밀 전원 하한, X61 가정을 선택한다. 100 ms까지 남은 시간과 플래시 설정 여유를 따로 확인한다. [교체 위치도](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-timing.svg)는 USB-C를 위로 두고 양면의 마스크 개구를 표시한다. 기본 실장에는 C144 220 pF와 C173 10 nF를 유지한다.

[A3 R4.10과 B1.12](../review/index.html#ntc-r4)에서 기동 조건을 바꾸면 지그의 500 mA 한도와 리셋 시점까지 남은 여유를 볼 수 있습니다. 그 아래 전원·접지 그림은 같은 배율로 복원한 R3와 R4 거버입니다. 저항 50%, 3 µF, 리플 10 mV를 선택한 뒤 용량을 4 µF로 올려 AUX 상한 여유 변화를 확인합니다. [회로도와 검증 자료](manufacturing/a3-ntc-r4.md)

[이전 R2와 B1.12 지그](../review/index.html#b1-delay)에서 전원 상승 기울기·훈련 시간·충전 조건을 바꿉니다. 지그 ZIP의 단일 PDF는 2쪽에서 U3, 7쪽에서 U6와 U23을 확인합니다. [전류 한도와 계측 절차](manufacturing/b1-12-mini-delay.md)를 함께 확인하세요. 아래 B1.11 선택기는 이전 설계 비교용입니다.

[B1.11 회로도 선택기](../review/index.html#b1-11-cem-release)에서 지그 통합 1.5 nF와 시험 10 nF를 선택하면 같은 쪽의 회로도와 PDF·ZIP 링크가 함께 바뀝니다. 7쪽은 U6와 C12, 2쪽은 U3와 소켓 리셋, 8쪽은 일반 PCIe 리셋입니다. [측정 위치 그림](../review/index.html#b1-mini-startup)을 눌러 상면 부품과 패드를 확대할 수 있습니다.

[설계 검토 화면](../review/index.html)은 가속카드 **A3**와 인터페이스 벤치 **B1**의 회로도·실제 3D·Gerber 재읽기·기구 조립 자료를 모은 로컬 검토 화면입니다. 저장소를 받은 뒤 `review/index.html`을 브라우저에서 엽니다. 다른 컴퓨터로 옮길 때 `review`, `docs`, `hardware`의 상대 위치를 유지합니다. 외부 출처 링크만 인터넷 연결이 필요합니다.

첫 화면은 [A3 NTC-RAMP R2](../review/index.html#ntc-ramp)입니다. [하면 교체도](../review/a3-ntc-push-pull/A3-NTC-RAMP-locations.svg)에서 C24·C147과 R173의 위치를 확인하세요. [기동 비교](../review/index.html#aux-start)에서 지그 기동 순서와 리셋 기준, 전원 입력과 충전 속도를 바꿉니다. R2의 18장 회로도는 ZIP의 `Drawings/RAMP.pdf` 한 부입니다. [R2 회로와 검사 결과](manufacturing/a3-ntc-ramp.md)

이전 A3 NTC 견적판에는 18장 회로도와 양면 CAD·Gerber 대조, 3D 조립이 있습니다. ERC·DRC·미연결·회로도 대조는 모두 0건입니다. 초도 ZIP에는 KiCad 원본, 전체 조립 STEP, 드릴, 넷리스트와 BOM/CPL이 있습니다. [A3 NTC 초도판 화면](../review/index.html#a3-ntc-window) · [KiCad·제조·견적 ZIP](../review/a3-ntc-push-pull/A3-NTC-FIRST-ARTICLE-RFQ.zip) · [P0–P2 항목별 결과](a3-review-findings.md)

[B1.11 리셋 비교판](../review/index.html#b1-11-cem-release)에서 10장 회로도와 타이머 주변의 Gerber, 기본형과 세 가지 실장 조합의 제조 파일, 두 Pi 위치의 통합 실장 STEP과 제작비 추정을 엽니다. B1.10의 검토 화면에는 U18·C27, U13과 TP5의 CAM 확대, Mini·CEM 전체 조립 STEP이 있습니다. [B1.11 전원 실장표](manufacturing/b1-11-populations.md) · [B1.10 검토](../review/index.html#b1-12v-monitor) · [B1.10 전체 조립](bench-mechanical-design.md#b110-전체-조립)

[B1.2 기준 벤치 항목](../review/index.html#overview)에서 [제작·조립 검토 ZIP](../review/b1-cam-assembly-rfq.zip)과 Mini·일반 PCIe 조립 STEP을 엽니다. 캐리어 ZIP에는 43개 구매 BOM과 SMT·관통홀 실장 좌표, 같은 PCB의 제조·검사 원본이 들어 있습니다. [REFCLK 위치 확대](../review/assets/artwork/bench/b1-refclk-probe-locations.png)

[NTC 제조 출력 보기](../review/index.html#ntc-cam)에서 Gerber 15개와 PTH·NPTH 두 파일을 고를 수 있습니다. 개별 레이어는 상면에서 투시한 방향입니다. CAD와 Gerber를 나란히 놓은 양면 그림은 해당 면에서 본 방향으로, 같은 24.20 mm 간격의 체결홀에 맞췄습니다. U1 확대도의 청록색 원은 KiCad 랜드 외곽이고, 작은 밝은 원은 마스크 개구입니다. 도금 홀과 슬롯은 보라색으로 구분합니다.

## 화면에서 확인하는 순서

1. 전체 현황의 보드 리비전, DRC와 미연결 결과를 읽습니다. DRC 0과 배선 완료는 서로 다른 검사입니다.
2. A3와 B1의 회로도 시트를 고릅니다. 저상형 A3의 층별 Gerber와 STEP은 A3 검토 ZIP에서 엽니다. 화면에서 B1의 CAM 층과 3D 방향을 바꿀 수 있습니다.
3. 3D 모델 목록에서 `stock`, `package_match`, `vendor`, 미확보·비대상·DNP 상태를 구분합니다. 미확보 모델을 실제 부품 형상처럼 표시하지 않습니다. 정밀 회전·치수 검토에는 연결된 STEP을 사용합니다.
4. Gerber와 KiCad CAD 층을 비교합니다. mask는 개구, copper는 도체이며 paste·silk·drill도 각각 의미가 다릅니다.
5. A3 NTC 18장과 B1.11 10장의 벡터 회로도에서 필요한 시트를 엽니다. A3의 16쪽은 전원 순서와 차단, 18쪽은 TH1과 비교기 출력입니다. B1.11은 8쪽에 U22 리셋 타이머, 10쪽에 U18·C27과 12 V 전용 기준이 있습니다. [A3 NTC 회로도](../review/a3-ntc-push-pull/A3-NTC-schematics.pdf) · [A3 전원·열 14–18쪽](../review/a3-ntc-push-pull/A3-NTC-power-thermal-sheets.pdf) · [A3 NTC P2 발췌](../review/a3-ntc-push-pull/A3-NTC-P2-sheets.pdf) · [B1.11 회로도](../review/b1-cem-release-timer/B1.11-schematic.pdf)
6. 기구 자료의 MINI/CEM 두 Pi 고정 위치와 카드 지지·케이블 경로를 확인합니다. 파란 FFC와 반투명 CEM 카드는 명시된 공간 모델이며 실제 선정 케이블·DUT CAD와 구분합니다.
7. 남은 항목과 검토 파일의 원본 보고서를 읽습니다. 화면은 제조 승인이나 실제 링크 성공 보고서가 아닙니다.

## 첫 페이지와 실제 회로

가속카드 첫 장은 PCIe lane·REFCLK·PERST의 실제 연결과 **2–18쪽의 하위 시트 안내 17개**를 포함합니다. 안내 상자를 클릭하면 해당 시트를 엽니다. 시트 사이의 같은 글로벌 넷 라벨은 전기적으로 이어집니다.

| PDF | 내용 |
|---|---|
| [A3 NTC 초도](../review/a3-ntc-push-pull/A3-NTC-schematics.pdf) | 1 PCIe·안내, 2 전원, 3 플래시·JTAG, 4 FPGA 전원, 5 필터, 6 디커플링, 7–8 미사용 I/O, 9 LED, 10 전원 선택, 11 USB-C·CC·보호, 12 USB 브리지, 13 JTAG 격리, 14–15 정밀 전압 감시, 16 전원 순서, 17 부하 전압 감지, 18 열 감시 |
| [벤치 B1.10](../review/b1-12v-monitor/B1.10-schematic.pdf) | 1–5 호스트·소켓·기구·전원, 6 CEM 저속 감시, 7 Mini 저속 감시, 8 CEM 고속 리셋, 9 공급원 전원 정상 입력, 10 12 V 전용 비교기 |
| [벤치 B1.11](../review/b1-cem-release-timer/B1.11-schematic.pdf) | 8 CEM 리셋 해제 타이머. 나머지 시트는 B1.10과 같은 구성. |
| [벤치 B1.2](schematics/history/pcie-interface-bench-B1.2-review.pdf) | 1 구성·안내, 2 Mini PCIe, 3 일반 PCIe, 4 미사용 핀·기구, 5 DUT 전원·측정 |

회로도·파일 안내에서 각 페이지를 편집 원본과 대조하고 이전 판본을 찾을 수 있습니다. [회로도·파일 안내](schematic-review.md#첫-페이지와-파일을-읽는-방법)

## 모델과 기구의 범위

U1은 DigiKey/Ultra Librarian에서 취득한 동일 BG381 패키지의 모델이며 전기 품번은 `LFE5UM-25F-8BG381C`를 유지합니다. J3은 Hirose, JM1은 TE, JC1은 Samtec의 실제 제조사 모델입니다. A3 추가 IC의 모델은 유통사 패키지 CAD 또는 제조사 도면 기반 STEP입니다. 카드의 기계 검토에는 사용한 모델의 종류와 치수 범위를 함께 확인합니다. 현재 reference별 상태와 DNP·회전·offset은 [TPS2553 기준판 높이·모델 대조](data/a3-x61-fit.json)와 [B1·이전 A3 모델 목록](../review/data/models.json)를 확인합니다.

[벤치 기구 M1](bench-mechanical-design.md)은 공식 Pi 5 모델, 실제 KiCad 보드, 베이스플레이트·지지대·슬라이딩 jaw와 명목 spacer를 조립했습니다. B1.10 Mini STEP과 렌더에는 A3 NTC 초도판의 실장품 286개가 들어갑니다. H1/H2 M2 체결 공간, 열 보호 부품의 간격과 JM1 접점부 모델의 겹침을 측정했습니다. STEP·DXF와 FFC 길이 계산을 함께 제공하며 실제 삽입·체결·케이블 공차는 시험 조립에서 확인합니다. [모델 근거와 높이 한계](3d-review.md) · [B1.10 장착 검토](../review/index.html#b1-12v-monitor)

## 전기·제조 상태를 읽는 기준

카드 내 USB-C는 이미 상세 CAD에 구현되어 있습니다. X61에서 분리한 카드의 시험용이며 기본 전류/A-to-C에서는 브리지 전용입니다. USB FPGA 주전원은 CC 고전류 광고와 USB configured 상태를 함께 요구합니다. [USB 하드웨어](usb-c-hardware-design.md), [전원 선택](card-source-selection.md).

A3는 과거 raw PG만 사용하던 전원 사슬을 정밀 감시기와 별도 논리로 보완했습니다. `ALL_RAILS_OK`는 FPGA의 7개 rail과 입력 감시를 통과한 신호이며 LED·reset·JTAG 허용에 사용합니다. 동적 고장·리플·기동 파형은 실측 대상입니다. [전원 설계와 계산 범위](card-power-design.md).

가속카드는 맞춤 8층 단면과 접점 완성 두께 1.00±0.10 mm를 요청합니다. 벤치는 JLC04161H-3313 4층/nominal 1.6 mm를 사용합니다. [카드 제조 조건](card-fabrication-requirements.md) 벤치의 차동·귀환·전압강하 검사도 완료된 상태입니다. 최종 공정·임피던스 쿠폰·SI/PI·DFM 및 실물 시험을 별도로 확인합니다. [B1 배선](bench-routing.md), [CAM 검토](artwork-review.md).

## 산출물과 정본

A3 NTC의 이전 견적 ZIP에는 TPS259470A, TH1, TLV1812와 TPS3897A를 사용하는 KiCad 원본이 있습니다. 이전 TMP303C·TMP302·Q1 시험판의 변경 이유는 Git 이력과 당시 검토 문서에서 확인합니다. [A3 NTC 초도 견적](manufacturing/a3-ntc-first-article.md) · [저상형 판본별 회로·BOM·CAM·STEP](a3-u2-low-profile.md)

| 위치 | 용도 |
|---|---|
| `hardware/x61_accel_a3/`, `hardware/b1-12v-monitor/` | 이전 A3 SPI·B1.10 KiCad 원본 |
| `hardware/pcie_interface_bench/` | B1.2 이전 기준판 KiCad |
| `hardware/x61_accel/`, `docs/schematics/history/`, `docs/archive/a3-baseline/` | 이전 A3 기준판, 당시 회로도와 CAM |
| `review/data/schematics.json` | PDF·페이지·이미지·KiCad 원본 연결 |
| `review/data/models.json` | B1·이전 A3 모델 분류·경로·변환·DNP |
| `review/data/fabrication.json` | B1·이전 A3의 CAD 통계·DRC·CAM 재읽기 |
| 편집용 A3·B1 검토 ZIP | A3 NTC-RAMP R2의 `Hardware/Card/`·`Checks/`, B1.11 기본형의 `hardware/b1-cem-release-timer/`·`Verification/` |
| `review/data/review.json` | B1 비교 화면과 이전 기준판의 데이터 |
| `review/3d/bench-mechanics/mechanics.json` | 기구 좌표·부품·FFC 계산·입력 모델 |
| `docs/schematics/history/` | 이전 회로도 및 120 Ω 비교 기준 |
| `review/3d/`, `review/fabrication/` | B1 STEP·CAM과 이전 A3 기준판 자료. 이 경로의 `card-assembly.step`과 `card-review-*`는 기준판의 검증 재현에 사용 |
| `review/assets/` | PDF 페이지, 실제 3D, CAM 재읽기·CAD 비교 이미지 |

A3 NTC-RAMP R2와 B1.11을 편집할 때는 해당 ZIP을 풀고 그 안의 `.kicad_pro`를 엽니다. A3 NTC는 `Hardware/Card/x61_accel.kicad_pro`를 사용합니다. [A3 R2 편집 원본](../review/a3-ntc-push-pull/A3-NTC-RAMP-EVAL.zip) · [B1.11 편집 원본](../review/b1-cem-release-timer/B1.11-CEM-RELEASE-ENGINEERING.zip)

## NTC 아트웍 재생성

KiCad 9 Python에서 `scripts/reinforce_a3_ntc_padstacks.py`의 `--raw-feed`와 `--jtag`는 각각 해당 수정 직전의 견적 ZIP을 입력으로 받습니다. 기존 수정이 들어간 보드에 같은 변경을 반복하지 않습니다. 아래 명령은 현행 ZIP에서 판독 그림만 다시 만들 때 사용합니다. KiCad Python의 Gerbonara, Shapely, resvg-py 환경이 필요합니다.

```powershell
$KiCadPython = 'C:\Program Files\KiCad\9.0\bin\python.exe'
$Package = 'review/a3-ntc-push-pull/A3-NTC-FIRST-ARTICLE-RFQ.zip'
& $KiCadPython scripts/render_a3_ntc_review.py $Package build/ntc-review-check.zip
python scripts/build_review.py --refresh-index
```

첫 명령의 후보 ZIP과 기판·도면을 대조한 뒤 배포본을 갱신합니다. 두 번째 명령은 배포 ZIP에서 회로도, 3D, 17개 레이어, U1 좌표 대조와 비아 검토표를 불러옵니다.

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

RAMP R2와 기존 세 실장을 B1.11 기본형 및 10 nF 지그에 각각 대조하려면 KiCad Python에서 `scripts/check_a3_ntc_b1_interface.py --all-ntc-pairs --output docs/data/a3-ntc-b1-11-pairs.json`을 실행합니다. [여덟 조합의 접점과 방향](data/a3-ntc-b1-11-pairs.json)을 확인합니다.

기존 NTC 견적판과 B1.11 통합 실장의 커넥터·전원 핀은 KiCad Python으로 `scripts/check_a3_ntc_b1_interface.py --b1-11-options review/b1-cem-release-timer/B1.11-POPULATION-OPTIONS.zip --output docs/data/a3-ntc-b1-11-interface.json`을 실행해 대조합니다.

`audit_3d.py --apply-models`는 KiCad의 STEP 참조를 수정합니다. `audit_fabrication.py --board card` 또는 `--board bench`로 한 보드의 CAM을 검사할 수 있습니다. KiCad에서 A3 NTC 전체 18장과 발췌 4·7·8·14·15쪽, 14–18쪽을 PDF로 내보내고 초도 ZIP의 `Schematic/`을 갱신합니다. `build_review.py --refresh-index`는 이 PDF들을 검토 화면 경로에 반영합니다. 직전 판에서 회로도 정리 절차를 재현하려면 커밋 `12ae96e`의 A3 NTC 초도 ZIP을 `scripts/redraw_a3_ntc_schematic.py`에 입력합니다.

CAD 생성·배치·라우팅 스크립트는 편집 정본을 바꾸므로 단순 미리보기 갱신에 실행하지 않습니다.
