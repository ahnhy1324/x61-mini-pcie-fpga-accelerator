# A3 SERDES 전원 링잉과 감쇠 부품 배치 검토

120 Ω 페라이트 비드를 유지한 채 폴리머 커패시터를 병렬로 추가하는 구조를 검토했다. 커패시터의 ESR이 비드와 MLCC의 공진을 감쇠한다. **기존 8층 아트웍에서 가까운 무변경 실장 위치를 확보하지 못했다.** 이 회로는 외부 벤치 비교용으로 검토한다. [A3 전원 필터](card-serdes-filter-qualification.md) · [배치 검사 원자료](data/card-serdes-damper-placement.json)

## 300 mA 운전 범위와 시험 방법

U3의 **합계 300 mA**에는 CORE와 SERDES/RX/TX가 모두 포함된다. 각 아날로그 분기 상한은 100/30/60 mA다. 네 분기의 300/100/30/60 mA를 한 번에 더한 490 mA는 기존의 과부하 민감도이며, 정상 동작 결과와 구분한다. 한 분기씩 램프를 인가·해제하고, CORE의 잔여 전류가 다른 분기와 함께 바뀌는 경우도 계산했다. 각 분기 에지는 0.5/10 µs이며, 모든 분기의 시작·종료 전류 합계는 각각 300 mA 이하다. 한 시점에서 분기별 응답의 극값이 겹칠 수 있다고 가정하는 상계다. [입력 전원 운전 범위](card-input-operating-envelope.md)

