# B1.10 소켓별 조립과 초도 점검

Raspberry Pi 5 한 대의 FFC를 한 번에 소켓 하나에 연결한다. JH1은 JM1 Mini, JH2는 JC1 일반 PCIe에 대응한다. DUT 전력은 별도 전류 제한 전원으로 JP1 또는 JP2에 공급한다. Pi의 USB-C와 DUT 전원이 모두 차단되고, 커넥터에서 잔류 전압이 내려간 뒤 FFC와 카드를 옮긴다. 물리 x16인 JC1은 lane 0이 연결된 전기 x1 소켓이다. [Raspberry Pi 5 FFC 사양](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf)

| 조립 및 목적 | 실장 변경 | 전원과 첫 계측 |
| --- | --- | --- |
| 기본 B1.10 · 일반 Mini 기준 DUT | R30 18 kΩ 실장, R32 미실장 | JP1.2에 3.3 V, JP1.3에 1.5 V. TP9·TP11로 두 레일과 TP2의 리셋 해제를 확인한다. |
| `MINI-3V3` · A3와 확인된 3.3 V 전용 DUT | R30 미실장, R32 10 kΩ 실장 | JP1.2에 3.3 V. TP11에서 1.5 V 레일이 공급되지 않는 상태를 확인하고 TP2에서 해제를 본다. |
| 기본 B1.10 · 일반 PCIe AUX 없이 시험 | R35·R46 실장, R33·R47 미실장 | JP2.2에 3.3 V, JP2.3에 12 V, JG1.1에 공급원 정상 신호. TP13·TP15·TP5를 기록한다. |
| `CEM-AUX` · 3.3 Vaux가 필요한 일반 PCIe DUT | R35·R46 미실장, R33 47.5 kΩ·R47 1 kΩ 실장 | 기본 전원에 더해 JP2.4에 3.3 Vaux. TP17·TP5와 실제 JC1 A11을 기록한다. |

두 조립본 ZIP에는 회로도·PCB·BOM·CPL·조립 STEP, 검증과 선택값별 페이스트를 넣었다. 옵션 저항 실장에 필요한 상면 페이스트 개구를 KiCad PCB의 해당 패드에 지정했다. 전기 접속과 외층·내층 동박, 마스크, 실크, 외곽 및 드릴은 동일 기판의 자료를 사용한다. 기본형은 B1.10-CEM-ENGINEERING 패키지에서 확인한다.

두 조립본 모두 ERC·DRC·미연결·회로도 대조가 각각 0건이다. 넷 191개와 호스트·전원 감시·리셋의 접점 51곳을 대조했고, 실장 좌표는 각각 123개다. 상면 페이스트 개구는 MINI-3V3에서 두 개, CEM-AUX에서 네 개씩 빼고 새 실장점에 같은 수를 추가했다. 나머지 Gerber와 PTH·NPTH 드릴 12개의 형상도 대조했다. STEP에서 두 옵션의 저항 교체와 나머지 부품의 위치를 확인했다. R32·R33·R47은 모두 상면에 있다. KiCad X/Y 좌표는 각각 **(109.45, 150.05)**, **(206.70, 147.55)**, **(192.50, 68.60) mm**다.

## 소켓과 DUT 확인 순서

1. Pi 전원과 외부 전원을 각각 입력하는 상태에서 카드 없이 JP1 또는 JP2의 레일과 반대쪽 소켓의 전압, PERST#·DET_WAKE를 먼저 본다. 두 소켓 모두 GND를 공유하므로 비활성 슬롯의 공급 단자와 DUT를 분리한다. JG1.1은 사용 중인 CEM 공급 레일의 정상 상태를 대표해야 한다.
2. Mini에서 TP1 PWR_EN과 U3.1에 들어오는 Pi RST_B, TP2의 JM1.22를 함께 측정한다. CEM은 TP4와 U4.1의 Pi RST_B, TP5 및 P2의 실제 JC1.A11을 함께 본다. CEM AUX 조립에서는 12 V와 주 3.3 V가 정상일 때 **AUX 없음 → AUX 정상 → AUX 하강**을 시험한다. 기본 Mini 조립에서는 1.5 V를 빼고 재인가해 TP2가 억제·복귀하는지 확인한다. 3.3 V 전용 조립은 1.5 V를 분리한 채 TP2의 해제와 PCIe 열거를 확인한다.
3. REFCLK와 PERST#를 같은 시간축에 저장한다. Mini는 전원 정상 후 1 ms, CEM은 100 ms를 적용하며 두 경우 모두 REFCLK 안정 후 100 µs를 측정한다. 호스트가 REFCLK를 늦게 내는 경우도 기록한다. CEM의 국부 전원 손실 시험은 전원 공급원 경보 시험과 함께 실시한다. [CEM 규격 목록](https://pcisig.com/specification-overview/pci-express-cem)
4. 전류 제한과 커넥터 부하 전압을 확인한 뒤 x1 협상이 가능한 저전력 기준 DUT를 먼저 장착한다. 카드 모델·실장 옵션, `lspci -nn`, `lspci -vv -s <BDF>`, 속도·폭, 커널 오류와 콜드 부팅·웜 재시작 횟수를 기록한다. A3 개발용 FPGA 이미지는 별도 입력이다.

Pi 5 기준 시험은 DUT 전원 선행, microSD 부팅, Gen1부터 시작한다. 호스트 RST_B 지연은 CEM 500 ms, Mini 100 ms를 첫 비교값으로 둔다. 소켓 PERST#와 동시에 기록해 Pi의 첫 링크 확인 구간에 DUT가 해제되는지 확인한다. 설정, 파형 분석기와 배선 검증은 기본형 B1.10 패키지에 있다. [Pi 5 기준 시험 절차](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/b1-perst-release.md#pi-5의-첫-링크-탐색)

공정과 조립 파일은 검토판 데이터다. 실제 Pi 5, 케이블, 각 시험 카드와의 전원·리셋·열거는 초도품에서 검증한다.
