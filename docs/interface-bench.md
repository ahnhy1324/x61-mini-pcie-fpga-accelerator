# 독립 PCIe 인터페이스 시험 벤치

## 목적과 기준 호스트

X61 가속카드뿐 아니라 다른 Mini PCIe/PCIe 카드의 전원·리셋·링크·열거·기능을 단계별로 확인한다. 사용자는 새 호스트 보드를 선정하는 조건을 확인했다. **B1 기준은 Raspberry Pi 5 + 64비트 Linux + 이 프로젝트의 DUT 캐리어 + 전류 제한형 벤치 PSU**다. Pi 5가 Linux 및 Root Complex를 담당하고 캐리어가 카드 소켓과 측정 지점을 제공한다. Pi 5의 외부 인터페이스는 PCIe Gen2 x1이다. [공식 제품 사양](https://www.raspberrypi.com/products/raspberry-pi-5/).

초기 X61 카드의 목표는 Gen1 x1이다. 물리 x16 소켓으로 더 긴 카드를 받을 수 있지만 전기 연결은 lane 0뿐이다. x1 협상, AArch64 드라이버와 전원 요구가 맞는 카드를 시험한다. x8/x16 대역폭, 75W 카드, GPU, 모든 PCIe 카드의 동작을 보장하지 않는다. 고속 다중 레인 카드의 본래 성능까지 시험하려면 이후 x86 호스트/다중 레인 인터페이스를 추가한다. 동시 두 카드 시험에는 두 root port 또는 PCIe switch가 필요하다.

```mermaid
flowchart LR
  PI[Pi 5 · 64비트 Linux · Root Complex] --> SEL[전원 OFF 후 하나의 FFC 선택]
  SEL --> HM[JH1 · 독립 x1 경로]
  SEL --> HC[JH2 · 독립 x1 경로]
  HM --> MINI[JM1 · Mini PCIe DUT]
  HC --> CEM[JC1 · 물리 x16 / 전기 x1 DUT]
  PSU[전류 제한형 외부 PSU] --> P[전원 입력 · 10mΩ 측정 저항]
  P --> MINI
  P --> CEM
  USB[선택적 USB 호스트] --> JU[JU1 · D−/D+/GND]
  JU --> MINI
```

선택 블록은 전자 스위치가 아니라 **케이블을 전원 차단 상태에서 옮기는 절차**다. PCB에는 두 FFC 입력을 서로 병렬로 묶지 않았다. 두 DUT를 꽂더라도 실제 시험은 하나씩 하고, 미선택 DUT의 전원도 분리한다.

## GitHub에서 찾은 기존 시험 맥락

| 기록 | 확인한 내용 / 해석 |
|---|---|
| [CrystalHD BRINGUP](https://github.com/ahnhy1324/crystalhd/blob/08df603f272c18cf5733c81f0e12be4ae80d5f85/BRINGUP.md#L7) | BCM70015 `14e4:1615`, Ubuntu에서 실제 시험 기록. 추가 비교 DUT 후보지만 ARM 호환성을 입증하지는 않는다. |
| [ZCU102 설정](https://github.com/ahnhy1324/zynq_host_files/blob/d1941e6817242e5f400d86be3f29c84abe5cb58f/setting.sh#L14) | PetaLinux 2022.2/ZCU102 BSP 기록. 보유·PCIe RC 완료의 증거로 취급하지 않는다. |
| [Catapult3 README](https://github.com/ahnhy1324/catapult3-llm-accelerator/blob/886a61131bcc73be12f532b36e322f5c0743e3f5/README.md#L9) | Arria 10 기반 카드 가정. 실제 카드 전력·엣지 핀아웃·x1 협상은 확인 전이다. |
| [TernaryCore 보드 메모](https://github.com/ahnhy1324/ternarycore/blob/df0d30ab736d728f79a4ba82d237805f63f37afd/docs/FPGA-WISHLIST.md#L28) | 다른 시스템의 빈 PCIe 슬롯 기록은 비교 시험 경로일 뿐, 이번 독립 호스트 보유품으로 확정하지 않는다. |

기존 저장소는 읽기만 했으며 설정·드라이버·FPGA 소프트웨어를 실행하거나 변경하지 않았다.

## B1.11 일반 PCIe 리셋 해제 비교판

B1.11은 U12와 상승 에지만 지연하는 U22로 소켓 리셋 해제 시각을 좁혔다. B1.10 기본 조립의 전원·소켓 위치와 고속 경로를 공유한다. Pi 5와 U5의 전원 선행 조건, 첫 링크, 전원 상실을 초도품에서 확인한다. [회로와 시험 절차](manufacturing/b1-cem-release-timer.md) · [KiCad·CAM·STEP](../review/b1-cem-release-timer/B1.11-CEM-RELEASE-ENGINEERING.zip)

`MINI-3V3-CEM-AUX` 조합은 Mini에 JP1.2의 3.3 V만 사용하고 CEM에는 JP2.2/.3/.4의 주전원과 AUX를 사용한다. 같은 보드에서 Pi FFC를 소켓별 한 곳에 연결해 시험한다. [B1.11 옵션별 실장과 전원](manufacturing/b1-11-populations.md) · [통합 실장 3D와 체결 치수](bench-mechanical-design.md#b111-통합-실장-전체-조립)

## B1.10 일반 PCIe의 12 V 감지

초도 조립은 기본형, R32를 실장한 Mini 3.3 V 전용, R33·R47을 실장한 CEM 3.3 Vaux 감시 구성에서 선택한다. 두 옵션의 KiCad와 상면 페이스트·BOM·CPL은 별도 ZIP에 있다. [조립 옵션 및 전원·리셋 연결표](manufacturing/b1-10-populations.md) · [B1.10 옵션 패키지](../review/b1-12v-monitor/B1.10-POPULATION-OPTIONS.zip)

현행 4층 캐리어는 전용 기준과 비교기로 JC1 12 V를 감시한다. 비교기 바이패스 C27을 하면 U18 옆에 배치했다. 전원 감시를 추가한 PCB에서 FFC와 두 소켓의 데이터·REFCLK 경로, Mini USB, 접지 귀환 및 REFCLK Gerber 개구를 다시 확인했다. [B1.10 회로와 초도 시험](manufacturing/b1-12v-monitor.md) · [현행 채널 검증](manufacturing/b1-12v-monitor.md#ffc에서-소켓까지의-고속-경로) · [B1.10 KiCad·CAM·IPC-D-356·STEP](../review/b1-12v-monitor/B1.10-CEM-ENGINEERING.zip) · [소켓별 PERST#·REFCLK 판정](manufacturing/b1-perst-release.md)

## B1.9 일반 PCIe 공급원 감시

소켓 전원이 떨어지기 전에 공급원이 전원 이상을 알릴 수 있도록 JG1을 추가했다. 공급원 신호와 소켓 전압이 모두 유효할 때 리셋 타이머가 해제를 허용한다. [B1.9 회로와 접점 시험](manufacturing/b1-source-power-good.md) · [KiCad·CAM·STEP](../review/b1-source-power-good/B1.9-CEM-ENGINEERING.zip)

## B1.8 일반 PCIe 소신호 감지

B1.8의 12 V 및 3.3 V 감지부에는 LT1715를 적용했다. 12 V의 1 V/µs 하강에서 30 pF 입력과 5 mV 오버드라이브를 가정한 접점 리셋 모델은 482.8 ns다. 얕고 완만한 하강, 정상 하한 리플과 Pi 전원 상실은 실제 접점 파형으로 확인한다. [B1.8 회로·계측·예산](manufacturing/b1-cem-low-overdrive.md) · [B1.8 KiCad·거버·STEP](../review/b1-cem-low-overdrive/B1.8-CEM-ENGINEERING.zip)

## B1.7 일반 PCIe 감지 정밀도 개선

B1.7은 2.5 V 정밀 기준을 사용하고 느린 감시와 고속 감시의 문턱을 함께 조정했다. 12 V 2 V/µs 모델은 355 ns다. 1 V/µs 조건에서는 비교기 오버드라이브에 따라 평가 결과가 500 ns의 양쪽에 있어 실측이 필요하다. [B1.7 회로와 계측](manufacturing/b1-rail-reset.md) · [B1.7 KiCad·거버·STEP](../review/b1-rail-reset/B1.7-CEM-ENGINEERING.zip)

## B1.6 일반 PCIe 고속 리셋

B1.6 일반 PCIe 슬롯은 3.3 V·12 V·선택형 3.3 Vaux의 저전압을 감시하고 Pi 전원으로 PERST#를 LOW로 유지한다. AUX 필수 카드에는 R35와 R46을 제거하고 R33과 R47을 실장한다. 12 V가 1 V/µs로 하강할 때 최악 문턱 도달만 647 ns로 계산되어 500 ns 조건은 미충족 상태다. B1.6의 회로도·BOM과 접점 시험 절차를 사용한다. [B1.6 설계·부품 선택](manufacturing/b1-fast-reset.md) · [B1.6 KiCad·CAM·STEP](../review/b1-fast-reset/B1.6-CEM-ENGINEERING.zip)

## B1.5 전원 감시 시제품

B1.5는 Mini 3.3 V·1.5 V와 CEM 3.3 V·12 V를 감시한다. A3용 Mini 3.3 V 전용 실장 선택과 CEM 3.3 Vaux 저전압에 따른 리셋 선택을 제공한다. CEM AUX 감시가 필요한 경우 R35 제거 후 R33을 실장하고 JP2.4에 3.3 Vaux를 공급한다. 500 ns TFAIL과 Pi 열거는 실물 검증 항목이다. [B1.5 조립·초도 시험](manufacturing/b1-aux-monitor.md) · [B1.5 통합 검토 화면](../review/index.html#b1-aux-monitor)

## B1.2 기준 CAD

캐리어 [KiCad 프로젝트](../hardware/pcie_interface_bench/pcie_interface_bench.kicad_pro)에 회로도 5장과 풋프린트 67개를 넣었다. 실제 TE Mini PCIe 소켓과 Samtec PCIe x16 소켓, 독립 FFC 두 개, 외부 전원 입력, 션트 5개, TP 18개, 3.3 V 표시 LED 두 개, Full-Mini 및 베이스 고정홀이 있다. Mini와 CEM의 REFCLK는 각각 기존 차동 트랙 위의 솔더마스크 개구 두 개에서 관측한다. [회로도 재검토](schematic-review.md) · [REFCLK 좌표와 프로브 방향](#refclk-계측)

PCB는 150×108mm, 1.6mm 4층이며 B1에서 전원·PCIe·USB·측정 배선을 추가했다. 상세 배선 규칙, 전압 강하와 최종 검사 수치는 [배선 검토](bench-routing.md)를 기준으로 한다. Pi 5를 위한 CPU 회로도/보드, 독립 전원 변환기, 자동 전원 차단기나 protocol analyzer를 이 PCB에 구현한 것으로 해석하지 않는다.

일반 PCIe 소켓은 164접점 중 lane 0만 쓴다. 나머지 데이터 레인은 NC지만 GND 접점은 모두 GND에 연결했다. PRSNT1 A1은 접지하고 B17/B31/B48/B81은 10kΩ pull-up의 공통 검출 노드로 만든다. 카드가 접점을 연결해야 presence가 low가 된다. B1.2에서는 일반 소켓 B12를 NC로 남기고, Pi 측 CLKREQ#은 R5=0Ω로 지속 요청한다. Mini CLKREQ#은 실제 카드 핀 7로 연결한다. 동적 PCIe 전원 관리 적합성을 주장하지 않는다.

## WAKE# 격리와 측정

기존 B1은 Pi가 요구하는 약 2.35 kΩ 분압을 소켓 측 WAKE#에도 직접 연결했다. B1.1에서 Mini Card §3.2.4.4의 5 kΩ 이상 요구를 맞추기 위해 슬롯 측에 별도 10 kΩ ±1% 풀업을 추가했고 B1.2에도 적용했다. CEM에서도 3.3 Vaux로 별도 바이어스한다. 버퍼는 Schmitt 입력과 전원 차단 시 출력 격리를 갖는 74LVC1G07GV,125다. [Mini Card §3.2.4.4](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=46) · [CEM WAKE# §2.2](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=29) · [Nexperia 데이터시트 §8](https://assets.nexperia.com/documents/data-sheet/74LVC1G07.pdf#page=5)

| 경로 | 카드 측 및 전원 | Pi 감지선과 프로브 |
| --- | --- | --- |
| Mini | JM1.1 → U1.2, R16을 통해 슬롯 3.3 Vaux에 풀업, C6 100 nF | U1.4 → JH1.14 및 TP3 |
| CEM | JC1.B11 → U2.2, R17을 통해 C_AUX에 풀업, C7 100 nF | U2.4 → JH2.14 및 TP6 |

호스트 5 V를 4.75–5.25 V로 놓고 분압 저항의 오차를 포함하면, 버퍼가 풀려 있을 때 검출선은 무부하 3.084–3.456 V다. 카드 전원을 0 V로 유지했을 때 버퍼 출력의 데이터시트 누설 상한은 ±2 µA이고, 분압기 위쪽 저항이 LOW에서 요구하는 최대 싱크 전류는 약 1.47 mA다. 카드 쪽 풀업의 최대 전류는 슬롯 3.465 V에서 약 0.35 mA다. Pi의 실제 입력 임계값과 부하를 두 TP에서 계측한다. DUT가 WAKE#를 당기거나 슬롯 바이어스가 램프 중인 상태에서 Pi가 검출선을 읽는 경우도 별도로 기록한다. [Pi 커넥터 규격 §2.1.2](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf) · [Nexperia 오프상태 전류](https://assets.nexperia.com/documents/data-sheet/74LVC1G07.pdf#page=5)

두 링크와 두 소켓은 별도 경로이며, B1.2의 WAKE# 전달 방향은 DUT에서 Pi다. CEM 3.3 Vaux를 생략한 시험에서는 WAKE# 전달이 비활성이고 Pi 분압 검출은 동작한다. OBFF·절전 복귀 전체 동작 및 실물 전원 순서는 별도로 검증한다.

## B1.2의 PERST# 게이트와 전원 순서

B1.10에서는 U3/U4에 3입력 SN74LVC1G11을 사용하며 소켓별 전원 감시 출력도 리셋의 해제 조건에 들어간다. CEM은 추가로 U12와 고속 리셋 경로를 적용한다. 현행 초도 시험은 B1.10의 절차를 사용한다. [B1.10 PERST# 파형 검사](manufacturing/b1-perst-release.md)

Pi 5 기준 시험은 DUT 전원을 먼저 안정화하고 microSD로 부팅한다. CEM의 U12 지연이 Pi의 첫 링크 확인 구간을 소모할 수 있어 두 리셋을 동시 측정한다. 기준 카드는 Gen1에서 확인한 뒤 Gen2로 올린다. [Pi 5 설정과 소켓 해제 검증](manufacturing/b1-perst-release.md#pi-5의-첫-링크-탐색)

| 경로 | 호스트 입력 | 게이트와 전원 | DUT 측 및 프로브 |
| --- | --- | --- | --- |
| Mini | JH1.16 RST_B, JH1.13 PWR_EN | U3 · M_3V3 · C8 100 nF | JM1.22 · TP2 |
| CEM | JH2.16 RST_B, JH2.13 PWR_EN | U4 · C_3V3 · C9 100 nF | JC1.A11 · TP5 |

U3/U4는 TI SN74LVC1G57DBVR이다. IN0을 GND에 두면 IN1과 IN2의 AND가 된다. 소켓 주 3.3 V가 유효할 때 호스트 RST_B와 PWR_EN 모두 HIGH이면 PERST#를 해제한다. RST_B 입력에는 10 kΩ, PWR_EN에는 기존 100 kΩ 풀다운을 둔다. 출력도 10 kΩ으로 당겨 카드 전원이 0 V일 때 LOW를 배정한다. 카드 쪽 누설이 0인 조건에서 게이트의 최대 10 µA Ioff로 인한 출력은 101 mV 이하다. 별도 AUX로 살아 있는 CEM 카드의 입력 바이어스가 있으면 완성 보드에서 추가로 측정한다. [TI 핀 배치·Ioff·AND 구성](https://www.ti.com/lit/ds/symlink/sn74lvc1g57.pdf) · [Pi 5 RST_B와 PWR_EN](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf)

DUT의 주전원과 추가 레일이 정상인 상태에서 Pi를 켜는 운용이다. Pi의 PWR_EN은 해당 슬롯 PERST#에만 관여하며 외부 전원 조절은 수동이다. 게이트의 명목 지연은 ns 범위이므로 CEM 전원 안정→PERST# 해제 100 ms와 REFCLK 안정→해제 100 µs를 생성하지 않는다. 이 두 구간은 TP5와 기준 클럭에서 실측한다. 3.3 V 램프 또는 브라운아웃 중 임계값도 실물에서 확인한다. [CEM §2.6.2](https://forums.developer.nvidia.com/uploads/short-url/4ERQj5sznwwmtCOkHFKBSFeAuko.pdf#page=40) · [전원과 링크 시험](a3-b1-bring-up.md)

3.3 V를 유지한 채 12 V가 떨어지는 경우를 다루도록, 별도 B1.3 시제품에 CEM 주전원 감시와 복귀 타이머를 추가했다. B1.3은 JC1 출력에서 두 레일과 Pi 제어 신호를 함께 확인한다. [B1.3 회로와 시험 절차](manufacturing/b1-cem-monitor.md) · [B1.3 회로도·3D·CAM](../review/index.html#b1-cem-monitor)

### REFCLK 계측

| 경로 | 외층·실크 | REFCLK− (KiCad X, Y mm) | REFCLK+ (KiCad X, Y mm) | 리셋 측정점 |
| --- | --- | --- | --- | --- |
| Mini | 상면 `M CLK`, − 왼쪽 / + 오른쪽 | 68.5375, 143.4000 | 68.8625, 143.4000 | Pi 입력 R18.1, 소켓 출력 TP2 |
| CEM | 하면 `CEM CLK`, − 위 / + 아래 | 173.1000, 143.8375 | 173.1000, 144.1625 | Pi 입력 R20.1, 소켓 출력 TP5 |

접점 중심 피치는 **0.325 mm**다. 0.125 mm 트랙 위에 각 **0.20 × 0.80 mm** 마스크 개구를 두었다. 같은 쌍 두 개구 사이의 명목 마스크 폭은 0.125 mm다. X/Y 정합 오차를 각각 ±0.05 mm로 가정하면 최소 0.090 mm²의 목표 동박이 노출되고, 가장 가까운 다른 넷 동박까지 0.1125 mm가 남는다. 실제 마스크 위치와 개구 치수는 제조사 CAM과 초도품에서 확인한다. 배선, 비아, 기준면, 스텐실 개구와 드릴은 이전판과 같은 형상이다. [상·하면 실물 방향 확대](../review/assets/artwork/bench/b1-refclk-probe-locations.png) · [Gerber·Excellon 대조 결과](data/b1-refclk-probe.json) · [JLCPCB 마스크 공정](https://jlcpcb.com/capabilities/pcb-capabilities/)

0.325 mm 간격까지 접근하는 저용량 능동 차동 프로브를 사용한다. 예를 들어 Tektronix P77BRWSR의 조절 피치는 0.2 mm부터다. 전원과 FFC를 분리한 상태에서 팁을 위치시키고, CEM은 하면을 향해 접근할 수 있도록 캐리어를 절연 지그에 지지한다. 먼저 알려진 정상 DUT로 Pi RST_B, PWR_EN, 소켓 PERST#와 REFCLK를 기록한다. 같은 설정에서 프로브를 뗀 뒤 열거 및 링크 속도·폭을 비교해 계측 부하의 영향을 확인한다. 이 지점은 B1 보드상의 클럭과 리셋 시점을 확인하는 위치다. 수신기 입력 파형이나 PCIe 적합성 시험은 그 위치에 맞는 별도 계측이 필요하다. [Tektronix 차동 팁 사양](https://www.tek.com/en/datasheet/trimode-probe-family)

## FFC 계약과 기구

공식 Pi 5 문서 Figure 1을 **이미지로 직접 읽은 핀 번호**를 적용했다. 검색 OCR의 GND 누락·핀 번호 이동을 사용하지 않았다. [Raspberry Pi PCIe 커넥터 규격](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf).

| FFC 핀 | 호스트 기준 신호 | 캐리어 처리 |
|---|---|---|
| 1, 2 | Pi의 5V | 해당 DET_WAKE 분압기 위쪽 R2/R4만 공급; DUT rail과 분리 |
| 3, 6, 9, 12 | GND | 공통 신호 기준 |
| 4, 5 | REFCLK +/− | 선택한 소켓 clock |
| 7, 8 | HOST_RX +/− | DUT TX에서 수신 |
| 10, 11 | HOST_TX +/− | DUT RX로 송신 |
| 13 | PWR_EN | 100 kΩ 풀다운, 측정 TP, PERST# 게이트 입력 |
| 14 | DET_WAKE | 호스트 5 V에서 3.6 kΩ/6.8 kΩ 분압. 버퍼가 DUT의 WAKE# LOW를 전달 |
| 15 | CLKREQ# | Mini 직결 / CEM 경로는 지속 요청 |
| 16 | PERST# | 게이트의 RST_B 입력. TP2/TP5는 게이트의 DUT 출력 |

DET_WAKE는 JH1 경로의 R2=3.6kΩ / R14=6.8kΩ, JH2 경로의 R4=3.6kΩ / R15=6.8kΩ로 만든다. 모두 1%이며 아래쪽 저항은 GND로 연결한다. 5.0V 기준 무부하 nominal 검출 전압은 `5×6.8/(3.6+6.8)≈3.27V`, 출력 저항은 약 2.35kΩ다. R2/R4 위쪽만 해당 FFC 1/2번의 호스트 5V를 사용하고, 외부 DUT 3.3V·3.3Vaux와 묶지 않는다. 따라서 호스트 검출을 외부 DUT 전원에 의존시키지 않으며, 이 분압기가 DUT에 동작 전원을 공급하지도 않는다. 실제 DET_WAKE의 부하·입력 임계값·기동 파형은 실물 검증 항목이다. [공식 PCIe 커넥터 규격 §2.1.2, p6](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf).

Hirose FH12-16S-0.5SH footprint는 후보이며, 최종 케이블의 접점 방향과 실제 pin 1→pin 1 연속성을 조립 전 대조한다. 반대 면 접촉형, 50mm 이하, GND plane을 가진 90Ω±10% FFC를 기준으로 한다. 카메라용 범용 FFC로 대체하지 않는다. PCB 배선 임피던스는 이 케이블 숫자를 그대로 복사하지 않고 카드 인터페이스와 제조 stackup에 맞춰 정한다.

두 입력은 약 92 mm 떨어져 있다. Pi 모듈은 선택된 입력 가까운 베이스 위치로 옮긴다. Full-Mini 지지점은 JM1 중심 대비 x=±12.1 mm, y=−48.05 mm이고 지지면 높이는 4.35 mm다. CEM 카드는 베이스의 높이 조절 브래킷으로 받친다. [공통 베이스·브래킷의 가공 도면, STEP 및 A3 조립 모델](bench-mechanical-design.md)

## 전원·측정 범위

B1은 외부에서 조정하고 전류를 제한한 DC 전원을 받는다. JP1/JP2에는 각 핀에 표시된 전압을 공급하고 모든 PSU return을 캐리어 GND와 공통으로 묶는다. Pi는 별도 USB-C 전원으로 공급한다. B1.10 Mini의 FFC 5 V는 DET_WAKE 분압에 쓰이고, CEM에서는 DET_WAKE와 전원 감시·리셋 회로를 구동한다. DUT 레일은 JP1 또는 JP2에서 공급한다. [현행 FFC 예산과 전원 차단 시험](manufacturing/b1-12v-monitor.md#pi-5-ffc-전원과-부분-전원-시험)

Pi 5 사용자는 Linux 6.12.22에서 µPD720201의 5.0 GT/s x1 링크와 벤더·장치 ID를 로그로 남겼다. 같은 글에서 다른 사용자는 해당 컨트롤러가 동작하지 않았다고 보고했다. CM5의 별도 다중 장치 시험에서는 일부 장치의 열거가 누락됐고, 한 사용자는 REFCLK 활성부터 PERST# 해제까지 지연을 늘린 뒤 개선됐다고 보고했다. B1.10에서 단일 기준 DUT 시험 시 Linux 커널·EEPROM 버전, 링크 속도·폭, 열거 결과, REFCLK와 PERST# 파형을 같은 시험 기록에 남긴다. 냉간 기동과 재부팅도 구분한다. [Pi 5 사용자 로그](https://github.com/geerlingguy/raspberry-pi-pcie-devices/issues/576) · [CM5 사용자 재현 기록](https://github.com/raspberrypi/linux/issues/7172)

| rail | 초기 저전력 시험 상한* | 측정 경로 |
|---|---|---|
| Mini 3.3V | 초기 실물 시험 0.50 A, PCB 모델 검토 1.0 A | R7 10mΩ, TP8 입력 / TP9 출력 |
| Mini 1.5V | 0.375A | R8, TP10 / TP11 |
| CEM 3.3V | 1.0A | R9, TP12 / TP13 |
| CEM 12V | 0.5A | R10, TP14 / TP15 |
| CEM 3.3Vaux | 0.075A | R11, TP16 / TP17 |

*이는 PCB 실측 정격이나 모든 카드의 요구전류가 아니라 **초기 시험에 정한 제한 프로파일**이다. 도체·커넥터·온도·PSU 응답을 해당 범위에 맞춰 검토한다. Mini 규격의 3.3V peak 2.75A와 1.5V peak 0.5A까지 수용하는 범용 최대부하 프로파일을 승인한 것은 아니다. 더 큰 카드에는 별도 전원 설계가 필요하다. R7–R11은 **Vishay WSLP1206R0100FEA, 10mΩ 1% 1W**이며 1A에서 명목 10mW/10mV다. 제조사 권장 land를 사용하며 source 및 상세 계산은 배선 문서에 기록한다.

TP 앞뒤 전압차를 DMM 차동 측정해 `I=(V_in−V_out)/0.01Ω`로 구한다. 감도는 **10mV/A**다. **shunt는 전류 제한기나 fuse가 아니다.** B1에서 TP8–17을 각 resistor pad로 별도 Kelvin 배선했다. TP18은 GND다. 3.3V LED는 전압 존재 표시이며 정밀 power-good가 아니다. 고속 데이터/clock 네트는 각 경로 두 커넥터만 연결하며 긴 TP 분기를 추가하지 않았다.

JC1의 전원·Presence·PERST#·WAKE#는 수동 x1 계측 카드 P1으로 확인한다. 부하를 P1에 연결하면 소켓 접점을 포함한 전압 강하를 직접 읽을 수 있다. 레일별 제한과 시험 단자, 접점 가공 조건을 한 문서에 정리했다. [P1 계측 카드 설계와 브링업](manufacturing/b1-cem-power-probe.md)

B1.11과 A3 NTC의 0.70 A 가정에서 52번이 개방되고 41번만 이상적인 접점이면 한 핀에 0.676 A까지 집중됐다. JM1의 접점당 한계는 0.50 A이므로, Mini 초기 시험은 R7의 총전류를 0.50 A 이하로 제한한다. 1.0 A PCB 동박 검토값으로 소켓의 실물 전류 분배를 판정할 수 없다. [A3 장착 계산과 측정점](a3-ntc-slot-input.md#지그의-전류-한계) · [TE 접점 사양](https://www.te.com/en/product-2041262-1.html)

B1은 수동 cold-boot 벤치다. Pi의 PWR_EN은 TP에서 관찰하고 PERST# 게이트에 사용한다. DUT는 외부 DC에서 수동으로 공급한다. 필요한 모든 DUT rail을 준비한 뒤 호스트를 켜며, 전원/카드/FFC를 바꾸기 전 호스트까지 완전히 끈다. 이 제한은 Pi HAT+ 자동 전원 관리 구현과 다르다. 자동 시험·suspend·hot-plug를 위해서는 rail enable, reverse blocking, discharge 및 전원 감시를 추가해야 한다.

## 시험 순서와 완료 기준

[A3·B1 초기 검증 절차](a3-b1-bring-up.md)에 실제 션트 연결, A3 측정 접점 및 X61 교차 확인 순서를 정리했다.

1. 배선·조립 검증 후, 모든 전원을 끈 상태에서 DUT 하나를 장착하고 해당 JH 입력에 FFC 하나만 연결한다.
2. 전압·극성·전류 제한·지원 rail과 FFC pin 1 연속성을 확인한다. 필요한 경우 JU1로 USB D−/D+/GND를 연결한다. JU1 pin 1은 NC라 USB VBUS를 카드에 공급하지 않는다.
3. 외부 DUT 전원을 안정화한 뒤 Pi를 켠다. TP1/TP4의 PWR_EN, TP2/TP5의 PERST#, CEM의 TP7 presence와 rail을 관찰한다. 전원 기동 파형은 실제 DUT의 요구와 대조한다.
4. Linux에서 `lspci -nn`, 대상 BDF의 `lspci -vv -s <BDF>`, 커널 로그로 링크 폭·속도·BAR·오류를 기록한다. 링크 없음, 열거 실패, 드라이버 미지원, 기능 실패를 별개로 기록한다. 이번에는 장비나 이 명령을 실제 실행하지 않았다.
5. 하드웨어 열거가 확인된 뒤 해당 카드의 호환 드라이버/시험 절차를 적용한다. CrystalHD 저장소의 Ubuntu 기록이 Pi 5 ARM에서 그대로 재현된다고 가정하지 않는다. FPGA 구현 작업은 이번 범위에서 제외한다.

CAD 연결·배선 검사와 함께 실제 전원 과도/고장, Gen1 x1 링크, 케이블/소켓 삽입성, 카드 지지와 냉각을 확인하여 운용 조건을 정한다. 가속카드의 USB-C 단독 프로그래밍 포트는 [카드에 구현한 별도 회로](usb-c-hardware-design.md)이며 이 벤치의 PCIe host 경로를 대신하지 않는다.

## 현재 검사 결과

이전 B0.1의 배선 0개·미배선 124건은 B1 상태를 나타내지 않는다. B1에는 실제 copper 배선과 Kelvin 측정 경로가 있으며 [배선 검토](bench-routing.md)에 마지막 검사 결과와 검사한 CAD hash를 기록한다. B1.2는 부품 67개, 번호가 있는 패드 369개, 회로도 5장이다. `scripts/validate_interface_bench.ps1`로 ERC·DRC·parity·경로 구조를 재검사한다. CAD 검사 통과를 실물 호스트 동작 또는 PCIe 전기 적합성 시험 통과로 표시하지 않는다.

[실제 보드·Gerber·3D 통합 검토 화면](../review/index.html)에서 최신 결과를 확인한다.
