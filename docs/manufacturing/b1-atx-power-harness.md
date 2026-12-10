# B1.9 CEM 전원 연결과 소켓 검증

B1.9의 JP2는 레일별 전류 제한을 갖춘 외부 DC 전원을 받는다. 먼저 조정형 전원으로 P1 부하·기동 시험을 한다. 공급원의 실제 차단 예고를 시험할 때는 **24핀 다중 레일 ATX 전원과 레일별 제한기**를 연결한다. Pi 5는 별도 USB-C 전원을 유지하고 JH2에만 FFC를 연결한다. [현행 B1.9 회로도 5·8·9쪽](../../review/b1-source-power-good/B1.9-schematic.pdf#page=5) · [B1.9 전원 감시 회로](b1-source-power-good.md)

![B1.9의 ATX 24핀, JP2 및 JG1 연결도](../../review/b1-source-power-good/B1.9-ATX-power.svg)

## ATX 하네스

아래 번호는 호환 ATX 전원이 제공하는 **메인보드 쪽 24핀 커넥터** 기준이다. 전원 본체가 모듈러형이면 해당 모델의 정품 케이블을 사용하고 24핀 끝에서 분기한다. 하네스 작업 중 전원을 분리하고 하우징의 번호와 도통으로 식별한다. ATX 원래 케이블의 13번 3.3 V 센스 결선은 유지한다. [Intel 24핀 표 5-1](https://edc.intel.com/content/www/us/en/design/ipla/software-development-platforms/client/platforms/alder-lake-desktop/atx-version-3-0-multi-rail-desktop-platform-power-supply-design-guide/2.1/main-power-connector-required/)

| ATX 24핀 | B1.9 | 배선 |
| --- | --- | --- |
| 3 COM | JP2.1 GND | 전력 귀환. 전원선을 따라 배치한다. |
| 1 +3.3 V | JP2.2 3V3 | 레일별 전류 제한을 거친다. R9 실측 상한 1.00 A. |
| 10 +12V1 | JP2.3 12V | 레일별 전류 제한을 거친다. R10 실측 상한 0.50 A. |
| 8 PWR_OK | JG1.1 PG | 7번 COM과 짝지어 접속한다. |
| 7 COM | JG1.2 GND | PWR_OK 신호 귀환. 3번 COM 경로로 부하 귀환을 유지한다. |
| 16 PS_ON# 및 17 COM | 전원 켜기 스위치 | 닫으면 ATX 주전원이 켜지고 열면 꺼진다. 벤치에는 연결하지 않는다. |
| 별도 3.3 Vaux 공급원 | JP2.4 AUX | AUX가 필요한 후속 시험에만 연결한다. 귀환은 JP2.1의 공통 GND에 묶는다. R11 실측 상한 75 mA. 첫 ATX 시험에서는 이 단자를 비워 둔다. |

PG 케이블은 JST XHP-2, SXH-001T-P0.6 두 개, 해당 크림프 규격에 맞는 22 AWG 연선 한 쌍을 사용한다. JP2의 BOM은 5.00 mm 피치 Phoenix Contact 1715048이다. 전력용으로 20 AWG 연선을 적용하고 접점 pull test와 단자 체결을 확인한다. 두 COM은 양 끝에서 같은 GND를 공유하므로 연결 상태에서 일부 귀환 전류가 JG1.2로도 흐를 수 있다. JG1을 뺀 상태에서 전력 귀환선을 먼저 도통 확인한다. 24핀 핀 9의 5VSB는 AC가 연결된 동안 살아 있으므로 하네스에서 절연한다. [JST XH 케이블 부품](https://www.jst.com/wp-content/uploads/2021/01/eXH-new.pdf#page=2) · [Phoenix Contact 1715048](https://www.phoenixcontact.com/en-de/products/pcb-terminal-block-mkds-15-4-1715048) · [Intel PS_ON# 동작](https://edc.intel.com/content/www/pl/pl/design/ipla/software-development-platforms/client/platforms/alder-lake-desktop/atx-version-3-0-multi-rail-desktop-platform-power-supply-design-guide/2.0/2.1a/ps-on-required/)

ATX의 PWR_OK는 공급원 내부에서 +12 V·+5 V·+3.3 V를 감시한다. HIGH 시험 전류 200 µA 안에 JG1의 최대 계산 부하 약 110 µA가 들어간다. JP2까지의 전류 제한기·배선·커넥터에서 생긴 고장과 별도의 3.3 Vaux는 ATX의 PWR_OK에 반영되지 않는다. AUX를 포함한 공급원 예고 시험에서는 AUX 상태도 외부에서 논리 AND로 결합해 JG1에 전달하고, 보드의 R35/R46을 제거하고 R33/R47을 실장한다. [Intel PWR_OK 조건](https://edc.intel.com/content/www/id/id/design/ipla/software-development-platforms/client/platforms/alder-lake-desktop/atx-version-3-0-multi-rail-desktop-platform-power-supply-design-guide/2.0/2.01/pwr-ok-required/) · [JG1 입력 계산](b1-source-power-good.md#입력-계산과-실측)

## 전압 강하 예산

ATX 규격의 출력 하한에서 CEM 소켓 한계까지의 차이에서 B1 PCB 계산 강하를 빼면 아래와 같다. 남는 값에 **전류 제한기의 전압 강하, 케이블과 접점 저항, 리플·과도응답**이 모두 들어가야 한다. 특히 3.3 V의 43.6 mV는 제한기와 배선만으로도 소진될 수 있다. P1에서 확인한 특정 PSU·하네스·부하 조합에만 ATX 모드를 적용한다. [Intel DC 허용 범위 표 4-2](https://edc.intel.com/content/www/us/en/design/ipla/software-development-platforms/client/platforms/alder-lake-desktop/atx-version-3-0-multi-rail-desktop-platform-power-supply-design-guide/2.0/2.01/dc-voltage-regulation-required/) · [B1 PCB 강하 계산](../bench-routing.md#power-and-current-measurement) · [CEM 소켓 한계](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=41)

| 레일 | ATX 표의 하한 | 소켓 하한 | B1 PCB 강하 | 나머지 배선·과도 여유 |
| --- | ---: | ---: | ---: | ---: |
| 3.3 V, 1.0 A | 3.14 V | 3.003 V | 93.39 mV | 43.61 mV |
| 12 V, 0.5 A | 11.20 V | 11.04 V | 29.22 mV | 130.78 mV |

예를 들어 직렬저항이 28.3 mΩ인 제한기는 3.3 V 1 A에서 전형적으로 28.3 mV를 소모해 케이블과 과도 여유가 15.3 mV로 줄어든다. 이 값에는 온도 상승과 접점을 포함하지 않았다. ATX의 전체 출력 과전류 차단과 B1 션트만으로는 이 시험의 분기 전류를 제한할 수 없다. 보호 회로를 포함한 하네스에서 공급 저전압, 제한 동작과 커패시터 충전 시 파형을 확인한다. 평가용 TPS25947EVM의 기본 UVLO는 약 10.8 V이므로 그대로 사용할 수 있는 채널은 12 V 쪽이다. 3.3 V에는 그 전압에서 동작하는 제한기를 따로 구성한다. [TPS25947 전형 저항·전류 한계](https://www.ti.com/product/TPS25947) · [EVM 기본 설정](https://www.ti.com/lit/ug/slvuc01/slvuc01.pdf#page=4)

## 연결 후 첫 시험

1. **조정형 전원과 P1.** Pi·DUT를 분리하고 3.3 V는 JP2에서 3.35 V ±1%, 12 V는 12.00 V로 설정한다. 실제 션트 전류가 상한을 넘지 않도록 공급 한도를 조정한다. P1로 무부하부터 25%, 50%, 75%, 목표 부하까지 올리고 JP2와 P1의 전압과 리플을 함께 기록한다. AUX의 75 mA는 WAKE 사용 프로파일이다. 공급원별 합산 귀환 전류와 제한기의 동작을 확인한다. [P1 접점과 부하 시험](b1-cem-power-probe.md#계측-순서)
2. **JG1 입력만 시험.** 조정형 전원 사용 시 JG1의 HIGH/LOW/개방을 시험 신호로 인가한다. HIGH는 같은 GND 기준의 전류 제한형 3.3 V 시험 출력, LOW는 GND, 개방은 단선 상태다. 이 신호로 U16·PERST#가 반응하는지 확인한다. 이후 정상 상태의 PERST# HIGH를 확인할 때는 Pi FFC가 JH2에 연결되어 있고 호스트의 RST_B와 PWR_EN도 유효해야 한다.
3. **ATX 실제 정전 시험.** 검증된 하네스와 계측 카드를 장착해 같은 부하 시험을 반복한다. JG1.1·PERST#(TP7)·12 V·3.3 V를 동시에 캡처한다. [P2](b1-cem-power-probe-p2.md)에서는 12 V를 TP13/TP14 양단에서 읽는다. PS_ON# 개방과 PSU AC 상실을 각각 시험한다. 50 µs 선행 목표는 JG1의 LOW 진입부터 먼저 하한을 벗어나는 접점까지 잰다. PERST#가 0.8 V 이하가 되는 시점과 100 µs 이상 LOW 유지도 기록한다. Intel T6의 >1 ms는 공급원 규정이며, 이 절차의 판정은 하네스 뒤 JC1 접점에서 한다. [Intel T6](https://edc.intel.com/content/www/us/en/design/ipla/software-development-platforms/client/platforms/alder-lake-desktop/atx-version-3-0-multi-rail-desktop-platform-power-supply-design-guide/2.0/2.01/timing-housekeeping-and-control-required/) · [B1.9 판정 조건](b1-source-power-good.md#입력-계산과-실측)
4. **소켓 국부 고장 시험.** PWR_OK를 HIGH로 유지하고 접점 전압만 하강시킨다. 조정형 전원으로 문턱과 느린 방전을 시험하고, 0.5·1·2 V/µs 시험에는 실제 하강 파형을 만들 수 있는 부하 또는 펄스 장치를 사용한다. 12 V가 0.5 V/µs로 내려갈 때 B1.9 모델은 899.7 ns로 CEM의 500 ns를 초과한다. 공급원 경보 시험과 국부 감지 시험의 파형을 각각 보관한다. 전압·리셋·부하 여유가 확인된 뒤 저전력 기준 카드를 써서 Pi에서 링크를 검증한다. [B1.9 파형·CSV 판정](b1-source-power-good.md#동기-파형-csv-판정) · [현행 브링업](../a3-b1-bring-up.md)
