# B1.12 Mini PCIe 지그와 A3 NTC-RAMP R2 기동 검토

**시제품 발주 보류.** R2의 전원 기동과 Pi의 링크 대기 시간을 분리해 관측하기 위한 지그다. A3 카드와 X61 본체에는 U23이 없다. B1.11의 C12만 교체해도 이 회로가 되지 않는다. Pi 5가 루트 컴플렉스이며 한 번에 소켓 하나만 사용한다.

ZIP 전체를 풀고 `hardware/b1-cem-release-timer/pcie_interface_bench.kicad_pro`를 연다. `Review/B1.12.pdf`에서 1쪽은 구성, 2쪽은 U3, 7쪽은 U6와 U23이다. `Review/B1.12-Mini-delay.png`의 황색과 청록색에는 하면 신호도 겹쳐 표시했다. 교차점에서 층을 구분하려면 CAM의 F.Cu와 B.Cu를 따로 켠다. `Review/B1.12-top.png`는 실장부 확대다.

## 리셋 경로

| 단계 | 조립과 검사 | 판단 근거 |
|---|---|---|
| U6 | LTC2962HUD, DVCC와 RDIS는 M_3V3. R28은 5.23 kΩ, R29는 1 kΩ. R30 미실장, R32·R31 각 10 kΩ | 3.3 V 전용 Mini 조립이다. V2는 3.3 V를 별도로 감시한다. JP1.3은 비운다. |
| U6.5 → R27.2 → U23.1 | R27 22 kΩ의 1번을 3.3 V로 변경. C12는 1.5 nF C0G 유지 | U6의 HIGH 출력 하한과 U23의 HIGH 입력 기준이 모두 전원 전압의 70%인 조건을 고려했다. 풀업은 LOW일 때 약 0.16 mA를 추가한다. |
| U23.5와 U23.2 | LTC6994IS6-1#TRMPBF, TSOT-23-6. C31 100 nF. V+와 GND는 같은 Mini 전원 도메인 | 1번 IN, 2번 GND, 3번 SET, 4번 DIV, 5번 V+, 6번 OUT이다. DFN과 핀맵이 다르다. |
| U23.6 → R72.1 → U3.3 | R72 22 kΩ 풀다운. R69 165 kΩ으로 추가 지연 조정 가능 | 전원 정상 신호가 올라갈 때만 계시한다. 입력이 다시 내려가면 지연을 취소한다. R72는 출력이 고임피던스일 때의 보조 수단이다. |
| U3.4 → TP2 → JM1.22 | Pi RST_B, Pi PWR_EN, M_RESET_READY 세 신호의 AND | 전원 정상 상태의 웜 리셋은 Pi를 바로 따른다. 전원 이상 검출과 논리 전파에는 유한한 시간이 걸린다. CEM 회로는 B1.11 통합 조립을 유지한다. |

