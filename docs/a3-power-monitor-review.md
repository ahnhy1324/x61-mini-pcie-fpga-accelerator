# 저상형 A3 전원 감시·기동 검토

현행 A3의 Sheet 14–17과 PCB에서 **저전압 감시 8채널**, 넷타이를 거치는 감지선 7개, CORE 직접 분기 1개를 대조했다. 판정에는 전원 감시 회로도, 실제 감지 위치, 시제품 파형을 함께 사용한다. [전원 감시 Sheet 14](schematics/x61-accelerator-A3-U2-low-profile.pdf#page=14) · [CORE/SERDES Sheet 15](schematics/x61-accelerator-A3-U2-low-profile.pdf#page=15) · [시퀀서 Sheet 16](schematics/x61-accelerator-A3-U2-low-profile.pdf#page=16) · [감지점 Sheet 17](schematics/x61-accelerator-A3-U2-low-profile.pdf#page=17) · [실제 프로브 위치](../review/a3-direct-monitor/a3-tps3898-thermal-probe-map.svg)

## 저전압 문턱과 PCB 감지점

아래 전압은 각 감시기의 GND를 기준으로 한 감지점 전압이다. 명목 하강 문턱은 `Vref × (1 + R상단 / R하단)`이다. U20은 0.400 V, U43은 0.500 V를 사용한다. 코너 계산에는 실장 저항의 초기 공차·65 K 온도 변화·저항당 납땜 편차 예산 0.05% + 0.05 Ω, 비교기 문턱·입력 전류를 적용했다. U20에는 복귀 히스테리시스 최대 10 mV를 반영했다. U43에는 문턱 히스테리시스 대신 입력 과도의 크기와 지속 시간에 따른 필터 및 RT가 적용된다. [TPS386000 §6.5·§8.3](https://www.ti.com/lit/ds/symlink/tps386000.pdf#page=7) · [LTC2962 전기 특성과 글리치 필터](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc2962-2963-2964.pdf#page=3)

| 레일과 실제 양전원 감지점 | 비교기 | 상단 / 하단 저항 | 명목 하강 | 코너 하강 범위 | 코너 복귀 상한 |
|---|---|---:|---:|---:|---:|
| IO 1.8 V · NT1, U1.P9 | U20.10 | 33.6 kΩ / 10 kΩ | 1.744 V | 1.720–1.768 V | 1.812 V |
| 보호 입력 · NT8, TP7 쪽 | U20.9 | 58.3 kΩ / 10 kΩ | 2.732 V | 2.694–2.770 V | 2.839 V |
| CORE 1.1 V · C71.1 분기 | U43.14 | 1.13 kΩ / 1 kΩ | 1.065 V | 1.057–1.073 V | 1.073 V |
| SERDES 1.1 V · NT3, U1.U6 | U43.15 | 2.40 kΩ / 2.15 kΩ | 1.058 V | 1.052–1.065 V | 1.065 V |
| RX 1.1 V · NT5, U1.T8 | U43.16 | (1 kΩ + 118 Ω) / 1 kΩ | 1.059 V | 1.052–1.066 V | 1.066 V |
| TX 1.1 V · NT6, U1.T10 | U43.13 | 2.40 kΩ / 2.15 kΩ | 1.058 V | 1.052–1.065 V | 1.065 V |
| AUX 2.5 V · NT4, U1.P15 | U20.7 | 10 kΩ / 1.98 kΩ | 2.420 V | 2.388–2.453 V | 2.514 V |
| SERDES AUX 2.5 V · NT7, U1.V11 | U20.8 | 10 kΩ / 1.98 kΩ | 2.420 V | 2.388–2.453 V | 2.514 V |

PCB 저장 동박에서 16개 감지 관련 넷의 패드 연속성을 확인했다. 그중 7개는 `KELVIN_*`, 8개는 `SENSE_*`, 1개는 RX 직렬 저항의 중간 접속이다. 6개 BGA 감지점의 랜드 중첩, TP7에서 NT8까지 F.Cu 연결, C71.1에서 R102.1까지 B.Cu–In5.Cu–B.Cu 경로를 각각 대조했다. `SENSE_SERDES_2V5`는 수평 투영 동박 길이 **54.806 mm**와 관통 비아 4개를 사용한다. 부하 스텝과 USB 동작 중 이 채널과 `AUX_GROUP_OK`를 함께 계측한다. 감지기 GND와 FPGA GND 간 전위차, 접점·포어의 전압 강하, 실제 리플은 위 코너 표에 추가로 적용한다. [측정 좌표와 동박 경로](data/a3-low-profile-power-probes.json) · [계산값과 넷리스트](data/a3-low-profile-pcie-startup-audit.json)

**과전압 검증 범위.** U20 SENSE4H와 U2 OVLO는 GND에 연결돼 있고 U43은 네 채널 모두 +ADJ 저전압 모드다. 현행 PCB에는 별도 과전압 차단 문턱이 없다. 1.1 V 계열 1.155 V, IO 1.890 V, 2.5 V 계열 2.625 V 상한은 레귤레이터 공차와 과도 응답을 포함해 시험한다. U42 TMP303C의 권장 전원 상한은 **3.600 V**이고 Mini Card 3.3 V +9%는 **3.597 V**다. 차이가 커넥터 기준 **3 mV**이므로 eFuse와 MUX의 명목 전압 강하만으로 U42 전원 여유를 인정하지 않는다. 상한 입력 시험은 B1 전류 제한 하에서 시작하고 C151 양단의 시동과 부하 해제 피크를 함께 확인한다. C151에서 계측 불확도를 포함한 피크가 3.600 V를 넘으면 상한 입력 조건을 통과 처리하지 않는다. U2의 명목 0.85 A 전류 제한은 입력 전압을 제한하는 기능과 별개다. [Mini Card Table 3-7](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=52) · [TMP303 §7.3](https://www.ti.com/lit/ds/symlink/tmp303.pdf#page=4) · [TPS25947 §7.3.3](https://www.ti.com/lit/ds/symlink/tps25947.pdf#page=26) · [Lattice 동작 조건](https://www.latticesemi.com/api/document/download?id=50461#page=51)

[U42 전용 1.8 V 회로 시험과 PCB 배치 검토](a3-thermal-rail-trial.md)

R9와 SERDES·TX 감시 저항의 소량 견적 후보를 넷리스트와 전압 코너에 대조했다. R9의 TCR을 10에서 25 ppm/°C로 넓힌 후보는 TX의 1.155 V 상한과 U43 감시 여유를 모두 소진해 제외했다. [0402 후보별 전압 코너와 공급 조건](manufacturing/a3-precision-resistor-options.md)

## 전원과 PERST#의 시간 기준

`INPUT_OK`가 풀리는 시점은 U42의 현행 온도 조건을 U44가 확인한 시점과 U20의 VIN 복귀 확인 시점 중 늦은 쪽이다. U42 최초 변환 **20–35 ms**는 C151 양단에서 VS가 1.4 V를 넘은 시점부터, U20 CT2의 **6.957–12.426 ms** 모델은 NT8에서 입력 복귀 문턱을 넘은 시점부터 계산한다. 출력 허가 뒤 IO → CORE 그룹 → AUX 그룹 → U8 RESET 해제의 지연 비교 합계는 **20.751 ms**다. 두 시작점을 같게 놓은 비교는 **55.751 ms**이며, 후속 U20 두 단계에 0.5 ms씩 더한 예시는 **56.751 ms**다. 이 수치에 실제 전원·레일 상승, U44, 풀업, 구성 및 SERDES 준비 시간이 더해진다. U8 C152는 TI Rev. N의 **130 pF** 시험값으로, 시험 조건의 RESET 해제 범위는 **0.75–1.75 ms**다. C152에 프로브를 직접 대면 기생 용량이 추가되므로 TP5와 TP1의 시간차를 측정한다. [현행 기동 모델](power-startup-timing.md) · [TMP303 최초 변환](https://www.ti.com/lit/ds/symlink/tmp303.pdf#page=10) · [TPS3808 §6.6](https://www.ti.com/lit/ds/symlink/tps3808.pdf#page=7)

A3의 `PROGRAM_N`은 전원 감시기가 제어하고, U1의 `PERST#`는 U7을 거쳐 호스트를 따른다. Mini Card의 전원 유효→PERST# 최소 **1 ms**와 REFCLK 안정→PERST# 최소 **100 µs**, 일반 CEM의 전원 유효→PERST# **100 ms**, Gen1/Gen2 Fundamental Reset 종료→Detect 최대 **20 ms**는 따로 판정한다. 55.751 ms 계산만으로는 X61에서 호스트 PERST# 해제와 실제 Detect의 관계를 알 수 없다. B1에서 DUT 전원을 먼저 투입한 시험과 X61의 동시 기동을 각각 기록한다. [Mini Card Table 3-2](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=44) · [CEM PERST# 시간](https://docs.amd.com/r/en-US/pg054-7series-pcie/Configuration-Access-Specification-Requirements) · [PCI-SIG Detect 기준](https://pcisig.com/PCI%20Express/ECN/Base/RelaxedDetectTiming)

## 초기 계측 묶음

| 시험 | 같은 시간축에 놓을 측정점 | 확인할 동작 |
|---|---|---|
| B1 전원만, 정상 온도 | B1 TP8–TP9 션트, A3 C134.1–.2, TP7, TP35, TP9 | 입력 강하와 돌입, 최초 IO 허가 및 레일 상승 |
| 과열 차단·냉각 복귀 및 고온 재인가 | U42 표면, U1 상면, C151.1–.2, R167.2, TP35, U4.1, TP9, TP1 | 60/50°C 명목 판정, 50–60°C 재인가, 62°C 초과에서 IO 상승·유효 EN 펄스 유무 |
| 저전압 후 복귀 | TP33, TP7, R167.2, TP35, TP36/37/38, TP5, TP1 | 센서는 정상인 상태에서 CT2 및 단계별 복귀 확인 |
| SPI·Gen1 기동 | U6.8 또는 인접 C22 양단, R23.2, TP1/2/3, B1 TP2 또는 X61 장착 A3 U7.2(F.Cu), R4.2, REFCLK·Detect | 플래시 전원 유효, SPI 선택, FPGA 구성, 두 PERST#와 링크 진입 |

채널 수가 부족하면 여러 번 반복해 각 파형 묶음에 같은 기준 신호를 남긴다. CSV의 한 행에는 같은 기동에서 동시에 계측했거나 시간 정렬이 입증된 이벤트를 넣는다. 하면 부품에 붙이는 리드와 열전대 높이는 무전원 상태에서 간섭을 확인한다. 50–60°C 창 및 고온 재인가에서는 U42의 초기 OUT과 U44가 공유 INPUT_OK를 LOW로 유지하는지 별도로 확인한다. 슬롯에서 분리한 A3만 USB-C로 시험한다. [A3·B1 전체 시험 절차](a3-b1-bring-up.md) · [열 차단과 합격 조건](thermal-environment-design.md#조립품-시험과-합격-조건)
