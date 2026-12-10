# B1.9 일반 PCIe 슬롯의 전원 상실 예고 입력

B1.9는 Raspberry Pi 5 기반 4층 시험 벤치에 외부 전원 정상 신호 입력 JG1을 추가한다. 외부 공급원이 전압 저하를 예고하면 JC1의 PERST#를 즉시 LOW로 구동한다. 공급 상태가 복구되면 U12가 180–420 ms 경과 후에만 리셋 해제를 허용한다. 일반 PCIe는 물리 x16 소켓에서 전기 x1, Mini PCIe는 별도 소켓에서 전기 x1을 사용한다. [KiCad 프로젝트](../../hardware/b1-source-power-good/pcie_interface_bench.kicad_pro) · [9장 벡터 회로도](../../review/b1-source-power-good/B1.9-schematic.pdf) · [통합 검토](../../review/index.html#b1-source-power-good)

## 배선과 동작

| 단자·부품 | 접속과 기능 |
| --- | --- |
| JP2 | 1 GND, 2 주 3.3 V, 3 12 V, 4 선택형 3.3 Vaux. 공급원의 전류 제한은 기존 벤치 한도를 적용한다. |
| JG1.1 | 공급원 PWR_OK. 공급원 사양의 LOW ≤0.4 V, HIGH 2.4–5.0 V. 신호가 개방되면 R56이 LOW로 돌린다. |
| JG1.2 | 공급원의 신호 귀환. 전력 귀환은 JP2.1을 사용한다. 두 전선은 짝으로 연결한다. |
| U16·D3 | TLV9031DBVR과 커넥터 근처 TPD1E05U06. R55는 입력 직렬 4.7 kΩ, R56은 47 kΩ 풀다운, R59는 680 kΩ 히스테리시스 피드백이다. R57/R58이 Pi 5 V에서 기준을 만든다. U16은 공급이 꺼진 상태에서도 입력에 0–5.5 V를 허용한다. |
| U17·U12 | U17은 Schmitt 입력의 74LVC1G08GV,125다. U11의 소켓 감시 결과와 U16 출력을 AND로 결합한다. LOW는 U13을 거쳐 즉시 PERST#를 당기고 동시에 U12의 MR#에 들어간다. |
| JP1·JM1 | Mini 3.3 V와 1.5 V를 기존 방식으로 공급한다. A3 전용 3.3 V 구성에서는 무전원에서 R30을 제거하고 R32 10 kΩ를 실장한다. |

