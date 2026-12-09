# 검증 및 완료 기준

다음 수량과 시간은 프로젝트 시험 목표입니다. 현재 통과했다는 의미가 아닙니다.

| Gate | 시험 | 통과 조건 | 상태 |
|---|---|---|---|
| G0 | 개발환경 | GitHub 원격과 KiCad 프로젝트 재검사 | 확인 |
| G1 | 호스트 | 정확한 슬롯/전력/기구 확인 및 테스트 endpoint 열거 | 미실행 |
| G2 | FPGA 도구 | 선택 부품용 endpoint 예제 bitstream 및 타이밍 보고서 | FPGA 소프트웨어 작업 범위 제외 |
| G3 | 전체 회로 | 핀·전원·클럭 검토와 ERC, 넷리스트 대조 | A3·B1 ERC 및 회로도–PCB 불일치 0. 실제 전원·REFCLK 파형 미측정 |
| G4 | PCB | 제조 stackup 확정, 미연결 0, 미해결 DRC 0, DFM 확인 | A3·B1 미연결·DRC 각 0, A3 CAM 재임포트 일치. 공급사 승인 및 실물 맞춤 미실행 |
| G5 | 전원 투입 | rail 허용범위, 순서, 과도응답, 역급전 없음 | 미실행 |
| G6 | PCIe | cold boot 20회, warm reboot 20회 정상 열거 및 계측 시한 충족 | 실측 미실행. [파형 입력과 판정](a3-b1-bring-up.md#시간-기록과-판정) |
| G7 | 기능 | 고정/랜덤 패턴 10,000회 오류 0 | FPGA 소프트웨어 작업 범위 제외 |
| G8 | 열·안정성 | 최악 시험부하 1시간, rail/온도 규격 내, 오류 0 | 미실행 |

## 파일 검증 해석

저상형 A3와 B1.2의 PDF·넷리스트는 KiCad 회로도와 대조합니다. CAM·실장 좌표·조립 모델은 각 PCB에서 내보낸 결과와 대조합니다. 실물 검증에는 A3·B1 초기 검증 절차의 시험 접점과 순서를 사용합니다. [현행 A3·B1.2 검증 결과](validation-results.md) · [A3의 P0–P2 판정](a3-review-findings.md) · [B1 검사](bench-routing.md) · [A3·B1 초기 검증 절차](a3-b1-bring-up.md)

## 제작 전 검토

- 커넥터 면·번호·키·고정홀을 실제 카드/소켓 도면과 대조.
- FPGA 모든 power/ground ball, unused channel, configuration strap 확인.
- 전원 시퀀스, CLKREQ/PERST 전압, config 완료시점, SSC/clock 규격 확인.
- PCIe TX/RX 방향, 극성, AC coupling과 연속 기준면 검토.
- 조립업체 BGA 공정, 접점 도금, bevel, board 두께 및 stackup 검토.

## 실기기 시험 기록

날짜, 보드 revision, Git commit, bitstream hash, FPGA MPN, BIOS/OS/커널, 슬롯, 전원 조건, 장비 모델, 파형/로그 경로, 결과를 함께 저장합니다. 예상 밖 전류·전압·온도 또는 링크 오류가 발생하면 해당 단계에서 원인을 확인한 뒤 진행합니다.
