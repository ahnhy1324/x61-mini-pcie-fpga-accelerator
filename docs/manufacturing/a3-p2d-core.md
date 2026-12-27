# P2D D.2 · CORE 기동 전류와 1.1 V 전원 검토

**기본 BOM 유지 · 외부 시험안 · 제작과 X61 장착 보류**

C25를 줄이면 CORE를 충전할 때 지그와 카드에 흐르는 전류가 감소한다. 순차 기동 최대치는 U46이 결정한다. 이 변경만으로 카드 전체의 최대 전류를 낮출 수 없다. 시제품에서 CORE 충전이 실제 문제로 확인될 경우에만 아래 두 부품을 함께 비교한다.

[양면 위치도](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-P2D-core.svg) · [D.2 카드 ZIP](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/raw/refs/heads/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D.zip) · [전류와 KiCad 검사](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/data/a3-p2d-core.json) · [과도 응답](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/data/a3-p2d-core-step.json) · [접점·리셋](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2d-cn10.md)

## 같은 PCB에서 바꾸는 두 부품

| 위치 및 회로 | 기본 X7R 조립 | CORE 시험 조립 | 기준점 X, Y와 높이 상한 |
|---|---|---|---|
| 하면 C25 · FB3 후단 SERDES_1V1 | GRM188R60J476ME15D 47 µF | [GRM187R61A226ME15D](https://www.digikey.com/en/products/detail/murata-electronics/GRM187R61A226ME15D/5877406) 22 µF 10 V X5R | 120.50, 83.75 mm · 0.80 mm |
| 상면 R139 · U3 피드백 상단 직렬 | RC0201FR-0764R9L 64.9 Ω | [RC0201FR-07100RL](https://www.yageogroup.com/component-documentation/download/specsheet/RC0201FR-07100RL) 100 Ω 1% | 113.45, 84.91 mm · 0.26 mm |

X7R은 기존 조립안 이름이다. C25 자체는 두 경우 모두 X5R이다. 다른 X5R 조립안의 C147 등은 섞지 않는다. C173 10 nF와 R184 15 MΩ, C144 100 pF, R173 57.6 kΩ을 유지한다. R173의 71.5 kΩ 선택지는 온도 시험용으로 별도 관리한다. [온도 조정과 전원 중단 시험](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-reset-p2d.md)

## 기동 전류

| 구간별 계산 상한 mA | CORE 기본 | CORE 시험 | 시험에서 상승 시간 단축 | U46 공통 | U5와 U46 완전 중첩 |
|---|---:|---:|---:|---:|---:|
| B1.14-M R7, 지그 소비 포함 | 467.76 | 443.99 | 467.76 | 482.05 | 581.90 |
| X61 상류 3.300 V | 463.60 | 440.08 | 463.59 | 477.80 | 576.09 |
| X61 접점 하한 3.003 V | 503.41 | 477.84 | 503.41 | 518.87 | 625.79 |

- 지그는 입력 3.361575 V와 5접점 각 75 mΩ, X61은 2·24·52와 접지 12개 각 50 mΩ을 가정한다. 전압을 고정한 위치가 다르다. 두 해상도의 동박 저항 해석 중 큰 전류를 기록한다. 표에는 계측 오차가 빠져 있다.
- 1.155 V, 1.890 V, 2.625 V의 상한과 효율 70%, 총 CORE 계열 부하 310 mA 조건을 두 조립에 공통 적용했다. 명목 용량 합계가 182.4 → 157.4 µF로 바뀐다. 10~90% 구간의 선형 충전 전류는 용량 공차 +20%를 포함해 0.96 × C(µF) × V / t(ms) mA다. 상승 시간 0.63158 ms를 유지하면 출력 충전 전류가 약 43.9 mA 감소한다. 용량에 비례해 0.54501 ms로 짧아지면 이득은 거의 사라진다.
- 시험 조립도 IO와 CORE가 동시에 충전되면 R7에 542.89 mA, CORE와 U5가 겹치면 543.29 mA로 계산된다. 지그 초도 시험 중지선은 오차 포함 500 mA다. 전류 제한이 걸리거나 반복 리셋이 있으면 중지한다. U2 TPS259470ARPWR와 R13 3.92 kΩ을 유지한다.
- [Mini Card Rev 1.2 표 3-9](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=55)의 D0~D2 및 D3hot 한도는 100 µs 이동평균 2,750 mA, 1초 이동평균 1,100 mA다. 구간 계산치로 두 평균과 실제 FRU 공급 능력을 판정할 수 없다. +1.5 V가 없고 3.3 Vaux가 유지되는 D3cold의 깨우기 미사용 한도 5 mA도 따로 확인한다.

## C173을 늘리지 않는 이유

| C173 nF | 접점 하한 U46 mA | 예시 DONE ms | AUX 안정 후 PROGRAM_N 여유 µs | 1.2초 뒤 CT mV |
|---:|---:|---:|---:|---:|
| 10 | 518.87 | 99.18 | +654.0 | 91.6 |
| 12 | 512.02 | 102.51 | +487.4 | 118.5 |
| 15 | 505.10 | 107.51 | +237.5 | 207.2 |
| 18 | 500.45 | 112.50 | −12.4 | 361.5 |
| 22 | 496.20 | 119.17 | −345.6 | 659.3 |

[TPS22997 식 1](https://www.ti.com/lit/ds/symlink/tps22997.pdf#page=14)은 VBIAS 5 V 기준이다. 약 2.56 V와 실제 CT 범위에서는 외삽이다. 전류에는 빠른 상승 가정인 식의 0.5배를, 시간에는 느린 상승 2배와 지연 2배를 썼다. 같은 파형의 동시 결과로 해석하지 않는다. R184 공차와 온도, CT 공차·기생 10 pF, 15 V 시작, 방전 반대 방향 누설 5 nA를 적용했다. 방전 판단선은 100 mV 가정이다. 12 nF부터 1.2초 재인가와 부팅 목표를 동시에 넘긴다. 18 nF부터 전원 순서 여유도 사라진다.

예시는 19.4 MHz 설정, −20% 클럭, x4, 163,840 B를 가정한다. TP1까지 43.965 ms와 이후 고정 시간 및 읽기 시간을 합산한다. 10 nF에서도 전체 길이 예측은 169.83 ms다. 실제 이미지와 호스트 PERST# 시점은 미확정이다. 100 ms는 설계 목표이며 열거 성공을 보증하지 않는다. 더 작은 CT로 바꾸거나 전류 제한을 올리는 조치는 적용하지 않았다.

## 과도 응답과 R139 선택

U3 공칭값은 0.600 × [1 + (8,660 + R139) / 10,000] V다. R139를 100 Ω으로 바꾸면 1.123494 → 1.125600 V가 된다. 기준 594~606 mV, 피드백 바이어스 ±50 nA와 저항 오차를 반영하면 시험 조립의 PWM DC는 1.112111~1.139129 V다. 여기에 리플 피크 4 mV와 접지 등 미모델링 오차 1.5 mV를 양방향으로 배정한다. 후자는 실측으로 확인해야 할 가정이다.

| C25 / R139 | 국부 7.15 µF일 때 U43 / 상한 mV | 국부 5 µF일 때 U43 / 상한 mV | 국부 5 µF일 때 볼 하한 mV |
|---|---:|---:|---:|
| 기본 47 µF / 64.9 Ω | +1.25 / +5.93 | −0.45 / +4.34 | +18.71 |
| 47 µF / 100 Ω | +3.27 / +3.74 | +1.57 / +2.15 | +20.73 |
| 22 µF / 64.9 Ω | +0.36 / +4.15 | −0.99 / +3.38 | +18.16 |
| 시험 22 µF / 100 Ω | +2.39 / +1.96 | +1.03 / +1.19 | +20.18 |

- U43은 R102.1과 NT3·NT5·NT6의 전압을 각 채널 최고 하강 문턱 1.072698 / 1.064642 / 1.065561 / 1.064642 V와 비교한다. 별도로 [ECP5UM 동작 범위](https://www.latticesemi.com/api/document/download?id=50461)의 1.045~1.155 V를 볼에서 검사한다. 서로 다른 곳과 시점에서 나온 최악값이다.
- 국부 5 µF에서 시험 조립의 가장 작은 감시 여유는 NT6, 높은 쪽 여유는 T6, 낮은 쪽 여유는 T7이다. C25 22 µF 조건에서 64.9·91·100·110·120 Ω 중 양쪽 최솟값이 가장 큰 100 Ω을 비교한다. 기동 전류에 문제가 없고 감시기만 민감하면 C25를 유지한 채 R139만 시험하는 쪽의 계산 여유가 더 크다. 이 단일 변경은 수치 비교만 했으며 실장표를 발행하지 않았다.
- 5 µF는 민감도 확인용이다. 음수는 가정한 범위에서 보장할 수 없다는 뜻이다. 1 mV 전후의 양수도 실장품의 정상 동작 근거로 부족하다. 측정 불확도가 여유보다 크면 보류한다.

### 계산 범위와 한계

1. [Murata SimSurfing](https://ds.murata.com/simsurfing/mlcc.html)의 1.155 V 바이어스, 0~85°C, 0.5°C 간격에서 AC 10 mV와 200 mV(47 µF) 또는 100 mV(22 µF) 대표 곡선을 조사했다. 최저 대표값에서 명목의 5%를 뺀 뒤 0.80과 0.95를 곱해 0.01 µF 단위로 내림했다. C25는 기본 17.61 µF, 시험 10.21 µF다. C77·C26·C27·C78은 각 7.15 µF와 5 µF를 비교했다. 제조사 최저 보증치나 고용량 쪽, 0°C 미만은 포함하지 않는다. [곡선 자료](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/data/a3-p2d-core-curves.json)
2. C12.1 기준, 외층 28 µm·내층 24.9 µm·홀 도금 16 µm, 85°C 동박과 전도율 95% 가정이다. CORE 20볼을 균등 분산하거나 한 볼에 집중한다. 균등 분산의 CORE 응답은 평균이다. U6와 T6 합계 100 mA, T8 30 mA, T10과 T7 합계 60 mA, CORE 포함 양 끝의 총합 310 mA 이내다. 각 부하의 단일 전이는 0.5 또는 10 µs다. 응답 최댓값과 최솟값을 각기 독립적으로 조합해 보수적으로 계산한다. 중간 시점의 합계 전류와 동시 발생 가능성을 추가로 제한하지 않는다. [동박 저항 행렬](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/data/a3-p2d-core-ports.json)
3. 소스 5·35·45 mΩ, U3 유효 19.19 µF와 ESR 5 mΩ, 각 비드 80·180 nH 및 13·39 mΩ, 각 분기 첫 용량 ESR 12 mΩ, 추가 국부 용량 15 mΩ, 바이패스 70 nF와 35 mΩ이다. 21 × 3 × 64 × 4 = 16,128개 조건에서 5종 저항을 비교했다. 정상상태의 별도 전압강하 계산과 T10 행렬지수 계산 5시점을 대조했다. 균등·K8, 5·45 mΩ, 시험안 국부 5 µF 표본에서 시간 간격 절반에 따른 차이는 0.00036 mV 미만, 동박 면적 해상도 0.024와 0.012 mm²의 차이는 0.055 mV 미만이다.
4. [Lattice TN-02038 표 3.1](https://www.latticesemi.com/api/document/download?id=50482#page=10)은 아날로그 전원에 120 Ω 비드를 권장한다. 실제 FB3~5는 [TDK 60 Ω](https://product.tdk.com/en/search/emc/emc/beads/info?part_no=MPZ1608Y600BTD25)이다. [이전 비교](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-60ohm-comparison.md)의 직류 저항과 감쇠 간 절충이 남아 있다. [TPS62825A 표 8-3과 출력 용량](https://www.ti.com/lit/ds/symlink/tps62824a.pdf#page=14)의 유효 10 µF 하한은 루프 안정성의 충분조건이 아니다. C10 1.2 nF를 유지한다. 이 수동 모델은 접지 귀환, 패키지·패드 ESL, 실제 비드 주파수 특성, 제어 루프와 반복 공진을 검증하지 않는다.

## 실측 순서와 중지 조건

1. [B1.14-M 냉기동 절차](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2d-charge.md)를 따라 기본 조립을 먼저 기록한다. Pi FFC, USB-C와 CEM 카드는 분리한다. 지그 TP8−TP9는 고측 차동으로 측정한다. 카드 TP8은 CORE, TP9는 IO다. TP10은 U46 출력이다.
2. 전원을 끄고 방전을 확인한 뒤 시험 조립과 비교한다. 같은 외부 지그, 온도, 부하에서 각 구간의 전압과 상승 시간, R7과 전류 제한 상태를 기록한다. TP8의 예비 10~90% 하한은 484 µs다. 이 한계만 만족해도 기본 조립보다 전류가 낮아진다는 보장은 없다.
3. 부하 인가와 해제를 모두 측정한다. C12와 C13, C77·C81, C79, C80·C161의 전원과 각 국부 접지 사이에서 리플·최대·최소 전압과 감쇠를 확인한다. U43의 감시점과 TP37을 함께 확인한다. 감시 분압점에 프로브를 달아 동작을 바꾸지 않는다. 과전압, 감시기 재동작, 지속 링잉, 온도 차단, 역급전 시 중단한다. 60 Ω 필터의 스위칭 주파수 감쇠와 링크 오류도 별도 관측한다.
4. TP1·TP3·PERST#를 함께 기록하고, CT 방전 후 재기동과 부팅 시간을 확인한다. 실제 X61은 WWAN 핀과 전원·기구 확인 후 별도 단계에서 검증한다. 측정 표본의 통과는 제작 승인이 아니다.

## KiCad와 패키지

D.2 ZIP의 기본 회로도와 기판은 각각 한 벌이다. `Assembly/CORE`에는 변경표, 시험용 전체 BOM·CPL, 바뀐 2·5쪽 벡터 PDF, 양면 위치도, 시험용 넷리스트와 검사 로그가 있다. 기본 CAM을 공유한다.

- KiCad 9에서 18쪽 ERC, DRC, 추가 DRC, 미연결과 회로도 대조 위반 각 0건이다. 435넷과 실장 위치 296곳이 동일하다. R1·R2·C166은 미실장이다. 실장표 차이는 C25와 R139뿐이다.
- Gerber와 드릴 17개 파일의 가공 명령 및 IPC가 같다. 시험용으로 다시 출력한 도체를 독립 재구성해 2,004접점, 428도체, PTH 646, NPTH 2, 단선·단락·미접속 섬 각 0을 확인했다. U1 상면 동박·마스크·페이스트가 각각 381개와 일치한다. R139의 구리 간격 0.18 mm와 페이스트 간격 0.372 mm는 서로 다르다. 0201 인쇄성은 조립사 공정 확인이 필요하다.
- ZIP 전체를 푼 루트에서 `python Assembly/CORE/p2d_core_trial.py . ../D2-CORE-trial`로 별도의 빈 경로에 시험용 KiCad 트리를 만든다. 기존 경로는 덮어쓰지 않는다. 다른 문서와 제조 파일은 복제하지 않는다. 기본과 시험용 실장표를 합치지 않는다.
- `Checks/Charge`의 세 CSV 양식과 교정값을 쓴다. `python Assembly/CORE/measure_p2d_core.py --help`로 인자를 확인한다. `io-core`, `core-raw`, `raw-ramp` 각각을 별도로 입력한다. 종료 코드 2는 중지, 1은 재검토, 0은 해당 표본에서 조건 충족이다.
- 저장소에서 KiCad Python과 기존 설계 의존성으로 `scripts/package_a3_p2d.py`를 실행하면 다중 포트 추출과 과도 계산을 포함한다. 곡선은 저장된 입력을 사용한다. `scripts/check_p2d_core.py --refresh-curves`는 제조사 대표 곡선을 다시 읽을 때 사용한다. 회귀 검사는 `python -m unittest discover -s scripts -p 'test_*.py'`로 실행한다.
