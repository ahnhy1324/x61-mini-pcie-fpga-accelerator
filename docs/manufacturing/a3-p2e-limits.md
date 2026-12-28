# E.1d · 같은 PCB에서 온도와 기동 여유 확인

**조립 전 검토용. 기본 U1은 -8C, R173은 57.6 kΩ으로 유지한다.** 이미 실장한 보드에는 발열 원인과 센서 지연을 먼저 확인하고 필요할 때 R173만 교체한다. U1과 온도 설정을 동시에 바꾼 조합은 검증하지 않았다. 보드 실측 및 X61 장착 승인은 남아 있다.

[설계 ZIP](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2E.zip) · [동박 및 전원 계산](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/data/a3-p2e-cn10.json) · [시험 위치와 파형](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2e-start.md)

[방전과 재기동 검증](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2e-cycle.md)에서 E.1 전용 동박 해석과 납땜 오차를 확인한다. 별도 방전 시험용 2.87 kΩ / 499 Ω 조합에는 아래 단일 저항 교체표를 쓰지 않는다.

## 차단이 너무 늦거나 빠를 때

TH1은 기판 하면 온도다. 정상 부하에서 접합 온도가 목표 75°C를 넘으면 먼저 부하와 냉각을 조정한다. R173을 바꿔도 방열 능력은 같다. 열전대나 표면 온도에서 접합 온도를 추정할 때는 모델 오차까지 포함한 상한이 필요하다.

| R173 · 실측 프로필 | TH1 공칭 차단 / 복귀 | 정상 TH1 상한 조건 | 접합−TH1 양의 차이 + 차단 후 상승 + 오차의 한도 |
|---|---:|---:|---:|
| 49.9 kΩ · `p2e_49k9` | 56.1 / 46.0°C | < 52.45°C | ≤ 16.30°C |
| 57.6 kΩ · `ntc_57k6` | 59.8 / 49.8°C | < 55.90°C | ≤ 12.35°C |
| 71.5 kΩ · `ntc_71k5` | 65.6 / 55.5°C | < 61.15°C | ≤ 6.15°C |

