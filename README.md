# X61 Mini PCIe FPGA Accelerator

ThinkPad X61의 Mini PCI Express 포트를 이용하는 FPGA 연산·데이터 처리 시험카드 개발 프로젝트입니다.

**상태: Rev A0 설계 준비 / 제작 불가.** KiCad 프로젝트, 커넥터 인터페이스 초안, PCB 배치 검토 틀과 설계문서를 작성했습니다. FPGA·전원회로·배선·펌웨어는 아직 구현하지 않았으며 X61 실기기 호환성도 미검증입니다.

## 시작

KiCad 9에서 `hardware/x61_accel/x61_accel.kicad_pro`를 엽니다.

- [설계문서](docs/design.md): 요구사항, FPGA 후보, 전원·클록·PCB 설계 방향
- [호스트 검증](docs/host-validation.md): X61 슬롯, BIOS, 전원, 기구 확인 절차
- [인터페이스](docs/interface.md): 핀 매핑과 신호 방향
- [FPGA/소프트웨어](docs/fpga-software.md): 시험 기능과 레지스터 계약 초안
- [검증 계획](docs/verification.md): 단계별 통과 조건
- [자료 목록](docs/sources.md): 출처, 확인 수준, 미확인 사항
- [작업 목록](docs/roadmap.md): 다음 설계 단계
- [환경 확인](docs/environment.md): GitHub와 KiCad 접근 결과
- [KiCad 범위](hardware/x61_accel/README.md): 현재 파일에 구현된 내용

## 개발 기준

목표는 PCIe Gen1 x1 링크에서 레지스터 접근, 내부 RAM 루프백, 정수 연산을 검증하는 것입니다. 초기 FPGA 후보는 SERDES가 있는 Lattice LFE5UM-25/45이며 최종 부품번호는 미정입니다. 호스트 데이터 전송시간을 포함해 CPU 대비 성능을 측정합니다.

문서의 `확인`은 직접 열람 또는 도구 실행 결과, `가정`은 검증 전 설계 기준, `미정`은 후속 결정 항목입니다. 설계 수치는 별도 언급이 없으면 프로젝트 목표이며 제조사 보증값이 아닙니다.

## 로컬 검증

PowerShell에서 `./scripts/validate.ps1`을 실행하면 KiCad CLI로 SVG, 넷리스트, ERC/DRC 보고서를 `build/`에 생성합니다. 보고서는 초기 설계의 미완성 항목을 포함하며 제작 승인으로 사용하지 않습니다. `build/`는 Git에 포함하지 않습니다.

원본 작업의 배포 라이선스는 아직 정하지 않았습니다. 내장된 KiCad 심볼의 출처와 라이선스는 [THIRD_PARTY.md](THIRD_PARTY.md)를 참고합니다.
