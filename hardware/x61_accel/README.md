# X61 FPGA 카드 KiCad 파일

최신 A3 8층 독립 감시판의 KiCad 프로젝트와 제조 검토 파일은 [검토 ZIP](../../review/a3-direct-monitor/A3-direct-monitor-REVIEW-ONLY.zip)에 있다. 압축을 푼 뒤 `Hardware/Card/x61_accel.kicad_pro`를 연다. 이 판본은 형상 DRC와 회로도 대조 0건, 전압 감시 미연결 4건이다. [항목별 검증](../../docs/a3-review-findings.md)

아래는 기존 저장 파일 안내와 보관 이력이다.

회로도는 `x61_accel.kicad_pro`에서 열고, 최신 배선은 `x61_accel-working.kicad_pcb`를 PCB 편집기에서 엽니다. 기본 이름의 `x61_accel.kicad_pcb`는 이전 6층 배치 파일이며 최신 배선이 아닙니다. 작업 PCB에는 아직 미연결이 있어 제작에 사용할 수 없습니다.

2026-09-06 보관 상태: 8층, 307개 footprint, 번호가 있는 pad 1,273개, 5,112개 track, 651개 via, 실제 미연결 28개. Native DRC 오류 0이며 21개 DC 전원의 전체 부하 pad, GND, 고속 신호의 귀환 경로 및 전압 감지 경로를 검사했습니다. [정확한 파일 해시·검사 결과](../../docs/data/card-working-status.json)가 현재 저장 상태를 식별합니다. 최종 배선 후 같은 파일에 대한 전원 분석과 전체층·Gerber·3D 직접 검토가 남아 있습니다.

회로도 검토본은 [17쪽 PDF](../../docs/schematics/x61-accelerator-A3-review.pdf), 현재 연결과 부품 목록은 `a2-connectivity.json` 및 `bom-a2.csv`입니다. 파일명은 초기 버전 명칭을 유지하지만 내용은 현재 회로와 부품 선정으로 갱신됩니다. USB-C는 카드를 X61에서 분리한 외부 시험용이며 FPGA 소프트웨어는 이 작업 범위에 포함하지 않습니다. 앞면 2.4mm, 뒷면 1.35mm 높이 한계를 적용합니다.

`x61_accel-input-e887.kicad_pcb`는 [이전 입력 전원 계산](../../docs/card-input-eight-review.md)의 정확한 원본을 보존한 파일입니다. `x61_accel-routing-review.kicad_pcb`와 A1/A2 문서는 이전 단계 기록입니다. 현재 PCB를 이전 생성기로 다시 만들면 검토한 배선·배치가 유지되지 않으므로 직접 수정한 작업 파일과 해시가 있는 검사 결과를 함께 사용합니다.
