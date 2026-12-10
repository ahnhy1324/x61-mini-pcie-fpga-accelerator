# 카드 전원·정밀 저전압 감시 설계

현행 저상형 A3의 전원 회로는 [U20·U43 감시와 기동 검토](a3-power-monitor-review.md)에 있다. 현행 CORE 설정은 R9 8.66 kΩ과 R139 64.9 Ω, R10 10 kΩ으로 명목 **1.123494 V**다. 초도 FB3–FB5는 **TDK MPZ1608Y600BTD25**, 120 Ω 비교 원본은 **MPZ1608S121ATDH5**다. C147은 **2.2 nF**다. [초도 17장 회로도](../review/a3-direct-monitor/A3-60R-schematic.pdf) · [120 Ω 기준 회로도](schematics/history/x61-accelerator-A3-U2-low-profile-120R.pdf) · [현행 저상형 A3 전원 과도 검토](a3-current-pdn.md)

이 문서의 U20/U21 채널 표, 8.87 kΩ U3 설정과 Murata BLM 비드 기록은 이전 TPS2553 기준판의 설계 및 계산 이력이다.

이 문서는 `scripts/card_power_design.py`가 추가하는 실제 회로와 그 계산 조건을 설명한다. 모듈은 기존 전원 회로를 수정하고 정밀 감시기 2개, 논리 IC 1개 및 주변 부품을 포함한 **41개 부품과 3개 시트**를 추가한다. 보드 전체의 최종 배선·검사 상태는 [검증 결과](validation-results.md)와 실제 CAD를 기준으로 한다. 아래 전류와 리플 수치는 설계 운전 범위이며 임의의 FPGA 구성이 소비하는 최대 전력을 뜻하지 않는다.

## 기동과 고장 동작

슬롯/USB 선택 및 전류 제한을 지난 `VIN_PROTECTED`를 U20/U21 정밀 감시기와 U22 논리 회로의 전원으로 사용한다. 이 회로의 전원을 감시 대상인 IO rail에 연결하지 않는다.

```mermaid
flowchart LR
    V[VIN_PROTECTED 정상] --> I[IO 전원 허용]
    I --> IQ[IO 전압 재확인]
    IQ --> C[CORE 전원 허용]
    C --> CQ[CORE·SERDES·RX·TX 전압 재확인]
    CQ --> A[AUX 전원 허용]
    A --> AQ[AUX·SERDES AUX 전압 재확인]
    AQ --> R[ALL_RAILS_OK → U8 → PROGRAM_N 해제]
```

실제 논리는 다음과 같다. U20/U21의 각 채널은 개별 복귀 지연을 가지며, 동일 단계에 해당하는 open-drain 출력만 묶는다.

| 노드 | 실제 조건과 연결 |
|---|---|
| `INPUT_OK` | `VIN_PROTECTED` 분압 감시와 U42 과열 억제의 wired-AND → U4.EN |
| `IO_OK` | `IO_1V8` 감시 |
| `CORE_EN` | `INPUT_OK AND IO_OK` → U3.EN |
| `CORE_GROUP_OK` | `CORE_1V1`, `SERDES_1V1`, `RX_1V1`, `TX_1V1` 네 감시 출력의 wired-AND |
| `AUX_EN` | `CORE_EN AND CORE_GROUP_OK` → U5.EN |
| `AUX_GROUP_OK` | `AUX_2V5`, `SERDES_2V5` 두 감시 출력의 wired-AND |
| `ALL_RAILS_OK` | `AUX_EN AND AUX_GROUP_OK` → U8.MR, LED 감시 입력, USB JTAG 출력 허용 조건 |

