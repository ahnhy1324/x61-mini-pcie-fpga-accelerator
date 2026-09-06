# 인터페이스 테스트 벤치: 커넥터와 호스트 검토

검토일: 2026-09-05. 이 문서는 커넥터 도면과 인터페이스 요구사항을 정리한 설계 입력이다. 회로와 배선의 구현 상태, 전원 정격 및 검사 결과는 벤치 프로젝트의 README와 검증 기록을 기준으로 한다.

## 선택한 구성

기준 호스트는 Raspberry Pi 5와 64비트 Linux다. Pi 5의 PCIe FFC에는 외부용 PCIe Gen2 x1 링크 하나가 나온다. 벤치에는 **물리 x16 PCIe 소켓과 Mini PCIe 소켓**을 마련하되, 각 소켓의 고속 신호를 별도 FFC 입력에 연결한다. 전원을 모두 끈 후 호스트 케이블을 해당 입력으로 옮겨 한 슬롯씩 시험한다. Pi 5를 함께 고정한 조립체가 독립 호스트 역할을 하며, 커넥터 PCB 자체에 CPU나 root complex가 생기는 것은 아니다. [Raspberry Pi 공식 설명](https://www.raspberrypi.com/news/double-standards/)

물리 x16 소켓의 초기 전기적 연결은 lane 0뿐이다. x4/x8/x16 카드가 꽂히는 공간과 x1로 링크를 구성할 수 있는 능력은 서로 다른 조건이다. 해당 카드의 x1 동작, 전원, 냉각, AArch64 Linux 드라이버 지원을 개별 확인한다. x16 소켓이라는 이유로 75 W 또는 GPU 지원을 선언하지 않는다.

동시에 두 카드를 시험하려면 독립 root port 두 개를 제공하는 호스트 또는 PCIe packet switch가 추가로 필요하다. 한 링크를 두 소켓에 수동으로 병렬 연결하는 방식은 채택하지 않는다. 고속 mux는 배타적인 포트 선택에 사용할 수 있지만 링크 수를 늘리지는 않는다. 3-port/4-lane switch와 downstream clock buffer를 갖춘 실제 부품군은 별도 구현 가능성의 예이며, 이번 보드에 구현되었다는 뜻은 아니다. [Diodes PI7C9X2G304/404EVQ 개요](https://www.diodes.com/assets/Databriefs/PI7C9X2G304_404EVQ-Product-Brief.pdf)

## 호스트 소켓 기준 핀 매핑

아래 TX/RX는 모두 **호스트 기준**이다. 두 소켓을 이 표대로 서로 직접 연결하라는 뜻이 아니라, 선택된 root-port 링크를 각 형식의 소켓에 연결하는 표다.

| 신호 | PCIe 소켓 | Mini PCIe 소켓 | 방향 |
|---|---|---|---|
| HOST_TX_P / N | B14 / B15 | 33 / 31 | 호스트 → 카드 RX |
| HOST_RX_P / N | A16 / A17 | 25 / 23 | 카드 TX → 호스트 |
| REFCLK_P / N | A13 / A14 | 13 / 11 | 호스트 → 카드 |
| PERST# | A11 | 22 | 호스트 → 카드 |
| CLKREQ# | B12는 참조 보드/규격 버전 확인 필요; B0 NC | 7 | B0 일반 소켓 경로는 Pi 측 지속 요청 |
| WAKE# | B11 | 1 | 카드 open-drain → 호스트 |
| 3.3 V | A9, A10, B8 | 2, 24, 39, 41, 52 | 전원 공급 |
| 3.3 Vaux | B10, 별도 역할 | 위 Mini 3.3 V 접점이 +3.3Vaux 역할 | 대기전원 정책에 따름 |
| 12 V | A2, A3, B1, B2, B3 | 없음 | PCIe 카드 전원 |
| 1.5 V | 없음 | 6, 28, 48 | Mini 카드 전원 |
| SMB_CLK / DATA | B5 / B6 | 30 / 32 | 선택적 관리 인터페이스 |
| USB D− / D+ | 없음 | 36 / 38 | 별도 USB 호스트 필요 |

PCIe lane 0와 보조 신호는 제조사가 공개한 CM4IO 회로 Fig. 6과 대조했다. 그 회로는 배선을 위해 데이터 P/N을 의도적으로 뒤집었다는 주석이 있으므로, CM4 네트 이름을 무비판적으로 복사하지 않는다. Mini 핀 번호는 TE 커넥터 도면 sheet 1과 Mini CEM Rev1.2 Table 3-6에 대조했다. [Raspberry Pi CM4IO 회로](https://pip-assets.raspberrypi.com/categories/756-raspberry-pi-compute-module-4-io-board/documents/RP-008172-DS/cm4io-datasheet.pdf), [TE 2041262 도면 제공 페이지](https://www.te.com/en/product-2041262-1.html), [PCI-SIG Mini CEM Rev1.2 원문, TI 보관본](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf)

PCIe의 A/B 면은 카드의 면을 기준으로 정의된다. **B가 부품 면, A가 납땜 면**이다. 소켓 footprint는 제조사 top-view의 A/B 위치를 따른다. 카드 edge footprint의 F.Cu/B.Cu 위치를 소켓 PCB 패드 위치로 혼동하지 않는다. [Samtec 권장 footprint, sheet 2](https://suddendocs.samtec.com/prints/pcie-xxx-02-x-d-th-footprint.pdf)

호스트 PCIe 소켓의 PRSNT1# A1은 GND 기준이다. 카드의 PRSNT2# 접점은 카드 길이에 따라 B17/B31/B48/B81에 위치하므로, 물리 x16 소켓에서 짧은 카드까지 검출할 수 있도록 해당 접점을 검출회로에 포함한다. 호스트 소켓에서 PRSNT1#와 PRSNT2#를 바로 묶으면 카드가 없어도 검출되므로 그렇게 연결하지 않는다. 카드 쪽의 A1–PRSNT2# 연결과 구분한다. [PCI-SIG CEM Rev1.1 명세 정보](https://pcisig.com/PCIExpress/Specs/CEM/CardElectromechanical_1.1), [TI XIO2200A 평가보드 카드 쪽 회로, PDF p26](https://www.ti.com/lit/ug/scpu030a/scpu030a.pdf)

## 검증한 footprint

| 로컬 footprint | 후보 부품 | 검토 내용 |
|---|---|---|
| `bench:PCIE_Samtec_164_02_F_D_TH` | Samtec PCIE-164-02-F-D-TH | 물리 x16, 164개 접점, through-hole, 89 mm 본체 |
| `bench:PCIE_Samtec_036_02_F_D_TH` | Samtec PCIE-036-02-F-D-TH | 물리 x1, 36개 접점, through-hole, 25 mm 본체; 라이브러리 대안 |
| `bench:MiniPCIe_TE_2041262_1_H6_8` | TE 2041262-1 | 52개 전기 접점, MP 2개, 정렬홀 2개, 높이 6.8 mm |

Samtec footprint는 제조사의 **PCIE-XXX-02-X-D-TH-FOOTPRINT Rev F, 2020-07-14** sheet 1과 **기구도 Rev Y**를 읽고 작성했다. x1과 x16은 같은 단일 key와 접점 배치를 공유한다. KiCad의 기존 `BUS_PCIexpress_x1`은 카드 edge이므로 이 소켓에 사용하지 않는다. [Samtec footprint](https://suddendocs.samtec.com/prints/pcie-xxx-02-x-d-th-footprint.pdf), [Samtec 기구도](https://suddendocs.samtec.com/prints/pcie-xxx-02-x-d-th-mkt.pdf)

Samtec footprint의 로컬 좌표는 pin 1의 x=0, 슬롯 중심 y=0이다. 단위는 mm이다.

- A1=(0,+1.25), B1=(0,−1.25), A2=(−1,+3.25), B2=(−1,−3.25).
- 핀 1…11의 x=−(n−1), 핀 12 이후의 x=−(n+1). 따라서 A11 x=−10, A12 x=−13이며 key에서 간격이 달라진다.
- 홀수 번호 접점은 |y|=1.25, 짝수 번호는 |y|=3.25이다. 양쪽 모두 0.70 mm 완성 홀이다. 구리 패드 1.40 mm는 이 프로젝트의 annular-ring 선택이다.
- NPTH는 지름 2.35 mm이며 x=−11.65 및 x1에서 −20.80, x16에서 −84.80이다.
- 부품 본체 외곽과 courtyard를 포함했다. 카드 고정 브래킷, 무게 지지대, 손 접근 공간은 보드/베이스플레이트에서 별도로 확보한다.

TE footprint는 KiCad 9의 `Connector_PCBEdge:BUS_PCI_Express_Mini`에서 파생하고 **C-2041262 Rev C, sheet 2**의 top-view 패턴과 대조했다. 핀 1은 (−11.8,+4.1), 핀 2는 (−11.4,−4.1), 52번은 (+11.8,−4.1)이다. 전기 패드는 0.6×2 mm, 두 정렬홀은 (−12.5,0) 지름 1.6 mm와 (+12.5,0) 지름 1.1 mm다. MP는 (±14.65,+3.5), 2.3×3.2 mm다. 검증되지 않은 generic 3D 모델은 제거했다. 이 좌표계에서 카드는 −Y 쪽으로 삽입되며 full-card 고정점은 y=−48.05, x=±12.1이다. 카드 중심 높이는 4.85 mm이므로, nominal 1 mm 카드의 지지면은 PCB 위 약 4.35 mm다. [TE 부품 페이지와 C-2041262 도면](https://www.te.com/en/product-2041262-1.html)

2026-09-05 제조사 페이지에서 TE 2041262-1은 Active, 2041262-2는 Superseded로 표시되었다. 재고를 확보했다는 의미는 아니다. 실제 주문할 부품 번호와 현행 도면은 제조 전에 다시 대조한다. [TE 2041262-1](https://www.te.com/en/product-2041262-1.html), [TE 2041262-2](https://www.te.com/en/product-2041262-2.html)

KiCad 9 `pcbnew.FootprintLoad`로 세 파일을 다시 읽어 접점 수와 번호, A1/B1, key 전후 좌표, lane 0 접점 좌표, 홀 수·드릴, Mini 접점 크기와 위치를 검사했다. 모두 통과했다. 이것은 footprint 데이터 검사이며 제조 조립이나 PCIe 신호 무결성 시험 결과가 아니다.

## 전원과 범용 카드의 범위

가속카드가 1.5 V를 사용하지 않더라도 범용 Mini PCIe 벤치에서는 별도 문제다. Mini CEM Rev1.2 Table 3-9의 normal/peak 값은 +3.3Vaux 1.1 A/2.75 A, +1.5 V 375 mA/500 mA이며 허용오차는 각각 ±9%, ±5%다. 따라서 1.5 V를 NC로 둔 가속카드 전용 어댑터를 범용 Mini 슬롯이라고 부르지 않는다. [Mini CEM Rev1.2, p55](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf)

초기 벤치의 외부 전원 입력에는 12 V, 3.3 V, 1.5 V의 정격과 극성, GND, 전류 제한값을 실크로 구분한다. 외부 PSU와 호스트 FFC의 5 V를 직접 연결하지 않는다. B0.1에서는 호스트 FFC 5 V를 DET_WAKE 검출용 3.6kΩ/6.8kΩ 분압기에만 사용한다. 규격의 다른 허용안은 상시 3.3 V에서의 2.2kΩ pull-up이며, 외부 DUT 전원 상태에 검출을 의존시키지 않도록 host 5 V 방식을 선택했다. [Raspberry Pi PCIe 규격 §2.1.2, p6](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf).

WAKE와 보조전원 접점이 연결되어 있어도 대기·자동 전원 관리·hot-plug 동작이 검증된 것은 아니다. 초기 cold-boot 시험은 해당 기능의 검증을 대신하지 않는다. 전원과 카드 교체는 호스트까지 꺼진 상태에서 수행한다. 이 절차와 정격은 이번 벤치의 운용 범위이며 표준 인증 주장이 아니다.

Mini 소켓의 USB 36/38은 PCIe에서 자동으로 생기지 않는다. USB 전용 WWAN, Bluetooth 복합 카드 등을 시험하려면 별도 USB 호스트 경로가 필요하다. UIM/SIM, RF, SMBus, W_DISABLE#, WWAN/WLAN/WPAN LED는 각각 지원 여부를 기록한다. 처음에는 미지원 기능을 NC로 명시하고 `PCIe ONLY` 등 실크로 범위를 알린다.

## 측정 배치와 실크

PCIe TX/RX와 REFCLK에는 긴 test-point branch나 범용 pin header를 매달지 않는다. 분기와 via stub는 고속 신호 경로의 임피던스를 바꾸므로, 필요하면 측정용 interposer/인라인 계측 구조를 별도 검토한다. 일반 오실로스코프 프로브를 꽂는 용도의 TP는 전원, GND, PERST#, CLKREQ#, presence와 저속 상태 신호에 둔다. 고속 pair의 층 변경 횟수를 맞추고 근처에 귀환 전류용 GND via를 둔다. [TI 고속 배선 지침](https://www.ti.com/lit/an/slaae45/slaae45.pdf)

보드 실크에는 최소한 다음 정보를 읽을 수 있게 남긴다.

- `PCIE x16 / x1 LINK`, `MINI PCIE`, 각 슬롯의 FFC 입력 이름, 선택된 슬롯 표시.
- `POWER OFF TO MOVE FFC`, `ONE HOST LINK`, `NOT mSATA`.
- 전원 입력 이름·극성·정격, 상태 LED의 실제 의미, TP 신호명과 가까운 GND.
- A1/B1, Mini pin 1, FFC pin 1, 홀과 고정 방향.
- 미사용 데이터 lane과 지원하지 않는 기능의 설명은 회로도 NC와 문서에 명시한다. 모든 GND 접점은 미사용 lane 사이에서도 GND에 연결한다.

Pi 5용 FFC는 제조사 규격의 반대 면 접촉형, 50 mm 이하, ground plane을 갖춘 90 Ω±10% 차동 임피던스 제품을 사용한다. 일반 카메라 FFC와 혼동하지 않는다. 케이블이 짧으므로 Pi 5와 두 FFC 입력의 물리적 위치를 베이스플레이트에서 함께 검토한다. [Raspberry Pi Connector for PCIe, Chapter 3](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf)
