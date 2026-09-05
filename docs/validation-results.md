# 검증 결과

## B0.1 — 인터페이스 벤치

2026-09-05, KiCad 9.0.7. 회로도 5장 / 53부품 / 327패드 대조 통과, ERC 오류·경고 0, 배치 DRC 위반 0, parity 0. **track 0 / 미배선 124건**. 두 슬롯의 독립 host TX/RX·clock, FFC 5V에서만 공급되는 DET_WAKE 3.6kΩ/6.8kΩ 분압기, DUT 전원 분리, presence, 고속 TP 분기 부재를 검사했습니다. B0 전체 핀 그룹과 비교해 DET_WAKE의 명시적 변경 외 연결이 유지되는지도 확인했습니다. Linux 호스트 실제 동작·드라이버·PCIe 링크·전력은 실물 시험 전입니다.

## A2 — 현재 PCB 하드웨어

2026-09-05, KiCad 9.0.7. `scripts/validate.ps1` 실행 결과입니다.

| 검사 | 결과 |
|---|---|
| 회로도 | 9장 파싱 및 SVG/넷리스트 내보내기 성공 |
| ERC | 오류 0 / 경고 0 |
| PCB 배치·현재 copper DRC | 위반 0 |
| 회로도–PCB parity | 문제 0 |
| 미배선 연결 | **456건 — 배선 미완료** |
| 넷리스트–패드 대조 | 153개 부품, numbered pad 772개 일치 |
| FPGA 핀 검증 | 381볼 집합, 전원/GND/NC 및 핵심 인터페이스 검사 통과 |
| 카드 기구 | 52접점, 앞뒤 offset, 2개 NPTH, 폐곡선/키 검사 통과 |
| 초기 배선 | track 선분 9개, through via 3개, 내부 GND 영역 2개 |
| 실크 | 기능 표기 22개, 부품 번호 94개, 최소 0.8mm/0.1mm, 실크 DRC 0 |
| FPGA 소프트웨어 | 이번 단계에서 수정·실행하지 않음 |

J1은 호스트가 구동하는 방향을 나타내도록 카드용 심볼로 수정했고 소켓용 MP 핀을 제거했습니다. 전원 flag는 외부 슬롯 공급과 실제 buck/필터 출력 노드에만 붙였습니다. ERC/DRC 제외 규칙으로 오류를 숨기지 않았습니다. KiCad가 생성한 개별 NC 네트까지 PCB에 반영했습니다. 실제 동작, 전력, 신호 무결성, 부품 높이 및 제조 공정 검증은 별도입니다.

이번 회로도 재검토에서 A2의 IO→core→aux 기동 사슬과 R34 pull-up을 반영하고 REFCLK R1/R2를 회로도·PCB·BOM의 기본 DNP로 맞췄습니다. 주요 전원·구성·LED 회로와 벤치 고속 경로는 wire를 따라 연결을 읽을 수 있도록 다시 그렸습니다. **ERC 0은 전원 순서, 종단 방식, 기동 조건이 옳다는 증거가 아니므로** 데이터시트 검토를 별도로 수행했습니다. TPS62822 PG만으로 FPGA rail의 전체 brownout 보호를 보장하지 못하는 한계는 [회로도 재검토](schematic-review.md)에 남겼습니다.

## A1 — 이전 기록

실행일: 2026-09-05. KiCad 9.0.7, Windows PowerShell.

| 확인 항목 | 결과 |
|---|---|
| GitHub API 계정 조회 | ahnhy1324 성공 |
| 저장소 생성 및 visibility 조회 | ahnhy1324/x61-mini-pcie-fpga-accelerator, PRIVATE |
| 카드 기구 검사 | 52접점, 면별 26개, 피치/offset/홀/키/폐곡선/UUID 검사 통과 |
| 회로도 SVG/넷리스트 | 성공, PCIe/clock/reset/전원 net과 J1 핀 번호 대조 |
| PCB SVG 내보내기 | 성공, 카드 접점/키/홀 형상 육안 확인 |
| FPGA 심볼 | 13개 unit 파싱·SVG 내보내기 성공, SERDES/CONFIG 렌더링 검토 |
| FPGA 볼 매핑 | 제조사 CSV 381개 고유 ball = KiCad footprint 381개 pad |
| ERC | **15 errors**, 0 warnings — 미통과 |
| DRC | 기하 위반 0, **미배선 17건** — 미통과 |
| FPGA backend simulation | **21 passed**, Python zlib 기준 비교 포함 |
| ECP5 backend synthesis | 성공, `check -assert`: 0 problems |
| 실기기 전기/기구/기능 시험 | 실행하지 않음 |

ERC 분류: 단일 핀에서 끝나는 label 8건, 구동되지 않은 input 5건, 구동되지 않은 power input 2건. 현재 J1 인터페이스만 있고 연결 대상과 전원회로가 없어 발생합니다. 위반을 제외 처리하거나 가짜 driver를 추가하지 않았습니다. DRC 미배선 17건은 14개 GND 접점 연결 13개와 5개 전원 접점 연결 4개입니다. FPGA 쪽 연결이 없으므로 이 개수는 최종 전체 미배선 규모를 뜻하지 않습니다.

넷리스트에서 HOST_TX_N/P=31/33, HOST_RX_N/P=23/25, REFCLK_N/P=11/13, PERST_N=22, CLKREQ_N=7을 확인했습니다. SLOT_3V3 5접점과 GND 14접점이 각각 묶여 있습니다. CSV에는 52개 전기 접점 외에 라이브러리의 MP 기계 핀 1행이 있으며 MP는 NC입니다.

J1의 schematic UUID를 PCB footprint에 연결했습니다. FPGA 전기회로, regulator, 배선은 아직 없고 제조 공차/도금/bevel/stackup/host fit은 검토 전입니다. 검증 스크립트 정상 종료는 파일 읽기/보고서 생성/기구 검사 성공이며 ERC/DRC 승인이라는 뜻이 아닙니다.

FPGA 시험은 빈 입력, 표준 문자열, 1~4096 경계 길이, byte-enable 쓰기, 주소 경계, misaligned/unmapped 접근, BUSY 중 쓰기, CLEAR/START 우선순위, reset 중 연산/대기 응답 취소, 응답 backpressure를 포함합니다. ECP5 합성 결과는 DP16KD 4, LUT4 676, TRELLIS_FF 341, CCU2C 39, PFUMX 190, L6MUX21 72입니다. PCIe IP/PHY가 제외된 backend 수치이고 timing/배치배선/bitstream 검증은 아닙니다.

재현: `scripts/validate.ps1`, `scripts/validate_fpga.ps1`. 테스트·합성 환경은 `fpga/requirements.txt`로 고정했습니다. GitHub Actions에는 backend 검증 workflow를 추가했으며 실행 상태는 저장소 Actions에서 확인합니다. 기존 A0 결과는 Git commit `6cf3151`에 보존되어 있습니다.

아래 이미지는 문서 작성 시점의 초안이며 최신 CAD는 hardware 디렉터리가 정본입니다.

![A1 connector schematic](previews/schematic.png)

![A1 keyed card outline with front and back contacts](previews/pcb.png)
