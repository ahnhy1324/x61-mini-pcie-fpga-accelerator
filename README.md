# X61 Mini PCIe FPGA Accelerator

ThinkPad X61의 Mini PCI Express 포트를 이용하는 FPGA 연산·데이터 처리 시험카드 개발 프로젝트입니다.

**[통합 설계 검토 화면](review/index.html)** — 회로도 14장, 실제 KiCad 3D 렌더, Gerber 재읽기·층별 아트워크와 미완료 항목을 함께 확인합니다. 저장소를 로컬에 받은 뒤 `review/index.html`을 브라우저에서 열면 서버 없이 사용할 수 있습니다. [화면 사용법·파일 구성·재생성 절차](docs/review-guide.md).

[![통합 검토 화면](review/overview.png)](review/index.html)

**상태: Rev A2 PCB 회로·배치 및 초기 배선 / 제작 전.** 일반 X61, WWAN 추정 슬롯, 64비트 Linux를 대상으로 합니다. 9장 회로도, FPGA 전체 381볼 및 전원·플래시·JTAG를 포함한 153개 부품을 배치했습니다. ERC 0, 현재 copper/배치 DRC 0, 회로도–PCB parity 0이며 **미배선 연결은 456건**입니다. 현재 작업 범위는 PCB이며 FPGA 소프트웨어 개발은 중단했습니다.

## 추가 테스트 벤치

[독립 PCIe 벤치 B0.1](docs/interface-bench.md)는 새로 선정한 Pi 5 호스트와 물리 x16/전기 x1 + Mini PCIe 소켓을 사용하는 설계입니다. [별도 KiCad 프로젝트](hardware/pcie_interface_bench/pcie_interface_bench.kicad_pro)에 5장 회로도와 53개 부품을 배치했습니다. 현재 미배선 124건이며 제작 전입니다.

가속카드에는 실제 앞뒤 실크로 부품 번호 94개와 기능 표기 22개를 추가했습니다. 밀집한 나머지 59개 부품 번호는 조립도에서 확인합니다.

[회로도 재검토](docs/schematic-review.md)에서 주요 회로를 연속된 배선으로 다시 그리고 전기적 오류도 수정했습니다. 가속카드 전원은 IO→core→aux 순서이며 REFCLK의 R1/R2 종단 저항은 기본 DNP입니다. 벤치 DET_WAKE는 호스트 5V의 3.6kΩ/6.8kΩ 분압기를 사용합니다. PG 출력만으로 완전한 brownout 보호를 보장하지는 않습니다.

## 시작

KiCad 9에서 `hardware/x61_accel/x61_accel.kicad_pro`를 엽니다.

바로 읽는 회로도: [가속카드 A2 PDF](docs/schematics/x61-accelerator-A2-review.pdf) · [벤치 B0.1 PDF](docs/schematics/pcie-interface-bench-B0.1-review.pdf).

가속카드 1페이지의 8개 상자는 **2–9페이지에 있는 실제 하위 회로도 안내**입니다. 상자 안에 페이지 번호와 기능을 넣었습니다. 벤치도 1페이지 안내 뒤에 2페이지 Mini PCIe, 3페이지 일반 PCIe, 4페이지 NC, 5페이지 전원 회로가 있습니다. [페이지·파일 안내](docs/schematic-review.md#첫-페이지와-파일을-읽는-방법)에서 전체 구성을 확인합니다.

- [설계문서](docs/design.md): 요구사항, FPGA 후보, 전원·클록·PCB 설계 방향
- [디버깅·USB-C 외부 시험](docs/debug-and-usbc.md): LED, NC 목록, 시험 절차 및 카드 내 USB-C 추가 검토
- [A2 PCB 설계](docs/a2-pcb-design.md): 구현한 회로, 부품 선정, 전원 계산, 배치와 남은 배선
- [회로도 재검토](docs/schematic-review.md): 가독성 수정, 전원 순서·REFCLK·DET_WAKE 정정과 검증 한계
- [A2 검토 BOM](hardware/x61_accel/bom-a2.csv): 153개 부품과 풋프린트, 발주 전 검토용
- [호스트 검증](docs/host-validation.md): X61 슬롯, BIOS, 전원, 기구 확인 절차
- [인터페이스](docs/interface.md): 핀 매핑과 신호 방향
- [FPGA/소프트웨어](docs/fpga-software.md): 시험 기능과 레지스터 계약 초안
- [검증 계획](docs/verification.md): 단계별 통과 조건
- [자료 목록](docs/sources.md): 출처, 확인 수준, 미확인 사항
- [작업 목록](docs/roadmap.md): 다음 설계 단계
- [환경 확인](docs/environment.md): GitHub와 KiCad 접근 결과
- [KiCad 범위](hardware/x61_accel/README.md): 현재 파일에 구현된 내용
- [A1 설계 결정](docs/a1-design-review.md): 카드 기구, FPGA 후보, 전압 범위 검토
- [FPGA 구현](fpga/README.md): BAR backend 계약, 시뮬레이션·합성 실행
- [현재 검증 결과](docs/validation-results.md): CAD와 FPGA 검증 수치 및 한계
- [3D 모델 검토](docs/3d-review.md): 제조사·패키지 대응 모델의 출처와 조립 검증 범위
- [CAD 라이브러리 조사](docs/library-sources.md): Mouser·DigiKey 확인과 FPGA 3D 패키지 대응 근거
- [Gerber·아트워크 검토](docs/artwork-review.md): 실제 CAM 재읽기, 외곽·드릴 대조와 제조 미확정 항목

## 개발 기준

목표는 PCIe Gen1 x1 링크에서 레지스터 접근, 내부 RAM 루프백, CRC32 연산을 검증하는 것입니다. 상세 검토 후보는 `LFE5UM-25F-8BG381C`이며 IP/전력/구매 검토 후 고정합니다. 호스트 데이터 전송시간을 포함해 CPU 대비 성능을 측정합니다.

문서의 `확인`은 직접 열람 또는 도구 실행 결과, `가정`은 검증 전 설계 기준, `미정`은 후속 결정 항목입니다. 설계 수치는 별도 언급이 없으면 프로젝트 목표이며 제조사 보증값이 아닙니다.

## 로컬 검증

PowerShell에서 `./scripts/validate.ps1`을 실행하면 KiCad CLI로 SVG, 넷리스트, ERC/DRC/parity 보고서, 카드 치수 및 772개 pad 연결 검사를 실행합니다. FPGA 소프트웨어는 이 검사에서 실행하지 않습니다. 보고서는 제작 승인으로 사용하지 않습니다. `build/`는 Git에 포함하지 않습니다. 기존 FPGA 검증 경로는 보존하며 PCB 변경에는 해당 CI가 실행되지 않도록 범위를 제한했습니다.

원본 작업의 배포 라이선스는 아직 정하지 않았습니다. 내장된 KiCad 심볼의 출처와 라이선스는 [THIRD_PARTY.md](THIRD_PARTY.md)를 참고합니다.
