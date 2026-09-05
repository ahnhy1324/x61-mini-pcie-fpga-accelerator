# 개발환경 확인

2026-09-05, Windows/PowerShell에서 확인했습니다.

| 항목 | 결과 |
|---|---|
| Git | 사용 가능 |
| GitHub CLI | 사용 가능, ahnhy1324 계정 인증 확인 |
| GitHub 읽기 | API user 조회 성공 |
| KiCad | 9.0.7 |
| KiCad CLI | `C:\Program Files\KiCad\9.0\bin\kicad-cli.exe` |
| KiCad Python/pcbnew | 설치된 Python에서 pcbnew import 및 버전 조회 성공 |
| 작업 위치 | `E:\KICAD\x61-mini-pcie-fpga-accelerator` |
| X61 실기기 접근 | 확인되지 않음 |
| FPGA toolchain | build/venv에 Amaranth 0.5.8 및 YoWASP Yosys 0.68 설치, 로직 시뮬레이션/합성 성공 |
| Lattice Diamond / PCIe IP license / JTAG | 확보 여부 미확인, PATH/통상 설치 경로에서 Diamond 발견 못함 |

원격 생성/업로드 결과와 CAD 검증 수치는 `validation-results.md`에 기록합니다. 인증 토큰은 파일에 기록하지 않습니다.
