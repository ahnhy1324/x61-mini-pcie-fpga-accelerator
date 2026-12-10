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

1. DUT 없이 [P1 접점 지그](b1-cem-power-probe.md)를 장착한다. 모든 전원을 끈 상태에서 전원·귀환·JG1 핀을 확인한다. 각 공급 정상에서 JG1을 LOW, HIGH, 개방으로 바꾸며 JG1.1, U16.1, U12.3과 P1 하면 TP7을 같은 트리거로 기록한다.
2. 실제 공급원을 차단하고 JG1.1과 P1의 12 V·3.3 V·사용 중인 AUX를 동시에 본다. P1 TP7이 먼저 0.8 V 이하인지, 리셋이 100 µs 이상 이어지는지 확인한다. Pi 5 V 동시 상실, 공급원만 재인가, 접점 감지와 공급원 신호가 서로 다른 순서로 복구되는 경우도 캡처한다. 정상 레일에서 해제 100 ms 이상, REFCLK 안정부터 해제 100 µs 이상을 확인한다.
3. JG1이 HIGH인 상태에서 소켓 쪽의 전선·접점 저항·국부 저전압을 따로 시험한다. 기존 U8/U9의 빠른 감지는 계속 동작하며, 접점 하한→PERST#의 CEM 500 ns 판정은 [기존 CSV 분석 절차](b1-cem-low-overdrive.md#전원-차단-파형과-판정)를 적용한다. 12 V 0.5 V/µs에서 로컬 감지만으로는 889.7 ns가 계산된다. 이 회로는 공급원이 예고하지 못하는 소켓 측의 느린 저전압과 접점 고장의 500 ns를 입증하지 못했다. [CEM 전원·리셋 조건](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=36)

## Pi 5 V 상실 시 PERST# 방전

B1.9의 현행 BOM은 **R21 1.5 kΩ**과 **R36 200 Ω**을 사용한다. R21은 JC1.A11을 GND로 당기고, R36은 슬롯 3.3 V로 구동하는 U15의 출력을 A11에 연결한다. U14와 U15가 모두 고임피던스가 되었을 때 R21이 A11을 방전한다. Pi 5 V 상실부터 고임피던스 진입까지의 시간과 U15의 중간 전원 상태는 별도 실측 대상이다.

| 항목 | 최초 B1.9 3.3 kΩ / 470 Ω | 현행 B1.9 1.5 kΩ / 200 Ω |
| --- | ---: | ---: |
| 정상 출력 HIGH 하한 계산 | 2.082 V | 2.104 V |
| 두 출력 고임피던스 이후 A11이 0.8 V까지 내려가는 시간, 30 pF | 162.6 ns | 71.1 ns |
| 같은 조건, 50 pF | 270.9 ns | 118.5 ns |
| 전환 겹침 전류 상한 | 7.81 mA | 18.35 mA |

HIGH 계산은 U15의 3 V 공급, 16 mA에서 보증된 2.4 V를 사용한다. 접점과 U14의 누설을 합쳐 20 µA로 두며 실제 정상 부하는 16 mA보다 작다. 방전 모델은 3.597 V에서 시작하고, 두 출력과 DUT가 A11로 공급할 수 있는 누설을 합해 30 µA를 적용한다. 표의 용량은 소켓·DUT·프로브를 포함한 시험 조건이다. R36의 겹침 전류는 3.597 V와 온도 포함 저항 −2%로 계산했다. U15의 24 mA 소스 및 정상 5 V에서 U14의 32 mA 싱크 시험 조건 이내다. R36의 겹침 손실 상한은 66.1 mW이고 발주품은 70°C 이하에서 100 mW 정격이다. [CEM 접점 전기 특성](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=35) · [U14 데이터시트 §5.5](https://www.ti.com/lit/ds/symlink/sn74lvc1g07.pdf#page=6) · [U15 데이터시트 §5.5](https://www.ti.com/lit/ds/symlink/sn74lvc1g126.pdf#page=6) · [R21](https://yageogroup.com/component-documentation/download/specsheet/RC0603FR-071K5L) · [R36](https://yageogroup.com/component-documentation/download/specsheet/RC0603FR-07200RL)

P1에서 3.3 V·12 V를 유지하고 Pi 전원만 끄며 U15 허가 입력, Pi 5 V, A11을 같은 시간축에 기록한다. 정상 복귀 시 3.003 V 슬롯에서 A11 HIGH ≥2.0 V를 다시 확인한다. 12 V 접점이 0.5 V/µs로 하강하는 국부 고장은 비교기 문턱 도달이 우선 병목이다. 위 방전 시간은 두 드라이버가 해제된 뒤의 시간이며 889.7 ns 국부 감지 결과와 별개다. [B1.9 공차 및 계산](../data/b1-source-power-good-timing.json)

## 제조 검토

- 4층 PCB의 검토 ZIP에는 KiCad 원본, 9장 회로도, X2 Gerber 11개, PTH·NPTH, IPC-D-356, 구매 BOM·실장 좌표, STEP과 검증 기록을 포함한다. 기본 실장은 108개이며 SMT 103개, 관통홀 5개다. JG1은 관통홀 실장표에 있다. [B1.9 제조 검토 ZIP](../../review/b1-source-power-good/B1.9-CEM-ENGINEERING.zip) · [검증 기록](../data/b1-source-power-good-checks.json)
- 9장 ERC, 4층 DRC, 미연결 및 회로도 대조 각각 0건이다. 새 외층 트랙은 0.20 mm로 수동 배선했다. PCIe·REFCLK와 USB 선분 및 그 주위 내층 기준면을 비교했다. STEP은 115개 유효 솔리드와 150 × 108 mm 캐리어 외곽을 포함한다. 독립 CAM에서 패드 중심 38개, PTH 489개·NPTH 10개를 확인했다. 저항 두 개를 변경한 뒤 176개 넷의 연결, Gerber 11개와 드릴 2개의 도형, STEP의 108개 실장 부품 형상·위치를 직전 B1.9와 대조했다. Excellon 파서의 G90 위치 알림은 새 비아 26개와 JG1 드릴 2개의 절대 좌표를 CAD에서 대조해 검증했다. JG1 케이블 굽힘과 커넥터 조작 공간은 조립품에서 확인한다. [상·하면 모델과 CAM](../../review/index.html#b1-source-power-good)

### 초도 부품과 제작 예산

C14의 조달 품번을 Murata **GRM188C71C475KE21J**로 바꿨다. Murata는 기존 D와 새 J를 같은 4.7 µF·16 V·X7S·0603 부품의 포장 코드로 명시한다. D는 Ø180 mm/4,000개, J는 Ø330 mm/10,000개 종이 테이프 릴이다. DigiKey의 J 품번 공개 표시가를 예산에 사용했다. C14의 전압과 풋프린트는 동일하며, Pi 5 V의 실제 리플·기동 시험은 기존 절차를 적용한다. [Murata 포장과 전기 특성](https://www.farnell.com/datasheets/4098522.pdf) · [DigiKey C14](https://www.digikey.com/en/products/detail/murata-electronics/GRM188C71C475KE21J/17852822)

108개 실장품의 BOM과 단면 실장비를 합산한 5·10·20장 계획값은 [현행 제작·조달 예산](current-board-budget.md#수량별-계획값)에 있다. 기판비는 같은 크기와 기본 적층을 사용한 B1.2의 공개 계산기 기록이며, B1.9 파일의 CAM 확인, 하네스·PSU, 배송과 세금은 별도다.