[ADI LTC2962 전기 특성과 RDIS](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc2962-2963-2964.pdf#page=3) · [ADI LTC6994 핀 기능](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC6994-1-6994-2.pdf#page=10) · [TI U3 입력 규격](https://www.ti.com/lit/ds/symlink/sn74lvc1g11.pdf#page=4)

## 지연과 기동 예외

R28·R29는 각각 ±0.1%에 25 ppm/K × 65 K를 더했다. 문턱은 0.4975~0.5025 V × (1 + R28/R29)에 입력 누설 ±15 nA × R28을 더해 **3.08572~3.14449 V**다. 분압기는 R28.1의 전압을 본다. R28.1, TP9, JM1과 A3 J1의 실제 전압 차이가 있으므로 3.003 V를 넘은 시각을 각각 기록한다. U6는 10% 과구동에서 저전압 전파 지연 최대 40 µs다. 문턱 바로 아래에서는 따로 측정한다.

R70 위쪽 100 kΩ, R71 아래쪽 52.3 kΩ에 각각 ±1%와 ±100 ppm/K × 65 K, DIV 입력 누설 ±10 nA를 적용하면 DIV/V+는 0.33585~0.35103이다. [ADI 표 1](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC6994-1-6994-2.pdf#page=13)의 코드 5 범위 0.32875~0.35875 안이다. R69는 ±0.1%와 25 ppm/K × 65 K, IC는 ±3%로 잡았다. 32,768 × (165/50) × 1 µs에서 **104.615~111.671 ms**가 나온다. C12 ±5%와 30 ppm/K × 65 K를 U6의 12~24 ms에 비례 적용해 11.377~25.247 ms를 더했다. 지터, 외부 누설, 글리치와 부팅 환경은 별도 검증한다.

**시동 우회 가능성**이 남아 있다. [U23 기동 설명](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC6994-1-6994-2.pdf#page=16)에 따르면 내부 초기화가 끝날 때 IN이 HIGH면 OUT은 지연을 생략한다. 전형 초기화 시간 1.65 ms에는 보증 상한이 없다. 냉간, 잔류 전하가 있는 재인가, 저전압 복귀를 따로 본다. U23 V+가 2.25 V 미만일 때의 논리 상태는 보증하지 않는다. R27.2가 충분히 LOW인지 확인하며 R72.1이 먼저 올라가거나 펄스가 생기면 시험을 중단한다.

| R28.1 기울기 | 가장 이른~늦은 해제 | 94.111 ms 기동 예 이후 이른 해제까지 | 늦은 해제 이후 200 ms까지 | 추가 훈련 20 ms 가정 후 |
|---|---:|---:|---:|---:|
| 문턱과 기준 시각 일치 | 115.99~136.92 ms | +21.88 ms | +63.08 ms | +43.08 ms |
| 10 mV/ms | 124.26~151.07 ms | +30.15 ms | +48.93 ms | +28.93 ms |
| 3 mV/ms | 143.57~184.08 ms | +49.46 ms | +15.92 ms | −4.08 ms |
| 2 mV/ms | 157.35~207.66 ms | +63.24 ms | −7.66 ms | −27.66 ms |

표의 0 ms는 R28.1이 3.003 V가 되는 시각으로 가정했다. Pi의 두 입력도 이때 HIGH이고, R2 전원 유효 시각도 같다고 놓은 민감도 계산이다. 실제 해제는 세 입력 중 마지막 HIGH 뒤다. [Pi rpi-6.12.y 드라이버](https://github.com/raspberrypi/linux/blob/rpi-6.12.y/drivers/pci/controller/pcie-brcmstb.c#L1644-L1679)의 약 200 ms는 Pi 자체 리셋 해제부터의 비교 창이다. 훈련 20 ms는 예산 가정이다. R2의 94.111 ms는 초기화 33 ms와 x4 전송을 더한 계산 예다. 실제 DONE과 Detect는 따로 관측한다. 전원 선행으로 지연이 이미 끝난 경우에는 표를 적용하지 않는다.

## 전류와 전압

3.35 V ±1%의 낮은 쪽 3.3165 V, 각 전원 접점 75 mΩ, 접지 한 접점의 보수적 저항 75 mΩ, 기타 전압 강하 40 mV를 적용했다. 양면 동박과 비아, 두 내층 접지면을 다시 추출했다. 지그 자체 부하로 R12 부근 2 mA, U6 2 mA, U3 1 mA, U23 1 mA를 배정했다. 6 mA는 추정 예산이며 C31 등 최초 충전은 별도다. R7에서 지그와 카드를 합해 **500 mA 한도**를 유지한다.

| C 합계 +20%의 R2 계산 | R7 전류 | 500 mA까지 |
|---|---:|---:|
| U46 상승 0.954 ms, 효율 75% | 489.74 mA | +10.26 mA |
| U46 상승 0.954 ms, 효율 70% | 522.36 mA | −22.36 mA |
| U46 상승 1.431 ms, 효율 70% | 494.52 mA | +5.48 mA |
| 전단과 후단 동시 충전, 빠른 상승, 효율 75% | 582.26 mA | −82.26 mA |

CORE 300 mA, IO 100 mA, AUX·SerDes 80·40 mA, 기타 150 mW를 가정했다. 첫 행 R28.1은 3.252 V로 높은 문턱보다 107.48 mV 높다. TP9는 3.265 V다. 구리 면적 요소 0.08과 0.02 mm²의 입력 전류 차이는 0.035 mA다. 1 A 단위 전류 해의 최대 잔차는 1.91 µA다. 모델 수렴과 실제 회로의 정확도는 별개다.

효율 70%에서 두 단계가 분리돼도 U46의 10~90% 상승이 **1.303 ms 이상**인지 확인한다. 0.954 ms 예에서 필요한 효율은 약 73.35%다. [TPS22998 표 6.8](https://www.ti.com/lit/ds/symlink/tps22998.pdf#page=7)은 전형값을 준다. CT는 이미 느린 GND 설정이다. 지그 R69는 리셋 해제만 바꾼다. 전류 제한과 R7을 바꾸지 않는다.

**500 mA를 올리지 않는 이유**는 한쪽 접점으로 쏠리는 전류다. 전원 접점 5개 또는 4개가 접촉하고 그중 한 개가 0 mΩ, 나머지가 각 75 mΩ인 25가지 가정에서 카드에 700 mA를 흘렸을 때 52번이 끊기고 41번이 이상 접점이면 41번에 675.8 mA가 집중된다. 이는 위험을 보기 위한 계산이며 시험 지시가 아니다.

**U46 대체 검토**에서 [TPS22997 핀 표](https://www.ti.com/lit/ds/symlink/tps22997.pdf#page=3)와 [TPS22998 핀 표](https://www.ti.com/lit/ds/symlink/tps22998.pdf#page=3)를 비교했다. R2에서 4번은 RAW_2V5에 직결된다. TPS22997의 4번은 오픈드레인 PG이므로 그대로 실장하면 출력이 LOW일 때 전원과 충돌한다. 6번도 QOD로 바뀌고 9번 CT에는 [최소 30 V 커패시터](https://www.ti.com/lit/ds/symlink/tps22997.pdf#page=14)가 필요하다. R2용 대체 BOM에서 제외한다.

## 실물 검사 순서

1. 전원을 끄고 JM1만 사용한다. JH1에 Pi 5용 FFC를 연결하고 JC1, JP2, 카드 USB-C와 JP1.3을 비운다. JP1.1은 GND, JP1.2는 전류 제한 공급기다. 기준 카드로 역급전과 초기 LOW를 먼저 확인한다.
2. TP8−TP9를 교정한 R7으로 나눠 입력을 관찰한다. 오차 상한까지 500 mA 미만인지 확인한다. R2 C18, TP10, C24와 C25에서 순서와 중첩을 확인한다. 전류 제한에 닿거나 순서가 바뀌면 중단한다.
3. R27.2, R72.1, Pi 측 R18.1과 TP1, 지그 TP2를 같은 시간축에 기록한다. U3 입력은 VCC 3~3.6 V에서 VIH 2 V 이상, VIL 0.8 V 이하와 전이율 10 ns/V 이하를 확인한다. RT·SET·DIV는 건드리지 않는다. [Mini 규격 표 3-9와 클럭 타이밍](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=44)에 따라 REFCLK 안정이 PERST# 해제보다 100 µs 이상 앞서는지 확인한다.
4. 카드 TP1 PROGRAM_N, TP3 DONE, R4.2 PERST#와 링크 상태를 기록한다. 냉간 비교는 `Verification/startup-events.csv`에 한 행씩 넣고 해당 폴더에서 `python check_b1_12_events.py startup-events.csv`를 실행한다. R7 전류는 측정 불확도를 포함한 상한을 쓴다. 모르는 시각은 비워 둔다. HOLD는 전원 한도 위반, U23 출력 선행·동시 상승 또는 U3 입력보다 이른 해제를 가리킨다. REVIEW는 누락·순서·시간 재검토다. WITHIN_EVENT_SCREEN은 기록한 시점만 확인한다. 파형 원본과 웜 리셋은 별도 검증한다.

## 산출물 검사

KiCad 9.0.7에서 10장, 197개 넷, 번호 있는 패드 662개, ERC·DRC·미연결·회로도 불일치 0건을 확인했다. 실장 133개, 미실장 R30·R35·R46이다. 상면에 스텐실 개구 16개가 늘었다. 11개 Gerber와 PTH 528개·NPTH 10개, IPC-D-356 1,026항목을 대조했다. IPC 비아 351개의 마스크 표기는 PCB와 양면 Gerber에서 복원했다. 데이터·클럭·USB 차동 7쌍과 기준면, 타이머 관련 25개 신호 선분의 0.18 mm 폭과 방향을 검사했다. 새 부품과 인접 STEP 몸체의 평면 최소 간격은 U23–R70 약 1.30 mm다. STEP 유전체 1.4942 mm와 완성 보드 명목 1.6 mm를 구분한다. EMI·임피던스·온도·실장 공차와 실제 열거는 실물 확인 대상이다.

<!-- online -->

[통합 화면](../../review/index.html#b1-delay) · [B1.12 설계 ZIP](../../review/b1-cem-release-timer/B1.12-MINI-DELAY.zip) · [검사 수치](../data/b1-12-mini-delay.json) · [R2 카드](a3-ntc-ramp.md) · [이전 B1.11](b1-11-mini-startup.md)

KiCad Python에서 `scripts/build_b1_12.py --cli <kicad-cli> --step-python <Open-CASCADE용-Python>`으로 재생성한다. B1.11 통합 조립과 R2의 네이티브 파일을 기준으로 핀과 실장 변화를 검증한다.
