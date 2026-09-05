# PCIe Interface Bench — B0.1

별도 호스트 기능을 가진 시험 벤치의 **DUT 캐리어 PCB 초안**이다. Raspberry Pi 5와 64비트 Linux를 기준 호스트 모듈로 선정했다. Pi 5, 전원장치와 이 캐리어를 함께 구성해야 독립 시험 벤치가 된다. CPU/Root Complex를 이 PCB에 새로 구현한 것은 아니다.

`pcie_interface_bench.kicad_pro`를 KiCad 9에서 연다. 회로도 5장, 부품 53개, 비교한 numbered pad 327개, 4층 nominal 1.6mm, 외곽 150×108mm다. **배선 0개, 미배선 124건이며 제작용이 아니다.** 현재 ERC 0, 배치 DRC 0, 회로도–PCB parity 0이다.

| 연결 | 용도 |
|---|---|
| JH1 | Pi 5 → Mini PCIe 전용 16핀 FFC 입력 |
| JH2 | Pi 5 → 일반 PCIe 전용 16핀 FFC 입력 |
| JM1 | TE 2041262-1 Full-Mini 소켓 |
| JC1 | Samtec PCIE-164-02-F-D-TH, 물리 x16 / 전기 x1 |
| JP1 | Mini 시험 전원: 1 GND / 2 3.3V / 3 1.5V |
| JP2 | 일반 PCIe 시험 전원: 1 GND / 2 3.3V / 3 12V / 4 3.3Vaux |
| JU1 | 선택적 USB 호스트: 1 NC / 2 D− / 3 D+ / 4 GND |
| H1/H2 | Full-Mini 고정점, M2.5, 지지면 PCB 위 4.35mm 목표 |
| H3–H6 | 베이스플레이트 M3 고정점 |

두 소켓의 고속 신호는 서로 분리돼 있다. **호스트와 모든 DUT 전원을 끈 뒤 하나의 FFC를 JH1 또는 JH2로 옮긴다.** 두 DUT 동시 시험, hot-plug, 자동 slot power 제어는 구현하지 않았다. Pi 5의 FFC 5V 접점은 DET_WAKE 검출 분압기 위쪽 R2/R4=3.6kΩ에만 연결한다. 아래쪽 R14/R15=6.8kΩ은 GND이며 네 저항은 모두 1%다. Pi 5는 별도 USB-C 전원장치로 구동하고, DUT 전원은 전류 제한형 외부 전원장치를 쓴다. 호스트 5V와 DUT rail을 연결하지 않는다.

자세한 [구성·전원·시험 절차](../../docs/interface-bench.md)와 [제조사 풋프린트·핀 매핑 연구](../../docs/interface-bench-research.md)를 참고한다. `bom.csv`는 캐리어의 검토용 BOM이며 Pi 5, PSU, 케이블, 스페이서와 카드 지지대는 별도 조립품이다. 고속 케이블 및 PCB stackup 검증도 남아 있다.

저장소 루트에서 `./scripts/validate_interface_bench.ps1`을 실행한다. 기존 `build_interface_bench.py`는 B0.1을 덮어쓰지 않도록 중단한다. 현재 회로도 배치 갱신 도구는 hash로 수동 CAD 변경을 보호하는 `redraw_bench_schematic.py`다. 수동 배선 후에는 생성기를 무조건 재실행하지 않는다. FPGA 소프트웨어를 수정·실행하지 않는다.