IO 또는 입력 고장은 CORE와 AUX를 함께 비활성화한다. CORE 계열 고장은 AUX를 비활성화한다. AUX 자체 저전압은 FPGA를 리셋한 채 AUX regulator가 복구하도록 한다. 감시기는 고장 신호에 의도적인 추가 RC 지연을 넣지 않으며, 복귀 시에만 정해진 시간 동안 정상 전압을 확인한다. 기존 `PG_IO`, `PG_CORE`, `PG_AUX`는 관찰용으로 남기고 정밀 허용 신호와 연결하지 않는다.

IO를 먼저 올리는 조건과 SERDES VCCA를 VCCAUXA보다 먼저 올리는 조건은 Lattice의 전원 요구 사항에서 정했다. 이 자료가 요구하지 않는 고정된 역순 방전 시간이나 전원 간 시간 간격을 규격인 것처럼 만들지 않는다. 이 회로는 하위 단계의 **enable을 차단**하지만 모든 부하·잔류전압 조건에서 전압이 일정한 역순으로 0V가 된다고 주장하지 않는다. [Lattice ECP5/ECP5-5G 데이터시트, §2.14.2 및 §3.5](https://www.latticesemi.com/view_document?document_id=50461)

저상형 A3의 U42 TMP303C가 명목 60°C에서 과열 신호를 내면 U44 TPS3898A가 INPUT_OK를 LOW로 당긴다. 명목 50°C에서 냉각 복귀한다. 기존 TPS2553 기준판은 TMP302A가 INPUT_OK를 직접 구동했다. 센서의 위치·FPGA 접합온도 차이와 응답 지연을 확인해야 하며, 상세 연결과 기동 조건은 [열 설계](thermal-environment-design.md)에 기록했다. 현행 부하 전압 감시는 7개 구리 넷타이와 CORE 전용 분기에서 가져온다. [감지점과 배선](a3-power-monitor-review.md#저전압-문턱과-pcb-감지점)

## 정밀 감시 부품과 실제 핀

U20/U21은 **TPS386000RGPR**, U22는 **SN74HCS08PWR**다. 4채널 감시기의 독립적인 reset 출력을 사용하므로 뒤 단계가 꺼져 있다는 이유로 앞 단계가 켜지지 못하는 교착을 만들지 않는다. U22는 Schmitt 입력을 사용하여 100kΩ pull-up의 느린 상승을 받는다. [TPS386000 핀 표·전기 특성·Reset Delay Time](https://www.ti.com/lit/ds/symlink/tps386000.pdf), [SN74HCS08 핀 표·입력 특성](https://www.ti.com/lit/ds/symlink/sn74hcs08.pdf)

| 감시기 채널 | SENSE 핀 / CT 핀 / RESET 핀 | U20 측정점 → 출력 | U21 측정점 → 출력 |
|---|---|---|---|
| 1 | 10 / 5 / 15 | IO → IO_OK | RX → CORE_GROUP_OK |
| 2 | 9 / 4 / 16 | CORE → CORE_GROUP_OK | TX → CORE_GROUP_OK |
| 3 | 8 / 3 / 17 | SERDES 1.1 → CORE_GROUP_OK | SERDES 2.5 → AUX_GROUP_OK |
| 4 | 7 / 2 / 18 | AUX 2.5 → AUX_GROUP_OK | 입력 → INPUT_OK |

두 IC 모두 VDD14와 MR1은 `VIN_PROTECTED`, GND12와 EP21은 GND다. 미사용 SENSE4H6, WDI20과 제조사가 접지를 권장하는 NC11도 GND로 연결한다. VREF13과 WDO19는 의도적으로 미연결한다. CT2–5 중 C147을 제외한 7개는 1nF C0G 5%다. 입력 채널 U21 CT2의 C147은 과열 센서 기동 구간을 기다리기 위해 12nF C0G 1%를 쓴다. 다음 4.126ms 값은 1nF 채널 기준이다. 명목 재확인 지연은 4.126ms이며, 데이터시트의 CT 충전 전류·문턱과 커패시터 공차를 적용한 범위는 약 3.071–5.804ms다. 각 감시기에 100nF 바이패스를 둔다.

U22의 1/2→3은 INPUT_OK/IO_OK→CORE_EN, 4/5→6은 CORE_EN/CORE_GROUP_OK→AUX_EN, 9/10→8은 AUX_EN/AUX_GROUP_OK→ALL_RAILS_OK다. 미사용 입력12/13은 GND, 출력11은 NC, VCC14는 `VIN_PROTECTED`, GND7은 GND다. 단계 출력에는 INPUT_OK의 R116=91kΩ를 제외하고 100kΩ pull-up, push-pull 허용 출력에는 100kΩ pull-down을 둔다. U22의 2V 미만 동작을 논리 보장에 사용하지 않는다. 그 구간은 buck의 UVLO 하한보다 낮다.

U8 TPS3808G18은 VDD를 `VIN_PROTECTED`로 옮기고 SENSE는 IO rail에 유지한다. MR이 `ALL_RAILS_OK`를 받아 모든 rail이 정상인 뒤 PROGRAM_N을 해제한다. RESET은 기존 1.8V pull-up의 open-drain 도메인이다. CT에는 C152=130pF C0G 1%를 추가했다. 130pF 시험점의 해제 지연은 명목 1.25ms, 전기 특성상 0.75–1.75ms다. 전체 전원 기동 시간과 FPGA 구성 시간을 구분한 [기동 시간 검토](power-startup-timing.md)를 따른다. U8 단독의 고정 IO 문턱을 전체 FPGA rail 보호로 취급하지 않는다. [TPS3808 전기 특성 및 MR/CT 동작](https://www.ti.com/lit/ds/symlink/tps3808.pdf)

## 조정 전압과 저전압 문턱

전압 허용 오차·감시기 오차·히스테리시스·비드 손실이 함께 성립하도록 명목 전압을 약간 높였다. `CORE_1V1` 같은 net 이름은 전압 계열을 뜻하며 명목 수치는 아래 표다. U3/U4/U5는 모두 **TPS62825ADMQ 강제 PWM형**이다. 이름에서 A가 빠진 PSM형 또는 기존 TPS62822로 대체하면 경부하 조건의 계산이 성립하지 않는다.

| 전원 | regulator / 상단·하단 저항 | 명목 | 계산된 DC 하한–상한 | 할당한 리플 peak |
|---|---|---:|---:|---:|
| IO | U4 / R6 20.5 kΩ, R7 10 kΩ ∥ R138 523 kΩ | 1.853518 V | 1.828878–1.878275 V | 8 mV |
| CORE 및 1.1V 비드 입력 | U3 / R9 8.87 kΩ + R139 64.9 Ω, R10 10 kΩ | 1.136094 V | 1.122289–1.149943 V | 4 mV |
| AUX 비드 입력 | U5 / R11 12.9k, R12 3.92k | 2.574490V | 2.537801–2.611432V | 8mV |

위 DC 범위는 VFB 594–606mV, FB 누설 ±50nA를 보수적으로 적용한 자체 계산이다. C6/C10은 **1.2 nF C0G 5%**다. R138이 반영된 IO 하단 등가는 9.812 kΩ이며, C6의 TI 식 목표는 1.223 nF다. CORE 하단 10 kΩ에 대한 C10 목표는 1.200 nF다. [실제 PCB 보정과 전원 재계산](card-feedback-trim-tradeoff.md) AUX의 C15는 **3.3nF50V C0G2% GRM1555C1H332GE01D**이며3.92kΩ에서 목표3.0612nF를 반올림한 값이다. 실제RC12.936µs(+7.8%)와 실장 과도응답 검증 조건을 [AUX 적용 근거](card-aux-voltage-margin.md)에 기록했다. [TPS62825A, §4, §6.5, §7.3.1 및 §8.2.2.2](https://www.ti.com/lit/ds/symlink/tps62825a.pdf)

CORE·IO의 7개10k 하단은 Stackpole RNCF0402TKY10K0 0.01%/5ppm, R9는 TE RN73C1E8K87BTDF 0.1%/10ppm을 채택했다. 65 K 변화에서 기존 저항의 초기 공차와 TCR 합산값은 Stackpole 하단 ±0.0425%, R9 ±0.165%, 기존 감시 상단 ±0.2625%다. 신규 부품의 납땜열과 조합된 저항 오차는 위 보정 기록에 있다. 입력은 R114 YAGEO57.6k와 R115 Stackpole10k를 사용하며65K+각 제조사의 실제 납땜열 한도까지 포함한다. AUX는 R12 Panasonic ERA2VRW3921X 0.05%/10ppm과 R106/R112 Stackpole10k, R107/R113 KOA1.98k를 채택하고 65K 및 실제 제조사 납땜열 변화를 모두 포함한다. R11은 KOA12.9k 그대로다. 제조사 초기시험 기준·실제 높이·구매 경로는 [정밀도 개선 근거](card-divider-precision-review.md)에 기록했다. 부품 자체 온도 조건이며 FPGA junction이나 허용 board ambient와 같지 않다. CORE/IO 표의 초기공차+TCR 범위 밖에는 RNCF 납땜열±.05%와 노화 영향이 남는다. AUX 표에는 채택한 부품별 납땜열 한도를 이미 포함했지만, 어느 표도 무조건 생산·수명 합격을 뜻하지 않는다.

| 감시 대상 | 상단 / 하단 | 명목 falling | 최악 falling 하한–상한 | 최악 rising 상한 | FPGA 권장 하한 |
|---|---|---:|---:|---:|---:|
| IO | 33.6k / 10k | 1.744V | 1.721661–1.766424V | 1.810127V | 1.710V |
| CORE·SERDES·RX·TX 각각 | 16.7k / 10k | 1.068V | 1.054885–1.081157V | 1.107908V | 1.045V |
| AUX·SERDES AUX 각각 | 10k / 1.98k | 2.420202V | 2.387625–2.452996V | 2.513707V | 2.375V |
| 보호된 입력 | 57.6k / 10k | 2.704V | 2.656023–2.752408V | 2.820501V | buck 입력 하한 2.400V |

감시 계산에는 기준 396–404mV, 최대 10mV 히스테리시스와 입력 누설 ±25nA를 포함한다. FPGA 권장 상한은 CORE 1.155V, IO 1.890V, AUX 2.625V이며, 위 DC 상한에 할당 리플을 더해도 넘지 않는다. 식과 모든 개별 rail 결과는 `python scripts/card_power_design.py`로 재생성한다.

FB1–5는 0603 **BLM18SG121TN1D**를 사용한다. Murata 표의 초기 DCR 최대 25 mΩ은 지정 시험 후 상온 최대 35 mΩ과 구분한다. 아래 31.25 mΩ 표는 이전 예산 기록이다. 현행 모델은 R100·R102·R104·R108·R110의 KOA 초기 정밀도·65 K TCR·납땜열 편차를 적용해 85°C에서 비드 45 mΩ까지 정적 여유를 확인했다. [Murata §3·4·8.5](https://www.murata.com/products/productdata/8796738650142/ENFA0003.pdf#page=4) · [KOA RN73R 규격](https://www.koaspeer.com/pdfs/RN73R.pdf#page=2) · [현행 열간 계산](card-rail-drop-budget.md#페라이트-비드와-입력-스위치-열간-검증)

| 비드 뒤 측정점 | 할당 연속 전류 | 비드 DCR 손실 할당 | 추가 공통 구리·GND 등에 남는 예산 |
|---|---:|---:|---:|
| SERDES_1V1 | 100mA | 3.125mV | 4.308mV |
| RX_1V1 | 30mA | 0.938mV | 6.495mV |
| TX_1V1 | 60mA | 1.875mV | 5.558mV |
| AUX_2V5 | 80mA | 2.500mV | 13.594mV |
| SERDES_2V5 | 40mA | 1.250mV | 14.844mV |

**이 표는 배선 완료 측정값이 아니다.** 1.1V 비드 후단의 가장 작은 추가 예산은 약4.308mV다. AUX는 실제 공통+국소 구리와 불리한 GND 오차를 위 비드 차감 후 예산에 비교한다. 비드 손실을 다시 차감하지 않는다. 기존 감시 전류500µA 안에서 두 부하점 분압에 각각225µA, 나머지50µA를 배정하므로 C17→FB1/FB2의 긴 공급 경로 전류는 합계0.1205A다(각각0.080275/0.040225A). 분압의 명목 증분은 각각69.638µA이며225µA 전체를 새 추가 부하로 중복 계산하지 않는다. R11/R12 regulator feedback 명목 약153µA는 별도 국소 부하로160µA를 상계한다. C17의 총공급0.12066A 중 이160µA는 긴 비드 입력 경로를 흐르는 전류가 아니다. 그 소비전력은150mW overhead에 이미 포함되어 다시 더하지 않는다. 최종 접지 해석에서는 U5 GND에 묶어 놓았던160µA를 실제R12.2로 옮긴다. AUX falling 기본 여유12.625mV에서 FPGA·감시기 사이 전원 공간차와 GND 기준차를 모두 차감한다. 감시 분압 상단은 **FPGA 전원 구리의 실제 부하점**에서 Kelvin 연결한다. [실제 부품과 경계 계산](card-aux-voltage-margin.md)

정밀 DC 문턱은 느린 전압 저하를 FPGA 권장 하한보다 먼저 검출하도록 정했다. 감시기의 유한한 전파 시간과 급격한 단락까지 수학적으로 모두 보장한 것은 아니다. 데이터시트의 일부 빠른 응답 수치는 typical이므로 이를 보증 최대 지연으로 사용하지 않는다. 리플 할당 역시 아직 부품별 유효 용량 곡선·배선 기생 성분을 넣은 시뮬레이션 결과가 아니다. 이 설계는 기존 PG chain의 느슨한 문턱 문제를 해결하지만 이 계산만으로 모든 과도 상태 보호가 검증됐다고 표시하지 않는다.

2026-09-06 채택 5저항과 RAW 보강의 선행 검토는 고정 후보 `062aac4e42ea5153045d8b76e3c881db58509457fd4c252f0e29c4b9c887502f` 기준이다. 실제 RAW h=0.05mm와 GND h=0.2mm 및 보존된 후단 h=0.1mm 모델에서 AUX/SERDES2.5의 기동 잔여는1.954/3.697mV, falling 공간·GND 차감 잔여는5.577/7.400mV였다. 최대전압+리플+GND 상한2.619865V다. 이는 전원 경로 보강 및 제조사 납땜열 오차를 포함한 **부분 배선 snapshot 결과**이며 이후 신호 비아·zone 변화가 있는 최종 PCB에서 재계산한다. 기존 YAGEO R12의 공식 납땜열±(0.5%+0.05Ω)를 새 monitor 조합에 쓰면 기동이 실패하여 Panasonic 변경이 필요했다. [R12 선정과 오차 근거](card-r12-precision-procurement.md) · [현행 AUX 전압 여유](card-aux-voltage-margin.md)

## 전류와 열의 설계 운전 범위

기본 계산상 운전 범위는 CORE 출력 합계 **0.30A**(비드0.19A 포함), IO0.10A, AUX 부하 합계0.12A다. AUX 분압 추가≤0.5mA의 전력은 아래 overhead에 포함한다. 명목 출력 전력은0.833399W, DC 출력 상한에서0.844033W다. 이전0.90A 프로파일은 입력UV/손실 조건과 맞지 않아 현행 범위에서 제외했다. 각 buck의 정격2A를 동시에 사용하는 모드는 포함하지 않는다. [실제 적용값과 전체 전원 경계](card-input-operating-envelope.md)

효율75%, PWM/감시/LED/논리 overhead150mW, 각 접점50mΩ, mux 실효RON50mΩ, GND/리플 등40mV 조건에서 고정8층 e887의 SOURCE 축선 보수망과 실제폭 VIN망은 입력0.450415A다. 채택한 R115의65K·공식납땜열 및 감시wire10µV를 포함한 loaded 복귀 잔여는11.215mV, 최소fall에서 AUX dropout 잔여는10.400mV다. VIN pad spreading의 이상화와 미완성 배선 snapshot이라는 한계를 유지하며, 최종 구리가 같다는 증명 전에는 최종 제작 승인값으로 쓰지 않는다. [실제8층 입력 검토](card-input-eight-review.md)에 원본SHA·행렬·재현코드와 R115의 채택 이유를 보관했다. 이전6층의18.177mV는 당시 generic 입력오차±.25%를 적용한 역사적 비교다. 이들은 조립품 검증 기준이며 제조사 최악 보증이나 실측값이 아니다. main 입력 연속 할당0.70A와 CORE0.30A는 U2의 과전류 문턱 또는 정전류 제한값이 아니다. 실제 소비가 이 범위인지 rail 전류·입력·열 시험으로 확인한다.

USB 브리지 전류는 이 0.70A의 3.3V main 예산과 별도다. 루트 전원 선택 회로는 USB-C의 1.5A 이상 CC 광고와 구성 완료·비절전 조건이 모두 성립할 때만 FPGA main 전원을 허용한다. 기본 전류 USB 연결에서 브리지만 켜지고 FPGA가 꺼져 있는 상태는 의도된 동작이다. FPGA 소프트웨어 또는 사용자 FPGA 구성의 최대 토글율 분석은 이 작업 범위에 포함하지 않는다.

기본 범위의 FPGA rail DC 상한 약0.844W와 변환 손실도 작은 X61 카드에서 열 검증이 필요하다. CORE의 analog0.19A를 전부 배정하면 fabric 산술 잔여는0.11A이며 임의 구성의 실제 소비전력 예측은 아니다. FPGA junction 한계와 노트북 장착 환경을 만족하는 사용 범위만 승인한다.

## 패드와 PCB 제약

TPS62825A는 기존 TPS62822와 핀 호환이 아니다. 전용 `Texas_DMQ0006A_VSON-HR-6_1.5x1.5mm` footprint를 TI 도면 4222645/E에 따라 만든다. 왼쪽 Cu land는 0.7×0.35mm, 오른쪽은 1.1×0.30mm이며 마스크·paste는 사방 0.05mm 축소한 SMD land다. 1.5mm 본체, 높이 최대 1mm다. 대칭적인 6핀 WSON footprint로 치환하지 않는다.

U20/U21 전용 `Texas_TPS386000_RGP20_4x4mm_EP2.15mm`는 해당 TPS386000 데이터시트의 4207608-2/L 도면을 따른다. 20개의 1.0×0.28mm land, 0.5mm pitch, EP **2.15×2.15mm**, 4개의 0.9×0.9mm paste aperture를 사용한다. EP paste 면적은 약 70%다. KiCad의 이름이 비슷한 RGP0020D는 EP가 2.7mm여서 이 부품에 그대로 적용하지 않는다. EP는 GND이며 footprint에 미충전 via-in-pad를 추가하지 않았다. signal pad 마스크 확장 0.07mm의 최소 web은 0.08mm이므로 제조사의 mask web 능력을 함께 확인한다.

정밀 sense는 SW와 인덕터에서 떨어뜨리고, 분압 하단은 감시기 GND를 거쳐 해당 전원 기준면에 연결한다. buck 입력 capacitor–VIN/GND와 SW–인덕터–출력 capacitor의 전류 루프를 짧게 만든다. FB와 Cff는 SW 구리와 평행하게 길게 배선하지 않는다. 출력 커패시터는 명목 10µF 개수만으로 판정하지 않고 DC bias·공차·온도 적용 후 유효 용량과 ESR로 위 리플 예산을 만족해야 한다.

기계 한도는 카드 30×50.95mm, 접점 완성 두께1.00±0.10mm, 위2.4mm/아래1.35mm다. 현재 배선 후보는 **8층 a3_8l_custom_1oz_v1**이며 외층 안쪽 **In1/In6가 GND**, In3는 CORE, In4는 IO 전원면이다. In3/In4와 GND 사이에는 다른 구리층이 있으므로 GND 공간 투영을 인접 기준면·내층 임피던스 보증으로 사용하지 않는다. 이전 JLC06101H-3313 6층 계산에서 나온 외층100Ω 폭0.125/간격0.200mm 및 USB90Ω 폭0.143/간격0.150mm는 **역사적 출발 기하**다. [기존 제조사 계산 원본](../hardware/x61_accel/jlc-primary-sources/)을 보관하지만 현재8층 PCBWay 맞춤 단면의 공정 공차·100Ω/90Ω coupon 승인을 대신하지 않는다. [현재 단면과 제조 조건](card-fabrication-requirements.md)에 따라 최종 공장 확인이 필요하다. PCIe와 USB는 별도 규칙을 쓰며, layer 변경 시 인접 GND via를 둔다. sense와 논리 신호를 위한 배선을 PCIe return plane의 절개 이유로 사용하지 않는다.

## 생성기 통합과 검증 경계

호출 순서는 기존 시트 가독성 재배치, source 선택, USB 하드웨어, `card_power_design.add_to_design(globals())`, `card_capacitor_design.add_to_design(globals())`다. 새 전원 페이지 이름은 `power_sense_main`, `power_sense_analog`, `power_sequence`다. 모듈의 custom footprint 파일은 생성기의 hash 보호 `save()`를 통해 저장한다. [커패시터 선정 문서](card-capacitor-selection.md)는 정확한 품번, DC bias와 온도·공차를 반영한 용량 검토를 기록한다.

| 기존 부품 핀 | 이전 → 새 net 또는 번호 |
|---|---|
| U4.EN | VIN_PROTECTED → INPUT_OK |
| U3.EN | PG_IO → CORE_EN |
| U5.EN | PG_CORE → AUX_EN |
| U8.MR / U10.3 / TP5 | PG_AUX → ALL_RAILS_OK |
| U8.VDD / C21.1 | IO_1V8 → VIN_PROTECTED |
| buck EN / FB / GND / SW / VIN / PG | 이전 1/2/3/6/7/8 → 새 1/3/4/5/6/2 |
| 이전 buck NC4 및 중복 PGND5 | 6핀 부품에 없으므로 symbol·instance·연결에서 제거 |

TP35/36/37/38은 INPUT_OK/IO_OK/CORE_GROUP_OK/AUX_GROUP_OK, TP5는 ALL_RAILS_OK다. 기존 TP4는 raw PG_IO로 남는다. LED 의미는 전 rail 정상 여부이며 PCIe link 또는 FPGA 연산 성공을 의미하지 않는다.

모듈의 계산 assertion, Python 구문 검사, 두 custom footprint의 KiCad 로딩·전기 pad 번호 검사는 수행했다. RGP footprint는 전기 pad 21개와 paste 전용 pad 4개가 있으므로 총 shape 수를 전기 핀 수로 세지 않는다. 최종 보드의 ERC·netlist parity·DRC·배선 완료·3D 조립 간섭 검사는 통합된 CAD에서 별도로 기록한다. 이 문서에 그 결과를 선행하여 합격으로 적지 않는다.
