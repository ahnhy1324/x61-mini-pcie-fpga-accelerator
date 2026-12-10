# 회로도 검토 — 가속카드 A3 / 벤치 B1

초도 제작 검토 기준은 **A3 60 Ω 17장**과 **B1.9 9장**입니다. A3는 2쪽에서 U2 TPS259470A, 5쪽에서 FB3–FB5, 15–16쪽에서 C147과 U42/U44를 확인합니다. B1.9의 일반 PCIe 리셋은 8쪽, 공급원 전원 정상 입력은 9쪽입니다. [A3 초도 PDF](../review/a3-direct-monitor/A3-60R-schematic.pdf) · [B1.9 PDF](../review/b1-source-power-good/B1.9-schematic.pdf)

A3 초도 KiCad는 ZIP의 `Hardware/Card/`에, B1.9는 `Hardware/Bench/`에 있습니다. A3 120 Ω 비교 PDF와 초기 회로도는 `docs/schematics/history/`에서 판본 이름으로 확인합니다. [A3 초도 KiCad](../review/a3-direct-monitor/A3-FB3-FB5-60R-REVIEW-ONLY.zip) · [B1.9 KiCad](../review/b1-source-power-good/B1.9-CEM-ENGINEERING.zip)

저상형 A3의 XML 넷리스트에는 부품 313개와 넷 425개가 있으며, KiCad의 개별 NC 항목 274개를 포함합니다. A3와 B1의 KiCad 검사에서 ERC, DRC, 회로도–PCB 불일치와 미연결은 모두 0건입니다. [A3 초도 회로도·넷리스트·검사 ZIP](../review/a3-direct-monitor/A3-FB3-FB5-60R-REVIEW-ONLY.zip) · [B1.9 배선 검증](data/b1-source-power-good-checks.json)

## 회로도와 견적본 선택

| 검토 목적 | 열어 볼 자료 |
| --- | --- |
| 저상형 A3 편집과 120 Ω 비교 | [120 Ω 비교 회로도 17장](schematics/history/x61-accelerator-A3-U2-low-profile-120R.pdf) |
| 60 Ω 초도 조립과 가공 견적 | [초도 조립 회로도 17장](../review/a3-direct-monitor/A3-60R-schematic.pdf) · [초도 제작·조립 견적 ZIP](../review/a3-60r-first-article-rfq.zip) |
| 소량 조립 견적 | 초도 견적 ZIP의 `Quote-Option-Small-Lot/` 회로도와 BOM. U1과 저항 다섯 개를 별도 견적하며 그 문턱과 실측 조건을 함께 적용한다. [소량 견적 옵션](manufacturing/a3-small-lot-factory-option.md) |

## 첫 페이지와 파일을 읽는 방법

가속카드 1페이지는 **실제 PCIe 인터페이스 회로와 하위 시트 안내**를 함께 담습니다. 오른쪽의 16개 상자는 2–17페이지의 실제 `.kicad_sch`를 가리킵니다. KiCad 계층 탐색기 또는 PDF 페이지 번호로 이동합니다. 시트 사이의 같은 global net label은 전기적으로 연결되므로 안내 상자에 선이 없다고 실제 전원·신호가 NC인 것은 아닙니다.

[통합 검토 화면](../review/index.html)은 A3 초도판 17장과 B1.9 9장을 개별 선택할 수 있습니다. 각 시트에서 해당 페이지의 벡터 PDF와 같은 판본의 KiCad ZIP으로 이동합니다. PNG는 실제 KiCad PDF에서 렌더합니다. 페이지 제목·역할·파일 경로는 [목록 JSON](../review/data/schematics.json)을 기준으로 합니다.

| 카드 PDF | 회로 파일 | 내용 |
|---|---|---|
| 1 | `x61_accel.kicad_sch` | Mini PCIe lane·REFCLK·PERST, 2–17페이지 안내 |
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
| 16 | `power_sequence.kicad_sch` | U42 TMP303C → U44 TPS3898A, U22 AND 게이트, 전원 허가와 측정점 |
| 17 | `power_kelvin.kicad_sch` | 부하측 감지 위치와 일곱 개 구리 net-tie |

