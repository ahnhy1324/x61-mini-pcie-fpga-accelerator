# X61 Mini PCIe FPGA Accelerator

ThinkPad X61의 Mini PCI Express 포트를 사용하는 FPGA 연산·데이터 처리 시험카드와 독립 PCIe 인터페이스 벤치 프로젝트입니다. 현재 작업 범위는 PCB 하드웨어이며 FPGA 소프트웨어는 개발·실행하지 않습니다.

**현재 설계는 가속카드 A3 / 인터페이스 벤치 B1입니다.** 카드는 17장 회로도, 299개 부품과 8개 구리 net-tie, 1,273개 번호 있는 패드를 포함하며 배선 작업이 진행 중입니다. 벤치는 5장 회로도, 53개 부품, 327개 패드이며 [B1 배선 보고서](hardware/pcie_interface_bench/routing-report.json)에서 ERC/DRC/parity 및 미연결 결과를 확인합니다. B1의 배선 완료·DRC 0·미연결 0 판정은 실물 채널·전력·제조 검증과 구분합니다.

**[통합 설계 검토 화면](review/index.html)**, [현재 배선 후보·수정 전후](review/routing.html), [EMI·열·노이즈 화면](review/environment.html), [제작 견적 화면](review/manufacturing.html)에서 회로도, 실제 KiCad 3D, Gerber 재읽기와 기구 조립을 함께 검토합니다. 저장소를 받은 뒤 `review/index.html`을 브라우저로 열면 됩니다. [화면 사용법과 재생성 절차](docs/review-guide.md). 출력의 원본 SHA가 현재 CAD와 다르면 이전 스냅샷입니다. 기본 PCB의 CAM 수치는 [제조 출력 감사](review/data/fabrication.json), 진행 중인 후보 수치는 [별도 배선 기록](docs/data/card-routing-current.json)을 기준으로 읽습니다.

**최신 보관 배선은 [8층 작업 PCB](hardware/x61_accel/x61_accel-working.kicad_pcb) / [KiCad 작업 프로젝트](hardware/x61_accel/x61_accel-working.kicad_pro)입니다.** 2026-09-06 스냅샷에는 5,112 tracks / 651 vias / **실제 미연결 28개**, native DRC 오류0이 있습니다. 21개 DC 전원의 전체 부하 패드, GND340개, 고속·전압 감지 경로를 검사했습니다. AUX 전원 구리 보강, 저항·시험점 6개의 배치 조정, FPGA 초기화와 JTAG·USB 제어 배선 추가 및 최신 선정 부품의 회로도·BOM·PCB 속성 동기화를 반영했습니다. [원본 해시와 미완료 상태](docs/data/card-working-status.json), [해당 PCB의 실제 연결 검사](docs/data/card-working-electrical-audit.json)를 함께 확인합니다. 이전 입력 전원 분석 원본은 [별도 PCB](hardware/x61_accel/x61_accel-input-e887.kicad_pcb)로 보존했습니다. 배선 작업은 계속되며 이 스냅샷은 제작용 완성본이 아닙니다.

기본 `x61_accel.kicad_pcb`와 통합 화면의 카드 제조 출력은 아직 이전 배치본입니다. [기존 6층 배선 화면](review/routing.html)의 미연결150개 후보도 과거 스냅샷이며 위 8층 작업 파일과 구분합니다. 최종 연결, 같은 PCB의 전원 검토 및 [배선 후 직접 시각 검토](docs/routing-review-process.md)를 마친 뒤 기본 파일과 전체 화면을 함께 갱신합니다.

## 현재 구현

- 카드에 외부 시험용 **USB-C 포트와 FT232HQ USB–JTAG 브리지**를 구현했습니다. USB-C는 X61에서 분리한 카드에 사용합니다. CC의 1.5 A 이상 광고와 USB configured 상태가 함께 만족될 때만 USB 경유 FPGA 전원을 허용합니다. 기본 전류·A-to-C·suspend 상태는 브리지 전용입니다.
- 슬롯 우선 역류 차단 전원 선택, 정밀 저전압 감시, IO→core→aux 순서, 1.8 V JTAG 경로 선택·격리, PWR/PG/DONE LED와 측정점을 포함합니다. USB 브리지 설정 EEPROM은 FPGA 소프트웨어와 별개의 제조 설정입니다.
- B1은 Pi 5 호스트, 물리 x16/전기 x1 소켓과 Mini PCIe 소켓을 갖습니다. 하나의 Pi와 50 mm 이하 FFC를 전원이 꺼진 상태에서 옮겨 경로를 선택합니다. 두 고속 경로를 수동 분기하지 않습니다.
- [벤치 기구 M1](docs/bench-mechanical-design.md)은 베이스플레이트, Pi 고정 위치 2곳, Mini 지지대와 높이 조절 PCIe 브래킷을 STEP/DXF·조립 이미지로 제공합니다.

## 프로젝트와 문서