계산에는 기판의 양극 동박 저항 행렬과 감시점, 두 상류 임피던스·저장 용량, 비드의 R/L 모델을 사용했다. 감쇠 커패시터는 FPGA 쪽 C81/C79/C80과 짧게 병렬 연결한 것으로 가정했다. 4 mV 피크 리플과 6 mV 감시점·접지 차이의 할당을 유지했다. 벅 제어 루프, 감쇠 분기의 긴 배선, 폴리머의 주파수·온도별 비선형 특성은 실측해야 한다. [TI TPS62825A](https://www.ti.com/lit/ds/symlink/tps62825a.pdf) · [Lattice 권장 전원 필터](https://www.latticesemi.com/api/document/download?id=50482#page=11)

## 760개 조건의 전압 여유

아래 표는 증폭 감시기와 기존 자리의 **R9 8.66 kΩ, R139 24.9/64.9 Ω** 두 조합을 비교한다. `상한 / 복귀`는 각각 1.155 V 상한과 1.060455 V 최악 복귀 문턱까지의 최소 여유다. 양수는 해당 모델 조건에서 통과한다. 각 열의 최솟값은 서로 다른 레일이나 부품 조합에서 나올 수 있다. R139 24.9 Ω에서 U3 명목은 **1.121094 V**다. [코너별 결과](data/card-serdes-damping.json) · [증폭 감시기](card-core-monitor-candidate.md) · [R139 구매 품번](https://www.digikey.com/en/products/detail/yageo/RC0201FR-0724R9L/5280394)

| 비드 및 감쇠 조건 | 24.9 Ω 상한 / 복귀 (mV) | 64.9 Ω 상한 / 복귀 (mV) |
| --- | ---: | ---: |
| 120 Ω, 기존 용량 | −29.39 / −29.25 | −31.88 / −26.94 |
| 120 Ω, 47/22/22 µF MLCC 교체 | −14.40 / −17.73 | −16.90 / −15.43 |
| 120 Ω, 47 µF 폴리머 | −3.12 / −3.73 | −5.62 / −1.43 |
| 120 Ω, 100 µF 폴리머 유효 40–120 µF / 0.10–0.32 Ω | **+0.93 / +1.22** | −1.56 / +3.52 |
| 120 Ω, 100 µF 폴리머 유효 60–120 µF / 0.12–0.23 Ω | **+3.82 / +4.05** | +1.32 / +6.36 |
| 70 Ω, 47 µF 폴리머 | +3.26 / +1.34 | +0.77 / +3.64 |
| 26 Ω, MLCC 유효 12/5/5 µF | +2.85 / −1.41 | +0.35 / +0.90 |

기존 저전압 감시 분압으로는 100 µF의 좁은 ESR 조건에서도 동적 복귀 여유가 음수다. 120 Ω을 유지하는 시험은 증폭 감시기, 24.9 Ω 트림과 용량·ESR 계측을 함께 적용해야 한다. 좁은 모델 조건의 약 4 mV 여유에는 새 배선 기생이나 벅 루프의 검증값이 들어 있지 않다.

변경 회로도 **Variant E**에 FB3/FB4/FB5 120 Ω, R139 24.9 Ω과 폴리머 C158–C160을 넣었다. KiCad 9.0.7의 **17개 시트 ERC 위반 0건**이고, 기존 422개 넷 중 408개 핀 집합이 일치한다. C158.1/C159.1/C160.1은 각각 SERDES/RX/TX에, 세 음극은 GND에 연결된다. 감쇠 커패시터를 외부 시험 부품으로 표시했다. [Sheet 5 확대](../review/assets/schematic/detail/candidate-polymer-filters.png) · [넷리스트 변경 증빙](data/card-serdes-damper-connectivity.json) · [시험 변경표](../hardware/x61_accel/a3-serdes-filter-bench-rework.csv)

## 낮은 높이의 감쇠 부품과 실제 동박

| 벤치 비교 부품 | 명목 및 기구 | PCB 적용 검토 |
| --- | --- | --- |
| Vishay T58W9476M6R3C0300 | 47 µF ±20%, 6.3 V, 0805 W9, 최대 높이 0.90 mm, 25°C·100 kHz ESR 최대 0.30 Ω | 0.74 × 0.89 mm 랜드, 중심 간격 1.79 mm |
| Vishay T58A0107M6R3C0200 | 100 µF ±20%, 6.3 V, 1206 A0, 최대 높이 1.00 mm, 25°C·100 kHz ESR 최대 0.20 Ω | 1.06 × 1.19 mm 랜드, 중심 간격 2.71 mm |

100 µF 폴리머의 높이는 Mini Card 하면 제한 **1.35 mm** 안에 들어간다. 우선 기존 CAD의 부품 코트야드와 0.06 mm 간격을 두고, 새 패드를 기존 트랙·패드·비아의 다른 넷에서 0.15 mm 이상 떨어뜨려 검색했다. 각 디커플링 양극에서 반경 8.50 mm, 0.10 mm 격자, 전·후면, 4방향을 검사했다. 두 케이스 모두 세 분기의 기존 아트웍을 유지하는 후보가 없었다. 100 µF 예에서 코트야드만 통과한 전면 후보의 패드는 SERDES 쪽 JTAG/IO 전원, RX 쪽 PCIe 수신쌍, TX 쪽 SPI/USB 보조 전원과 겹친다. 반경 밖 배치와 기존 배선 이동을 전제로 한 경로는 이 검사의 범위 밖이다. [Vishay 데이터시트와 권장 랜드](https://www.vishay.com/docs/40189/t58.pdf#page=18) · [기존 8층 단면](card-eight-layer-stack.md)

### 1206 배치 시험의 KiCad DRC

다른 전면 후보 세 곳에 제조사 랜드 크기를 사용한 1206 풋프린트를 올려 KiCad로 검사했다. 원본의 **부품 위치 309개와 트랙·비아 6,436개**는 대조 결과가 동일하다. 후보판에서 다른 넷의 동박 접촉 8건, 드릴 이격 4건, 솔더 마스크 브리지 8건과 새 패드 미연결 6건이 검출됐다. 이 후보판은 부품 배치 검토 단계이며 제작용 PCB와 CAM은 현행 A3를 기준으로 한다. [네이티브 DRC 증빙](data/card-serdes-damper-native-drc.json)

| 전면 배치 중심 (mm) | 전원 | DRC에서 접촉한 실제 넷 |
| --- | --- | --- |
| C158 (116.8, 89.2) | SERDES | `USB_FT3V3`가 양극과 음극에 닿음 |
| C159 (112.0, 115.8) | RX | `PERST_N` 트랙 및 비아가 음극에 닿음 |
| C160 (125.8, 104.2) | TX | `USB_AUX3V3`가 양극과 음극에 닿고 `AUX_GROUP_OK`가 음극에 닿음 |

![A3 전면의 폴리머 감쇠 커패시터 배치와 동박 충돌](../review/assets/artwork/card/coordinate-overlays/serdes-damper-placement-conflicts.svg)

다른 위치를 탐색했을 때 SERDES 후면의 가장 가까운 자리는 U11의 USB 브리지 코트야드를, RX/TX 후면의 가장 가까운 자리는 U6의 SPI 플래시 코트야드를 사용한다. C158 전면에서 `USB_FT3V3`를 옆으로 우회한 검토에서도, 폴리머 양극에서 FB3 쪽 기존 비아까지 이어지는 경로가 우회한 전원과 `USB_FT_RESET_N`을 가로질렀다. 음극을 연결할 가까운 새 관통 비아 후보 일부는 In5 CORE 동박을 침범했다. 100 µF·0805의 Panasonic ETPU100MSI는 제조사 단종 상태라 제작 품번에서 제외했다. [Panasonic 품번 상태](https://industrial.panasonic.com/tw/eol/pt/poscap/models/ETPU100MSI)

### 연결 위치·접지 루프를 포함한 전압 여유

기존 분석에서 폴리머를 디커플링에 붙인 연결을, 각 분기의 **실제 구리 전압 전달 행렬에 해당하는 탭**과 별도 직렬 R/L로 바꿔 비교했다. 새 연결의 R/L은 설치 방법을 비교하기 위한 값이다. PCB에서 추출한 수치는 기존 전원망에 해당한다. 저항에는 새 공급·리턴 경로를 합산했다. 새 모델에서 직렬 L을 1 pH까지 줄였을 때 기존 RC 모델과의 차이는 **0.000027 mV**다. [320개 조건과 극값](data/card-serdes-damper-interconnect.json) · [Analog Devices 감쇠 가이드](https://www.analog.com/en/resources/app-notes/an-1368.html) · [TI 배치와 리턴 가이드](https://www.ti.com/lit/an/snva054c/snva054c.pdf)

| 연결 위치 | 경로 추가 R / L | 60–120 µF 및 부품 ESR 0.12–0.20 Ω | 40–120 µF 및 부품 ESR 0.10–0.28 Ω |
| --- | --- | ---: | ---: |
| C81 / C79 / C80와 병렬 | 각 25 mΩ / 4 nH | **+3.96 / +4.19 mV** | **+1.21 / +1.52 mV** |
| FB3 후단 / C26 / C27와 병렬 | 18/40/40 mΩ, 3/7/7 nH | **+3.26 / +3.67 mV** | **+0.58 / +1.08 mV** |
| C25 / C26 / C27 벌크 MLCC 대체 | 각 35 mΩ / 7 nH | **−7.49 / −6.96 mV** | — |

각 셀은 `상한 / 복귀`의 최소 여유다. 저용량 편차에서 원격 연결의 잔여가 1 mV 안팎이므로 기존 PCB의 빈 자리 확보만으로 제작 판정을 내리기 어렵다. 기존 MLCC는 유지하고, 실제 시험에서는 C/L/ESR·배선·접지와 U3 과도응답을 한 세트로 계측한다.

후면의 빈 자리 (117.8, 75.8 mm)에서 C25.1까지는 양극 중심 기준 직선 7.30 mm다. 시험한 후면 경로는 USB_BRIDGE_5V, USB_AUX3V3 및 FT_TCK와 교차했다. 시험한 In4 경로에도 USB_CC2와 IO_1V8이 있었다. 감쇠 부품을 짧은 리드로 평가할 수 있도록 A3에서 분리된 2층 시험 PCB를 만들었다. [시험 PCB와 측정 절차](../hardware/a3_damper_fixture/README.md)

## 외부 벤치에서 비교할 지점

1. X61에서 분리한 카드와 전류 제한형 B1 전원에서 측정한다. 단독 전원 시험에서 U3 출력 **C12.1**, 부하 쪽 **C81.1/C79.1/C80.1**, TX T7 비교점 **C78.1**에 각각 인접 접지를 사용한다. 전원 공급, `ALL_RAILS_OK`, `PROGRAM_N`도 같은 시간축에 기록한다.
2. 기존 120 Ω 비드와 MLCC를 실장한 상태에서 기준 파형을 저장한다. 양극을 해당 디커플링 양극, 음극을 바로 옆 GND에 연결한 감쇠 부품으로 반복한다. 임시 접속의 경로 길이와 프로브 접지를 기록한다. 온도·시험 주파수에서 커패시터 C/ESR과 전류 실제 파형을 남긴다. 100 µF의 벤치 목표는 **60 µF 이상 유효**, ESR과 연결 저항의 합 **0.12–0.23 Ω**이다. 제조사 허용 범위와 장기 용량 편차는 데이터시트 및 시제품에서 별도로 확인한다.
3. 전기적 측정값은 계측 오차 포함 **1.045–1.155 V** 이내이며 기동·복귀가 성립해야 한다. 전원 리플 2.2 MHz와 고조파, PCIe Gen1 링크, 외부 및 X61의 cold boot 전원·PERST#·REFCLK·PROGRAM_N·INIT_N·DONE을 함께 확인한다. 신호 품질 확인은 RF 프로브·제조 임피던스 쿠폰과 실제 링크에서 수행한다.

## 재현

```text
python scripts/check_card_serdes_damping.py --output build/card-serdes-damping.json
python scripts/check_card_damper_interconnect.py --output build/card-serdes-damper-interconnect.json
kicad-python scripts/check_card_damper_placement.py --pcb hardware/x61_accel/x61_accel-manual-review.kicad_pcb --output build/card-serdes-damper-placement.json
python scripts/stage_card_core_monitor_candidate.py --output build/card-polymer --polymer-120ohm <KiCad-symbols>/Device.kicad_sym
kicad-cli sch erc --format json --exit-code-violations -o build/card-polymer/erc.json build/card-polymer/x61_accel.kicad_sch
kicad-cli sch export netlist --format kicadxml -o build/card-polymer/netlist.xml build/card-polymer/x61_accel.kicad_sch
python scripts/check_card_core_monitor_connectivity.py --polymer-120ohm --candidate build/card-polymer --netlist build/card-polymer/netlist.xml --erc build/card-polymer/erc.json --output build/card-polymer/connectivity.json
```

전압 모델에는 NumPy/SciPy, 배치 검사에는 KiCad 9 Python의 `pcbnew`와 Shapely 2가 필요하다. 네이티브 배치 DRC는 `stage_card_damper_pcb.py`로 `build/`에 PCB를 만든 뒤, 현행 A3와 동일한 이름의 `.kicad_pro`, `.kicad_dru`, `fp-lib-table`, `x61.pretty`를 곁에 복사해 실행한다. `report_card_damper_trial.py`가 DRC의 접촉 좌표와 확대도를 생성한다.
