# A0 검증 결과

실행일: 2026-09-05. KiCad 9.0.7, Windows PowerShell.

| 확인 항목 | 결과 |
|---|---|
| GitHub API 계정 조회 | ahnhy1324 성공 |
| 저장소 생성 및 visibility 조회 | ahnhy1324/x61-mini-pcie-fpga-accelerator, PRIVATE |
| pcbnew Python API | import/version/PCB 저장 성공 |
| 회로도 SVG 내보내기 | 성공, 이미지로 렌더링하여 글자 겹침 수정 후 재확인 |
| 회로도 넷리스트 | 성공, PCIe/clock/reset/전원 net과 J1 핀 번호 대조 |
| PCB SVG 내보내기 | 성공, 참고 외곽 및 배치 표시 육안 확인 |
| ERC | **15 errors**, 0 warnings — 미통과 |
| DRC | 0 violations / 0 unconnected — 빈 PCB이므로 제작 검증 의미 없음 |
| 실기기 전기/기구/기능 시험 | 실행하지 않음 |

ERC 분류: 단일 핀에서 끝나는 label 8건, 구동되지 않은 input 5건, 구동되지 않은 power input 2건. 현재 J1 인터페이스만 있고 연결 대상과 전원회로가 없어 발생합니다. 위반을 제외 처리하거나 가짜 driver를 추가하지 않았습니다. J1의 footprint도 미지정이며 이번 ERC가 이 누락을 검출하지 않았으므로 별도 미완성 사항으로 관리합니다.

넷리스트에서 HOST_TX_N/P=31/33, HOST_RX_N/P=23/25, REFCLK_N/P=11/13, PERST_N=22, CLKREQ_N=7을 확인했습니다. SLOT_3V3 5접점과 GND 14접점이 각각 묶여 있습니다. CSV에는 52개 전기 접점 외에 라이브러리의 MP 기계 핀 1행이 있으며 MP는 NC입니다.

회로도-보드 동기화, 카드 접점, FPGA, regulator, 실제 배선, 정식 외곽을 아직 구현하지 않았습니다. 검증 스크립트가 정상 종료하는 것은 파일 읽기/보고서 생성에 성공했다는 뜻이며 ERC/DRC 승인이라는 뜻이 아닙니다.

아래 이미지는 문서 작성 시점의 초안이며 최신 CAD는 hardware 디렉터리가 정본입니다.

![A0 connector schematic](previews/schematic.png)

![A0 placement scaffold, no components](previews/pcb.png)
