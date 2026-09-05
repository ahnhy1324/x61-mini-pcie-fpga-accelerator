# KiCad A2 하드웨어

KiCad 9에서 `x61_accel.kicad_pro`를 엽니다. 현재 정본은 이 디렉터리의 회로도와 PCB입니다.

- 회로도 9장: 카드 인터페이스, 전원, 구성/JTAG, FPGA 전원, 필터, 디커플링, LED/debug, 미사용 핀 2장.
- PCB 153개 부품, FPGA 381볼, WSON 플래시, 전원 IC 3개 및 입력 보호/감시/리셋 회로.
- 52개 카드 접점, 키 홈, 2개 NPTH; 6층 nominal 1mm.
- 초기 SW/GND 배선 9선분, through via 3개, 내부 GND 영역 2개. **미배선 456건**.
- ERC 0, 현재 배치/copper DRC 0, 회로도–PCB parity 0. 제작 승인 상태가 아닙니다.

`x61_hw.kicad_sym`은 A2 실제 회로에 쓰는 프로젝트 라이브러리입니다. FPGA configuration 핀 타입과 카드 커넥터 방향/MP 처리를 반영했습니다. `x61_fpga.kicad_sym`과 `fpga-ball-map.csv`는 A1 원본 핀 검토 자료로 보존합니다. `a2-connectivity.json` 및 `bom-a2.csv`가 A2 연결/부품 검토 목록입니다. BOM은 발주용으로 확정하지 않았습니다.

자세한 선정 근거와 표준 높이 검토, 후속 배선은 [A2 설계문서](../../docs/a2-pcb-design.md)에 있습니다. 부품 높이는 앞면 2.4mm, 뒷면 1.35mm를 기준으로 검토합니다. 뒷면 플래시는 최대 0.8mm WSON을 사용합니다.

현재 전원 순서는 IO→core→aux이며 PG_CORE에 R34 pull-up을 추가했습니다. TP5와 PG LED는 마지막 PG_AUX를 관찰합니다. REFCLK shunt R1/R2는 기본 DNP입니다. [회로도 재검토](../../docs/schematic-review.md)에 연속 배선 재작성과 전기 수정 근거를 기록했습니다. PG 사슬은 완전한 brownout 보호가 아니며 전체 PCB 배선도 남아 있습니다.

`scripts/validate.ps1`은 현재 파일을 읽어 CAD·기구·772개 pad 연결을 검사합니다. FPGA 소프트웨어는 실행하지 않습니다. `build_pcb_a2.py`는 A1 commit을 기반으로 만든 초기 생성기이며, 기록된 hash와 다른 수동 편집 파일을 덮어쓰지 않습니다. 직접 KiCad에서 수정한 이후에는 생성기 대신 현재 파일을 편집/검증합니다.
