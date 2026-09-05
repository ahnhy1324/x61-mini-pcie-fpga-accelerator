# 검증 및 완료 기준

다음 수량과 시간은 프로젝트 시험 목표입니다. 현재 통과했다는 의미가 아닙니다.

| Gate | 시험 | 통과 조건 | 상태 |
|---|---|---|---|
| G0 | 개발환경 | GitHub 원격 생성/업로드, KiCad 파일 파싱 | 환경 결과 참조 |
| G1 | 호스트 | 정확한 슬롯/전력/기구 확인 및 테스트 endpoint 열거 | 미실행 |
| G2 | FPGA 도구 | 선택 부품용 endpoint 예제 bitstream 및 타이밍 보고서 | 미실행 |
| G3 | 전체 회로 | 핀/전원/clock 검토, 미해결 ERC 0 | 미완성 |
| G4 | PCB | 제조 stackup 확정, 미연결 0, 미해결 DRC 0, DFM 확인 | 미완성 |
| G5 | 전원 투입 | rail 허용범위, 순서, 과도응답, 역급전 없음 | 미실행 |
| G6 | PCIe | cold boot 20회, warm reboot 20회 정상 열거 | 미실행 |
| G7 | 기능 | 고정/랜덤 패턴 10,000회 오류 0 | 미실행 |
| G8 | 열·안정성 | 최악 시험부하 1시간, rail/온도 규격 내, 오류 0 | 미실행 |

## 파일 검증 해석

CLI SVG/넷리스트 생성은 파일을 KiCad가 읽는다는 증거입니다. ERC/DRC는 **반드시** 결과를 읽고 분류합니다. A1에서는 J1 footprint와 association을 추가했지만 FPGA/전원회로가 없고 전원·접지 접점도 배선되지 않았습니다. ERC 15건과 미배선 17건을 무시 규칙으로 숨기지 않습니다. 커넥터 외에 회로가 없으면 DRC 오류 수가 적어도 설계 품질을 증명하지 못합니다. FPGA backend의 시뮬레이션/합성 통과는 endpoint 예제 빌드(G2) 또는 실기기 G7을 대체하지 않습니다.

## 제작 전 검토

- 커넥터 면·번호·키·고정홀을 실제 카드/소켓 도면과 대조.
- FPGA 모든 power/ground ball, unused channel, configuration strap 확인.
- 전원 시퀀스, CLKREQ/PERST 전압, config 완료시점, SSC/clock 규격 확인.
- PCIe TX/RX 방향, 극성, AC coupling과 연속 기준면 검토.
- 조립업체 BGA 공정, 접점 도금, bevel, board 두께 및 stackup 검토.

## 실기기 시험 기록

날짜, 보드 revision, Git commit, bitstream hash, FPGA MPN, BIOS/OS/커널, 슬롯, 전원 조건, 장비 모델, 파형/로그 경로, 결과를 함께 저장합니다. 예상 밖 전류·전압·온도 또는 링크 오류가 발생하면 해당 단계에서 원인을 확인한 뒤 진행합니다.
