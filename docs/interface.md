# Mini PCIe 인터페이스 초안

현재 J1은 KiCad `Connector:Bus_PCI_Express_Mini` 심볼을 사용합니다. **소켓 footprint를 카드의 금도금 접점으로 사용하면 안 됩니다.** 설치 라이브러리의 `BUS_PCI_Express_Mini*` footprint는 소켓 형상임을 확인했으므로 J1 footprint를 비워 두었습니다.

아래 번호는 심볼 및 공개 카드 자료[S8]의 핀 이름을 교차 확인한 설계 입력입니다. 규격 원문과 실물 접점 면/번호를 검증하기 전 제조용 매핑으로 승인하지 않습니다. PET/PER는 호스트 기준 이름입니다.

| 핀 | 표준 신호 | 이 프로젝트의 net | 카드에서의 방향 |
|---|---|---|---|
| 31 / 33 | PETn0 / PETp0 | HOST_TX_N / HOST_TX_P | 입력, FPGA RX로 |
| 23 / 25 | PERn0 / PERp0 | HOST_RX_N / HOST_RX_P | 출력, FPGA TX에서 |
| 11 / 13 | REFCLK- / REFCLK+ | REFCLK_N / REFCLK_P | 입력 |
| 22 | PERST# | PERST_N | 입력 |
| 7 | CLKREQ# | CLKREQ_N | open-drain 출력 검토 |
| 2,24,39,41,52 | 3.3V | SLOT_3V3 | 전원 입력 |
| 4,9,15,18,21,26,27,29,34,35,37,40,43,50 | GND | GND | 접지 |

1 WAKE#, 6/28/48 1.5V, 20 W_DISABLE#, 30/32 SMBus, 36/38 USB, SIM/UIM, LED, reserved 핀은 이 초안에서 NC입니다. NC는 카드에서 사용하지 않겠다는 의미이며, 호스트 핀에 신호가 없다는 뜻은 아닙니다. 향후 WAKE/전력관리 추가 시 재검토합니다.

회로도에는 J1에서 신호별 net label까지만 존재합니다. FPGA 쪽 연결, TX coupling, 클록 conditioning, reset supervisor, open-drain 회로는 아직 없습니다. 따라서 연결명이 존재해도 전기적으로 완성된 인터페이스가 아닙니다.

## 검토 순서

1. 삽입 방향과 홀수/짝수 면을 실제 소켓·카드 도면으로 확인.
2. HOST_TX는 FPGA RX, HOST_RX는 FPGA TX로 종단간 추적.
3. pair +/- 극성과 ball 번호를 독립적으로 검토.
4. 전원/접지 모든 접점과 금도금 형상을 확인.
5. FPGA bank 전압, clock 입력 규격, PERST/CLKREQ의 전원 차단 상태 검토.

정식 52핀 검토표는 생성 스크립트가 만든 `hardware/x61_accel/pin-map.csv`에 있습니다.
