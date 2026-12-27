# 저상형 A3 전원 감시·기동 검토

**NTC 초도판**은 [실장별 8채널 감시 계산](data/a3-ntc-inrush.json)과 [기동·계측 절차](manufacturing/a3-ntc-inrush.md)를 사용한다. U43 SERDES·TX 문턱 상한은 기본 1.06464 V, 소량 1.07031 V다. 소량판의 R104·R105·R110·R111은 각각 2.70·2.40·2.70·2.40 kΩ이다. 이전판 동박의 국소 전압차와 과도 여유를 NTC판의 실측값으로 사용하지 않는다. [현행 회로도 14쪽](../review/a3-ntc-push-pull/A3-NTC-schematics.pdf#page=14)

## TMP303C 비교판

이전 A3의 Sheet 14–17과 PCB에서 **저전압 감시 8채널**, 넷타이를 거치는 감지선 7개, CORE 직접 분기 1개를 대조했다. 판정에는 전원 감시 회로도, 실제 감지 위치, 시제품 파형을 함께 사용한다. [전원 감시 Sheet 14](../review/a3-direct-monitor/A3-60R-schematic.pdf#page=14) · [CORE/SERDES Sheet 15](../review/a3-direct-monitor/A3-60R-schematic.pdf#page=15) · [시퀀서 Sheet 16](../review/a3-direct-monitor/A3-60R-schematic.pdf#page=16) · [감지점 Sheet 17](../review/a3-direct-monitor/A3-60R-schematic.pdf#page=17) · [실제 프로브 위치](../review/a3-direct-monitor/a3-tps3898-thermal-probe-map.svg)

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

## 실제 동박에서의 저전압 검출 여유

현행 8층 동박에서 전원 볼 49개와 실제 GND 볼 85개를 계산했다. 85°C, 외층 28 µm, 내층 24.9 µm, 홀 벽동 16 µm, 면 도전율 0.95배를 적용했다. J1의 GND 접점 14개를 공통 기준으로 두고 FPGA 귀환 전류 0.52 A를 그 85개 볼에 임의의 비음수 분포로 나눴다. 각 전원 볼의 부하 분포와 접지의 최악 조건을 독립적으로 취했다. 전원과 GND에 각각 두 메시를 사용했다. 내층 랜드 보강 후 접지 모델은 최대 삼각형 면적 0.024/0.012 mm²로 다시 풀었고, 두 접지 메시의 전달저항 원소 최대 차이는 0.288 mΩ이었다. [볼별 계산과 검사 조건](data/a3-voltage-sense-spatial.json)

| 레일 | 최소 하강 문턱과 부하 하한 차이 | 감지점에서 다른 볼까지 전원 손실 | 최악 귀환 전위차 | 남는 정적 검출 여유 |
|---|---:|---:|---:|---:|
| IO_1V8 | 10.325 mV | 1.620 mV | 4.970 mV | +3.735 mV |
| CORE_1V1 | 12.331 mV | 2.419 mV | 5.486 mV | +4.425 mV |
| SERDES_1V1 | 6.651 mV | 0.000 mV | 5.568 mV | +1.083 mV |
| RX_1V1 | 7.454 mV | 0.000 mV | 5.491 mV | +1.962 mV |
| TX_1V1 | 6.651 mV | 0.485 mV | 5.489 mV | **+0.677 mV** |
| AUX_2V5 | 12.615 mV | 2.122 mV | 4.716 mV | +5.776 mV |
| SERDES_2V5 | 12.615 mV | 0.000 mV | 4.351 mV | +8.263 mV |

귀환 계산에는 감시기 GND와 분압 하단의 GND를 각각 넣었다. 상·하단 비를 `k`라고 하면 등가 기준의 GND 전압은 `(1+k)·V감시기GND − k·V분압하단GND`다. 표의 0.000 mV는 양전원 쪽에서 계산한 추가 최악 손실이며, 경로 자체의 총 전압 강하와는 별개다. RX·SERDES AUX의 하한은 프로젝트에서 사용하는 1.045 V와 2.375 V다. 계산은 슬롯 전원 모드의 느린 전압 저하에 적용한다. 케이블·커넥터, FPGA 패키지 내부, AC 귀환과 측정 오차는 실측에서 확인한다. [Lattice 권장 전압](https://www.latticesemi.com/api/document/download?id=50461#page=51) · [현행 1.1 V 부하 스텝 모델](a3-current-pdn.md)

TX는 T10에서 감지하지만 T7에서 0.485 mV 낮아질 수 있다. 시제품에서는 C80과 C161을 모두 차동으로 계측하고 TP37을 함께 잡는다. 실제 측정 오차가 여유에 걸리면 판정을 보류한다. 10 MΩ 프로브를 비교기 입력에 연결하면 입력 보호 채널의 환산 문턱이 약 2.33 mV, IO는 1.34 mV 이동하는 계산이다. 평상시 문턱 측정은 분압기 입력 쪽 전원 노드에서 한다. 비교기 입력을 계측할 때는 프로브 부하를 별도로 반영한다. 하면의 아홉 쌍, 총 18개 패드 중심은 초도품의 하면 동박·마스크·페이스트 Gerber에서도 확인했다. [측정 위치](../review/assets/manufacturing/a3-rail-sense-probes.svg) · [초도품 판정](manufacturing/a3-rail-first-article.md)

### 60 Ω 실장의 TX 저전압 복귀

U43이 저전압을 검출하면 TP37이 LOW로 내려가 U22가 U5의 AUX 전원과 FPGA 구성을 차단한다. 입력과 IO가 유효한 TX 단독 고장에서는 U3가 CORE를 계속 공급한다. TP37 복귀 → U5 재기동 → AUX 정상 → TP5 → TP1 순서와 중간에 다시 떨어지는지를 계측한다. 증가하는 TX 전압은 C80과 C161에서 동시에 읽는다. C144 470 pF의 RT 지연은 **전형 5.66 ms**다. U43의 최대 40 µs 하강 지연은 비교기 과구동 10% 조건에서 규정된다. T7의 운용 하한까지 내려갔을 때 모델의 과구동은 기본 실장 0.07%, TX 저항 교체안 0.37%이므로 실제 글리치 폭과 복귀 지연은 실물에서 측정한다. [FB5 분리 시험](manufacturing/a3-rail-first-article.md#tx-trip-and-restart-with-input-power-held-on) · [ADI LTC2962 전기 특성](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC2962-2963-2964.pdf#page=3)

| 60 Ω 실장 | T7 느린 저전압 검출 | 정상 시차 부하의 최저 U43 여유 | 부하가 안정된 뒤 T10 복귀 문턱 여유 |
|---|---:|---:|---:|
| 기본 | +0.677 mV | +4.968 mV · RX | +17.748 mV |
| R110/R111 2.70 kΩ / 2.40 kΩ 시제품 재작업 | +3.824 mV | +2.349 mV · T10 | +12.135 mV |
| 소량 견적 옵션 D 전체 | +3.824 mV | +1.578 mV · T10 | +11.364 mV |

느린 저전압 열은 현행 접지 모델을 사용한다. 정상 부하와 복귀 열은 TX 두 볼을 포함한 앞선 과도 계산의 결과다. 정적 복귀에는 DCR 8코너, 소스 5/35/45 mΩ, 총 300 mA 및 TX 합 60 mA를 만족하는 24개 부하 상태를 사용했다. 부하 스텝은 C25 세 조건을 비교하고 T10 최저 파형을 25 ns 간격으로 다시 계산했다. 복귀 표의 수치는 U3 출력이 이미 안정된 상태에 적용한다. 실제 U5 방전과 재기동, 패키지, 레귤레이터 루프 및 실장 후 편차는 시험에서 확인한다. 옵션 D 전체의 8,000시간 저항 드리프트 민감도는 정상 부하 여유가 −0.082 mV이고, TX 두 저항만 교체하는 경우 +1.204 mV다. 시제품은 기본 BOM으로 준비하고, 기존 랜드의 두 저항 교체 구성은 같은 부하에서 비교한다. [60 Ω 복귀 계산](data/a3-tx-recovery.json) · [초도 견적 자료와 별도 재작업 부록](../review/a3-60r-first-article-rfq.zip)

### 과전압 비교기와 Cff 선택

U42의 3.600 V 동작 상한과 슬롯 최대 3.597 V 차이는 **3 mV**다. U2의 OVLO 입력은 1.183–1.223 V로 규정된다. 이상적인 분압으로 가장 이른 차단을 3.597 V에 맞춰도 가장 늦은 차단은 **3.719 V**다. U20 SENSE4H를 AUX에 배정하는 구성을 검토했다. 이전 정상 상한 계산 2.6199 V를 허용하고 비교기 자체의 0.396–0.404 V 오차만 적용해도 가장 늦은 차단은 **2.673 V**다. 두 입력은 현행 회로에서 GND에 연결되어 있다. 상한 보호를 증명하려면 정상 입력 과도와 U42 자체의 전원 여유를 확인해야 한다. 센서 전원에 별도 1.8 V를 공급하는 U46 시험판은 기존 3 mV 조건을 해소하는 비교 구성이다. [TPS25947 전기 특성](https://www.ti.com/lit/ds/symlink/tps25947.pdf#page=9) · [TPS386000 전기 특성과 윈도 비교기](https://www.ti.com/lit/gpn/tps386000#page=7) · [U46 비교판](a3-thermal-rail-trial.md)

TPS62825A의 권장식은 `Cff × R하단 = 12 µs`다. 현행 U3/C10은 12.000 µs, U4/C6은 R7∥R138을 반영해 11.775 µs, U5/C15는 12.936 µs다. U5의 +7.8% 차이는 기동과 부하 해제 시험에 반영했다. 조정형의 Cff는 데이터시트 지정 부품이므로 기본 실장한다. U8은 제조사가 직접 특성화한 130 pF 시험점에 맞춘다. [TPS62825A 식 5 및 조정형 구성](https://www.ti.com/lit/ds/symlink/tps62825.pdf#page=12) · [TPS3808 RESET 타이밍](https://www.ti.com/lit/ds/symlink/tps3808.pdf#page=7)

## 전원과 PERST#의 시간 기준

`INPUT_OK`가 풀리는 시점은 U42의 현행 온도 조건을 U44가 확인한 시점과 U20의 VIN 복귀 확인 시점 중 늦은 쪽이다. U42 최초 변환 **20–35 ms**는 C151 양단에서 VS가 1.4 V를 넘은 시점부터, U20 CT2의 **6.957–12.426 ms** 모델은 NT8에서 입력 복귀 문턱을 넘은 시점부터 계산한다. 출력 허가 뒤 IO → CORE 그룹 → AUX 그룹 → U8 RESET 해제의 지연 비교 합계는 **20.751 ms**다. 두 시작점을 같게 놓은 비교는 **55.751 ms**이며, 후속 U20 두 단계에 0.5 ms씩 더한 예시는 **56.751 ms**다. 이 수치에 실제 전원·레일 상승, U44, 풀업, 구성 및 SERDES 준비 시간이 더해진다. U8 C152는 TI Rev. N의 **130 pF** 시험값으로, 시험 조건의 RESET 해제 범위는 **0.75–1.75 ms**다. C152에 프로브를 직접 대면 기생 용량이 추가되므로 TP5와 TP1의 시간차를 측정한다. [현행 기동 모델](power-startup-timing.md) · [TMP303 최초 변환](https://www.ti.com/lit/ds/symlink/tmp303.pdf#page=10) · [TPS3808 §6.6](https://www.ti.com/lit/ds/symlink/tps3808.pdf#page=7)

A3의 `PROGRAM_N`은 전원 감시기가 제어하고, U1의 `PERST#`는 U7을 거쳐 호스트를 따른다. Mini Card의 전원 유효→PERST# 최소 **1 ms**와 REFCLK 안정→PERST# 최소 **100 µs**, 일반 CEM의 전원 유효→PERST# **100 ms**, Gen1/Gen2 Fundamental Reset 종료→Detect 최대 **20 ms**는 따로 판정한다. 55.751 ms 계산만으로는 X61에서 호스트 PERST# 해제와 실제 Detect의 관계를 알 수 없다. B1에서 DUT 전원을 먼저 투입한 시험과 X61의 동시 기동을 각각 기록한다. [Mini Card Table 3-2](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=44) · [CEM PERST# 시간](https://docs.amd.com/r/en-US/pg054-7series-pcie/Configuration-Access-Specification-Requirements) · [PCI-SIG Detect 기준](https://pcisig.com/PCI%20Express/ECN/Base/RelaxedDetectTiming)

## 초기 계측 묶음

| 시험 | 같은 시간축에 놓을 측정점 | 확인할 동작 |
|---|---|---|
| B1 전원만, 정상 온도 | B1 TP8–TP9 션트, A3 C134.1–.2, TP7, TP35, TP9 | 입력 강하와 돌입, 최초 IO 허가 및 레일 상승 |
| 과열 차단·냉각 복귀 및 고온 재인가 | U42 표면, U1 상면, C151.1–.2, R167.2, TP35, U4.1, TP9, TP1 | 60/50°C 명목 판정, 50–60°C 재인가, 62°C 초과에서 IO 상승·유효 EN 펄스 유무 |
| 저전압 후 복귀 | TP33, TP7, R167.2, TP35, TP36/37/38, TP5, TP1 | 센서는 정상인 상태에서 CT2 및 단계별 복귀 확인 |
| SPI·Gen1 기동 | U6.8 또는 인접 C22 양단, R23.2, TP1/2/3, B1 TP2 또는 X61 장착 E.1·D.2 R5.1과 U7.5(이전 R4.10은 U7.2와 R4.2), REFCLK·Detect | 플래시 전원 유효, SPI 선택, FPGA 구성, 두 PERST#와 링크 진입 |

채널 수가 부족하면 여러 번 반복해 각 파형 묶음에 같은 기준 신호를 남긴다. CSV의 한 행에는 같은 기동에서 동시에 계측했거나 시간 정렬이 입증된 이벤트를 넣는다. 하면 부품에 붙이는 리드와 열전대 높이는 무전원 상태에서 간섭을 확인한다. 50–60°C 창 및 고온 재인가에서는 U42의 초기 OUT과 U44가 공유 INPUT_OK를 LOW로 유지하는지 별도로 확인한다. 슬롯에서 분리한 A3만 USB-C로 시험한다. [A3·B1 전체 시험 절차](a3-b1-bring-up.md) · [열 차단과 합격 조건](thermal-environment-design.md#조립품-시험과-합격-조건)