단일 공급원의 PWR_OK는 그 공급원에서 실제로 관리하는 레일의 선행 신호로 사용한다. 독립 공급원을 여러 대 쓰면 사용 중인 각 레일을 감시한 결과를 상류에서 결합해 JG1.1에 전달한다. Pi 5는 별도 USB-C 전원을 쓰고, CEM AUX가 필요한 경우에는 R35/R46을 제거하고 R33/R47을 사용한다. PC 전원과 같이 선행 경보를 제공하는 공급원은 부하 조건에서 먼저 계측한다. Intel ATX의 T6는 1 ms 이상이지만, 커넥터·퓨즈·케이블·부하를 지나 실제 소켓에 남는 시간은 별도로 잰다. JG1의 영구 HIGH 연결은 전원 상실 예고를 무효화한다. [ATX PWR_OK 전기 특성](https://edc.intel.com/content/www/br/pt/design/ipla/software-development-platforms/client/platforms/alder-lake-desktop/atx-version-3-0-multi-rail-desktop-platform-power-supply-design-guide/2.1/pwr-ok-required/) · [ATX T6](https://edc.intel.com/content/www/th/th/design/ipla/software-development-platforms/client/platforms/alder-lake-desktop/atx-version-3-0-multi-rail-desktop-platform-power-supply-design-guide/2.0/2.1/timing-housekeeping-and-control-required/) · [U16 입력](https://www.ti.com/lit/ds/symlink/tlv9031.pdf#page=22) · [U17 핀과 동특성](https://assets.nexperia.com/documents/data-sheet/74LVC1G08.pdf)

8쪽은 U12에서 U13·U14로 이어지는 리셋 해제 경로를, 9쪽은 JG1에서 U16·U17 및 기준 분압기로 이어지는 연결을 도선으로 보여준다. ERC·DRC·미연결·회로도 대조는 각각 0건이며, 176개 넷의 핀과 135개 회로도 부품 기록이 이전 도면과 일치한다. [PERST# 8쪽](../../review/b1-source-power-good/B1.9-schematic.pdf#page=8) · [PWR_OK 9쪽](../../review/b1-source-power-good/B1.9-schematic.pdf#page=9)

## 입력 계산과 실측

| 항목 | 계산 |
| --- | ---: |
| JG1 상승 문턱 | 1.153–1.428 V |
| JG1 하강 문턱 | 1.122–1.392 V |
| 배선·리플 여유 포함 LOW/HIGH 입력 경계 | 0.60 / 2.20 V |
| JG1 입력 전류 상한 | 약 110 µA |
| 출력 HIGH 상태에서 JG1이 열렸을 때 U16의 최대 입력 | 0.356 V |
| 입력과 케이블의 합산 200 pF, 능동 LOW 전환 | 3.01 µs |
| 200 pF, JG1 신호 개방 | 22.01 µs |

부품 공차와 모델 여유는 저항 ±2.5%, Pi 5 V 4.75–5.25 V, U16 입력 ±15 mV를 적용했다. 선택한 공차에 외부 PWR_OK의 유효 범위가 들어온다. 시간 계산은 100 mV 오버드라이브까지의 RC와 U16→소켓에 배정한 250 ns를 더했다. 비교기 데이터시트의 100 ns는 정해진 입력과 부하의 전형값이며, 계산에 사용한 250 ns는 시험 예산이다. 초기 권장 확인 조건은 실제 소켓이 정상 범위를 벗어나기 적어도 **50 µs 전에** JG1이 LOW가 되는 운용이다. [계산 원본](../data/b1-source-power-good-timing.json) · [U16 동특성](https://www.ti.com/lit/ds/symlink/tlv9031.pdf#page=10) · [U12 MR#·복귀 시간](https://www.ti.com/lit/ds/symlink/tps3808.pdf#page=7)

1. DUT 소켓에 [P2 계측 카드](b1-cem-power-probe-p2.md)를 장착한다. 기본 레일·PERST# 점검에는 P1도 사용할 수 있다. 모든 전원을 끈 상태에서 전원·귀환·JG1 핀을 확인한다. 각 공급 정상에서 JG1을 LOW, HIGH, 개방으로 바꾸며 JG1.1, U16.1, U12.3과 계측 카드 하면 TP7을 같은 트리거로 기록한다.
2. 실제 공급원을 차단하고 JG1.1과 P2의 접점 12 V(TP13/TP14)·3.3 V·사용 중인 AUX를 TP7과 같은 시간축에 기록한다. 가장 먼저 하한을 벗어난 레일을 기준으로 TP7이 미리 0.8 V 이하에 도달하고 100 µs 이상 LOW를 유지하는지 확인한다. Pi 5 V 동시 상실은 별도 채널에 캡처한다. 파형 측정점은 [P2 계측 카드](b1-cem-power-probe-p2.md)에 있다.
3. JG1이 HIGH인 상태에서 소켓 쪽의 전선·접점 저항·국부 저전압을 따로 시험한다. U8/U9의 출력은 U11과 U17을 거쳐 U13, U14 및 U15 경로로 전달된다. B1.8의 비교기→접점 65 ns 예산에 U17 10 ns를 더했다. U17의 데이터시트 최대 5.5 ns는 공급 4.5–5.5 V, 출력 50 pF, 입력 에지 2.5 ns 이하 조건이다. 75 ns는 Pi 전원이 유지되는 상태의 시험 예산으로 U15의 비활성 전환, U14의 싱크 전환과 실제 소켓 부하를 포함해 검증한다. [U17 동특성 Table 8·10](https://assets.nexperia.com/documents/data-sheet/74LVC1G08.pdf#page=6) · [CEM TFAIL Table 2](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=36)
4. 전원 복귀는 P2 하면 TP10/TP11에서 읽는 REFCLK를 포함해 장시간 동기 파형으로 수집한다. 12 V·3.3 V·사용 중인 AUX가 모두 유효 범위에 들어온 시점부터 해제까지 100 ms 이상, REFCLK가 안정된 시점부터 해제까지 100 µs 이상인지 확인한다. 공급원만 재인가하는 경우와 소켓 감지·JG1이 서로 다른 순서로 복구되는 경우를 기록한다. R5는 Pi에 연속 클럭을 요청한다. U12의 지연은 전원 감시와 JG1에서 시작하므로 클럭이 늦게 나타나는 경우는 REFCLK·Pi RST_B·소켓 PERST#를 함께 캡처해 판정한다. [CEM Figure 8과 Table 2](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=36)

| 12 V 접점 하강 | B1.9 모델, 입력 30 pF·5 mV 오버드라이브 |
| --- | ---: |
| 급락 | 88.5 ns |
| 2 V/µs | 289.3 ns |
| 1 V/µs | 492.8 ns |
| 0.5 V/µs | 899.7 ns |

0.5 V/µs에서 500 ns를 넘기는 주원인은 11.04 V 하한과 최악 하강 문턱 10.655 V 사이의 전압 차이다. 이 구간을 내려가는 데만 771 ns가 걸린다. 1 V/µs에서도 모델 여유는 7.2 ns이고, 필요한 오버드라이브가 10 mV일 때는 514.3 ns가 된다. 11.03 V에 머무는 얕은 저전압도 현재 문턱 범위에서 검출을 보장할 수 없다. 공급원 선행 경보로 동작하는 경우와 경보가 없는 느린 국부 고장은 각각 확인해야 한다. [공차와 하강률 계산](../data/b1-source-power-good-timing.json)

### 12 V 감지 저항 변경 검토

현행 R39 1.54 kΩ·R40 464 Ω의 저항 공차와 U8·U10·R54의 오차를 적용해 R39를 0.1 Ω 간격으로 계산했다. 정상 11.04 V에서 20 mV 여유를 확보하려면 R39는 최대 **1,540.1 Ω**이고 이때 0.5 V/µs의 지연은 **898.6 ns**다. 500 ns의 계산 목표에 도달하려면 적어도 **1,577.7 Ω**이 필요한데, 이 값에서는 최악 하강 문턱이 **11.227 V**로 정상 범위까지 올라간다. 따라서 1.54 kΩ을 적용한다.

현행 분압비, 5 mV 오버드라이브, 30 pF, 75 ns 경로 예산을 사용하면 0.5 V/µs용 정적 하강 문턱 창은 약 **10.855–11.020 V**다. 12 V 접점에서 허용되는 문턱 전체 폭은 약 165 mV이며, 비교기 입력의 등가 반폭은 약 19 mV다. 이 19 mV에는 기준전압, 분압 공차, 바이어스, 리플과 온도 영향을 모두 포함해야 한다. 300 µF가 0.50 A로 방전되는 예에서는 남은 아날로그 시간 동안 접점이 약 **0.69 mV**만 내려가므로 20 mV 정상 여유와 500 ns를 고정 문턱으로 동시에 확보할 수 없다. 이 운용에서는 공급원 선행 경보가 필요하다.

문턱 오차를 줄이는 회로를 검토할 때는 R54 뒤의 기준전압과 U8/U9 세 입력의 결합부터 측정한다. R54만 줄이면 Pi 5 V가 사라질 때 C15에 저장된 전하가 비교기 입력으로 흘러가는 제한도 함께 바뀐다. 다음 시험에서는 CEM 레일을 유지한 Pi 단독 상실과 동시 상실에서 R54 양단, Pi 5 V, A11을 각각 기록한다. [저항 스윕과 방전 계산](../data/b1-source-power-good-timing.json) · [LT1715 바이어스 및 저오버드라이브 조건](https://www.analog.com/media/en/technical-documentation/data-sheets/1715fa.pdf#page=10) · [TMUX1511 전원 차단 격리 조건](https://www.ti.com/lit/ds/symlink/tmux1511.pdf#page=22)

### 동기 파형 CSV 판정

오실로스코프 원본과 함께 `time_ns,perst_V,jg1_V,v12_V,v33_V` 형식의 CSV를 보존한다. P2에서는 TP13/TP14를 `v12_V`로 내보내고 `--fixture P2`를 지정한다. P1을 사용한 이전 절차의 기본값은 P1이다. AUX를 공급했다면 `aux_V` 열과 `--aux-error-v` 인자를 함께 사용한다. 한 번에 한 차단을 기록하고, 채널 간 지연을 보정한 같은 시간축에서 샘플 간격은 최대 20 ns로 둔다. 분석기는 측정 오차를 적용한 교차 구간 전체로 판정한다. 아래 수치는 명령 형식의 예이며 실제 채널·프로브·감쇠·스큐 오차를 입력한다.

```sh
python3 scripts/check_b19_power_loss.py capture.csv --mode source --fixture P2 --rail-12v-error-v 0.005 --rail-33v-error-v 0.005 --perst-error-v 0.020 --jg1-error-v 0.050 --deskew-ns 2 --output result.json
```

공급원 차단에는 `--mode source`를 사용한다. JG1의 LOW가 첫 레일 하한 이탈보다 50 µs 이상 빠르고, PERST#도 하한 이탈 전에 LOW에 도달해야 한다. 접점 자체의 지속 저전압에는 `--mode local`을 사용하며 JG1이 HIGH인 상태의 첫 레일 하한 이탈부터 500 ns를 적용한다. 두 경우 모두 PERST# LOW가 100 µs 이상 유지되어야 한다. 종료 코드는 통과 0, 확인된 기준 위반 1, 불확도·레일 복귀·파형 부족 등으로 판정할 수 없으면 2다. 전원 상승, 과전압 및 반복 펄스는 원본 파형에서 검토한다. [B1.9 분석기](../../scripts/check_b19_power_loss.py)

## Pi 5 V 상실 시 PERST# 방전

B1.9의 현행 BOM은 **R21 1.5 kΩ**과 **R36 200 Ω**을 사용한다. R21은 JC1.A11을 GND로 당기고, R36은 슬롯 3.3 V로 구동하는 U15의 출력을 A11에 연결한다. U14와 U15가 모두 고임피던스가 되었을 때 R21이 A11을 방전한다. Pi 5 V 상실부터 고임피던스 진입까지의 시간과 U15의 중간 전원 상태는 별도 실측 대상이다.

| 항목 | 최초 B1.9 3.3 kΩ / 470 Ω | 현행 B1.9 1.5 kΩ / 200 Ω |
| --- | ---: | ---: |
| 정상 출력 HIGH 하한 계산 | 2.082 V | 2.104 V |
| 두 출력 고임피던스 이후 A11이 0.8 V까지 내려가는 시간, 30 pF | 162.6 ns | 71.1 ns |
| 같은 조건, 50 pF | 270.9 ns | 118.5 ns |
| 전환 겹침 전류 상한 | 7.81 mA | 18.35 mA |

HIGH 계산은 U15의 3 V 공급, 16 mA에서 보증된 2.4 V를 사용한다. 접점과 U14의 누설을 합쳐 20 µA로 두며 실제 정상 부하는 16 mA보다 작다. 방전 모델은 3.597 V에서 시작하고, 두 출력과 DUT가 A11로 공급할 수 있는 누설을 합해 30 µA를 적용한다. 표의 용량은 소켓·DUT·프로브를 포함한 시험 조건이다. R36의 겹침 전류는 3.597 V와 온도 포함 저항 −2%로 계산했다. U15의 24 mA 소스 및 정상 5 V에서 U14의 32 mA 싱크 시험 조건 이내다. R36의 겹침 손실 상한은 66.1 mW이고 발주품은 70°C 이하에서 100 mW 정격이다. [CEM 접점 전기 특성](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=35) · [U14 데이터시트 §5.5](https://www.ti.com/lit/ds/symlink/sn74lvc1g07.pdf#page=6) · [U15 데이터시트 §5.5](https://www.ti.com/lit/ds/symlink/sn74lvc1g126.pdf#page=6) · [R21](https://yageogroup.com/component-documentation/download/specsheet/RC0603FR-071K5L) · [R36](https://yageogroup.com/component-documentation/download/specsheet/RC0603FR-07200RL)

계측 카드에서 3.3 V·12 V를 유지하고 Pi 전원만 끄며 U15 허가 입력, Pi 5 V, A11을 같은 시간축에 기록한다. 정상 복귀 시 3.003 V 슬롯에서 A11 HIGH ≥2.0 V를 다시 확인한다. 표의 방전 시간은 두 드라이버가 해제된 뒤부터다. Pi 전원이 유지되는 국부 저전압에서는 U14의 싱크 구동을 포함하는 75 ns 경로 예산을 적용한다. [B1.9 공차 및 계산](../data/b1-source-power-good-timing.json)

## 제조 검토

- 4층 PCB의 검토 ZIP에는 KiCad 원본, 9장 회로도, X2 Gerber 11개, PTH·NPTH, IPC-D-356, 구매 BOM·실장 좌표, STEP과 검증 기록을 포함한다. 기본 실장은 108개이며 SMT 103개, 관통홀 5개다. JG1은 관통홀 실장표에 있다. [B1.9 제조 검토 ZIP](../../review/b1-source-power-good/B1.9-CEM-ENGINEERING.zip) · [검증 기록](../data/b1-source-power-good-checks.json)
- 9장 ERC, 4층 DRC, 미연결 및 회로도 대조 각각 0건이다. 새 외층 트랙은 0.20 mm로 수동 배선했다. PCIe·REFCLK와 USB 선분 및 그 주위 내층 기준면을 비교했다. STEP은 115개 유효 솔리드와 150 × 108 mm 캐리어 외곽을 포함한다. 독립 CAM에서 패드 중심 38개, PTH 489개·NPTH 10개를 확인했다. 저항 두 개를 변경한 뒤 176개 넷의 연결, Gerber 11개와 드릴 2개의 도형, STEP의 108개 실장 부품 형상·위치를 직전 B1.9와 대조했다. Excellon 파서의 G90 위치 알림은 새 비아 26개와 JG1 드릴 2개의 절대 좌표를 CAD에서 대조해 검증했다. JG1 케이블 굽힘과 커넥터 조작 공간은 조립품에서 확인한다. [상·하면 모델과 CAM](../../review/index.html#b1-source-power-good)

### 초도 부품과 제작 예산

C14의 조달 품번을 Murata **GRM188C71C475KE21J**로 바꿨다. Murata는 기존 D와 새 J를 같은 4.7 µF·16 V·X7S·0603 부품의 포장 코드로 명시한다. D는 Ø180 mm/4,000개, J는 Ø330 mm/10,000개 종이 테이프 릴이다. DigiKey의 J 품번 공개 표시가를 예산에 사용했다. C14의 전압과 풋프린트는 동일하며, Pi 5 V의 실제 리플·기동 시험은 기존 절차를 적용한다. [Murata 포장과 전기 특성](https://www.farnell.com/datasheets/4098522.pdf) · [DigiKey C14](https://www.digikey.com/en/products/detail/murata-electronics/GRM188C71C475KE21J/17852822)

108개 실장품의 BOM과 단면 실장비를 합산한 5·10·20장 계획값은 [현행 제작·조달 예산](current-board-budget.md#수량별-계획값)에 있다. 기판비는 같은 크기와 기본 적층을 사용한 B1.2의 공개 계산기 기록이며, B1.9 파일의 CAM 확인, 하네스·PSU, 배송과 세금은 별도다.
