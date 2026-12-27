# 회로도 검토 — 가속카드 A3 / 벤치 B1

## 현재 검토할 회로도

가속카드는 **P2E E.1**을 선택한다. 1.5 V 감지 회로가 없는 D.2는 비교판이다. 로컬 서버는 설계 ZIP 안의 PDF를 직접 연다. [한 화면에서 보기](../review/index.html#p2e) · [실행 방법](review-guide.md)

| 구분 | 회로도 | 확인할 부분 |
|---|---|---|
| [R4.10-P2E E.1](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2E.zip) | `Drawings/P2E.pdf` 18장 | 1쪽 J1.48, 2쪽 U2.1 허가, 9쪽 R31, 10쪽 D6와 U48, 18쪽 R173. [계측점](../review/a3-ntc-push-pull/A3-P2E-probes.svg) |
| [무부하 계측 카드 M1.2](manufacturing/x61-cn10-probe.md) | [M1 회로도](../review/x61-cn10-m1/M1-schematic.pdf) 1장 | 6번 TP3, 28번 TP15, 48번 TP14는 각각 별도 넷 |
| [R4.10-P2D 비교판](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D.zip) | `Drawings/P2D.pdf` 18장 | 2쪽 C167 560 pF, 5쪽 C172 220 pF와 C173 10 nF·R184 15 MΩ 병렬, 15쪽 C144 100 pF와 C147 1 nF, 18쪽 R173 57.6 kΩ |
| 같은 PCB의 [X5R 실장 시험](manufacturing/a3-p2d-x5r.md) | 카드 ZIP의 `Assembly/X5R/P2D-X5R-2-5-15.pdf` 3장 | 기본판의 2·5·15쪽만 교체한다. C147은 820 pF다. 시험용 BOM과 CPL을 함께 사용한다. |
| [B1.14-M 지그](../review/b1-cem-release-timer/B1.14-M.zip) | `Review/B1.14-M.pdf` 10장 | 5쪽 R7, 7쪽 R28 8.20 kΩ과 R29 1.58 kΩ, R69.2에서 U23 출력까지의 연결을 확인한다. |

E.1의 [R173 교체 조건](manufacturing/a3-p2e.md)을 따른다. D.2의 [플래시와 IO0 경로](manufacturing/a3-p2d-spi.md), X5R 시험용 BOM과 E.1 제작 자료를 혼용하지 않는다. X5R 시험과 온도 설정 변경은 분리한다. 이전 회로도의 부품 번호가 같아도 값과 배선은 다를 수 있다.

## R4.10과 B1.12 비교 자료

**이전 기준판 회로도는 [NTC-RAMP R4.10 검토 ZIP](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4.zip)의 `Drawings/RAMP.pdf`입니다.** 18장 모두 표제란에 NTC-RAMP-R4.10으로 표시됩니다. 2쪽 U2.7의 C167 820 pF와 R180 348 kΩ, 5쪽 U47 TPS3895A·C172 100 pF·C174 100 nF와 U46 TPS22997·C173 10 nF, 15쪽 C144 220 pF, 18쪽 R173을 확인합니다. [회로도·실장 변경과 기동 비교](manufacturing/a3-ntc-r4.md)

당시 지그는 [B1.12 ZIP](../review/b1-cem-release-timer/B1.12-MINI-DELAY.zip)의 `Review/B1.12.pdf` 10장입니다. 검토 서버에서는 두 ZIP의 PDF를 곧바로 열 수 있습니다. [실행 방법](review-guide.md)

## 이전 견적 자료

이전 견적 기준은 **A3 NTC 18장**과 **B1.11 10장**입니다. A3는 2쪽에서 U2 TPS259470A, 16쪽에서 전원 허가와 `INPUT_OK`, 18쪽에서 TH1과 U45의 온도 판정을 확인합니다. B1.11은 8쪽에 CEM 리셋과 U22 타이머, 9쪽에 공급원 전원 정상 입력, 10쪽에 12 V 전용 감시 회로가 있습니다. [A3 NTC PDF](../review/a3-ntc-push-pull/A3-NTC-schematics.pdf) · [B1.11 PDF](../review/b1-cem-release-timer/B1.11-schematic.pdf)

A3 NTC KiCad는 초도 ZIP의 `Hardware/Card/`에, 소량형은 같은 ZIP의 `Small-Lot/Hardware/Card/`에 있습니다. B1.11의 기본형과 소켓별 전원 옵션은 각각의 ZIP에서 엽니다. [A3 NTC 초도 KiCad](../review/a3-ntc-push-pull/A3-NTC-FIRST-ARTICLE-RFQ.zip) · [B1.11 기본형 KiCad](../review/b1-cem-release-timer/B1.11-CEM-RELEASE-ENGINEERING.zip) · [B1.11 실장 옵션](../review/b1-cem-release-timer/B1.11-POPULATION-OPTIONS.zip)

A3 NTC의 XML에는 회로도 부품 326개와 넷 429개가 있고 조립 BOM에는 286개 실장 위치가 있습니다. A3 NTC 기본형·소량형과 B1.11의 ERC, DRC, 회로도–PCB 불일치와 미연결은 각각 0건입니다. [A3 NTC 넷리스트·검사 ZIP](../review/a3-ntc-push-pull/A3-NTC-FIRST-ARTICLE-RFQ.zip) · [B1.11 실장 조합 검증](manufacturing/b1-11-populations.md)

## 이전 회로도와 견적본 선택

| 검토 목적 | 열어 볼 자료 |
| --- | --- |
| 이전 A3 NTC 초도 조립 | [회로도 18장](../review/a3-ntc-push-pull/A3-NTC-schematics.pdf) · [초도 제작·조립 견적 ZIP](../review/a3-ntc-push-pull/A3-NTC-FIRST-ARTICLE-RFQ.zip) |
| A3 전원·열 및 P2 확대 | [전원·열 14–18쪽](../review/a3-ntc-push-pull/A3-NTC-power-thermal-sheets.pdf) · [P2 4·7·8·14·15쪽](../review/a3-ntc-push-pull/A3-NTC-P2-sheets.pdf) |
| A3 NTC 소량 조립 | 초도 ZIP의 `Small-Lot/` 회로도와 BOM. 산업용 U1과 저항 다섯 개의 주문 품번과 문턱을 확인합니다. [소량 실장과 조달](manufacturing/a3-ntc-first-article.md) |
| 이전 TMP303C와 120 Ω 비교 | [SPI 회로도 17장](../review/a3-spi-bias/A3-SPI-bias-schematic.pdf) · [120 Ω 비교 회로도](schematics/history/x61-accelerator-A3-U2-low-profile-120R.pdf) |

## 첫 페이지와 파일을 읽는 방법

가속카드 1쪽은 **PCIe 인터페이스 회로와 하위 시트 안내**를 함께 담습니다. 오른쪽의 17개 상자는 2–18쪽의 `.kicad_sch`를 가리킵니다. KiCad 계층 탐색기 또는 PDF의 상자를 클릭해 이동합니다. 시트 사이의 같은 글로벌 넷 라벨은 전기적으로 이어집니다. [A3 NTC 회로도 첫 장](../review/a3-ntc-push-pull/A3-NTC-schematics.pdf#page=1)

통합 검토 화면에서 A3 NTC 18장과 B1.11 10장을 엽니다. 이전 판본의 페이지 미리보기와 원본 경로는 별도 목록에 있습니다. [통합 검토 화면](../review/index.html) · [이전 판본 목록](../review/data/schematics.json)

| 카드 PDF | 회로 파일 | 내용 |
|---|---|---|
| 1 | `x61_accel.kicad_sch` | Mini PCIe lane·REFCLK·PERST, 2–18쪽 안내 |
| 2 | `power.kicad_sch` | 입력 보호, IO·core·aux buck, reset |
| 3 | `configuration.kicad_sch` | SPI 플래시, J2·FPGA JTAG net, strap·TP |
| 4 | `fpga_supply.kicad_sch` | FPGA 전원·GND 볼 |
| 5 | `filters.kicad_sch` | ferrite 및 bank bulk capacitor |
| 6 | `decoupling.kicad_sch` | 전원 볼별 100 nF |
| 7 | `unused_io.kicad_sch` | 미사용 I/O의 개별 NC |
| 8 | `unused_io_2.kicad_sch` | 나머지 I/O·reserved·NC |
| 9 | `debug.kicad_sch` | PWR·PG·DONE LED와 버퍼 |
| 10 | `source_selection.kicad_sch` | USB 전류 허가, USB 3.3 V, 슬롯 우선 mux |
| 11 | `usb_port.kicad_sch` | USB-C·CC 감지·ESD·USB 보조 전원 |
| 12 | `usb_bridge.kicad_sch` | FT232HQ·12 MHz 발진·구성 EEPROM |
| 13 | `usb_jtag.kicad_sch` | 1.8 V 변환·USB/J2 선택·무전원 격리 |
| 14 | `power_sense_main.kicad_sch` | IO·core·SERDES core·aux 정밀 감시 |
| 15 | `power_sense_analog.kicad_sch` | RX·TX·SERDES aux·입력 정밀 감시 |
| 16 | `power_sequence.kicad_sch` | U44 TPS3897A의 열 차단과 TP35, U22의 전원 허가와 구성 리셋 |
| 17 | `power_kelvin.kicad_sch` | 부하측 감지 위치와 일곱 개 구리 net-tie |
| 18 | `thermal_window.kicad_sch` | TH1, U45 TLV1812, R172/R173, 온도와 센서 고장에 따른 출력 |

| 벤치 PDF | 회로 파일 | 내용 |
|---|---|---|
| 1 | `pcie_interface_bench.kicad_sch` | Pi 5 호스트 구성과 시트 안내 |
| 2 | `mini_socket.kicad_sch` | JH1→Mini PCIe lane·clock·sideband·DET_WAKE |
| 3 | `pcie_socket.kicad_sch` | JH2→일반 PCIe lane 0·clock·presence |
| 4 | `unused_connectors.kicad_sch` | 나머지 GND·미사용 lane·NC·기구 |
| 5 | `bench_power.kicad_sch` | 외부 DC·shunt·Kelvin 측정·LED |
| 6 | `cem_power_monitor.kicad_sch` | 3.3 V·12 V·선택형 AUX 감시 및 복귀 |
| 7 | `mini_power_monitor.kicad_sch` | Mini 3.3 V·1.5 V 감시 및 옵션 스트랩 |
| 8 | `cem_fast_reset.kicad_sch` | LT1715·REF3425, U22 리셋 해제 타이머, JC1.A11 PERST# 구동 |
| 9 | `cem_source_power_good.kicad_sch` | JG1 PWR_OK, U16 문턱과 히스테리시스, U17 소켓 전원 결합 |
| 10 | `cem_12v_monitor.kicad_sch` | U18·C27과 12 V 전용 감시 |

`.kicad_pro`는 프로젝트 설정, `.kicad_sch`는 논리 연결, `.kicad_pcb`는 실제 배치·구리 배선입니다. PDF·PNG는 읽기용 출력이고 BOM·connectivity·NC 목록은 대조 자료입니다. 파일 이름에 유지된 `a2`를 현재 리비전 판정으로 사용하지 않습니다.

## 회로 표현과 검토

초기 A2 회로도는 핀별 net label에 치우쳐 전원·신호 흐름을 읽기 어려웠습니다. 주요 경로를 다음처럼 다시 그렸고 그 표현을 A3에서 유지합니다.

- 첫 페이지의 TX/RX·REFCLK는 커넥터→AC capacitor→FPGA 경로를 직접 따라갑니다. R1/R2 DNP와 PERST 변환도 표시합니다.
- 전원 페이지는 입력 보호·인덕터·출력 capacitor·feedback의 실제 wire를 보여줍니다. A3의 enable은 14–16페이지 정밀 감시 논리에서 옵니다.
- 구성 페이지는 FPGA→SPI 플래시를 연결하고 J2와 FPGA의 JTAG net 이름을 구분합니다. 둘은 13페이지 mux/격리 회로를 통해 연결되므로 J2와 FPGA를 직접 같은 net으로 합치지 않습니다.
- LED 페이지는 감시 입력·Schmitt 버퍼·open-drain 드라이버·전류 경로를 구분합니다.
- 벤치는 FFC→DUT의 lane·clock·제어를 경로별로 그리고 미사용 핀을 별도 시트로 분리합니다.

NC를 지워 ERC를 맞추지 않습니다. 부품·핀·net 연결 집합과 PCB pad를 독립 대조하고 일반 DRC와 미연결을 따로 읽습니다. Sheet 5의 비드·출력 커패시터와 I/O 병렬 바이패스, Sheet 10의 U30→U31→U32→L4와 슬롯 우선 분압기, Sheet 16의 U22A–E 및 TP35–38을 실제 도선으로 그렸습니다. 나머지 시트도 같은 제목 계층과 관련 시트 표기를 사용합니다. 보드의 기존 넷 이름을 유지하기 위해 미사용 U22D 출력의 단독 라벨과 NC 표시를 함께 뒀습니다. [Sheet 1·5·10·16 수정 전후](../review/a3-direct-monitor/a3-schematic-flow-comparison.png)

## USB·전원 감시 시트 읽는 순서

| 페이지 | 회로도에서 확인할 내용 |
| --- | --- |
| [11](../review/a3-ntc-push-pull/A3-NTC-schematics.pdf#page=11) | U12의 미연결·기본 전류·1.5 A·3 A 상태표, U30으로 가는 OUT1과 R44/R45 뒤 브리지 경로 |
| [14](../review/a3-ntc-push-pull/A3-NTC-schematics.pdf#page=14) | 0.400 V와 0.500 V 분압식, 레일별 U20/U43 입력 핀, U20 RESET1–4 출력 |
| [15](../review/a3-ntc-push-pull/A3-NTC-schematics.pdf#page=15) | 나머지 분압기 입력 핀, U43 RT와 U20 CT2·CT3의 복귀 타이머, C166 DNP |
| [16](../review/a3-ntc-push-pull/A3-NTC-schematics.pdf#page=16) | 열 허가 입력 `THERM_COOL`·`THERM_WARM`에서 U44, R116·TP35 `INPUT_OK`, U22 전원 허가까지 추적 |
| [17](../review/a3-ntc-push-pull/A3-NTC-schematics.pdf#page=17) | 일곱 개 구리 넷타이와 CORE의 별도 감지 분기를 분압기 입력까지 추적 |
| [18](../review/a3-ntc-push-pull/A3-NTC-schematics.pdf#page=18) | TH1의 전압과 R173 설정이 U45에서 비교되는 경로, 정상·고온/단락·저온/단선 상태표 |

## A3의 실제 추가 회로

| 항목 | 현재 동작 |
|---|---|
| USB-C | X61에서 분리한 카드의 외부 시험용 온보드 포트. 별도 외장 프로그래머로 대체한 설계가 아님 |
| USB 전원 허가 | CC 1.5 A/3 A 광고와 USB configured 상태가 함께 유효할 때 FPGA 주전원 허용. 기본 전류·A-to-C·suspend·미설정 EEPROM은 주전원 OFF |
| 소스 선택 | TPS2117의 슬롯 우선·역류 차단. 보호된 USB 3.3 V와 슬롯 3.3 V를 선택 |
| JTAG | FT232HQ MPSSE, 1.8 V 변환과 J2 경로 선택. FPGA rail 무전원·미정상 상태에서 target 출력 격리 |
| 정밀 전압 감시 | U20 TPS386000과 U43 LTC2962로 FPGA 7개 레일과 보호 입력을 감시. U22가 코어·보조 레일을 순차 허용 |
| 상태·reset | `ALL_RAILS_OK`→U8 MR·PG LED 감시·USB JTAG 허용. PWR는 선택된 입력, DONE은 FPGA 구성 완료 |

[USB-C 설계](usb-c-hardware-design.md), [소스 선택](card-source-selection.md), [전원 감시 설계와 공차 계산](card-power-design.md)에 실제 품번·핀·값·전류 예산과 미검증 조건이 있습니다. USB 브리지의 제조 EEPROM 설정은 FPGA 프로그램과 구분하며 FPGA 소프트웨어는 이번 작업에서 변경·실행하지 않습니다.

## 전원 순서와 brownout 범위

A2의 raw `PG_IO→PG_CORE→PG_AUX` 사슬은 정밀한 FPGA 저전압 보호를 보장하지 못했습니다. **A3는 그 회로에 정밀 감시기와 별도 enable 논리를 추가했습니다.** 현재 논리는 `INPUT_OK→IO`, `INPUT_OK AND IO_OK→CORE_EN`, `CORE_EN AND CORE_GROUP_OK→AUX_EN`, `AUX_EN AND AUX_GROUP_OK→ALL_RAILS_OK`입니다. 감시기는 `VIN_PROTECTED`에서 동작합니다.

TP4의 `PG_IO` 등 raw PG는 진단용으로 남고 TP5와 PG LED는 `ALL_RAILS_OK`를 관찰합니다. LED는 FPGA 계산이나 PCIe 링크 정상의 증명이 아닙니다. DC 임계·저항 오차와 리플 예산을 계산했지만 감시 지연·급격한 단락·부하 급변·종료 시 잔류전압·ferrite 뒤 파형은 실물 시험이 필요합니다. [현재 전원 계산](card-power-design.md), [Lattice 전원 조건 §2.14.2/§3.5](https://www.latticesemi.com/view_document?document_id=50461).

## 유지한 인터페이스 수정

R1/R2 REFCLK 션트는 기본 DNP이며, C3/C4 100 nF는 실장합니다. EXTREF 내부 bias를 사용합니다. 소스에서 종단되는 출력이 확인되면 입력 Hi-Z부터 계측하고, 필요하면 100 Ω 내부 차동 종단의 파형을 비교합니다. R1/R2를 실장할 경우 커패시터 앞의 호스트 쪽에 DC 귀환을 제공합니다. [X61 클럭 경로와 종단 판단](a3-pcie-signal-review.md#x61-wwan-클럭과-종단)

벤치 DET_WAKE는 host FFC 5 V의 3.6 kΩ/6.8 kΩ 분압으로 외부 DUT 전원과 독립합니다. host 5 V는 이 검출 회로만 공급하며 DUT rail에 연결하지 않습니다. DUT 전원은 전류 제한형 외부 PSU에서 공급하고 passive shunt로 측정합니다. PWR_EN은 감시 신호이며 전원 스위치가 아닙니다. 두 FFC의 고속 경로는 분리되어 있고 케이블을 전원이 꺼진 상태에서 이동합니다. [Raspberry Pi PCIe 커넥터 규격](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf), [B1 배선·전력 조건](bench-routing.md).

## 이전 견적 조립의 검증과 출력

카드의 `Checks/A3-NTC-schematic-review.json`에는 1·14–18쪽을 다시 그린 뒤 두 실장 옵션에서 수행한 넷·부품 필드·PCB 대조 결과가 있습니다. B1.11의 8쪽과 9쪽에서 `PERST#`의 타이머, 출력 버퍼와 공급원 정상 입력을 따라갈 수 있습니다. 실제 링크·임피던스 쿠폰·전력·열·기구 조립·제조 품질은 실물에서 판정합니다. [A3 NTC 초도 ZIP](../review/a3-ntc-push-pull/A3-NTC-FIRST-ARTICLE-RFQ.zip) · [B1.11 리셋 타이밍](manufacturing/b1-cem-release-timer.md)

`scripts/export_review_schematics.py`가 실제 KiCad PDF·페이지 PNG·시트 목록·KiCad 원본 목록을 갱신합니다. [전체 재생성 절차](review-guide.md#재생성), [기구 M1](bench-mechanical-design.md), [3D 모델 상태](3d-review.md), [Gerber 검토](artwork-review.md).