| 벤치 PDF | 회로 파일 | 내용 |
|---|---|---|
| 1 | `pcie_interface_bench.kicad_sch` | Pi 5 호스트 구성과 시트 안내 |
| 2 | `mini_socket.kicad_sch` | JH1→Mini PCIe lane·clock·sideband·DET_WAKE |
| 3 | `pcie_socket.kicad_sch` | JH2→일반 PCIe lane 0·clock·presence |
| 4 | `unused_connectors.kicad_sch` | 나머지 GND·미사용 lane·NC·기구 |
| 5 | `bench_power.kicad_sch` | 외부 DC·shunt·Kelvin 측정·LED |
| 6 | `cem_power_monitor.kicad_sch` | 3.3 V·12 V·선택형 AUX 감시 및 복귀 |
| 7 | `mini_power_monitor.kicad_sch` | Mini 3.3 V·1.5 V 감시 및 옵션 스트랩 |
| 8 | `cem_fast_reset.kicad_sch` | LT1715·REF3425, U12 복귀 지연, JC1.A11 PERST# 구동 |
| 9 | `cem_source_power_good.kicad_sch` | JG1 PWR_OK, U16 문턱과 히스테리시스, U17 소켓 전원 결합 |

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
| [11](../review/a3-direct-monitor/A3-60R-schematic.pdf#page=11) | U12의 미연결·기본 전류·1.5 A·3 A 상태표, U30으로 가는 OUT1과 R44/R45 뒤 브리지 경로 |
| [14](../review/a3-direct-monitor/A3-60R-schematic.pdf#page=14) | 0.400 V와 0.500 V 분압식, 레일별 U20/U43 입력 핀, U20 RESET1–4 출력 |
| [15](../review/a3-direct-monitor/A3-60R-schematic.pdf#page=15) | 나머지 분압기 입력 핀, U43 RT와 U20 CT2·CT3의 복귀 타이머, C166 DNP |
| [16](../review/a3-direct-monitor/A3-60R-schematic.pdf#page=16) | U20과 U44의 `INPUT_OK` 오픈드레인 결합, 센서 차단·복귀 문턱, U8 `PROGRAM_N`과 U7 호스트 리셋의 경로 |
| [17](../review/a3-direct-monitor/A3-60R-schematic.pdf#page=17) | 일곱 개 구리 넷타이와 CORE의 별도 감지 분기를 분압기 입력까지 추적 |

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

## 현재 검증과 출력

카드의 KiCad·ERC·DRC·CAM은 [초도 ZIP](../review/a3-direct-monitor/A3-FB3-FB5-60R-REVIEW-ONLY.zip)에서 확인합니다. B1.9의 [8쪽](../review/b1-source-power-good/B1.9-schematic.pdf#page=8)에서 U12의 RESET# 출력부터 U13과 U14로 이어지는 PERST# 해제 경로를 볼 수 있습니다. [9쪽](../review/b1-source-power-good/B1.9-schematic.pdf#page=9)에서는 JG1.1에서 R55, U16, U17까지와 U16의 기준 분압기를 도선으로 따라갈 수 있습니다. 입력 문턱과 반대편 시트의 핀도 표기했습니다. [B1.9 제작 검증](data/b1-source-power-good-checks.json) 이 검사는 실제 링크·임피던스 쿠폰·전력·열·기구 조립·제조 품질의 실물 판정과 구분합니다.

`scripts/export_review_schematics.py`가 실제 KiCad PDF·페이지 PNG·시트 목록·KiCad 원본 목록을 갱신합니다. [전체 재생성 절차](review-guide.md#재생성), [기구 M1](bench-mechanical-design.md), [3D 모델 상태](3d-review.md), [Gerber 검토](artwork-review.md).
