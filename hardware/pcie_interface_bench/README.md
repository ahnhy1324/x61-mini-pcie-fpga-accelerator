# PCIe Interface Bench — B1.2

별도 호스트 기능을 가진 시험 벤치의 **DUT 캐리어 PCB 초안**이다. Raspberry Pi 5와 64비트 Linux를 기준 호스트 모듈로 선정했다. Pi 5, 전원장치와 이 캐리어를 함께 구성해야 독립 시험 벤치가 된다. CPU/Root Complex를 이 PCB에 새로 구현한 것은 아니다.

`pcie_interface_bench.kicad_pro`를 KiCad 9에서 연다. 회로도 5장, 부품 67개, 번호가 있는 패드 369개, 4층 nominal 1.6mm, 외곽 150×108mm다. **실제 배선 세그먼트 2,072개, 비아 135개, 미배선 0건이다.** 전체 심각도 DRC 0, 회로도–PCB parity 0과 독립 연결·전원 계산 검사를 통과했다. 제조사 계산으로 100Ω/90Ω 배선 치수를 정했으며, 최종 제조·실물 신호 품질 검증은 남아 있다. [배선 설계와 검증](../../docs/bench-routing.md)을 참고한다.

[제작·조립 검토 ZIP](../../review/b1-cam-assembly-rfq.zip)에서 Gerber·Drill, IPC-D-356, 구매 BOM과 실장 좌표, KiCad 검사 원본 및 캐리어 STEP을 확인한다. [가공 및 조립 명세](../../docs/manufacturing/b1-review-package.md)

| 연결 | 용도 |
|---|---|
| JH1 | Pi 5 → Mini PCIe 전용 16핀 FFC 입력 |
| JH2 | Pi 5 → 일반 PCIe 전용 16핀 FFC 입력 |
| JM1 | TE 2041262-1 Full-Mini 소켓 |
| JC1 | Samtec PCIE-164-02-F-D-TH, 물리 x16 / 전기 x1 |
| JP1 | Mini 시험 전원: 1 GND / 2 3.3V / 3 1.5V |
| JP2 | 일반 PCIe 시험 전원: 1 GND / 2 3.3V / 3 12V / 4 3.3Vaux |
| JU1 | 선택적 USB 호스트: 1 NC / 2 D− / 3 D+ / 4 GND |
| H1/H2 | Full-Mini Ø2.70 mm 고정홀, 벤치 체결 M2, 지지면 PCB 위 4.35 mm 목표 |
| H3–H6 | 베이스플레이트 M3 고정점 |

두 소켓의 고속 신호는 서로 분리돼 있다. **호스트와 모든 DUT 전원을 끈 뒤 하나의 FFC를 JH1 또는 JH2로 옮긴다.** 두 DUT 동시 시험, hot-plug, 자동 slot power 제어는 구현하지 않았다. Pi 5의 FFC 5V 접점은 DET_WAKE 검출 분압기 위쪽 R2/R4=3.6kΩ에만 연결한다. 아래쪽 R14/R15=6.8kΩ은 GND이며 네 저항은 모두 1%다. Pi 5는 별도 USB-C 전원장치로 구동하고, DUT 전원은 전류 제한형 외부 전원장치를 쓴다. U1/U2의 오픈드레인 출력과 독립 풀업이 DUT WAKE#를 Pi 감지선에서 분리한다. U3/U4는 Pi의 PWR_EN과 RST_B로 슬롯 PERST#를 제어하며 TP2/TP5에서 출력 신호를 확인한다. [WAKE# 및 PERST# 회로와 시험](../../docs/interface-bench.md#wake-격리와-측정)

자세한 [구성·전원](../../docs/interface-bench.md), [A3·B1 초기 검증과 측정점](../../docs/a3-b1-bring-up.md), [베이스와 조립 STEP](../../docs/bench-mechanical-design.md)을 참고한다. `bom.csv`는 캐리어의 검토용 BOM이며 Pi 5, PSU, 케이블, 스페이서와 카드 지지대는 별도 조립품이다. R7–R11은 10mΩ 1% Vishay WSLP1206R0100FEA이며 별도 Kelvin 배선으로 측정한다. 최종 고속 케이블·커넥터 연결부 및 제조 공정 검증은 남아 있다.

저장소 루트에서 `./scripts/validate_interface_bench.ps1`을 실행한다. 기존 `build_interface_bench.py`는 B0.1/B1을 덮어쓰지 않도록 중단한다. B1.2의 회로도와 PCB는 KiCad에서 편집한다. 이전 판본 생성 스크립트는 이력 재현용이다. `check_interface_bench.py` 결과는 `routing-report.json`에 저장한다. FPGA 소프트웨어를 수정·실행하지 않는다.
