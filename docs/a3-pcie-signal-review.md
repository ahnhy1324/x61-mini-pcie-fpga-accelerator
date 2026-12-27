# A3 PCIe 기준 클럭과 데이터 배선

저상형 A3의 상면 `REFCLK_P` 배선 두 꼭짓점을 이동했다. R1·C4 근처의 차동 트랙 최소 간격이 **0.156 → 0.200 mm**로 늘었다. 이동한 트랙의 폭은 **0.125 mm**이며, 수정한 구간은 수평·수직·45°로 연결한다. 양쪽 트랙의 평면 길이 차이는 **0.088 mm**다. 프로젝트의 기하 검토 한계 0.127 mm 안에 있으므로 이 구간에 길이 보정용 굴곡을 추가할 필요가 없다. [상면 배선 전후](../review/assets/artwork/card-tps3898/A3-REFCLK-spacing.svg) · [좌표와 네트별 검사](data/a3-low-profile-pcie-routing.json) · [상면 Gerber](../review/assets/artwork/card-tps3898/REVIEW_ONLY_x61_accel-F_Cu-GERBER.png)

## 신호 연결과 귀환 경로

| 경로 | P / N 트랙 중심선 길이 | 선당 관통 비아 |
|---|---:|---:|
| FPGA TX → C1/C2 | 3.760 / 3.760 mm | 2 |
| C1/C2 → Mini Card 접점 25/23 | 13.458 / 13.458 mm | 2 |
| Mini Card 접점 33/31 → FPGA RX | 22.793 / 22.793 mm | 2 |
| Mini Card 접점 13/11 → C3/C4 | 21.032 / 21.120 mm | 2 |
| C3/C4 → U1.Y11/Y12 | 2.901 / 2.901 mm | 0 |

고속 신호는 8층 스택의 F.Cu와 B.Cu만 사용한다. 각 외층의 기준면은 In1.Cu와 In6.Cu다. 저장된 기준면을 다시 읽어 두 층 모두에 구리로 연결된 GND 비아가 16개 신호 비아 각각에서 **0.566–1.874 mm** 안에 있는지 확인했다. 가장 먼 곳은 `FPGA_TX_N`의 (110.200, 107.200) mm 전환이다. 이 지점은 첫 채널 계측에서 전환부 영향을 살펴볼 후보다. 비아와 커넥터 인출창을 제외한 검사 경로에서 신호 중심선 아래 기준면 단절은 발견되지 않았다. REFCLK 상면 비교창의 커버리지는 94.87%에서 94.82%로 바뀌었고, 중심선 공백 비교 결과는 같다. 이 수치들은 PCB 평면 기하다. 완성 임피던스, 비아 지연, REFCLK 지터와 데이터 아이는 소재·압착 단면과 조립 채널을 기준으로 측정한다. [환경 기하 자료](emi-noise-layout.json) · [적층 및 임피던스 조건](card-eight-layer-stack.md)

## X61 WWAN 클럭과 종단

공개 Wistron 06216-1 회로도에서 WWAN 클럭은 U67의 **SRC0+/− → CN10.13/11**로 직접 이어진다. 그 경로에 외장 직렬·션트 종단이 표시되어 있지 않다. U67에 여러 실장 옵션이 있고, 사용자 X61의 FRU와 실제 출력 드라이버는 확인이 필요하다. CN10.7의 CLKREQ#는 R855를 거쳐 `CLKREQ_ROBSON`에 연결된다. U67 도면상 이 이름은 **SRC4의 OE4#**에 대응하므로, CN10.7을 LOW로 만드는 것만으로 SRC0의 전환을 판정할 수 없다. CN10.22의 리셋은 시스템 `PLTRST_NEAR#`이며, A3에서 레벨을 변환한다. [X61 U67, 18쪽](https://www.informaticanapoli.it/download/SCHEMIELETTRICI/IBM-LENOVO/IBM_X61.pdf#page=18) · [X61 CN10·R855, 42쪽](https://www.informaticanapoli.it/download/SCHEMIELETTRICI/IBM-LENOVO/IBM_X61.pdf#page=42)

