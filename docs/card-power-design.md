# 카드 전원·정밀 저전압 감시 설계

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

U42 TMP302A는 명목 60°C에서 INPUT_OK를 low로 만들고 50°C에서 자동 복귀한다. 센서의 위치·FPGA 접합온도 차이와 응답 지연을 확인해야 하며, 상세 연결과 기동 조건은 [열 설계](thermal-environment-design.md)에 기록했다. 부하 전압 감시는 [8개 구리 net-tie](card-monitor-kelvin.md)를 통해 지정한 FPGA 부하 지점에서 가져온다.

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
| IO | U4 / R6 20.8k, R7 10k | 1.848V | 1.822315–1.873841V | 8mV |
| CORE 및 1.1V 비드 입력 | U3 / R9 8.87k, R10 10k | 1.1322V | 1.117806–1.146661V | 4mV |
| AUX 비드 입력 | U5 / R11 32.8k, R12 10k | 2.568V | 2.530959–2.605287V | 8mV |

위 DC 범위는 VFB 594–606mV, FB 누설 ±50nA를 보수적으로 적용한 자체 계산이다. 피드백 저항을 기존 값의 약 1/10로 줄였으므로 C6/C10/C15도 **1.2nF C0G 5%**로 바꾼다. 이 값은 제조사의 `Cff = 12µs / Rbottom` 식에 10kΩ을 대입한 결과다. [TPS62825A, §4, §6.5, §7.3.1 및 §8.2.2.3](https://www.ti.com/lit/ds/symlink/tps62825a.pdf)

모든 정밀 저항은 초기 0.1%, TCR 최대 25ppm/K 조건이다. 계산은 25°C에서 최대 60K 차이로 각 저항의 독립 오차를 ±0.25%까지 잡는다. 이것은 부품 주위 0–85°C 설계 범위이며, FPGA의 junction 온도 범위와 같다는 뜻이 아니다. 노화 오차는 별도 할당하지 않았으므로 더 큰 공차나 TCR 부품을 임의 대체할 수 없다.

| 감시 대상 | 상단 / 하단 | 명목 falling | 최악 falling 하한–상한 | 최악 rising 상한 | FPGA 권장 하한 |
|---|---|---:|---:|---:|---:|
| IO | 33.6k / 10k | 1.744V | 1.719082–1.769086V | 1.812855V | 1.710V |
| CORE·SERDES·RX·TX 각각 | 16.7k / 10k | 1.068V | 1.053603–1.082480V | 1.109264V | 1.045V |
| AUX·SERDES AUX 각각 | 50.5k / 10k | 2.420V | 2.384560–2.455692V | 2.516445V | 2.375V |
| 보호된 입력 | 60.4k / 10k | 2.816V | 2.774397–2.857905V | 2.928608V | buck 입력 하한 2.400V |

감시 계산에는 기준 396–404mV, 최대 10mV 히스테리시스와 입력 누설 ±25nA를 포함한다. FPGA 권장 상한은 CORE 1.155V, IO 1.890V, AUX 2.625V이며, 위 DC 상한에 할당 리플을 더해도 넘지 않는다. 식과 모든 개별 rail 결과는 `python scripts/card_power_design.py`로 재생성한다.

FB1–5는 동일 0603 크기의 **BLM18SG121TN1D**로 변경한다. 카탈로그 최대 DCR 25mΩ에 온도·짧은 배선 손실의 설계 여유 25%를 더해 31.25mΩ으로 계산한다. 이 25%는 제조사가 보증한 온도 계수가 아니라 이 보드의 손실 한도다. [Murata 부품 정보](https://www.murata.com/en-us/products/productdetail?partno=BLM18SG121TN1%23)

| 비드 뒤 측정점 | 할당 연속 전류 | 최대 할당 DC 손실 | 리플·오차·손실 적용 후 복귀 여유 |
|---|---:|---:|---:|
| SERDES_1V1 | 100mA | 3.125mV | 1.416mV |
| RX_1V1 | 30mA | 0.938mV | 3.604mV |
| TX_1V1 | 60mA | 1.875mV | 2.666mV |
| AUX_2V5 | 80mA | 2.500mV | 4.013mV |
| SERDES_2V5 | 40mA | 1.250mV | 5.263mV |

**이 표의 가장 작은 여유는 약 1.4mV다.** 따라서 ripple, 비드 뒤 배선 손실과 부하 한도를 느슨한 참고값으로 다룰 수 없다. 감시 분압 상단은 비드 앞 regulator 출력이 아닌 **FPGA 전원 구리의 실제 부하점**에서 Kelvin 연결한다. 필터 DC 손실이 위 한도를 넘거나 리플이 지정값을 넘으면 문턱·부품·배치를 다시 계산해야 한다.

정밀 DC 문턱은 느린 전압 저하를 FPGA 권장 하한보다 먼저 검출하도록 정했다. 감시기의 유한한 전파 시간과 급격한 단락까지 수학적으로 모두 보장한 것은 아니다. 데이터시트의 일부 빠른 응답 수치는 typical이므로 이를 보증 최대 지연으로 사용하지 않는다. 리플 할당 역시 아직 부품별 유효 용량 곡선·배선 기생 성분을 넣은 시뮬레이션 결과가 아니다. 이 설계는 기존 PG chain의 느슨한 문턱 문제를 해결하지만 이 계산만으로 모든 과도 상태 보호가 검증됐다고 표시하지 않는다.

## 전류와 열의 설계 운전 범위

초기 연속 연산 프로파일은 CORE 출력 합계 0.90A(비드 0.19A 포함), IO 0.10A, AUX 합계 0.12A다. 명목 출력 전력은 `1.1322×0.90 + 1.848×0.10 + 2.568×0.12 = 1.512W`다. 각 buck의 정격 2A를 동시에 사용하는 운전 모드는 입력 예산에 포함하지 않는다.

rail 변환 효율을 설계 가정 80%로 두면 1.890W가 필요하다. 강제 PWM형의 무부하 입력 전류는 IC당 **typical 8mA**이므로 3개 합계 24mA, 3.3V에서 약 79mW도 예산에 남긴다. 이를 부하 변환 손실과 중복 포함하고 LED·감시·논리용 12mA를 추가하면 입력 3.0V 기준 약 **0.67A**다. 운전 프로파일의 main 입력 연속 상한을 0.70A로 둔다. 이 계산의 효율·무부하 전류는 최악 보증값이 아니며, 최종 커패시터·인덕터와 실제 사용 프로파일의 전력 추정으로 다시 확인한다.

USB 브리지 전류는 이 0.70A의 3.3V main 예산과 별도다. 루트 전원 선택 회로는 USB-C의 1.5A 이상 CC 광고와 구성 완료·비절전 조건이 모두 성립할 때만 FPGA main 전원을 허용한다. 기본 전류 USB 연결에서 브리지만 켜지고 FPGA가 꺼져 있는 상태는 의도된 동작이다. FPGA 소프트웨어 또는 사용자 FPGA 구성의 최대 토글율 분석은 이 작업 범위에 포함하지 않는다.

약 1.5W의 FPGA 부하와 변환 손실은 작은 X61 카드의 열 조건에서 무시할 수 없다. 부품 주위 85°C 계산 범위, FPGA junction 한계 및 노트북 장착 환경을 만족하는 부하 범위를 최종 동작 프로파일로 관리해야 한다. 이 문서는 모든 fabric가 최대 토글하는 상태의 방열 완료를 주장하지 않는다.

## 패드와 PCB 제약

TPS62825A는 기존 TPS62822와 핀 호환이 아니다. 전용 `Texas_DMQ0006A_VSON-HR-6_1.5x1.5mm` footprint를 TI 도면 4222645/E에 따라 만든다. 왼쪽 Cu land는 0.7×0.35mm, 오른쪽은 1.1×0.30mm이며 마스크·paste는 사방 0.05mm 축소한 SMD land다. 1.5mm 본체, 높이 최대 1mm다. 대칭적인 6핀 WSON footprint로 치환하지 않는다.

U20/U21 전용 `Texas_TPS386000_RGP20_4x4mm_EP2.15mm`는 해당 TPS386000 데이터시트의 4207608-2/L 도면을 따른다. 20개의 1.0×0.28mm land, 0.5mm pitch, EP **2.15×2.15mm**, 4개의 0.9×0.9mm paste aperture를 사용한다. EP paste 면적은 약 70%다. KiCad의 이름이 비슷한 RGP0020D는 EP가 2.7mm여서 이 부품에 그대로 적용하지 않는다. EP는 GND이며 footprint에 미충전 via-in-pad를 추가하지 않았다. signal pad 마스크 확장 0.07mm의 최소 web은 0.08mm이므로 제조사의 mask web 능력을 함께 확인한다.

정밀 sense는 SW와 인덕터에서 떨어뜨리고, 분압 하단은 감시기 GND를 거쳐 해당 전원 기준면에 연결한다. buck 입력 capacitor–VIN/GND와 SW–인덕터–출력 capacitor의 전류 루프를 짧게 만든다. FB와 Cff는 SW 구리와 평행하게 길게 배선하지 않는다. 출력 커패시터는 명목 10µF 개수만으로 판정하지 않고 DC bias·공차·온도 적용 후 유효 용량과 ESR로 위 리플 예산을 만족해야 한다.

기계 한도는 카드 30×50.95×1mm, 위 2.4mm/아래 1.35mm다. 선정한 JLC06101H-3313 6층 stack은 외층 바로 안쪽 In1/In4를 GND 기준면으로 쓴다. 제조사 계산에서 외층 100Ω는 폭 0.125/간격 0.200mm, USB 90Ω는 0.143/0.150mm다. [제조사 계산 원본](../hardware/x61_accel/jlc-primary-sources/)을 보관했으며, 실제 가공의 임피던스 coupon과 완성 두께 0.9–1.1mm 보증은 별도 승인 항목이다. PCIe와 USB는 별도 규칙을 쓰며, layer 변경 시 인접 GND via를 둔다. sense와 논리 신호를 위한 배선을 PCIe return plane의 절개 이유로 사용하지 않는다.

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
