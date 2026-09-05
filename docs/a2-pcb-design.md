# A2 PCB 회로 및 배치

2026-09-05. 대상은 일반 X61, WLAN 옆 WWAN 추정 Mini PCIe 슬롯, SATA2 unlock BIOS, **64비트 Linux**입니다. 이번 단계는 PCB 하드웨어만 진행했습니다. 기존 FPGA 소프트웨어는 수정하지 않았습니다.

## 현재 구현

KiCad 프로젝트에 9장 회로도와 152개 부품을 넣었습니다. FPGA 381볼 전체, 카드 접점, 전원, 구성 플래시, JTAG, 리셋, 클록 및 디커플링을 실제 넷으로 연결했습니다. PCB에는 앞뒤 부품 배치, 스위칭 노드 6개 선분, 입력 커패시터 GND 연결 3개 선분·비아 3개, 내부 GND 영역 2개가 있습니다. **나머지 배선은 진행 중이며 제작 데이터가 아닙니다.**

| 회로도 | 내용 |
|---|---|
| x61_accel | 카드 접점, PCIe TX/RX, reference clock, PERST 변환 |
| power | 입력 전류 제한, 3개 buck, power-good 및 reset supervisor |
| configuration | FPGA 구성 핀, SPI IO0–3, 플래시, JTAG, 시험 패드 |
| fpga_supply | FPGA 전원 및 GND 전체 볼 |
| filters | 아날로그 필터와 bank별 bulk capacitor |
| decoupling | 연결한 전원 볼마다 100nF, 총 49개 |
| debug | PWR/PG/DONE LED 및 감시 버퍼 |
| unused_io / unused_io_2 | 미사용 I/O, NC 및 RESERVED 처리 |

## 디버깅 보강

PWR/PG/DONE LED 3개와 Schmitt 입력·open-drain 구동 회로를 debug 시트에 추가했습니다. NC 252핀은 핀별 목록으로 추적합니다. [디버깅 및 USB-C 검토](debug-and-usbc.md)에 측정 절차와 카드 분리 상태에서 사용하는 카드 내 USB-C 전원·프로그래밍 포트 추가안을 기록했습니다. USB-C 상세 회로는 아직 CAD 구현 전입니다.

## 자료로 결정한 PCIe 연결

Mini Card CEM Rev1.2 [S13] 및 ECP5 자료 [S11, S12, S15, S16]를 설계 기준으로 사용합니다. 표준으로 결정할 수 있는 연결은 X61 측정을 기다리지 않고 구현했습니다. WWAN이라는 슬롯 용도만으로 PCIe를 USB로 대체하지 않습니다.

| 카드 접점 / 회로 | FPGA / 부품 | A2 연결 |
|---|---|---|
| J1.33/31 HOST_TX +/- | U1.Y5/Y6 | FPGA 수신으로 직결하는 넷; 외부 RX capacitor 추가 없음 |
| J1.25/23 HOST_RX +/- | U1.W4/W5 | C1/C2 100nF를 거쳐 FPGA 송신 연결 |
| J1.13/11 REFCLK +/- | U1.Y11/Y12 | R1/R2 49.9Ω shunt 후 C3/C4 100nF AC coupling |
| J1.22 PERST# | U7 → U1.R1 | SN74LVC1G07, 1.8V pull-up을 사용한 비반전 open-drain 변환 |
| J1.7 CLKREQ# | R3 0Ω → GND | 초기 시험용 지속 clock request |

클록 회로는 HCSL 입력을 가정한 프로젝트 설계입니다. SERDES reference 입력의 **내부 DC bias 활성화 / 내부 종단 Hi-Z**가 이 외부 종단 구성의 조건입니다. 내부 100Ω까지 함께 켜는 구성을 전제로 하지 않습니다. 이는 하드웨어 연결 조건의 기록이며 이번 단계에서 FPGA 설정 코드를 작성하지 않았습니다. 실제 host 출력에 이미 다른 종단이 있다면 R1/R2 실장 조건을 다시 검토합니다. 데이터 수신기의 PCIe 종단 설정과 reference clock 종단 설정은 별개입니다.

R3은 기동 시 clock 요청을 구성 완료에 의존하지 않도록 한 시험용 strap입니다. 동적 CLKREQ#/저전력 clock 제어를 구현한 회로가 아니므로 전체 전원 관리 적합성을 주장하지 않습니다. 완전한 모바일 전원 관리가 필요하면 이 자리에 기본 asserted 상태를 보장하는 제어 회로를 설계합니다.

미사용 SERDES CH1은 RX 입력 접지, TX 출력 개방, 전용 RX 전원 T9 개방, TX 전원 T10 공급으로 처리했습니다. CH0와 공유하는 VCCA 및 VCCAUXA, REFCLK는 유지합니다. 일반 미사용 I/O는 NC이며 모든 미사용 bank VCCIO는 1.8V에 연결했습니다. RESERVED는 개방했습니다.

## 전원 및 구성 회로

`SLOT_3V3 → U2 TPS2553DBVR → VIN_PROTECTED → U4/U3/U5` 순서입니다. 슬롯 전압을 FPGA I/O에 직결하지 않습니다.

