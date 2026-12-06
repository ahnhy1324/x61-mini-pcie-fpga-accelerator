# A3 가속카드와 B1 벤치의 초기 검증

이 절차는 [현재 A3 8층 프로젝트](../hardware/x61_accel_a3/x61_accel.kicad_pro)와 [B1 캐리어](../hardware/pcie_interface_bench/pcie_interface_bench.kicad_pro)에 적용한다. 전원·기구·USB 브리지 시험은 FPGA 구성 없이 진행할 수 있다. PCIe 열거의 기준 장비에는 동작이 확인된 별도 Endpoint를 사용하고, A3 자체의 열거 단계에서는 이미 검증된 구성 이미지를 사용한다. 아래 항목의 실측값은 아직 없다.

## 1. 전원 연결과 기준 DUT 확인

1. 무전원 상태에서 베이스·지지대·보드 외곽을 확인하고, A3의 골드핑거, 상단 체결홀, USB-C 셸, U43.15 충전·캡 도금 지점을 검사한다. FFC의 1번 핀 연속성과 접점 방향을 확인한다. Pi 5는 Mini의 `JH1` 또는 CEM의 `JH2` 쪽 한 위치에 설치하고 선택하지 않은 소켓의 DUT와 전원은 분리한다. 삽입·FFC 변경 전에는 Pi와 DUT 전원을 모두 끈다. [B1 조립 STEP과 정렬 치수](bench-mechanical-design.md) · [Pi 5 FFC 규격](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf)
2. Pi는 별도 USB-C 전원에 연결한다. B1의 DUT 전원은 조정된 전류 제한형 외부 전원으로 공급한다. Mini `JP1.1`은 GND, `.2`는 3.3 V, `.3`은 1.5 V다. A3는 Mini의 3.3 V에서 기동하며 `.3` 1.5 V는 공급하지 않아도 된다. CEM `JP2.1`은 GND, `.2`는 3.3 V, `.3`은 12 V, `.4`는 3.3 Vaux다. 기준 DUT의 사양에 따라 필요한 전압을 공급한다. [B1 전원 프로파일](interface-bench.md#전원측정-범위)
3. 선택한 소켓에 검증된 저전력 x1 호환 Endpoint를 장착한다. DUT 전압을 안정화한 다음 Pi를 켠다. 기본 링크와 A3 목표인 Gen1 x1을 확인한다. B1은 명목 Gen2 x1 호스트와 두 소켓을 하나씩 시험하는 구조다. CEM 물리 x16 소켓도 전기적으로 lane 0만 사용한다. [B1 경로와 제약](interface-bench.md#목적과-기준-호스트)

| 경로 | 호스트 제어와 상태 | 외부 입력–소켓 션트 측정점 |
| --- | --- | --- |
| Mini | TP1 PWR_EN, TP2 PERST#, TP3 DET_WAKE | 3.3 V `TP8−TP9` (R7), 1.5 V `TP10−TP11` (R8) |
| CEM | TP4 PWR_EN, TP5 PERST#, TP6 DET_WAKE, TP7 PRSNT# | 3.3 V `TP12−TP13` (R9), 12 V `TP14−TP15` (R10), 3.3 Vaux `TP16−TP17` (R11) |
| 기준 접지 | TP18 GND | 션트 양단은 차동 측정한다. |

션트 10 mΩ의 감도는 10 mV/A다. 저전류에서는 오프셋을 기록하고, 빠른 돌입은 대역폭을 기록한 전류 프로브나 차동 계측으로 확인한다. 일반 접지 클립을 션트의 어느 전원 단자에 연결하면 공급원을 단락시킬 수 있다. `PWR_EN`은 모니터 지점이며 현재 B1은 이 신호로 DUT 전원을 자동 제어하지 않는다.

## 2. A3 전원·과도·온도 측정

| 관측할 신호 | 최종 A3 측정점 |
| --- | --- |
| 슬롯 입력, 선택 전원, 보호 입력 | B1 TP9 또는 호스트 인터포저에서 슬롯 3.3 V. A3 TP33 `SELECTED_3V3`, TP7 `VIN_PROTECTED`, TP34 전원 선택 상태. |
| 입력 감시와 폴트 | TP35 `INPUT_OK`, TP6 `INPUT_FAULT_N`. TP6는 TP33과 같이 측정한다. 과열 진단은 U42.5의 VS·국부 온도와 입력 전압을 함께 본다. |
| 레귤레이터 출력과 감시 상태 | TP9 IO, TP8 CORE, TP10 RAW AUX. TP36 IO_OK, TP37 CORE_GROUP_OK, TP38 AUX_GROUP_OK, TP5 ALL_RAILS_OK. |
| FPGA 인접 부하 레일 | CORE C71.1, SERDES C81.1, RX C79.1, TX C80.1/C161.1, AUX C73.1, SERDES AUX C83.1의 가까운 .2 GND와 차동 측정. |
| 구성·리셋 | TP1 PROGRAM_N, TP2 INIT_N, TP3 DONE. PERST#는 B1 TP2 또는 X61 인터포저에서, FPGA 쪽 1.8 V PERST는 R4.2에서 관측한다. |

첫 전원은 B1의 3.3 V 전류 제한 전원으로 공급한다. 무부하 전류·시동 시 TP7·TP35·TP1을 캡처하고, 승인된 입력 할당 0.70 A 안에서 부하를 올린다. 정적 모델이 예측한 약 0.448 A는 부하 시 기준값이다. `TP6`가 HIGH인 동안에도 짧은 전류 제한이 지나갈 수 있으므로, 밀리초 구간의 션트 전류와 TP7 상승을 함께 본다. 연속 전류 제한, 재기동 반복, 레일 극값 이탈 또는 예상 밖의 온도 상승이 있으면 전원을 끈다. [입력 전원 및 돌입 계산](card-input-operating-envelope.md#배선-완료판의-입력-여유) · [TPS2553 §8.3](https://www.ti.com/lit/ds/symlink/tps2553.pdf#page=14)

시동 순서는 IO → CORE 및 VCCA → AUX 및 VCCAUXA → `PROGRAM_N` 해제로 확인한다. 저전압 감시가 켜져 있는 동안 각 레일의 순간 최저·최고, 오버슈트, 링잉, 전원 복귀 및 오류 플래그를 기록한다. 1.1 V CORE·SERDES·TX의 권장 범위는 1.045–1.155 V다. RX는 1.1 V를 공급하는 이 설계의 감시 조건도 적용한다. 모델상 TX 상한 여유가 1 mV보다 작으므로, 원거리 테스트포인트만으로 판단하지 않고 FPGA 근처 소자의 짧은 차동 프로브와 계측 불확도를 사용한다. [Lattice 동작 범위](https://www.latticesemi.com/api/document/download?id=50461#page=51) · [64개 부하 스텝 모델](data/a3-routed-pdn-transient.json)

60°C 차단, 50°C 복귀는 U42 국부 온도에서 확인한다. 고온 기동 억제, 냉각 복귀, 입력 저전압 폴트를 각각 유도하고 U42 주변 온도와 입력·PG 상태를 같이 기록한다. X61 장착 검증에서는 닫힌 상태의 열 조건과 U1 추정 접합 온도를 별도로 기록한다. [열 검증 방법과 기준](thermal-environment-design.md#조립품-시험과-합격-조건)

## 3. 외부 USB-C와 JTAG

A3 카드를 X61과 B1 소켓 모두에서 분리한 상태로 USB-C 시험을 한다. 두 플러그 방향과 기본 전류/1.5 A/3.0 A 광고, 브리지 열거 전후, suspend/resume을 관측한다. `TP12 VBUS`, `TP13 AUX3V3`, `TP14 OUT1`, `TP15 OUT2`, `TP16 PWREN#`, `TP30 MAIN_EN`, `TP31 MAIN_FAULT#`, `TP32 MAIN_3V3`를 기록한다. 기본 전류 또는 suspend에서 FPGA 주전원이 올라오면 합격 처리하지 않는다. [USB-C 모드 표와 생산 EEPROM 조건](usb-c-hardware-design.md#전원-허용-조건과-전류) · [TI 전류 광고 진리표](https://www.ti.com/lit/ds/symlink/tusb320lai.pdf#page=12)

`TP17 ARM`, `TP18 SELECT`, `TP19 OE#` 및 `TP5 ALL_RAILS_OK`를 확인한다. J2와 USB JTAG를 한 번에 한 경로씩 선택해 TCK/TMS/TDI/TDO 경유와 비선택 경로 격리를 확인한다. J2 VTREF는 전압 감지용이다. D1·D2(PG)·D3(DONE) 표시는 각 전압과 파형을 확인한 뒤 진단에 사용한다. [JTAG 격리 절차](usb-c-hardware-design.md#jtag-격리와-시험)

## 4. PCIe 시간과 X61 교차 확인

공급 유효, REFCLK, 호스트 PERST#, `PROGRAM_N`, `INIT_N`, `DONE`, 링크 Detect를 공통 시간축에 기록한다. REFCLK는 차동 프로빙 가능한 인터포저나 계측되는 픽스처에서 관측한다. A3 C3/C4 후단에 긴 시험 리드를 추가하면 종단을 교란한다. 외부 지연 추정치 90.788 ms와 FPGA의 실제 구성 시간을 구분해 기록한다. Mini Card와 CEM의 기준은 각 커넥터에서 적용한다. [타이밍 규격과 판정 근거](power-startup-timing.md)

B1에서 기준 DUT로 양쪽 소켓을 확인한 뒤, X61의 정확한 FRU와 CN10 옵션을 확인한다. 알려진 PCIe Endpoint로 WWAN 추정 슬롯의 POST와 열거를 검증한 후 A3를 장착한다. Linux에서 `lspci -nn`, `lspci -tv`, `lspci -vv -s <BDF>`와 커널 로그를 저장한다. 콜드 부팅과 웜 재시작을 각각 20회 수행할 때 호스트·슬롯·전원·시험 이미지 식별자·링크 속도/폭·BAR·오류·파형을 기록한다. 기준 DUT 결과와 A3 결과를 별도로 판정한다. [X61 슬롯과 BIOS 확인 항목](host-validation.md) · [검증 상태표](verification.md)