- 가령 정상 TH1 상한 52°C, 접합 상한 72°C인데 센서 지연을 포함한 합이 15°C라면 기본값의 차단 시 상한은 77.65°C다. 더 일찍 끊는 49.9 kΩ에서 같은 합을 입증하면 73.70°C다. 이 숫자는 판정 예시다.
- 정상 TH1만 높고 접합 온도 여유가 충분한 경우에만 71.5 kΩ을 비교한다. 가장 늦게 차단되는 조건으로 계산한다. 기판에 실제로 남는 열과 전원 차단 후 PCIe 복구까지 재현해야 한다.
- 전원과 모든 케이블을 분리한다. `Rework/R173-location.svg`로 하면의 0402 R173을 확인한다. 49.9 kΩ은 `Rework/R173-earlier.csv`, 71.5 kΩ은 `Rework/R173-only.csv` 중 하나를 선택한다. 두 표 모두 기본 부품에서 출발한다. 병렬 덧붙이기나 두 변경의 병합은 하지 않는다. [Yageo RT0402BRD0749K9L](https://yageogroup.com/component-documentation/download/specsheet/RT0402BRD0749K9L#page=1)은 0.1%, ±25 ppm/°C다.
- 49.9 kΩ은 납땜과 동박의 추가 오차를 넣기 전 131,072개 공차 조합에서 차단 53.526~57.530°C, 복귀 44.538~48.336°C였다. 2.667~3.597 V, R173 ±0.35%, TH1 R25 ±1%, B 4207.5~4354.11 K, 비교기 ±6 mV 및 양쪽 출력 손실 각각 최대 0.25 V 가정이다. [Murata TH1](https://www.mouser.com/datasheet/3/76/1/NCU15WF104F6SRC.pdf#page=2) 및 [TI U45](https://www.ti.com/lit/ds/symlink/tlv1812.pdf#page=8) 자료를 이용한 계산이며 실제 기판의 온도 구배와 스위칭 잡음은 포함하지 않았다. E.1 판정에서는 RT 계열의 내납땜열 오차와 고온 비교 경로의 동박 전압차 예산 12 mV를 더했다. 이때 조기 차단은 52.480~58.698°C다.
- `Checks/P2E-thermal.csv`에 각 실장 조건을 따로 기록한다. Checks 폴더에서 `python measure_p2e_thermal.py P2E-thermal.csv thermal-report.json`을 실행한다. 정상 온도와 차단 후 최고 온도를 모두 확인한다. 종료값 0은 입력한 행의 수치 조건 충족, 1은 미달, 2는 입력 오류다. 고온·저온·단선·단락 차단은 별도 파형으로 확인한다. 시험 중 열 차단을 PCIe 정상 종료 수단으로 쓰지 않는다.

## 온도 등급은 조립 전에 선택

[X61 사용 설명서](https://ftpmirror.infania.net/sites/pccbbs/mobiles_pdf/42x3408.pdf#page=66)의 해발 2,438 m 이하 동작 주변 온도는 5~35°C다. 닫힌 기기 내부의 TH1 온도나 접합 온도에는 이 범위를 대입할 수 없다. [Lattice 동작 온도](https://media.latticesemi.com/-/media/LatticeSemi/Documents/ApplicationNotes/PT/FPGA-TN-02210-1-4-Power-Consumption-and-Management-for-ECP5-Devices.ashx?document_id=50468#page=14)와 [주문표](https://www.latticesemi.com/api/document/download?id=50461#page=103)를 적용했다.

| 조립 | U1 · 접합 온도 범위 | ZIP에서 한 쌍만 사용 |
|---|---|---|
| 기본 | LFE5UM-25F-8BG381C · 0~85°C | `Assembly/P2E-BOM.csv`와 `P2E-CPL.csv` |
| 온도 등급 대안 | LFE5UM-25F-8BG381I · −40~100°C | `Assembly/U1-8I/P2E-8I-BOM.csv`와 같은 폴더의 `P2E-8I-CPL.csv` |

두 부품은 속도 등급 −8, 381볼 caBGA다. 대안도 R173 기본값과 접합 목표 75°C를 유지한다. 별도 회로도나 거버를 배포하지 않는다. 조립 지시에는 사용할 BOM과 CPL 쌍을 명시한다. 실장 후 U1 변경에는 BGA 재작업이 필요하므로 온도 설정만 조정할 때는 사용하지 않는다. 전력과 기동 파형, 타이밍, 보드 전체의 저온 운용은 별도 시험 대상이다.

기존 R175/R176/R177은 20/174/237 kΩ이다. TH1 저온 차단·복귀 공칭 −19.55/−9.62°C는 센서 단선을 포함한 이상 상태 검출용이며 상업용 FPGA의 0°C 하한을 보호하지 못한다. 4.75/11/237 kΩ 대안을 B 4000~4354.11 K로 넓혀 살폈다. 차단 하한 −0.24°C, 복귀 상한 5.55°C라 0°C 보호와 5°C 재기동에 모두 여유가 없다. 저온 B값은 외삽과 민감도 가정이다. R175와 R176은 유지하고, 저온 보관 후에는 결로가 사라지고 보드 전체가 사용 온도 범위에 들어온 뒤 전원을 인가한다.

## 1.5 V 허가 신호와 저온 기동

J1.48에서 D6.2까지 77.13 mΩ, D6.3에서 U48.3까지 5.95 mΩ이다. 20 µA를 가정하면 신호선 손실 상한은 1.67 µV다. 접지 전위차를 더한 최대 손실은 1.3815 mV이며 두 해상도의 계산 차이는 0.00633 mV 이하다. E.1c의 최대 손실 1.4156 mV와 비교하면 감지선 자체 손실이 1.6734에서 1.6615 µV로 줄었다. 104개 조건에서 U48.2 기준 접지 전위차는 0.00940~0.03408 mV 줄었다. 최악 조건은 low_extra/U5+U46이며 30 mV 예산 중 28.619 mV가 남는다. 접점 1.425 V는 카드 접지 접점 기준이다. 리플·측정 오차와 과도 응답이 남아 있으므로 기존 30 mV 예산을 유지한다. [TPS3895A](https://www.ti.com/lit/ds/symlink/tps3895.pdf#page=6) 상승 문턱 최대 505 mV와 합하면 D6 허용 강하 경계는 890 mV다. 가장 추운 사용 조건에서 D6.3−U48.2의 하한이 505 mV를 넘는지 확인한다.

- [BAV70M](https://assets.nexperia.com/documents/data-sheet/BAV70M.pdf#page=4)과 같은 패키지의 [BAT54CM](https://assets.nexperia.com/documents/data-sheet/BAT54CM.pdf#page=3)을 비교했다. 25°C 순방향 강하 최대는 각각 715 mV @ 1 mA, 240 mV @ 100 µA다. 시험 전류가 다르고 실제 저온 최대값은 알 수 없다. 25°C, 역전압 25 V의 누설 상한은 각각 30 nA와 2 µA다. 동작점 누설로 환산하지 않는다. D6를 유지한다.
- D6를 저항 두 개로 바꾸는 방법도 제외했다. J1.48에서 100 kΩ, USB 주전원에서 200 kΩ, R185 100 kΩ을 가정하면 슬롯에서 분리해 USB 3.3 V만 넣어도 개방된 48번에 약 1.1 V가 나타난다. 실물에서는 슬롯 단독일 때 TP32, USB 단독일 때 J1.48의 잔류 전압과 방전도 확인한다. 동시 연결은 금지한다.

## 3.3 V 기동 전류와 정지선

| 기준 위치와 조건 | CORE 충전 | U46 충전 | 충전 후 | U5와 U46 완전 중첩 |
|---|---:|---:|---:|---:|
| B1.14-ME R7, JP1 3.361575 V, 5접점 각 75 mΩ | 467.20 mA | 481.50 mA | 442.34 mA | 581.45 mA |
| 카드 3.3 V 접점 최저 3.003 V, 3접점 각 50 mΩ | 502.92 mA | 518.38 mA | 476.25 mA | 625.43 mA |

지그 행은 [B1.14-ME](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/b1-14-me.md)의 3.3 V 경로다. M과 같은 동박이고, R32를 제거해 줄어드는 3.3 V 부하를 차감하지 않고 지그 자체에 6 mA를 배정했다. **초도 시험은 R7 전류와 측정 오차의 합이 500 mA에 도달하면 중지한다.** 기본 분압기 전력을 별도로 더한 순차 충전의 전류 여유는 약 18.50 mA다. R7이 10±0.05 mΩ이고 차동 오차가 ±20 µV인 예에서 최악의 표시 상한은 490.36 mA다. U46을 켤 때 U5 충전 전력의 약 9.64%가 남으면 표시 상한이 500 mA에 이를 수 있다. 이는 중첩 시간 비율이 아니다. TP8·TP9·C18.1·TP10과 TP37·TP39, R7 양단을 함께 관찰한다. 중첩, 전류 제한, 전압 강하, 재시작이 보이면 파형으로 원인을 구분한다. 지그 정지선으로 X61의 실제 허용 전류를 판단하지 않는다.

분압기 별도 전력을 추가하기 전의 CN10 비교에서 상류가 3.003 V이고 접점당 100 mΩ, 공통 추가 저항 100 mΩ 및 별도 손실 40 mV를 둔 경우 완전 중첩에서 카드 접점 최저 2.866 V, U20 유지 여유 −8.75 mV가 된다. 이미 접점 3.003 V 하한을 벗어난 조건이다. M1.2의 무부하 측정 후에도 **부하 상태의 접점 전압**을 확인해야 한다.

## 재현과 한계

위 표와 E.1 판정은 `scripts/check_p2e_cycle.py` 및 `Checks/Cycle.json`을 사용한다. `Checks/CN10.json`은 기존 150 mW에 분압기를 포함한 접점 비교용이다.

`scripts/package_a3_p2e.py`가 두 변경을 각각 기본 E.1의 임시 사본에서 적용한다. ERC, 기본·추가 DRC, 회로도 대조, 미연결은 각각 0건이다. 438개 넷과 300개 실장 위치, 381볼의 기능과 중심, 거버 15개 및 드릴 2개의 가공 명령을 대조했다. 결과는 `Checks/R173-49k9.json`, `Checks/U1-8I.json`, `Checks/CN10.json`에 있다. 기존 71.5 kΩ 시험은 `Checks/E1.json`에 있다.

KiCad Python으로 `scripts/check_p2e_cn10.py`를 실행하면 E.1 동박과 접지망을 두 해상도로 다시 계산한다. 13개 접점·전압 조건과 8개 충전 상태를 조합했다. X7R 기본 실장의 커패시터와 전원부가 D.2와 일치하는지 넷과 부품 단위로 대조했다. 85°C 동박과 U33 50 mΩ, U2 45 mΩ, 효율 70%, 기타 150 mW, CORE 310 mA, IO 100 mA, AUX 최대 120.71 mA를 가정했다. 충전 용량은 명목의 120%, 10~90% 시간은 IO·CORE·U5 0.632 ms, U46 1.636 ms다. R15와 R136은 LOW, R31은 LED 전압 0 V, U48은 20 µA로 계산했다. U2의 보조 전류와 U47 등은 합산 부하로 근사했다. 전원 과도 현상, 입력 벌크 충전, 스위칭 노이즈, 다이오드 누설, PCIe 열거 또는 실물 온도 시험을 포함하지 않는다.