KiCad 9에서 [가속카드 프로젝트](hardware/x61_accel/x61_accel.kicad_pro) 또는 [벤치 프로젝트](hardware/pcie_interface_bench/pcie_interface_bench.kicad_pro)를 엽니다. 바로 읽는 회로도는 [A3 PDF](docs/schematics/x61-accelerator-A3-review.pdf)와 [B1 PDF](docs/schematics/pcie-interface-bench-B1-review.pdf)입니다. [전체 시트 안내](docs/schematic-review.md#첫-페이지와-파일을-읽는-방법)에서 페이지와 원본 파일을 대응합니다.

| 자료 | 내용 |
|---|---|
| [USB-C 하드웨어](docs/usb-c-hardware-design.md) · [전원 선택](docs/card-source-selection.md) | 카드 내 포트·브리지·보호·전류 허가·역류 방지 |
| [정밀 전원 설계](docs/card-power-design.md) · [과열 보호](docs/thermal-environment-design.md) | 감시 임계값, 60°C 차단·50°C 복귀, 기동 순서와 동적 검증 |
| [EMI·노이즈 기하 검사](docs/emi-noise-layout.md) · [전원 기동 시간](docs/power-startup-timing.md) | SW/감지선·기준면·실제 접지 경로 및 cold-boot 확인 조건 |
| [제작 견적](docs/manufacturing-estimate.md) | PCBWay 카드 / JLCPCB 벤치 5·10·20장 가격과 미포함 항목 |
| [B1 배선 설계](docs/bench-routing.md) | 실제 공급업체 적층, 임피던스 계산, 차동·귀환·Kelvin·전압강하 |
| [검토 화면](docs/review-guide.md) · [회로도 검토](docs/schematic-review.md) | 현재 산출물과 회로 읽는 방법 |
| [3D·기구 검토](docs/3d-review.md) · [모델 출처](docs/library-sources.md) | 제조사/동일 패키지 모델 및 추가 IC 모델 확보 상태 |
| [Gerber·아트워크 검토](docs/artwork-review.md) | CAM 재읽기, 원본 대응과 제조 검증 범위 |
| [배선 방식과 직접 검토](docs/routing-review-process.md) | 스크립트·자동배선 적용 범위, 1차 배선 후 층별 시각 검토와 수정 기록 |
| [호스트 검증](docs/host-validation.md) · [검증 계획](docs/verification.md) | X61 추정 WWAN 슬롯·BIOS·64비트 Linux와 실물 시험 |
| [카드 BOM](hardware/x61_accel/bom-a2.csv) · [벤치 BOM](hardware/pcie_interface_bench/bom.csv) | 현재 검토용 부품 목록; 카드 파일명의 `a2`는 기존 경로 유지 |
| [검증 기록](docs/validation-results.md) · [자료 목록](docs/sources.md) | 검사 이력과 출처; 각 항목의 리비전·원본 hash 확인 |

[A1 설계 결정](docs/a1-design-review.md), [A2 PCB 설계](docs/a2-pcb-design.md), A2/B0.1 PDF는 과거 설계 이력입니다. 현재 A3/B1 부품 수·배선 상태나 USB 구현 여부를 그 기록에서 읽지 않습니다. 기존 [FPGA 초안](fpga/README.md)은 보존 자료이며 이번 하드웨어 작업의 완료 항목이 아닙니다.

## 검증과 남은 범위

현재 카드 작업 파일은 [8층 맞춤 요청 단면](docs/card-eight-layer-stack.md), 벤치는 [JLC04161H-3313, 4층 nominal 1.6 mm](hardware/pcie_interface_bench/jlc-primary-sources/README.md)을 사용합니다. 카드 외층 임피던스 계산의 출발점인 기존 JLC 6층 기록은 제조사 승인값이 아닙니다. 실제 압착 단면·동박·완성 접점 두께와 공정별 임피던스는 제조사 확인 대상이며, 과거 PCBWay 6층 가격을 현재 8층 견적으로 사용하지 않습니다. [견적·전체 부품비 예산](docs/manufacturing-estimate.md).

카드 배선 완료 및 최종 DRC/CAM 갱신, X61 슬롯 실측, FFC/커넥터 채널, 기구 공차 및 전력·열·기동 파형 시험이 남습니다. 추가 IC 모델은 두 종류의 유통사 패키지 STEP와 네 종류의 공식 도면 기반 STEP로 채웠고, 실제 패드·방향 검증을 기록했습니다. Hirose J3 USB-C, TE JM1, Samtec JC1의 실제 제조사 모델과 U1의 동일 패키지 라이브러리 모델은 확보되어 있습니다. [추가 IC 모델 상태](docs/card-model-sources.md).

PowerShell에서 `./scripts/validate.ps1`과 `./scripts/validate_interface_bench.ps1`을 실행합니다. 보고서와 원본 hash를 함께 확인하며 정상 종료를 제조 승인으로 사용하지 않습니다. 검토 산출물 재생성은 [검토 화면 안내](docs/review-guide.md#재생성)를 따릅니다. `build/`는 Git에 포함하지 않습니다.

원본 작업의 배포 라이선스는 아직 정하지 않았습니다. 포함된 심볼·모델의 출처와 권리 고지는 [THIRD_PARTY.md](THIRD_PARTY.md)를 확인합니다.
