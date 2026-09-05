# Mini PCIe 인터페이스 초안

현재 J1은 KiCad `Connector:Bus_PCI_Express_Mini` 심볼을 사용합니다. 설치 라이브러리의 `BUS_PCI_Express_Mini*`는 소켓이므로 A1에서 규격 도면 기반 전용 `x61:Mini_PCIe_Full_CardEdge_A1` footprint를 만들고 연결했습니다. [기구 검토](a1-design-review.md)를 참고합니다.

아래 번호는 심볼 및 규격 Rev1.2 Table 3-6[S13]의 핀 이름을 대조한 설계 입력입니다. 실물 소켓/장착 방향 확인 전 제조용 매핑으로 승인하지 않습니다. PET/PER는 호스트 기준 이름입니다.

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

A2에는 FPGA 연결, TX coupling, clock AC coupling과 기본 DNP 종단 선택지, reset supervisor 및 PERST level 변환이 구현되었습니다. CLKREQ#는 시험용 상시 요청 strap입니다. [A2 상세](a2-pcb-design.md)를 참조합니다. 전체 PCB 배선과 동적 전원 관리는 아직 완료하지 않았습니다.

## 검토 순서

1. 삽입 방향과 홀수/짝수 면을 실제 소켓·카드 도면으로 확인.
2. HOST_TX는 FPGA RX, HOST_RX는 FPGA TX로 종단간 추적.
3. pair +/- 극성과 ball 번호를 독립적으로 검토.
4. 전원/접지 모든 접점과 금도금 형상을 확인.
5. FPGA bank 전압, clock 입력 규격, PERST/CLKREQ의 전원 차단 상태 검토.

52핀 검토표는 `hardware/x61_accel/pin-map.csv`에 있습니다. 원본 검토표의 MP 행은 KiCad 소켓 심볼의 기계 핀이며 52개 전기접점에 포함되지 않습니다. A2 카드 심볼에서는 MP를 제거했습니다. PCB의 2개 NPTH는 번호 없는 기계 홀입니다. J1의 전기적 핀 타입은 카드가 바라보는 호스트 구동 방향으로 정정했습니다.
