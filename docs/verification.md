# 검증 및 완료 기준

| Gate | 시험 | 통과 조건 | 상태 |
|---|---|---|---|
| G0 | 개발환경 | GitHub 원격과 KiCad 프로젝트 재검사 | 확인 |
| G1 | 호스트 | 정확한 슬롯/전력/기구 확인 및 테스트 endpoint 열거 | [NTC 슬롯 전압·전류 2종 각 30조건](a3-ntc-slot-input.md) 계산. B1.11 조립 모델의 체결·FFC 명목 간격 확인. X61 슬롯·전력, 실제 체결과 열거는 미실행. [조립 치수](bench-mechanical-design.md#b111-통합-실장-전체-조립) |
| G2 | FPGA 도구 | 선택 부품용 endpoint 예제 bitstream 및 타이밍 보고서 | FPGA 소프트웨어 작업 범위 제외 |
| G3 | 전체 회로 | 핀·전원·클럭 검토와 ERC, 넷리스트 대조 | A3·B1 ERC 및 회로도–PCB 불일치 0. 실제 전원·REFCLK 파형 미측정 |
| G4 | PCB | 제조 stackup 확정, 미연결 0, 미해결 DRC 0, DFM 확인 | A3 NTC·B1.11 미연결·DRC 각 0. A3의 +32 µm 공구와 반경 손실 20 µm 조건에서 3 mil 미달은 일반 비아 0곳, Type VII 0곳이다. 실제 공정 공차와 동일 패널 단면을 확인해야 한다. 실물 맞춤은 미실행이다. [A3 내층 이격·전압 강하](manufacturing/a3-ntc-usb-feed.md) · [B1.11 검증](data/b1-11-populations.json) |
| G5 | 전원 투입 | rail 허용범위, 순서, 과도응답, 역급전 없음 | [RAMP R2의 빠른 기동 예](manufacturing/a3-ntc-ramp.md)는 효율 75%에서 488.7 mA, 70%에서 521.3 mA다. B1 첫 시험 500 mA 이내 유지와 시동 파형은 미확인 |
| G6 | PCIe | cold boot 20회, warm reboot 20회 정상 열거 및 계측 시한 충족 | RAMP R2와 지그 C12 10 nF에서 리셋 해제 후 20 ms까지 여유는 스위치 상승 2배 가정 시 동시 시작 +5.09 ms, 느린 입력 −4.45 ms다. 실측 미실행. [파형 입력과 판정](a3-b1-bring-up.md#시간-기록과-판정) |
| G7 | 기능 | 고정/랜덤 패턴 10,000회 오류 0 | FPGA 소프트웨어 작업 범위 제외 |
| G8 | 열·안정성 | 최악 시험부하 1시간, rail/온도 규격 내, 오류 0 | A3 NTC 양면 측정점과 두 저항값의 수치 판정 도구를 검증했다. 닫힌 X61 실측은 미실행이다. [NTC 초도 검증 절차](manufacturing/a3-ntc-thermal-first-article.md) |

## 파일 검증 해석

RAMP R2를 포함한 카드 4종과 지그 2종의 [여덟 조합별 접점 대조](data/a3-ntc-b1-11-pairs.json)에서 A3 접점 52개와 B1.11 소켓·전원 패드 258개의 연결이 일치했다. [R173 교체판](data/a3-ntc-r173-rework.json)은 기본판과 429개 넷, 실장 위치 286곳, Gerber 15개와 드릴 2개가 같고 열 설정 저항만 바뀐다. KiCad 9 Python으로 `scripts/check_a3_ntc_b1_interface.py --all-ntc-pairs --output pairs.json`을 실행하면 다섯 조립의 실제 회로도와 PCB, 넷리스트, CPL을 다시 읽는다.

B1.11 통합 조립의 Mini C12 시험은 1.5 nF와 10 nF의 BOM·CPL·회로도·기판을 대조했다. 두 조립의 194개 넷, 646개 번호 있는 패드의 네트 지정, 127개 실장 위치, 11개 Gerber와 두 드릴 형상이 일치한다. IPC-D-356 전기검사 1,005건 중 346개 비아의 마스크를 상하면 Gerber와 대조했다. A3 NTC 1 nF와 330 pF의 연결 및 구성 시간은 두 지그 조립과 각각 대조했다. 지그 입력과 TP2 순서 판정은 합성 데이터 시험이며 G6는 실물 측정 전이다. [기동 비교와 검증](data/b1-11-mini-startup.json) · [측정 절차](manufacturing/b1-11-mini-startup.md)

A3 NTC의 18장과 B1.11 통합 실장의 10장 회로도를 각 제조 검토 ZIP에 보관한다. ZIP 안의 원본에서 넷리스트를 다시 내보내 PCB 핀과 대조했다. 시제품 확인에는 양쪽 보드의 기동, 열, 접점 시험 절차를 적용한다. [A3 NTC 제조 자료](manufacturing/a3-ntc-first-article.md) · [B1.11 제조 자료](manufacturing/b1-11-populations.md) · [A3·B1 넷리스트 대조](data/a3-ntc-b1-11-interface.json) · [실기기 검증 절차](a3-b1-bring-up.md)

4층 B1.11 비교판의 ERC, DRC, 미연결, KiCad 회로도–PCB 대조는 각각 0건이다. B1.10의 일곱 차동 경로와 접지 귀환을 독립 Gerber에서 대조했다. CEM 리셋 해제와 전원 상실, Pi 5 링크는 초도품에서 확인한다. [검증 데이터](data/b1-11-cem-release-timer.json) · [초도품 시험](manufacturing/b1-cem-release-timer.md)

B1.11의 3개 옵션별 ERC·DRC·미연결·회로도 대조도 각각 0건이다. 변경한 상면 스텐실 개구와 BOM·CPL·STEP를 확인하고 통합 실장의 A3와 Pi FFC 양쪽 핀을 재검사했다. [실장 검증](data/b1-11-populations.json) · [A3–B1.11 핀 대조](data/a3-ntc-b1-11-interface.json)

B1.10의 Pi RST_B·소켓 PERST# 사이 지연을 파형에서 계산하는 기능은 합성 파형으로 검증했다. Pi 5와 기준 Endpoint의 첫 링크 및 전원 복귀 후 재열거는 동기 파형과 Linux 로그 확인을 기다린다. [첫 링크의 시간 예산과 측정 절차](manufacturing/b1-perst-release.md#pi-5의-첫-링크-탐색)

## 제작 전 검토

- 커넥터 면·번호·키·고정홀을 실제 카드/소켓 도면과 대조.
- FPGA 모든 power/ground ball, unused channel, configuration strap 확인.
- 전원 시퀀스, CLKREQ/PERST 전압, config 완료시점, SSC/clock 규격 확인.
- PCIe TX/RX 방향, 극성, AC coupling과 연속 기준면 검토.
- 조립업체 BGA 공정, 접점 도금, bevel, board 두께 및 stackup 검토.

## 실기기 시험 기록

날짜, 보드 revision, Git commit, bitstream hash, FPGA MPN, BIOS/OS/커널, 슬롯, 전원 조건, 장비 모델, 파형/로그 경로, 결과를 함께 저장합니다. 예상 밖 전류·전압·온도 또는 링크 오류가 발생하면 해당 단계에서 원인을 확인한 뒤 진행합니다.