| 부품 | 기능 / 설정 |
|---|---|
| U2 TPS2553DBVR | 입력 제한, R13=30.1kΩ 1%; 계산상 약 0.786–0.945A, nominal 0.860A |
| U4 TPS62822DLCR | I/O 1.800V; 200k/100k 0.1% divider |
| U3 TPS62822DLCR | 코어 1.101V; 83.5k/100k 0.1% divider |
| U5 TPS62822DLCR | 보조 원전원 2.496V; 316k/100k 0.1% divider |
| U8 TPS3808G18DBVR | 1.8V 감시, core/aux PG를 MR#에 연결, CT 개방으로 nominal 20ms 지연 |
| U6 W25Q32JWZPIQ | 1.8V, 32Mbit, WSON-8 6×5mm; IO0–3 및 EP 접지 연결 |
| L1–L3 DFE201610P-R47M=P2 | 470nH ±20%, 해당 P-series 풋프린트 |
| FB1–FB5 BLM18PG121SN1D | 120Ω@100MHz, 최대 DCR 0.05Ω 후보 |

U4의 PG가 core/aux buck을 enable합니다. U3/U5의 open-drain PG를 묶어 supervisor MR#로 보내고, supervisor가 PROGRAM#을 유지합니다. PG의 검출 범위가 FPGA 권장 전압 범위의 정밀 검증을 대신하지는 않습니다. 종료·brownout 시 rail 간 방전 순서는 아직 검증하지 않았습니다. 부품값과 후보 MPN은 [BOM](../hardware/x61_accel/bom-a2.csv)에 있습니다.

구성 모드는 CFG[2:0]=010입니다. JTAG는 **1.8V VTREF 감지 방식**의 별도 pogo pad 배열이며 표준 케이블 핀아웃을 주장하지 않습니다. J2의 1~6번은 VTREF, GND, TCK, TMS, TDI, TDO입니다. 외부 프로그래머가 VTREF에 전원을 공급하는 사용법은 설계하지 않았습니다. PROGRAM# pull-up은 supervisor 권고 범위에 맞춰 10kΩ로 정했고 상승 시간을 확인해야 합니다. 플래시 구성 시간과 PCIe 열거 준비 시간의 관계는 하드웨어 시험 항목입니다.

초기 저전력 시험 예산은 core+1.1V analog 합계 0.85A, 2.5V 계통 0.10A, 1.8V 계통 0.10A로 두었습니다. 이는 전력 추정 결과가 아닌 **시험 목표 할당량**입니다. 출력 합계 약 1.365W, 효율 85% 및 보호 스위치 뒤 2.85V 가정에서 입력 약 0.564A입니다. 기동 전류와 실제 FPGA 부하가 이 예산에 맞는지 검증해야 합니다. 특히 ferrite의 DC 전압 강하와 아날로그 잡음 예산은 아직 닫히지 않았습니다.

## 배치와 남은 배선

Full-Mini 30×50.95mm, nominal 1mm, 6층 기구를 유지했습니다. 앞면은 상부 전원부·중앙 FPGA·하부 PCIe 주변 회로, 뒷면은 플래시·pull-up·디커플링입니다. 내부 In1/In4에는 GND 영역을 추가했으며 접점 아래쪽까지 무조건 연장하지 않았습니다. 모든 GND 볼이 아직 plane에 배선된 것은 아닙니다.

높이는 Mini Card 그림 2-6의 앞면 2.4mm / 뒷면 1.35mm 한도를 적용했습니다[S13]. U1 caBGA381 최대 높이 1.76mm는 앞면 한도 이내입니다[S24]. 뒷면 플래시는 초기 SOIC 후보의 최대 1.75mm가 한도를 넘으므로 **WSON-ZP 최대 0.80mm로 변경**했습니다[S21]. WSON exposed pad는 GND에 연결하며 열린 via-in-pad를 두지 않습니다. 나머지 뒷면 수동부품도 조립 높이 1.35mm 이하를 구매 조건으로 유지합니다. 이 표준 높이 검토와 X61 내부의 국부 간섭 확인은 별개입니다.

현재 디커플링 배열은 배치 검토용입니다. BGA escape via 위치와 함께 재배치해야 합니다. 배선 도중 부품을 옮기는 것은 정상적인 다음 단계입니다. PCIe 및 reference clock 차동쌍은 아직 라우팅하지 않았습니다.

다음 순서로 진행합니다.

1. 조립 가능한 stackup/도금/미세패턴 조건을 선택하고 차동 100Ω에 맞춰 선폭·간격 산출.
2. 전원부의 VIN–CIN–PGND 루프, SW–L–COUT 루프 및 FB Kelvin 경로 완성.
3. BGA 전원/GND escape와 decoupling 배치 확정, 잡음·전압 강하 검토.
4. PCIe TX/RX 및 REFCLK 라우팅, 귀환 경로와 길이 편차 검토.
5. SPI/JTAG/reset 배선, 전체 ERC/DRC 및 제조 검토.

X61의 슬롯 연결·전원 공급 능력·BIOS 동작·높이 실측은 실기기 적합성 확인에 필요합니다. **이 확인을 위 회로·배선 설계의 중단 조건으로 사용하지 않습니다.**

## 검증

KiCad 9.0.7: ERC 오류/경고 0, 배치·현재 copper의 DRC 위반 0, 회로도–PCB parity 문제 0. 별도로 **미배선 연결 455건**이 남아 있습니다. 770개 numbered pad를 KiCad가 직접 내보낸 넷리스트와 대조했습니다. 381볼 집합 및 핵심 인터페이스 연결도 독립 검사했습니다. 이 결과는 기능·SI/PI·제조 통과가 아닙니다.

`scripts/validate.ps1`은 CAD 검사만 실행합니다. 생성 스크립트는 수동 편집한 CAD를 덮어쓰지 않도록 hash를 검사합니다. A2 이후 직접 KiCad에서 편집해도 되며, 수동 편집 후 초기 생성기를 무조건 재실행하지 않습니다.

![앞면 배치](previews/a2-front.png)

![뒷면 배치 — 앞면에서 투영한 방향](previews/a2-back.png)
