# A3 가속카드와 B1 벤치의 초기 검증

**현행 시험 조합은 [A3 R4.10-P2C](manufacturing/a3-reset-p2.md)와 [B1.13](manufacturing/b1-13-mini-por.md)이다.** [소켓 받침](bench-mechanical-design.md)과 [통합 측정표](../review/index.html#p2-bench)를 먼저 본다. P2C는 C144 100 pF, C172 220 pF다. 카드의 J1.22는 R5.1, FPGA 리셋은 U7.5다. R4.2와 U7.2는 모두 접지다. 지그 TP2와 카드 TP2는 각각 PERST#와 INIT_N이다. 아래 다른 판본의 핀 지시를 P2C에 적용하지 않는다.

[동작 중 고온 차단·복귀 모의](manufacturing/a3-reset-p2.md#동작-중-고온-차단과-복귀-시험)는 기본품에서 Pi 케이블을 분리하고 수행한다. 무전원에서 미리 부착한 접점으로 신호를 바꾼다. 지그 TP2는 PERST#, 카드 TP2는 INIT_N이다. 시험선을 모두 제거한 뒤 호스트 접속 시험으로 넘어간다.

[P2C-X6S 시험안](manufacturing/a3-p2c-x6s.md)은 조립 기록을 별도로 둔다. C8·C17과 C9·C18 네 부품을 확인하고 `--x6s`와 전용 기록표를 사용한다. C144 100 pF, R173 57.6 kΩ을 유지한다. 기본판도 handoff 및 split의 동시 충전 기울기를 확인한다.

전원을 연결하기 전에 B1.13의 R69.2와 R72.1이 연결되고 GND와 단락되지 않았는지 확인한다. U23은 LTC6995-2다. 냉간 기동은 B1.13 ZIP의 Verification/B1.13-events.csv를 쓰고 R72.1 상승 뒤 250 ms 이상 재전이가 없는지 확인한다. 기존 [B1.12](manufacturing/b1-12-mini-delay.md)는 해당 ZIP의 Verification/P2C-events.csv만 쓴다. 카드 파형 검사는 P2C ZIP의 Checks/P2-ramps.csv를 쓴다. X61은 P2C ZIP의 Checks/P2-boot.csv에 fixture=X61로 기록한다. USB-C는 슬롯에서 분리한 카드의 외부 시험 전용이다.

## R4.10 기준판 전용 절차

X61 장착 시험에는 [접점 전압과 절전 및 기동 순서](x61-slot-margin.md)를 적용한다. R4.10 ZIP의 `X61-current.csv`와 `X61-events.csv`는 X61용이다. `R4-capture.csv`와 `R4-events.csv`는 B1.12용이다.

**기준판 조합은 [A3 NTC-RAMP R4.10과 B1.12](manufacturing/a3-ntc-r4.md)다.** Mini 3.3 V 전용으로 구성한다. 지그의 R30 미실장, R32 10 kΩ과 JP1.3 미연결을 확인한다. 카드의 U46 TPS22997RYZR, U47 TPS3895ADRYR, C172 100 pF, C174 100 nF, R14 10 kΩ, R180 348 kΩ, C167 820 pF를 대조한다. R183과 R184는 R4.10에 없다. USB-C는 X61과 지그에서 분리한 카드 단독 시험에만 쓴다.

**리셋 입력부터 확인한다.** [J1.22와 U7 검사](manufacturing/a3-ntc-r4.md#j122-리셋과-입력-한계)에서 TP2(B1)와 U7.2(A3)는 슬롯 PERST#이며 R4.2(A3)는 FPGA 쪽 신호다. R4.10의 U7은 슬롯 전원에서 동작한다. USB 단독에서는 R4가 FPGA 쪽 리셋을 해제할 수 있으므로 외부 프로그래밍만 한다.

1. 기본 C144 220 pF, C173 10 nF와 R173 57.6 kΩ에서 시작한다. C18.1과 TP10은 U46의 입력과 출력이다. U5 PG, C172.1, U46.10과 함께 관측한다. C23·C24 실효용량과 100 ns 부하 제거는 별도 측정한다.
2. [R4.10 ZIP](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4.zip)의 `Checks/R4-capture.csv`와 `R4-events.csv`를 사용한다. 지그 R7과 카드 전압은 JP1이 켜지기 전부터 링크 성립까지 기록한다. 카드 TP2는 INIT_N이고 지그 TP2는 Mini PERST#다. [전체 판정 절차](manufacturing/a3-ntc-r4.md#실측-절차와-판정)에 따라 불확도를 포함한 500 mA와 리셋 순서를 확인한다.
3. [기동 비교용 100 pF와 8.2 nF](../review/index.html#r46-trial)는 별도 시험이다. 기존 JP1 전압 하한에서 501.47 mA이므로 기본 실장과 섞지 않는다. U43이 감시하는 네 레일의 안정 시간과 C18 기동 순서를 확인한다. R173 조정은 따로 진행한다.

## 이전 기판별 비교 기록

**이전 NTC-RAMP-R2의 TP10은 U46 출력이다.** 전단 RAW_2V5는 C18.1에서 측정한다. R180 316 kΩ, U46 TPS22998, R183 4.7 kΩ, C172 6.8 nF, C24 15 µF, C147 1 nF와 R173 기본값을 대조한다. C166은 미실장이다. TP7과 TP35를 비교해 입력 복귀 지연과 열 보호를 함께 확인한다. 카드 단독 전원에서 Pi 역급전이 없고 TP2가 LOW인지 먼저 확인한다. 그 뒤 지그 기본 C12로 카드 선행 기동과 동시 기동을 분리해 기록한다. B1의 TP8·9 양단 전압, C18.1, C172.1, TP10을 함께 기록하고 C25.1의 VCCA가 C24.1의 VCCAUXA보다 먼저 켜지는지 확인한다. [순차 충전 기준](manufacturing/a3-ntc-ramp.md)과 해당 ZIP의 실장표를 적용한다. 아래의 TP10 RAW 표기는 U46이 없는 기판에만 해당한다.

**이전 NTC-AUX-EVAL**의 변경품은 R180 348 kΩ, R181·182 332 kΩ과 U5·U20 분압기, C15·17·18·24·82·83, FB1·2다. 기존 판의 스텐실·CPL과 섞지 않는다. C17·18의 실효 용량 합계가 10 µF 이상인지 확인한다. TP10, C76.1, V10 뒤 C24.1과 R7을 동시 기록한다. 기존 견적판 V10 뒤는 C82.1이다. R7 500 mA 한도, 2.375–2.625 V, 부하 해제 후 최대 리플과 감시기 재진입을 측정 불확도까지 포함해 확인한다. [실장별 계산과 시험 중단 조건](manufacturing/a3-ntc-aux-pdn.md)

초기 대조군에서는 **A3 NTC 초도판**과 **B1.11 통합 실장**을 시험 조합으로 사용했다. B1.10은 CEM 리셋 타이밍의 대조군으로 쓴다. 전원·기구·USB 브리지 시험은 FPGA 구성 없이 진행할 수 있다. PCIe 열거는 먼저 별도의 정상 Endpoint로 확인한다. A3 자체의 열거에는 검증된 구성 이미지가 필요하다. 아래 항목의 실측값은 아직 없다. [A3 NTC KiCad 및 견적 ZIP](../review/a3-ntc-push-pull/A3-NTC-FIRST-ARTICLE-RFQ.zip) · [B1.11 조립별 제조 ZIP](../review/b1-cem-release-timer/B1.11-POPULATION-OPTIONS.zip) · [B1.10 대조군](../review/b1-12v-monitor/B1.10-CEM-ENGINEERING.zip)

A3와 대조군 B1.10의 회로도를 KiCad에서 다시 열어 넷리스트와 PCB를 대조했다. A3 골드핑거 **52개**와 B1.10의 FFC·소켓·전원 패드 **258개**가 해당 회로도와 일치한다. PCIe lane 0과 REFCLK는 JH1에서 JM1을 거쳐 A3 U1까지 극성과 방향을 확인했다. JH2에서 JC1로 이어지는 CEM의 lane 0과 REFCLK도 확인했다. A3의 1.5 V 접점 세 곳과 USB 핀 36/38은 개방이다. B1.10 기본 실장은 1.5 V도 감시하므로 A3에 3.3 V만 공급하는 시험은 아래의 R30/R32 조립 조건을 적용한다. [핀별 대조 결과](data/a3-ntc-b1-10-interface.json) · [NTC판 장착 3D와 체결 수치](bench-mechanical-design.md#b110-전체-조립)

B1.11 통합 실장에서도 동일한 A3 접점 52개와 벤치 패드 258개, R32·R33·R47 실장을 다시 대조했다. A3 Mini 시험에는 JP1.3을 비워 둔다. 일반 PCIe로 전환할 경우에만 해당 DUT의 전원 요구에 따라 JP2를 연결하고 B1.11의 리셋 해제 조건을 적용한다. [통합 실장 핀 대조](data/a3-ntc-b1-11-interface.json) · [B1.11 조립과 절차](manufacturing/b1-11-populations.md) · [통합 실장 3D와 체결 치수](bench-mechanical-design.md#b111-통합-실장-전체-조립)

## 1. 전원 연결과 기준 DUT 확인

> 아래 초기 A3의 U7·R4 측정점과 시간 기록은 해당 회로도에서만 사용한다. P2C에는 위의 전용 절차를 적용한다.

1. 무전원 상태에서 베이스·지지대·보드 외곽을 확인하고, A3의 골드핑거, 상단 체결홀, USB-C 셸, U43.15 충전·캡 도금 지점을 검사한다. FFC의 1번 핀 연속성과 접점 방향을 확인한다. Pi 5는 Mini의 `JH1` 또는 CEM의 `JH2` 쪽 한 위치에 설치하고 선택하지 않은 소켓의 DUT와 전원은 분리한다. 삽입·FFC 변경 전에는 Pi와 DUT 전원을 모두 끈다. [B1 조립 STEP과 정렬 치수](bench-mechanical-design.md) · [Pi 5 FFC 규격](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf)
2. Pi는 별도 USB-C 전원에 연결한다. B1의 DUT 전원은 조정된 전류 제한형 외부 전원으로 공급한다. Mini `JP1.1`은 GND, `.2`는 3.3 V, `.3`은 1.5 V다. A3는 Mini의 3.3 V에서 기동한다. B1.10에서 1.5 V 공급을 생략할 때는 먼저 R30을 제거하고 R32를 10 kΩ으로 실장한다. 기본 조립에는 1.5 V를 공급해야 PERST#가 해제된다. CEM `JP2.1`은 GND, `.2`는 3.3 V, `.3`은 12 V, `.4`는 3.3 Vaux다. AUX가 필수인 일반 PCIe 카드는 전원을 끈 상태에서 R35와 R46을 제거하고 R33과 R47을 실장한 뒤 JP2.4에 3.3 Vaux를 공급한다. JC1의 JG1.1에는 공급원의 정상 신호, JG1.2에는 신호 귀환을 연결한다. [공통 하네스와 전원 조건](manufacturing/b1-source-power-good.md#배선과-동작) · [B1.10 변경 내용](manufacturing/b1-12v-monitor.md)
3. 선택한 소켓에 검증된 저전력 x1 호환 Endpoint를 장착한다. Mini는 무전원에서 JM1에 비스듬히 밀어 넣고 H1/H2 두 지지대에 무리 없이 내려앉는지 확인한다. 두 M2 관통 나사가 가볍게 통과해야 하며, 나사로 카드를 끌어당겨 수평을 맞추지 않는다. 양쪽 골드핑거의 삽입 자국과 카드 휨을 체결 전후 대조한다. DUT 전압을 안정화한 다음 Pi를 켠다. 기본 링크와 A3 목표인 Gen1 x1을 확인한다. B1은 명목 Gen2 x1 호스트와 두 소켓을 하나씩 시험하는 구조다. CEM 물리 x16 소켓도 전기적으로 lane 0만 사용한다. [B1 경로와 제약](interface-bench.md#목적과-기준-호스트)

| 경로 | 호스트 제어와 상태 | 외부 입력–소켓 션트 측정점 |
| --- | --- | --- |
| Mini | TP1 PWR_EN, TP2 PERST#, TP3 DET_WAKE | 3.3 V `TP8−TP9` (R7), 1.5 V `TP10−TP11` (R8) |
| CEM | TP4 PWR_EN, TP5 PERST#, TP6 DET_WAKE, TP7 PRSNT# | 3.3 V `TP12−TP13` (R9), 12 V `TP14−TP15` (R10), 3.3 Vaux `TP16−TP17` (R11) |
| 기준 접지 | TP18 GND | 션트 양단은 차동 측정한다. |

JC1 접점의 부하 전압과 온도는 기준 Endpoint 삽입 전에 계측 카드로 측정한다. P1과 P2에서 세 레일, PERST#, WAKE#를 관측할 수 있다. B1.10의 12 V 국부 저전압과 복귀 시험에는 P2의 A2/A4 전압과 A13/A14 REFCLK를 사용한다. [P2 파형 확인](manufacturing/b1-cem-power-probe-p2.md#파형-확인) · [P1 부하 시험](manufacturing/b1-cem-power-probe.md)

DUT 전원을 끈 상태와 정격으로 올린 상태에서 Pi 쪽 TP3 또는 TP6을 각각 관측한다. 정상 전원 상태에서 카드에 규격에 맞는 open-drain LOW를 인가해 TP3 또는 TP6에서 LOW 전달과 해제를 확인한다. CEM WAKE# 시험에는 JP2.4의 3.3 Vaux가 필요하다. 다시 모든 전원을 끈 뒤 다른 소켓으로 옮긴다. [WAKE# 동작 범위와 회로](interface-bench.md#wake-격리와-측정)

션트 10 mΩ의 감도는 10 mV/A다. 저전류에서는 오프셋을 기록하고, 빠른 돌입은 대역폭을 기록한 전류 프로브나 차동 계측으로 확인한다. 일반 접지 클립을 션트의 어느 전원 단자에 연결하면 공급원을 단락시킬 수 있다. `PWR_EN`은 TP1/TP4에서 관측하고 DUT 쪽 reset 게이트의 입력에도 사용한다. DUT 전원은 별도 PSU로 수동 제어한다.

Mini U3.1·U3.6과 CEM U4.1·U4.6에서 호스트 RST_B와 PWR_EN을 본다. DUT 없이 Pi만 인가한 경우, DUT 전원만 인가한 경우, 두 전원이 켜졌으나 RST_B가 LOW인 경우, 두 호스트 입력이 HIGH인 경우에 TP2/TP5를 각각 캡처한다. CEM에서 AUX만 살아 있을 때도 역급전과 PERST# 상태를 확인한다. **B1.10 및 B1.11 CEM은 JG1.1, 실제 JC1.A11과 사용 중인 모든 소켓 전압을 같은 시간축에 기록한다.** 공급원 경보에서 첫 소켓 하한 이탈까지의 여유와 국부 고장 때 A11의 LOW 전환 시간을 각각 판정한다. U18 전원 노이즈 진단은 12 V 접점과 A11을 공통 기준 채널로 두고 C27 양단 및 U18.1을 함께 본다. [소켓별 조립과 기준 카드 시험](manufacturing/b1-10-populations.md) · [공통 전원 상실 CSV 판정](manufacturing/b1-source-power-good.md#동기-파형-csv-판정) · [PERST# 해제 CSV 판정](manufacturing/b1-perst-release.md)

Pi 5 V만 차단하는 시험에서는 R4.1의 전압과 JH2의 부호 있는 5 V 전류를 A11과 함께 기록한다. 3.3 V와 AUX가 남아 있을 때 감지 분압기에서 유입되는 전류와 기준 커패시터 방전 구간을 확인한다. [FFC 전원과 부분 전원 시험](manufacturing/b1-12v-monitor.md#pi-5-ffc-전원과-부분-전원-시험)

## 2. A3 전원·과도·온도 측정

[8채널 전압 문턱](a3-power-monitor-review.md) · [NTC 초도품 온도·비교기 측정점](#조정형-ntc-초도품) · [TMP303C 비교판 상·하면 프로브 지도](../review/a3-direct-monitor/a3-tps3898-thermal-probe-map.svg)

| 관측할 신호 | 최종 A3 측정점 |
| --- | --- |
| 슬롯 입력, 선택 전원, 보호 입력 | B1 `JP1.2–JP1.1` 납땜 랜드에서 보드 입력, `TP9`에서 션트 후단, A3 하면 `C134.1–C134.2`에서 카드 슬롯 입력을 측정한다. A3 TP33 `SELECTED_3V3`, TP7 `VIN_PROTECTED`, TP34 전원 선택 상태. A3 기준 GND는 TP11이다. |
| 입력 감시와 폴트 | TP35 `INPUT_OK`, TP6 `INPUT_FAULT_N`. TP6는 TP33과 같이 측정한다. NTC 열 보호는 TH1 주변 온도, R178.1 `THERM_COOL`, R179.1 `THERM_WARM`을 함께 기록한다. |
| 레귤레이터 출력과 감시 상태 | TP9 IO, TP8 CORE, TP10 RAW AUX. TP36 IO_OK, TP37 CORE_GROUP_OK, TP38 AUX_GROUP_OK, TP5 ALL_RAILS_OK. |
| FPGA 인접 부하 레일 | IO C74.1, CORE C71.1, SERDES C81.1, RX C79.1, TX C80.1/C161.1, AUX C73.1, SERDES AUX C83.1의 가까운 .2 GND와 차동 측정. |
| 구성·리셋 | TP1 PROGRAM_N, TP2 INIT_N, TP3 DONE. 호스트 PERST#는 B1 TP2 또는 X61의 A3에서 읽는다. P2C는 R5.1과 U7.5를 사용한다. 이전 R4.10은 U7.2와 R4.2다. |

C134는 A3 하면 0603이다. 장착하면 접근이 좁아지므로 무전원 상태에서 차동 측정용 접점을 준비하고, 장착 후 두 패드 사이를 측정한다. B1과 A3의 귀환 강하를 따로 볼 때는 두 보드의 GND를 차동 측정한다.

B1 Mini의 JP1을 **3.35 V ±1%**로 맞추고 전류 제한 설정 오차를 포함해 **R7 전류 0.50 A 이하**에서 시작한다. 먼저 무부하 전압을 기록하고 카드 기동 시 JP1, R7 양단, TP7·TP35·TP1을 캡처한다. JP1 설정 하한 3.3165 V, 슬롯 5접점에 55 mΩ을 적용한 B1.11·A3 NTC 정적 모델은 R7 약 **0.411 A**를 예측한다. 여기에는 지그 자체 전류 5 mA를 포함했다. A3 0.70 A 설계 할당에는 별도 접점 전류 분배 검증이 필요하다. B1 초기 시험에서 공급 제한으로 기동이 멈추면 전류 제한·JP1 강하·TP7의 상승을 먼저 구분한다. `TP6`가 HIGH인 동안에도 짧은 전류 제한이 지나갈 수 있으므로, 밀리초 구간의 션트 전류와 TP7 상승을 함께 본다. 연속 전류 제한, 재기동 반복, 레일 극값 이탈 또는 예상 밖의 온도 상승이 있으면 전원을 끈다. [A3 NTC 슬롯 입력과 저전압 복귀](a3-ntc-slot-input.md) · [TI TPS25947 §7.3](https://www.ti.com/lit/ds/symlink/tps25947.pdf)

**AUX 충전 구간을 따로 측정한다.** 소량판의 앞선 정적 조건에서 명목 용량과 1 ms 상승을 적용하면, AUX가 올라가는 동안의 부하가 30 mA일 때 B1 R7은 492 mA, 60 mA일 때 527 mA가 필요하다. 실제 전류는 미확인이다. 첫 파형은 B1 JP1과 TP8−TP9, A3 TP7·TP9·TP8·TP10·TP1을 같은 시간축에 둔다. 지그 TP8/9는 션트 양단이고 카드 TP8/9는 CORE/IO다. [측정과 판정](manufacturing/a3-ntc-inrush.md) · [빈 CSV](data/a3-ntc-inrush-capture.csv) · [전류 판정 도구](../scripts/check_a3_ntc_inrush_capture.py)

시동 순서는 IO → CORE 및 VCCA → AUX 및 VCCAUXA → `PROGRAM_N` 해제로 확인한다. C8·C12·C17에서 조정기 출력을, 하면의 C74·C71·C81·C79·C80·C161·C73·C83에서 부하 전압을 각각 읽는다. C80과 C161을 함께 본다. TX의 느린 저전압 검출 여유 0.677 mV는 이전 TMP303C 비교판 기본 실장 모델이다. NTC판은 아래 두 실장안별 문턱과 해당 PCB에서의 국소 전압을 대조한다. [전원·접지 계측 위치](../review/assets/manufacturing/a3-rail-sense-probes.svg) · [전원 시험 기준](manufacturing/a3-rail-first-article.md) · [TX 단독 저전압과 복귀 절차](manufacturing/a3-rail-first-article.md#tx-trip-and-restart-with-input-power-held-on) 저전압 감시가 켜져 있는 동안 각 레일의 순간 최저·최고, 오버슈트, 링잉, 전원 복귀 및 오류 플래그를 기록한다. [Lattice 동작 범위](https://www.latticesemi.com/api/document/download?id=50461#page=51)

닫힌 X61에서는 보조 팬 유무와 동작을 기록하고, 같은 주변 온도·전원 모드·CPU/WLAN 부하에서 A3 장착 전후 우측 팜레스트 표면 온도를 비교한다. NTC판의 시험점과 공차는 아래 절차를 사용한다. TMP303C를 조립한 비교판의 58°C 정상 운전 상한, 62°C 고온 기동 및 U42 OUT 검사는 비교판 RFQ 절차를 사용한다. [열과 실장 환경의 합격 조건](thermal-environment-design.md#조립품-시험과-합격-조건) · [TMP303C 비교판 파형 절차](manufacturing/a3-thermal-first-article.md)

### 조정형 NTC 초도품

NTC판은 B1 Mini에서 열 보호 A/B 출력을 확인한 뒤 X61에 넣는다. 양면 지도와 같은 기판의 두 실장값에 대한 파형·온도 판정 도구가 견적 ZIP에 있다. [NTC 초도 견적 ZIP](../review/a3-ntc-push-pull/A3-NTC-FIRST-ARTICLE-RFQ.zip) · [현행 NTC 시험 절차와 CSV](manufacturing/a3-ntc-thermal-first-article.md) · [양면 측정 지도](../review/a3-ntc-push-pull/A3-NTC-thermal-probe-map.svg)

| 관측점 | 측정 목적 |
| --- | --- |
| TH1 옆 열전대와 U1 패키지 위 열전대 | 동일 시간축에서 센서 가까이의 온도와 FPGA 표면 온도를 기록한다. 접합 온도 환산과 측정 불확도를 같이 남긴다. |
| TP7, R178.1, R179.1 | 보호 입력 전압, 고온 허가 `THERM_COOL`, 저온 허가 `THERM_WARM`을 구분한다. |
| U4.1–C8.2, C74.1–C74.2, TP1, TP3 | 벅 EN, FPGA 쪽 IO 1.8 V, `PROGRAM_N`, `DONE`으로 차단과 복귀를 확인한다. |

1. R172 464 kΩ과 R173 57.6 kΩ 장착을 확인한다. 보드 전체를 서서히 가열·냉각해 고온 차단과 냉각 복귀, 하강 중 두 문턱 사이에서 전원 재인가, 고온 기동 억제를 확인한다. 정상 입력전압을 유지하고 고온에서는 R178.1이 LOW, 저온에서는 R179.1이 LOW로 바뀌는지 기록한다. 정상 온도에서 입력 저전압도 별도 재현한다.
2. TH1 단선·단락, 저온·과열에서 완전 방전 기동과 빠른 전원 재인가를 시험한다. C151과 비교기 두 출력, U4 EN과 FPGA 쪽 IO 전압을 동시에 캡처한다. 정상 실장으로 복원한 뒤 기동을 재확인한다. [고장별 판정과 측정 접점](manufacturing/a3-ntc-thermal-first-article.md#b1-mini에서-보호-경로-확인)
3. 닫힌 X61에서는 목표 부하에서 FPGA 접합 온도 추정 상한이 **75°C 이하**인지 기록한다. 정상 TH1 온도 상한은 57.6 kΩ에서 **57.05°C 미만**, 71.5 kΩ에서 **62.50°C 미만**이다. 늦은 차단점 61.35°C 또는 67.30°C에 접합–센서 온도차, 문턱 통과 뒤 최고 추가 상승과 불확도를 합친 값도 75°C 이하여야 한다. [동일 PCB 온도 판정과 CSV](manufacturing/a3-ntc-thermal-first-article.md#덮개를-닫은-x61에서-부하와-접합-온도-확인)

### X61 슬롯 전압 강하와 복귀

1. B1.11 통합 실장에서 A3의 정상 전압·전류 파형을 먼저 잡는다. 전류 제한형 전원으로 JP1을 낮추고 다시 올리면서 C134 양단, TP33, TP7과 TP35의 정상·차단·복귀를 확인한다. B1 션트·캐리어의 전압 강하는 JP1과 TP9에서 기록한다. 공급 변화 시 TP1 PROGRAM_N과 벅 출력도 확인한다. 이 시험 도중 B1 자체의 Mini PERST#가 먼저 내려갈 수 있으므로 카드 전원 복귀와 링크 복귀를 따로 기록한다.
2. X61에서는 M1으로 옵션 접점 전압을 확인한 뒤 전원을 끄고 A3로 교체한다. 전원을 넣기 전에 A3 NTC 양면 위치도에서 지정한 입구·체결·부품 간격을 확인한다. 부팅·정상 부하·재시작에서 C134.1–.2, TP33, TP7과 TP35를 같은 시간축에 저장한다. C134와 TP33이 함께 떨어지면 상류를, TP33은 유지되고 TP7이 떨어지면 U2와 이후 부하를 본다. TP6가 HIGH여도 U2의 UVP 가능성이 있으므로 TP33/TP7을 확인한다. X61에 장착된 상태에서는 카드의 USB-C를 분리해 둔다. [NTC 장착 검사](a3-x61-fit.md#a3-ntc-초도판-장착-검사) · [M1 핀과 순서](manufacturing/x61-cn10-probe.md) · [TI eFuse 상태표](https://www.ti.com/lit/ds/symlink/tps25947.pdf#page=38)
3. 복귀 문턱은 B1에서 온도를 안정화한 뒤 작은 전압 단계로 찾는다. 각 단계에서 U20의 감시 지연과 열 보호 회로가 안정된 뒤 상면 TP7과 TP35를 읽는다. NT8은 마스크 아래에 있다. 지그에서 감지점 전압을 정밀 확인할 때는 전원을 끄고 하면 R114.1과 R115.2의 납땜부에 차동 프로브를 고정한 뒤 시험한다. [실제 마스크 개구와 측정점](../review/a3-ntc-push-pull/A3-NTC-slot-probes.svg) NTC판은 R178.1·R179.1, TMP303C 비교판은 U42 OUT도 함께 읽어 온도 경로의 차단을 구별한다. 정상 부하 중 TP35·TP1 재차단 유무를 확인한다. A3 NTC의 3접점 50 mΩ 정적 모델은 0.445 A와 최대 복귀 문턱 2.839 V를 적용한다. JP1을 3.003 V까지 낮추면 55 mΩ에서 +2.2 mV, 75 mΩ에서 −9.3 mV가 남는다. 저전압 시험에서 불안정해지면 전원을 차단하고 TP35와 TP2의 선후를 확인한다. 콜드 부팅 돌입·기동과 PCIe 첫 링크는 각각 파형으로 판정한다. [A3 NTC 슬롯 입력과 저전압 복귀](a3-ntc-slot-input.md)

### U46 센서 전원 검토본

이 판에서는 C151.1의 센서 전압과 R168.1의 감지 전압을 따로 기록한다. 전원을 끈 뒤 C171.1에서 공급선 비아로 가는 하면 경로를 개방한 시험판과 R168.1을 감지선에서 분리한 시험판을 각각 사용한다. 정상 온도에서 VIN을 인가해 U46 VDD가 유효한 동안 TP35 및 U4 EN이 LOW인지, IO 전압이 올라가는지 확인한다. 복구 후에는 같은 보드에서 초도 기동과 열 차단·복귀 파형을 비교한다. 다른 A3 판본과 측정값을 구별하도록 보드 판본을 기록한다. [센서 전원 배선·단선 검증](a3-thermal-rail-trial.md#센서-쪽-전원-단선-검증)


### TMP303C 비교판의 열 측정 기록과 수치 판정

B1에서는 열전대나 적절한 비접촉 계측으로 센서 주변과 U1 패키지를 계측하고, 작은 부하부터 올려 차단 파형을 잡는다. 센서 온도를 교정할 때는 보드 전체를 안정화한 상태로 서서히 가열·냉각한다. 전원 차단 응답을 볼 때는 실제 부하가 변하는 동안 온도 센서·TP35·U4 EN·TP9를 동시에 기록한다. 열전대와 리드가 닫힌 X61 덮개와 접촉하거나 방열 경로를 바꾸지 않는지 확인하고, A3를 장착한 동일 기기의 CPU·WLAN 부하 및 팬 상태를 기록한다. 시험 중 접합 상한 추정이 75°C에 접근하면 외부 부하를 줄이거나 전원을 끄고 조건을 낮춘다.

다음 CSV에는 원본 파형 식별자와 부하·전원·덮개·팬 조건을 기록한다. 표면에서 추정한 U1 접합 온도의 변환 근거와 오차를 남긴다. 예를 들어 Lattice의 DTR을 쓰는 경우 보정과 계측 불확도가 필요하다. DTR을 읽을 수 없는 무구성 시험에서는 표면 온도와 실측 전력에 기반한 보수적 열 모델의 상한을 사용한다. 근거가 없으면 접합 온도 칸은 미계측으로 둔다. [온도 경로와 계측의 한계](thermal-environment-design.md) · [Lattice Digital Temperature Readout](https://www.latticesemi.com/view_document?document_id=50461)

| CSV 열 | 기록 방법 |
| --- | --- |
| `run`, `capture`, `condition`, `profile` | 시험 ID, 원본 온도·오실로스코프 기록 ID, 환경과 부하, 그리고 60°C 시험판의 `tmp303c_60`을 넣는다. `lm26lv_65_study`는 65°C 설계안의 계산 조건이다. |
| `steady_u42_upper_c` | 정상 연속 부하에서 U42 최고값에 정상 계측 오차와 반복 운전 변동 상한을 포함한다. |
| `junction_to_u42_at_crossing_upper_c` | 센서가 고온 문턱을 통과하는 시각의 접합–U42 온도차 상한이다. 센서 지연을 보기 위해 U42 전기 출력이 뒤늦게 전환한 시각과 구분한다. |
| `junction_extra_rise_upper_c` | 그 온도 문턱을 통과한 순간부터 전원 차단 이후까지 U1에서 추가 상승한 최고값이다. 센서 변환 대기, 회로 반응과 레일 하강 중 상승을 포함한다. |
| `dynamic_error_c` | 두 동적 항목에 아직 배정하지 않은 계측·시각 정렬·접합 모델의 총 불확도 상한이다. |

```sh
python3 scripts/check_a3_thermal_captures.py template thermal-captures.csv
python3 scripts/check_a3_thermal_captures.py assess thermal-captures.csv thermal-results.json
```

정상 온도 상한은 이른 차단점 **미만**, 늦은 차단점을 더한 접합 추정 상한은 **75°C 이하**여야 한다. 검사기는 제출한 행의 두 조건을 계산한다. 종료 코드 0은 입력한 행의 수치 기준 통과, 1은 수치 기준 위반, 2는 미입력·형식 오류다. 각 조건의 원시 온도, 고온 기동 중 유효 EN 펄스, 차단 후 재기동 반복, 저온 동작과 PCIe 링크 복구는 파형과 시험 기록으로 따로 확인한다.

고온 기동과 빠른 전원 재인가에서는 C151 양단, R167.2–C169.2, U4.1–C8.2, C74 양단을 같은 시간축에 기록한다. `waveform --mode hot_inhibit`는 U42가 1.40 V에 도달한 뒤 최대 35 ms의 첫 변환 구간을 포함해 U4 EN과 IO_1V8을 판정한다. `sensor_ceiling`은 정상 기동과 부하 변동에서도 C151 최고값에 계측 오차를 더해 3.600 V 상한을 확인한다. [파형 채널과 판정 방법](manufacturing/a3-thermal-first-article.md) · [TMP303C 비교판 ZIP](../review/a3-60r-first-article-rfq.zip)

### 1.1 V 부하 스텝 판정

개방 작업대에서는 L1을 C26(RX), C27(TX), C25(SERDES) 또는 C12(CORE)에 연결한다. 부하 전류는 L1 TP4–TP5, 전압은 A3의 해당 로컬 패드에서 차동 측정한다. 보드 자체와 다른 채널 전류를 합산해 각 레일과 300 mA 그룹 한도를 확인한다. TX 공통 분기의 외부 스텝에서는 T7/T10 전압을 각각 읽는다. [L1 실장값·계측 순서](../hardware/a3_pulse_load/README.md) · [상·하면 패드 지도](../review/a3-pulse-load/L1-A3-pads.svg)

상류 C12.1/C12.2와 후단 C81.1/C81.2, C79.1/C79.2, C80.1/C80.2를 차동 측정한다. TX는 C80(T10)과 C161(T7)을 같은 획득에서 관측한다. 각 스텝에서 실제 전류 파형, U43의 TP37, TP5 및 TP1을 함께 기록한다. 개별 분기 스텝 이후 같은 에지의 가감과 시차를 둔 가감을 비교한다. 총 전류와 TX 분기 전류의 최대값을 기록하고, T7·T10 배분을 직접 계측하지 못하면 부하 상태와 양쪽 전압을 기록한다. 전체 선형 램프 0.5 µs와 10 µs는 각각 10–90% 전이 0.4 µs 및 8 µs에 대응한다. 인가와 해제의 실제 전류 전이를 따로 기록한다. [현행 A3의 전압·노이즈 계산](a3-current-pdn.md)

120 Ω 비교품에서 동일 부하와 온도의 파형을 먼저 저장한다. RX·TX에 60 Ω을 비교할 때는 FB4·FB5만 교체하고 FB3는 120 Ω으로 둔다. PCB와 B1의 입력 전압, 스텝 전류, 1.1 V 레일 극값 및 TP37·TP5·TP1을 같은 조건에서 다시 측정한다. 큰 신호 과도 측정과 별도로, 같은 프로브와 설정으로 C12·C79·C80의 2.2 MHz 및 고조파와 PCIe 링크 속도·폭·오류 카운터를 기록한다. 낮은 입력, 정상 및 열 안정 상태와 과열 복귀에서도 비교한다. [시험용 비드 사양과 배치](a3-current-pdn.md#초도-비교-조립)

첫 제작 견적의 조립에는 같은 C25를 두고 FB3·FB4·FB5를 모두 60 Ω으로 실장한다. 기본판과 각 시험판에서 C81의 2.2 MHz 및 고조파, C79의 저전압과 TP37, C80·C161의 전압 상한을 비교한다. C25의 실제 유효 용량과 전류 분포를 함께 기록한다. [C25 용량과 비드 선택 비교](a3-current-pdn.md#실제-c25-품번의-용량과-부하-여유)

시차 부하에서는 C79에서 RX 저전압과 TP37을 함께 기록한다. 기본판 모델의 RX 재현 조건은 두 램프 시작이 4 µs 떨어지고 각 에지가 0.5 µs인 경우다. C81에서는 8 µs 간격, 각 0.5 µs에서 나타난 SERDES 부하 해제 피크를 확인한다. CSV의 개별 볼 전류는 내부 부하의 모델 포트다. 보드에서 독립적으로 구동·계측할 수 있는 지점과 실측한 전류를 기록한다. 비교 구성의 FB3·FB4·FB5 주문품번과 바이어스 상태의 C25 유효 용량도 기록한다. [시차 부하와 파형 CSV](a3-current-pdn.md#전류-제한을-유지한-시차-부하)

운용 중 1.1 V CORE·SERDES·TX는 계측 불확도를 포함해 1.045–1.155 V 안에 있어야 한다. RX의 Lattice 하한은 0.30 V이며 A3는 RX에도 설계 목표 1.045 V를 적용한다. 계측 오차가 한계에 걸치는 결과는 재측정으로 판정하며, 정상 부하 스텝에서 TP37·TP5·TP1이 내려가는 경우는 별도 실패로 기록한다. U43 자체의 저전압 차단은 느린 전압 하강 및 복귀 시험으로 확인한다. [Lattice 동작 범위](https://www.latticesemi.com/api/document/download?id=50461#page=51) · [U43 감시 문턱](a3-power-monitor-review.md#저전압-문턱과-pcb-감지점)

소량 초도 옵션 D에서는 NT3와 NT6의 전압을 국소 GND 기준으로 TP37과 같이 기록한다. 저전압을 천천히 내리고 올려 하강 문턱과 복귀 문턱을 확인한 뒤 C12·C81·C80·C161의 부하 스텝과 TP37·TP5·TP1을 대조한다. 초기 저항 코너의 하강 문턱은 1.05485–1.07018 V다. 납땜 편차까지 넣은 [A3 NTC 실장별 재계산](data/a3-ntc-inrush.json)에서 SERDES·TX는 소량판 1.05472–1.07031 V, 기본판 상한 1.06464 V다. 이 범위는 감시기 기준이며 FPGA 전원 볼 판정에는 국소 GND 차이도 적용한다. 동일한 DUT에서 전원 재인가와 U43 복귀 시간을 기록한다. [옵션 D 전압 모델](manufacturing/a3-precision-resistor-options.md#60-ω-초도-소량-조립-옵션-d)

## 3. 외부 USB-C와 JTAG

A3 카드를 X61과 B1 소켓 모두에서 분리한 상태로 USB-C 시험을 한다. 두 플러그 방향과 기본 전류/1.5 A/3.0 A 광고, 브리지 열거 전후, suspend/resume을 관측한다. `TP12 VBUS`(실크 `V5`), `TP13 AUX3V3`, `TP14 OUT1`, `TP15 OUT2`, `TP16 PWREN#`, `TP30 MAIN_EN`, `TP31 MAIN_FAULT#`, `TP32 MAIN_3V3`를 기록한다. 기본 전류 또는 suspend에서 FPGA 주전원이 올라오면 합격 처리하지 않는다. [USB-C 모드 표와 생산 EEPROM 조건](usb-c-hardware-design.md#전원-허용-조건과-전류) · [TI 전류 광고 진리표](https://www.ti.com/lit/ds/symlink/tusb320lai.pdf#page=12)

동일한 USB 2.0 고속 지원 호스트와 C-to-C 케이블로 플러그를 양 방향으로 꽂는다. 각 방향에서 Linux `lsusb -t`로 FT232H가 `480M`에서 열거되는지 확인한다. 같은 FTDI 전송 시험을 반복하고 USB 재접속, 전송 오류 및 `dmesg`의 오류 기록을 남긴다. 링크가 12 Mb/s로 내려가거나 한 방향에서만 오류가 나면 그 방향과 케이블·소스·보드 조합을 기록한다. J3의 분기와 D4 경로는 [배선 기하](outer-pair-impedance.md#a3의-짧은-결합-이탈-구간)에서 확인할 수 있다.

1.5 A를 광고하고 USB 데이터를 전달하는 소스로, 커넥터에서 4.75 V와 4.40–4.50 V를 재현한다. TP30을 트리거로 VBUS 전류, C131(U31 입력), C139(스위칭 후 전원 뱅크), C132(벅 입력), C133(벅 출력), C135(3.3 V MUX USB 입력), TP31을 기록한다. 브리지 전원은 C94·C95에서 돌입 전류와 함께 확인하고 분리 직후 잔류 전압 및 반복 연결 때의 열거를 기록한다. 주분기 허가 직후의 재열거·반복 기동·FAULT와 광고 하향 이후 VBUS 부하가 내려가는 시간도 확인한다. [상·하면 프로브 지도](../review/assets/manufacturing/a3-usb-probe-map.svg) · [시험 행렬과 파형 판정](manufacturing/a3-usb-first-article.md)

외부 USB 전원에서 부하를 단계적으로 높이고 C133 또는 VOS 인출점 C138의 전압을 C135·C151과 같은 시간축에서 비교한다. U33.6의 부하 중 목표는 3.003 V 이상이다. C135에서 읽은 값에 배선 강하와 계측 불확도를 적용해 판정이 모호하면 U33.6에서 재측정한다. U32.6–U33.6 핀 사이 강하를 비교할 때는 양쪽 국소 GND를 사용하고 무전원 상태에서 미세 프로브를 고정한다. [전원 경로 해석](data/a3-usb-power-copper.json) · [조립품 패드 좌표와 여유](data/a3-usb-probe-map.json)

`TP17 ARM`, `TP18 SELECT`, `TP19 OE#` 및 `TP5 ALL_RAILS_OK`를 확인한다. J2와 USB JTAG를 한 번에 한 경로씩 선택해 TCK/TMS/TDI/TDO 경유와 비선택 경로 격리를 확인한다. J2 VTREF는 전압 감지용이다. D1·D2(PG)·D3(DONE) 표시는 각 전압과 파형을 확인한 뒤 진단에 사용한다. [JTAG 격리 절차](usb-c-hardware-design.md#jtag-격리와-시험)

## 4. PCIe 시간과 X61 교차 확인

NTC판의 330 pF 조립 시험은 1 nF 초도판과 같은 기판에서 비교한다. B1에서 레일 안정과 고장 복귀를 먼저 확인하고 X61에서 Q75 뒤의 부하 전압과 CN10 PERST#를 계측한다. 각 캡처 이름에 `1nF` 또는 `330pF`와 보드 식별자를 포함한다. [NTC 시험 부품·판정 절차](manufacturing/a3-ntc-fast-ct-trial.md) · [X61 전원·리셋 경로](power-startup-timing.md#330-pf-시험-조립과-x61-슬롯-타이밍) · [이전 SPI 비교판](manufacturing/a3-fast-ct-trial.md)

공급 유효, REFCLK, 호스트 PERST#, `PROGRAM_N`, `INIT_N`, `DONE` 및 링크 Detect를 공통 시간축에 기록한다. X61은 메인보드 TP85(+)/TP87(−)에서, B1은 Mini 상면 `M CLK` 또는 CEM 하면 `CEM CLK`에서 REFCLK를 읽는다. [극성과 프로브 위치](interface-bench.md#refclk-계측) A3 C3/C4 후단에 긴 시험 리드를 추가하면 종단을 교란한다. X61의 CN10.7 LOW와 SRC0 클럭 존재를 독립적으로 기록한다. ECP5 EXTREF 입력 파형과 종단 조건은 별도 절차로 점검한다. [REFCLK 계측 조건](a3-pcie-signal-review.md#x61-wwan-클럭과-종단) B1.11 CEM은 공급원과 소켓 전원 감시를 통과하고 Pi의 요청과 U12·U22 지연 조건을 충족해야 리셋이 해제된다. 규격상 지연 시간은 DUT 선행 투입과 호스트 동시 투입을 구별해 실측한다. 기준 DUT를 선행 투입할 때는 DUT의 WAKE#가 3.3 V를 능동 출력하지 않는지와, Pi 전원을 끈 상태에서 FFC 측 5 V·PERST#·DET_WAKE에 예상 밖의 전압이 생기지 않는지 확인한다. [타이밍 규격과 판정 근거](power-startup-timing.md) · [Pi 5 FFC §2.1](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf)

B1은 기준 DUT로 양쪽 소켓을 확인한다. X61은 FRU를 기록하고 M1으로 CN10 옵션 전원과 무부하 리셋을 확인한다. 알려진 PCIe Endpoint로 WWAN 추정 슬롯의 POST와 열거를 검증한 후 A3를 장착한다. Linux에서 `lspci -nn`, `lspci -tv`, `lspci -vv -s <BDF>`와 커널 로그를 저장한다. 콜드 부팅과 웜 재시작을 각각 20회 수행할 때 호스트·슬롯·전원·시험 이미지 식별자·링크 속도/폭·BAR·오류·파형을 기록한다. 기준 DUT 결과와 A3 결과를 별도로 판정한다. [M1 접점별 측정](manufacturing/x61-cn10-probe.md) · [X61 슬롯과 BIOS 확인 항목](host-validation.md) · [검증 상태표](verification.md)

B1.11 통합 조립의 기본 Mini 시험은 DUT 선행 전원으로 링크 기준을 잡고, Pi의 지연 설정을 바꾼 시험은 JM1.22에서 실제 리셋 간격을 기록한다. 표준 C12를 장착한 벤치의 리셋 지연이 X61 CN10의 가장 빠른 조건을 가리지 않도록 X61의 전원과 리셋은 별도 캡처한다. [Mini 전원 문턱과 리셋 시험 조건](manufacturing/b1-perst-release.md#mini-소켓의-정상-전압-범위와-리셋-시험)

### 시간 기록과 판정

**B1.11 Mini 전용 측정**에서는 아래 명령으로 지그 C12와 U3 입력을 포함한 양식을 만든다. 시험 ZIP의 `Verification/capture-template.csv`와 같다. X61과 일반 PCIe용 양식은 이 절 마지막에 있다.

```sh
python3 scripts/check_a3_pcie_startup.py template --mini-gates mini.csv
python3 scripts/check_a3_pcie_startup.py assess mini.csv mini-results.json
```

`b1_c12_pf`에 지그 실장값 1500 또는 10000을 적고, `pi_rst_b_ms`에 R18.1, `pi_pwr_en_ms`에 지그 TP1, `u6_ok_ms`에 R27.2의 유효 HIGH 시점을 적는다. 세 입력이 HIGH로 유지되는 단일 기동 파형에 사용한다. `host_perst_release_ms`는 지그 TP2다. A3 TP1과 TP2는 각각 PROGRAM_N과 INIT_N이다. `B1_U3_release_order`는 마지막 입력 후보와 TP2 해제의 순서, Pi의 명목 대기 잔여 시간과 DONE에서 TP2까지의 차이를 표시한다. 입력이 누락되거나 해제 순서가 시간차 오차 안에 있으면 순서 판정은 미확인이다. 해제보다 분명히 늦은 필수 입력이 있으면 실패다. 겹친 입력들은 마지막 원인 후보로 함께 표시한다. [조립값과 계측 위치](manufacturing/b1-11-mini-startup.md) · [상면 Gerber 확대](../review/b1-cem-release-timer/B1.11-Mini-startup.png)

| CSV 신호 | 계측 위치 및 시점 |
| --- | --- |
| `connector_power_valid_ms` | A3가 실장된 X61에서는 C134.1(B.Cu, SLOT_3V3) 또는 계측용 통과 픽스처에서 읽는다. B1은 Mini TP9 또는 CEM TP13·15·17을 사용한다. DUT의 공급이 정격에 들어가 유지된 시점을 기록한다. |
| `vin_at_1p4v_ms`, `input_ok_ms`, `io_ok_ms` | NTC판은 TP7의 VIN_PROTECTED 1.4 V 통과, TP35 및 TP36 상승을 기록한다. 원본에는 TP7의 2.4 V 통과와 R178.1·R179.1(U45 양쪽 허가 출력)도 남긴다. TMP303C 비교판에서는 C151.1의 U42 공급이 1.4 V에 도달한 시점을 쓴다. |
| `core_group_ok_ms`, `aux_group_ok_ms`, `all_rails_ok_ms` | A3 TP37, TP38, TP5 상승. |
| `flash_1p7v_ms`, `spi_cs_first_low_ms` | U6.8이 1.70 V 이상에서 안정된 시점과 U6.1의 첫 LOW. U6 인접 C22.1–.2와 R23.2에서도 전원과 CS#를 관측할 수 있다. |
| `program_release_ms`, `init_release_ms`, `done_release_ms` | A3 TP1, TP2, TP3의 유효 상승. INIT#의 최초 정상 해제와 오류로 다시 내려간 구간을 원본 파형에 남긴다. |
| `host_perst_release_ms`, `endpoint_perst_release_ms` | 첫 값은 DUT 커넥터에 도달한 PERST# 해제 시점이다. B1.12·B1.11·B1.10은 Mini TP2 또는 CEM JC1.A11·TP5에서, X61은 P2C R5.1 또는 계측용 통과 픽스처의 CN10.22에서 읽는다. 둘째 값은 P2C U7.5의 1.8 V 해제 시점이다. R4.10은 각각 U7.2와 R4.2다. |
| `clkreq_assert_ms`, `refclk_valid_ms`, `detect_ms` | Mini 커넥터 7번의 유효 LOW, 차동 REFCLK가 안정된 시점, 계측한 Endpoint LTSSM Detect 시각. R4.10은 Q1으로 요청한다. 접점 전원 유효 시각과 J1.7의 실제 LOW 시각을 따로 기록한다. |
| `flash_below_0p8v_duration_ms` | 전원을 다시 올리기 전 U6 전원이 연속해서 0.80 V 미만에 머문 시간. 전원 제거를 포함하는 정상·재투입 파형에서 기록한다. |

모든 시간은 동일한 트리거를 기준으로 **ms** 단위를 사용한다. `interval_error_ms`에는 샘플 시간, 프로브 채널 보정 오차와 임계값 판독을 합친 **시간차 오차 상한**을 기록한다. `capture`에는 원본 파형 식별자를, `enumerated`에는 첫 스캔 결과 `yes` 또는 `no`를 기록한다. `profile`은 `x61_mini_a3`, `b1_mini_a3`, `b1_mini_reference`, `b1_cem_reference` 중 하나다. `cycle`은 `cold`, `power_cycle`, `brownout`, `thermal_recovery`, `warm`을 사용한다. brownout과 열 복귀에서는 실제로 전원까지 떨어졌는지 남기고, 계속 유효했던 공급은 원래 기준 시점을 사용한다.

`detect_method=ltssm`은 계측한 Endpoint 상태에 사용한다. 명확히 Endpoint에서 송신한 프로토콜 활동만 확인한 경우 `endpoint_activity`로 기록한다. 활동이 시한 전에 보이면 Detect 진입의 상한을 제공하고, 활동이 늦으면 Detect 불합격을 단정할 수 없어 해당 결과는 미검증이다. 근거가 없으면 빈칸을 사용한다. 분석기는 R4.2 해제 이후의 시간과 호스트 PERST# 해제 이후의 시간 모두 검토하고, 원본 파형과 결과 JSON을 함께 남긴다.

```sh
python3 scripts/check_a3_pcie_startup.py template captures.csv
python3 scripts/check_a3_pcie_startup.py assess captures.csv capture-results.json
```

종료 코드 0은 입력한 모든 시험의 해당 시간 항목 통과, 1은 판정 가능한 위반, 2는 미계측·불확도 겹침 또는 입력 오류다. 결과 JSON의 `runs[].checks`에서 개별 판정을 확인한다. 파형 진폭·SI, 시동 중 순간 과열 허가, 전원 한계 및 반복 열거 전체 판정은 원본 파형과 시험 기록에서 확인한다. [NTC 1 nF·330 pF와 B1.11 지그 시간 모델](data/b1-11-mini-startup.json)