- **기본 실장**은 R1/R2 49.9 Ω DNP, C3/C4 100 nF 실장이다. R1/R2는 커패시터의 **호스트 쪽**에 있으며, 실장하면 각 레그에 GND로 향하는 DC 귀환을 제공한다. R1.1/R2.1 랜드는 현재 주 배선에 포함되어 열린 가지가 생기지 않는다.
- **FPGA 입력**은 커패시터 뒤에 있으므로 EXTREF 자체 DC bias가 필요하다. 기존 시험 이미지에서 bias와 입력 모드를 확인한다. source-terminated 출력이 확인되면 Hi-Z부터 측정하고, 링잉이나 반사가 크면 내부 100 Ω 차동 종단을 비교한다. 종단을 넣은 뒤 스윙과 공통 모드도 재측정한다. 일반 HCSL에 소스 측 DC 귀환이 필요한 것으로 확인되면 R1/R2 실장 조합을 별도로 검증한다. [Lattice EXTREF 설정, TN-02206 §7](https://www.latticesemi.com/api/document/download?id=50463#page=90) · [Renesas AN879, HCSL/LP-HCSL](https://www.renesas.com/en/document/apn/879-low-power-hcsl-vs-traditional-hcsl?r=118646#page=3)
- **시제품 계측**은 M1 TP4에서 무부하 PERST#를 읽고 X61 메인보드 TP85(+)/TP87(−)에서 저부하 차동 프로브로 100 MHz REFCLK를 확인한다. A3를 꽂은 상태에서는 X61의 같은 REFCLK 지점과 E.1·D.2의 R5.1(호스트 PERST#), U7.5(FPGA PERST#)를 사용한다. 이 두 판의 U7.2는 GND다. C3/C4 양쪽에 접근할 수 있으면 소스와 EXTREF 입력을 각각 확인한다. [M1 계측 순서](manufacturing/x61-cn10-probe.md) U1에서 차동 Vpp 최소 200 mV, 듀티 40–60%, 20–80% 전이시간 200–1000 ps, 각 핀 허용범위 0–(VCCA+0.4 V)를 적용한다. 호스트 지터 및 리셋·열거는 별도 절차로 기록한다. USB-C 시험은 슬롯에서 카드를 뺀 상태에서 실시한다. [ECP5 데이터시트 Table 3.29](https://www.latticesemi.com/api/document/download?id=50461#page=77) · [Mini Card §3.2.4](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=42) · [A3/B1 초기 시험](a3-b1-bring-up.md)

## 제조·검증 자료

KiCad ERC, DRC, 미연결, 회로도 대조가 각각 0건이다. 기존 45°보다 큰 두 선분 회전 0건을 유지했고, 이번 수정은 비정각 세그먼트를 추가하지 않았다. 좌표 허용 오차 0.002 mm로 분류한 기존 비정각 세그먼트 432개는 별도 배선 이력에 남아 있다. 독립 Gerber 재임포트에서 F.Cu의 대상 트랙 3개만 변경됐다. 그 외 Gerber 14개, PTH/NPTH의 **656개 홀·슬롯**, IPC-D-356과 BGA 랜드 배열을 대조했다. 공정 감리용 650개 비아 좌표에서 가장 가까운 다른 넷 동박의 거리도 동일했다. 기본 조립 STEP을 두 보드에서 다시 내보내 형상과 스타일 엔티티 173,993개가 모두 일치하는 것을 확인했다. 실측 Gen1 링크, X61 장착과 공급업체 CAM 확인은 시제품 검증에 남아 있다. [KiCad·CAM·BOM/CPL·STEP 묶음](../review/a3-direct-monitor/A3-TMP303C-TPS3898-ENGINEERING.zip) · [배선 각도 이력](a3-track-angle-review.md)

## 외층 임피던스와 짧은 전환

PCB 공칭 단면 계산은 PCIe/REFCLK 102.2 Ω, USB 92.1 Ω이다. FPGA_TX의 B.Cu 전환에서는 1.293 mm 길이의 두 트랙이 최소 0.493 mm 떨어져 있어 커넥터·비아와 함께 조립 채널에서 확인한다. USB-C는 양 방향 모두 각 활성 핀에서 R44/R45까지 4.075 mm와 관통 비아 1개를 거친다. 양면 분기 위치가 다른 구간은 USB 실물 계측 대상으로 남겼다. [기하와 독립 임피던스 모델](outer-pair-impedance.md) · [제작용 TDR 조건](manufacturing/outer-pair-tdr.md)
