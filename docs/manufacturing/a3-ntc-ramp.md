# X61 Rev A3 NTC-RAMP R2 전원 기동 시험판

**검토용 설계이며 제작 승인은 보류한다.** U46을 실장한 8층 보드다. 기존 견적판과 동시 충전 비교판에는 이 스위치가 없다. 동일한 PCB에 부품 세 개만 더 붙이는 변경이 아니다. 아래의 전류와 시간은 계산 예이며 실측은 아직 없다.

[양면 3D 및 조건별 기동 비교](../../review/index.html#ntc-ramp) · [실제 거버 확대](../../review/a3-ntc-push-pull/A3-NTC-RAMP.svg) · [KiCad와 검사 자료](../../review/a3-ntc-push-pull/A3-NTC-RAMP-EVAL.zip)

ZIP을 모두 풀어 `Hardware/Card/x61_accel.kicad_pro`를 연다. 회로도는 `Drawings/RAMP.pdf` 한 부이며 2번 시트에서 U5와 R180, 3번에서 TP10, 5번에서 U46과 R183·C172·C24, 15번에서 C147을 확인한다. 3D 모델의 상대 경로는 압축 파일의 루트 기준이다. ZIP 안에서는 `Drawings/RAMP.svg`, `Drawings/top.png`, `Drawings/bottom.png`를 직접 연다.

## 배선과 실장 변경

| 위치 | 이번 설계 | 확인 방법 |
|---|---|---|
| U5 출력 | L3.2, C17.1, C18.1, R11.1, C15.1과 U46.1~4만 RAW_2V5에 연결 | C18에서 스위치 앞 전압 측정 |
| U46 출력 | 6~8번을 RAMP_2V5로 묶고 FB1.1·FB2.1·TP10.1에만 연결 | TP10에서 비드 전단 확인. 전원 인가 전 U46 입출력 단락 검사 |
| 켜짐 제어 | U5.2에 R14 100 kΩ을 통해 IO_1V8을 연결한다. R183 4.7 kΩ 뒤 C172 6.8 nF와 U46.10이 연결된다. U46.5와 CT 9번은 GND | R183 양단과 C172.1에서 PG와 ON 비교 |
| U5 피드백 | R12 3.09 kΩ과 병렬인 R180을 348 kΩ에서 316 kΩ으로 변경. C15는 3.9 nF 유지 | 공칭 2.560735 V, 보정 전보다 1.746 mV 높음 |
| 조립 | C17·C18 중심을 각각 왼쪽 0.16·0.24 mm 이동. L3 문자를 위로 옮기고 후면 C93 표시는 새 패드와 겹쳐 실크에서 숨김 | 실장표에는 C93 유지. U46 1번 핀에 흰 점 표시 |

[TI TPS22998 핀 및 랜드](https://www.ti.com/lit/ds/symlink/tps22998.pdf#page=22)에 맞춰 0.5 mm 피치로 그리고 마스크를 각 방향 0.05 mm 열었다. F.Cu 인덕터 인출과 스위치 출력은 각각 0.25 mm, 입력 패드 연결부는 0.28 mm다. C17·18 사이 0.80 mm 연결을 유지했다. In2.Cu의 새 전원 구간은 0.35 mm로 통일했다. L3의 기존 출력 비아는 제거했다. U46을 거치지 않고 비드로 가는 동박은 없어야 한다.

상면 U46은 TI 4226834/B 최대 외형 1.6 × 2.1 × 0.8 mm와 핀 표식으로 만든 검사용 STEP이다. 단자 모양과 납땜 필렛은 생략했다. C18과의 평면 간격은 0.630 mm다. 하면 C172와 R183 사이 간격은 명목 0.655 mm다. C172는 STEP 몸체 0.50 mm보다 큰 **최대 0.65 mm**를 적용해 납땜 높이와 X61 하부 여유를 따로 확인한다. [C172 규격](https://www.digikey.de/en/products/detail/murata-electronics/GRM1555C1H682GE01D/16033407) · [R180 규격](https://www.digikey.com/en/products/detail/yageo/RC0201FR-07316KL/5280455) · [R183 규격](https://www.digikey.com/en/products/detail/yageo/RC0201FR-074K7L/1948894)

## RAMP R2에서 교체할 두 부품

[실물 하면 교체도](../../review/a3-ntc-push-pull/A3-NTC-RAMP-locations.svg)는 USB-C가 위, 골드핑거가 아래다. 전원을 모두 분리하고 방전된 상태에서 위치를 확인한다. 처음 만든 **U46 실장 RAMP**와 431개 넷, 292개 실장 좌표와 방향, 거버 15개에서 복원한 45,093개 도형 및 드릴 2개의 가공 명령을 대조했다. 기존 RAMP PCB로 시험할 수 있다. U46이 없는 NTC-AUX와 견적판에는 적용할 수 없다. R173은 이번 두 부품 교체와 독립이다.

| 회로도와 위치 | 기존 RAMP | R2 실장 | PCB 절대좌표와 최대 외형 |
|---|---|---|---|
| 5번 C24, FB2 후단 VCCAUXA | 22 µF GRM155R60J226ME11D | [15 µF 6.3 V X5R ±20%](https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM155R60J156ME15-01A.pdf#page=2) GRM155R60J156ME15D | X 115.080 Y 106.000 mm, 1.15 × 0.65 × 0.65 mm |
| 15번 C147, U20 CT2 | 2.2 nF GRM1555C1H222GA01D | [1 nF 50 V C0G ±2%](https://www.digikey.com/en/products/detail/murata-electronics/GRM1555C1H102GA01D/4380474) GRM1555C1H102GA01D | X 108.700 Y 96.060 mm, 1.05 × 0.55 × 0.55 mm |

두 부품은 모두 0402다. 하면 마스크 개구와 CPL 좌표를 대조했다. C24는 0.50 × 0.62 mm 패드 두 개에 안쪽 간격 0.46 mm, C147은 0.56 × 0.62 mm에 간격 0.40 mm다. 최대 몸체와 이웃의 명목 STEP 간격은 각각 C82까지 0.395 mm, C146까지 0.535 mm다. STEP의 기준 착좌면 0.085 mm를 합한 하면 돌출 추정은 0.735와 0.635 mm다. 실제 납땜·실장 오차와 노트북 하우징은 따로 확인한다. ZIP의 `Rework/R2-change.csv`는 CPL의 음수 Y 표기를 사용한다. `Checks/R2-change.json`과 `Checks/step-check.json`에 세부 결과가 있다.

### 15 µF를 선택한 이유

[Lattice 표 3.1](https://www.latticesemi.com/api/document/download?id=50482#page=10)의 비드와 벌크 구성을 따른다. FB2 120 Ω과 C82·C83 100 nF는 유지한다. [Murata SimSurfing](https://ds.murata.com/simsurfing/mlcc.html?lcid=en-us)에서 각 품번의 온도별 전형 곡선을 DC 2.5·2.625 V와 AC 10·100 mVrms 조합으로 조회했다. −25~85°C, 0.5°C 간격의 221개 지점에서 최솟값을 찾았다. 여기에 명목 용량 5%를 빼고 용량 공차와 추가 노화 여유를 적용한 비교값은 (최소 전형값 − 명목값 × 0.05) × 0.80 × 0.95다. 3 µF는 이 회로의 과도응답 계산에 쓴 하한이다. 제조사가 보증한 값은 없다.

| 0402 후보 | 최소 전형값 | 여유 반영 후 | 판단 |
|---|---:|---:|---|
| GRM155R60J106ME15D | 3.629 µF | 2.378 µF | 3 µF 미달 |
| GRM155R60J156ME15D | 5.166 µF | 3.356 µF | 실장하고 실측 |
| GRM155R60J226ME11D | 5.926 µF | 3.668 µF | 기존품, 기동 전류 증가 |

[U5 출력단의 최소 실효 용량](https://www.ti.com/lit/ds/symlink/tps62825a.pdf#page=14) 10 µF는 **스위치 앞의 C17·C18만으로** 충족해야 한다. [GRM188Z71A106KA73D](https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM188Z71A106KA73-01A.pdf#page=2)의 25°C·1 Vrms 곡선을 2.625 V에서 보간하면 합계 14.165 µF다. 0.90 × 0.85 × 0.95를 곱한 민감도 예는 10.294 µF다. 해당 품번은 전압과 온도를 함께 바꾼 곡선을 확보하지 못했다. X7R의 15%를 가정한 값이므로 저신호 조건과 온도·노화를 반영해 실측한다. C23도 같은 품번으로 발주하며 양쪽 비드 후단은 각 3 µF 이상인지 확인한다. C24의 별도 25°C·0.5 Vrms 곡선은 동시 충전 비교용이다. ZIP의 `Checks/C24-bias.json`과 `Checks/power-check.json`을 참조한다.

## 기동 한도와 재시작

B1.11의 R7 초도 시험 한도는 전체 입력 500 mA다. 계산에는 3.3165 V, 접점당 75 mΩ, CORE 300 mA, IO 100 mA, AUX·SerDes 80·40 mA, 변환 효율 75%와 기타 150 mW를 적용했다. U46의 바이어스 전류는 U5에 20 µA를 추가했다. 이전 348 kΩ NTC-AUX의 동시 충전은 561.0 mA다. R2의 316 kΩ과 45.6 µF를 스위치 없이 동시에 충전하는 비교 계산은 541.1 mA다. X61은 별도 공급 조건을 사용한다.

| 가정 | 첫 단계 | 두 번째 단계 | 동시 피크 가정 |
|---|---:|---:|---:|
| 명목 용량, 전형 상승 | 331.0 mA | 443.7 mA | 500.7 mA |
| 용량 +20% | 342.1 mA | 450.1 mA | 518.7 mA |
| 용량 +20%, 두 상승 시간 75% | 364.3 mA | 462.9 mA | 554.9 mA |
| 용량 +20%, U5 75%, U46 50% | 364.3 mA | **488.7 mA** | 581.3 mA |

기존 RAMP의 빠른 조건 510.0 mA보다 21.3 mA 낮다. 두 단계가 분리되어도 변환 효율이 73.19% 아래로 낮아지면 500 mA를 넘는다. 70%에서 521.3 mA다. 75%일 때 이 조건에서 U33.3은 3.200 V, NT8은 3.134 V, U5 입력은 3.123 V로 추정한다. 지그 전류 제한은 올리지 않는다.

- [TPS62825A 표 7-1 및 전기 특성](https://www.ti.com/lit/ds/symlink/tps62825a.pdf#page=5)에 따라 PG는 출력 94~98%에서 해제될 수 있다. PG 상승 필터 100 µs는 전형값이다. U5의 95% 도달 1.25 ms 중 대기 0.25 ms를 제외한 1.00 ms를 전류 계산에 썼다. 지연 비교는 대기까지 모두 상승으로 잡고 25% 연장해 남은 6% 구간을 98.7 µs로 잡았다.
- R14와 R183을 통하는 C172 충전 시간은 (R14 + R183) × C172 × ln[(최종 전압 − 초기 전압)/(최종 전압 − ON 문턱)]이다. 저항 ±2.3%, C0G ±2.195%, IO 변동과 리플, PG 저전압 0.4 V, ON 0.765~1.035 V, 누설 0.1·1 µA 방향을 고려한 민감도 범위는 174~696 µs다. 3.9 nF일 때 계산 여유 1.3 µs가 6.8 nF에서 75.6 µs로 증가한다. PG가 흡수하는 전류 추정 상한은 0.456 mA로 1 mA 이내다. ON 누설은 데이터시트의 시험 조건과 실제 전압이 다르다.
- [TPS22998 §6.8](https://www.ti.com/lit/ds/symlink/tps22998.pdf#page=7)의 CT 접지 전형값을 1.8 V와 3.3 V 사이에서 보간한 10~90% 시간은 1.908 ms다. C × 0.8 × V / t로 구한 후단 충전 전류를 정상 부하에 더했다. 후단 25.6 µF의 +20%에서 최소 0.833063 ms가 필요하다. 계측 판정에서는 올림한 834 µs를 사용한다. 시험 조건은 입력 47 µF, 출력 0.1 µF, 1 mA이며 이 보드와 다르다. 평균 기울기만으로 순간 피크를 보장할 수 없다.
- 이전 제안의 VIN_PROTECTED 대신 U46의 **VBIAS를 VIN과 함께 RAW_2V5**에 연결했다. 기동 중 2.2 V 미만에서 차단이나 출력 방전을 가정하지 않는다. 입력과 출력의 전위 역전 및 초기 선충전을 측정한다. VBIAS 유효 시에만 60 Ω과 30.72 µF로 방전 10%까지 약 4.24 ms다. 전원 재인가 허용 시간으로 사용하지 않는다. 출력 커패시터는 비드 후단에 있어 U46 인근의 순간 전압과 긴 경로의 링잉도 확인한다.

### 보호 입력과 PCIe 시간

[TPS386000 식 8](https://www.ti.com/lit/ds/symlink/tps386000.pdf#page=27)을 적용한 C147의 명목 지연은 0.5 + 1 / 0.242 = 4.632 ms다. C166은 미실장이다. C147의 ±2%와 온도 60 K × 30 ppm/K를 반영한 978.2 pF는 개방 구분 기준 220 pF를 넘는다. 1.180~1.299 V, 0.235~0.365 µA에서 C × V / I는 3.162~5.648 ms다. 전압이 단조 상승할 때 감시기가 해제되는 입력 문턱은 2.4 V보다 높다. [TH1·U45·U44 경로](../a3-ntc-push-pull.md)의 2.154 ms와 시작 시점을 맞춰도 계산상 1.008 ms가 남는다. C167 +5%의 전형 기울기로 추산한 VIN의 잔여 상승은 약 0.246 ms다. 저전압 반복과 TH1 단선·단락에서 TP35 조기 허가 여부를 확인한다.

이전 계산은 뒤의 두 U20 단계에만 0.5 ms를 더했다. R2는 CT2에도 0.5 ms를 별도로 더해 지연 상단을 비교한다. 공통 모델에서 줄어든 시간은 6.278 ms다. 고정항과 전류·문턱 극값의 결합은 민감도 예다. C140·C143·C146은 330 pF, C144는 470 pF다. U8 C152는 [TI가 0.75~1.75 ms를 명시한 130 pF](https://www.ti.com/lit/ds/symlink/tps3808.pdf#page=7)를 유지한다.

전원 유효부터 U46을 제외한 TP1 계산값은 28.195 ms다. [5.42 Mbit](https://www.latticesemi.com/api/document/download?id=50462#page=11)를 49.6 MHz ×4로 전송하는 27.319 ms와 [초기화 33 ms](https://www.latticesemi.com/api/document/download?id=50461#page=85)를 전부 합치면 88.514 ms다. 여기에 PG 0.100 ms, RC 0.473 ms, 스위치 대기 0.031 ms, 전체 상승 1.908/0.8 ms를 추가하면 **91.503 ms**다. RC 상단에 상승 시간 1.5배는 92.918 ms, 2배는 94.111 ms다. 이전 RAMP의 동일한 표시값은 97.781~100.388 ms였다.

| B1.11의 기동 예 | 이른 PERST# 해제 | 94.111 ms 기준 해제까지 여유 | 해제 후 20 ms까지 여유 |
|---|---:|---:|---:|
| 기본 C12 1.5 nF, 동시 | 11.400 ms | −82.71 ms | −62.71 ms |
| 시험 C12 10 nF, 동시 | 79.200 ms | −14.91 ms | +5.09 ms |
| 시험 C12 10 nF, U6가 9.543 ms 선행 | 69.657 ms | −24.45 ms | −4.45 ms |
| 기본 C12, 카드 전원 선행 후 Pi RST_B가 300 ms에 해제되는 예 | 300 ms | +205.89 ms | +225.89 ms |

[지그의 U6 지연과 Pi 입력 조건](b1-11-mini-startup.md)을 사용했다. 먼저 역급전과 TP2 LOW 유지를 확인한 뒤 카드 선행 기동으로 원인을 분리한다. 300 ms는 예시다. 동시 기동과 웜 리셋은 따로 시험한다. 100 ms는 비교선이며 [Gen1의 리셋 해제 후 Detect 진입](https://pcisig.com/PCI%20Express/ECN/Base/RelaxedDetectTiming)과 구분한다. 계산에 없는 클럭 전환·FPGA 기동 완료·링크 준비 시간이 더 필요하다. 실제 PERST#, REFCLK, TP1, DONE, Detect와 Linux 첫 열거는 미확인이다. X61에 지그의 시간을 적용하지 않는다.

## 전압 여유와 제조 데이터 검사

U46 전후를 각각 추출해 VIN 세 핀과 VOUT 세 핀을 패키지에서 등전위로 가정했다. U5 피드백 지점부터 두 비드 전단까지 7 mΩ 스위치 포함 9.92·9.99 mV의 전압 강하를 계산했다. 비드 65 mΩ에서 AUX 복귀 여유는 기존 348 kΩ 유지 시 0.52 mV에서 316 kΩ 적용 시 2.20 mV로 개선된다. SerDes는 4.44 mV다. 0·7 mΩ 두 조건에서 각각 576가지 C·비드 저항·인덕턴스·ESR 조합을 계산했다. 0.5 µs 부하 제거 시 최소 상한 여유 2.26 mV, 0.1 µs 추가 사례 2.07 mV다. 리플 가정 8 mV가 10 mV가 되면 후자의 여유는 약 0.07 mV다. 스위치와 벅의 비선형 과도응답은 포함하지 않았다.

| 검증 | 결과 | ZIP 내 증빙 |
|---|---|---|
| KiCad 9.0.7 | 18장 ERC·DRC·미연결·회로도 대조 각 0건, R1·R2·C166 미실장 | Checks/erc.json, drc.json, net.xml |
| 아트웍 | 배선 4,829개, 비정규 각도·두 선분의 45° 초과 꺾임·중복·지지 동박 없는 끝점 0건. 50 µm 미만 88개 유지 | Checks/RAMP-checks.json |
| 기준면 | 고속 배선·비아 188개 동일. PCIe·REFCLK 18개 구간의 지정 인출부 밖 기준면 누락 0 mm. 기존 센스·켈빈 기준면 공백 12건 유지 | Checks/RAMP-checks.json의 planes |
| CAM 재구성 | 거버 15개와 PTH·NPTH 2개. U1 동박·마스크·페이스트 각 381개 중심과 면적, U46 각 10개 중심과 크기를 대조했다. 도금 663개, 비도금 2개, 8층 비아 랜드 5,272개 대조. 431개 논리 넷에서 넷타이 7개를 반영한 424개 도체. 2,007개 검사점, 단선·쇼트·미검사 도체 0건 | CAM/RAMP.ipc, Checks/RAMP-artwork.json, RAMP-bare-board-test.json |
| 공정 | 비아 659개 중 패드 중첩 173개와 마스크 근접 21개에 수지 충전·동도금 캡 지정. 공구 +40 µm, 반경 손실 20 µm에서 최소 링 76.82 µm. +50 µm에서 71.82 µm로 3 mil 미달 | CAM/A3-via-in-pad.csv, Checks/RAMP-vias.csv, RAMP-mask.csv |
| 조립 | 292개 BOM·CPL·STEP 대조. 80 µm 스텐실의 면적비 0.66 미만 0건. 실장용 검토 페이스트는 Assembly/Stencil-Review에 분리 | Assembly/RAMP-BOM.csv, RAMP-CPL.csv, RAMP.step, Checks/RAMP-stencil.json |

## 처음 전원을 넣을 때

1. 전류 제한된 외부 지그에서 C18·C172·TP10과 입력 전류를 동시에 기록한다. 냉간과 짧은 재인가에서 500 mA 초과, 선충전, 비단조 상승, 전원 폴트가 있으면 중지한다. USB-C는 카드 외부 시험에만 사용한다.
2. [ECP5UM 전원 시퀀스](https://www.latticesemi.com/api/document/download?id=50461#page=52)에 따라 C25의 VCCA가 C24의 VCCAUXA보다 먼저 올라야 한다. 두 비드 후단의 단조 상승과 0.01~10 V/ms 범위를 확인한다. U46 출력 평균은 1.09 V/ms로 추정하지만 후단 파형을 직접 측정한다. 비드 후단과 FPGA 근처에서 전압 상하한과 링잉을 확인한다. TP1, DONE, PERST#와 비교한다. 동시 부하·부하 제거까지 재현하고 2.375~2.625 V 범위를 벗어나거나 감시기가 반복 복귀하면 원인을 먼저 수정한다.
3. 열 보호는 TH1 기준 기본 59.8°C 차단, 49.8°C 복귀다. 과열인지 센서 위치와 차단점 문제인지 열전대와 접합 온도 추정으로 구분한다. R173 한 개를 57.6 kΩ에서 71.5 kΩ으로 교체하는 경우 명목 65.6°C 차단, 55.5°C 복귀다. 75°C 접합 목표까지 센서와 접합 차이, 차단 후 추가 상승, 측정 불확도의 합이 7.70°C 이내일 때만 검토한다. 두 실장안은 모든 넷·부품 위치·거버·드릴과 STEP 외형이 같다. R173을 바꾸면 열 감시 경로 계산이 2.1542 ms에서 2.1521 ms로 줄고 CT2와의 시간차는 1.0082 ms에서 1.0103 ms로 늘어난다. 두 경우 모두 CT2가 더 늦으므로 TP35 이후 시점은 같다. `Rework/R173-location.svg`, `Rework/R173-only.csv`, `Checks/RAMP-R173.json`을 함께 본다.
4. X61 WWAN 슬롯의 PCIe 결선, 스탠드오프와 케이스 간격, 실제 전원 한도는 장착 전 확인한다. 접점당 50 mΩ, 3.003 V 가정의 명목 요구량은 479.4 mA, 빠른 충전은 528.0 mA다. 빠른 충전에서 NT8은 2.872 V로 예상되어 최대 복귀 문턱 2.839 V까지 약 33 mV가 남는다. B1 시험 한도를 X61 사양으로 해석하지 않는다.

### 냉간 파형 확인

ZIP의 `Checks/RAMP-capture.csv`는 빈 양식이다. 시간 단위는 µs, R7은 오프셋을 보정한 TP8−TP9의 mV, 나머지는 V다. 카드의 aux_v는 TP10, c18_v는 C18.1, c172_v는 C172.1, c25_v는 C25.1, c24_v는 C24.1이다. JP1 인가 100 µs 전부터 PROGRAM_N 90% 도달 1 ms 뒤까지 1 µs 이하 간격으로 같은 시간축에 기록한다. 계측 채널이 모자라면 별도 기록으로 검토하고 비동기 파형을 합쳐 판정하지 않는다.

Checks 폴더에서 `python check_a3_ntc_ramp_capture.py capture.csv --r-mohm R --r-error-mohm dR --mv-error dV`를 실행한다. R과 dR은 교정된 저항과 절대 오차(mΩ), dV는 절대 측정 오차(mV)다. HOLD는 500 mA 관측 초과, REVIEW는 불확도·충전 순서·파형 이상 등 재검토가 필요한 경우다. WITHIN_SAMPLED_BUDGET은 입력한 표본에서만 유효하다. 50 mV 선충전과 20 mV 하강 검출은 계측용 기준이다. TP7 2.69386 V 최초 통과부터 IO 10%까지 3,162 µs 미만이면 TP35와 NT8을 직접 재확인한다. 공통 입력 검사기의 AUX 단계 구분은 기존 2.574 V를 유지한다. 별도 R2의 TP10 구간은 공칭 2.560735 V의 10~90%로 계산한다. 빠른 재시작과 PERST#는 별도로 확인한다.

## 재현

저장소 루트에서 KiCad Python에 scripts, build/routing-deps, build/fabrication-deps를 추가한다. STEP 검사는 Python 3.12와 build/ocpdeps를 사용한다. `--publish`는 로컬 검토 파일만 생성한다. 기존 RAMP와의 가공 데이터 비교에는 저장소 이력을 사용한다. 이력이 없는 환경에서는 `--previous`로 기존 RAMP ZIP 경로를 지정한다.

```text
python scripts/stage_a3_ntc_ramp.py build/ntc-aux7/local --cli kicad-cli
python scripts/stage_a3_ntc_ramp.py build/ntc-aux7/local --mesh
python scripts/check_a3_ntc_ramp.py build/ntc-aux7/local
python3.12 scripts/check_a3_ntc_ramp_step.py build/ntc-aux7 --cli kicad-cli
python scripts/package_a3_ntc_ramp.py build/ntc-aux7
python scripts/check_a3_ntc_aux_rework.py build/ntc-aux7 --ramp --cli kicad-cli --step-python python3.12
python scripts/package_a3_ntc_ramp.py build/ntc-aux7 --publish
python scripts/build_review.py --refresh-index
```
