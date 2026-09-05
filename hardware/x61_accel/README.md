# KiCad A1 범위

`x61_accel.kicad_pro`는 KiCad 9 프로젝트입니다.

회로도는 실제 52핀 Mini PCIe J1 심볼과 신호 label/NC, 이후 설계할 블록 설명을 담습니다. FPGA 및 전원회로는 아직 없습니다. 심볼은 회로도 내부에 내장되어 있습니다.

PCB에는 6 copper layer, nominal 1.0 mm 두께, 규격 기반 Full-Mini 외곽, 키 홈, 52개 카드 접점, 2개 Ø2.6 mm NPTH가 있습니다. 실제 stackup은 미정이며 FPGA/전원 부품과 배선은 없습니다. 17 × 17 mm FPGA 영역은 후보 패키지 크기 참고 표시이고 footprint가 아닙니다. [기구 검토](../../docs/a1-design-review.md)의 미확정 사항을 해결하기 전에는 제작하지 않습니다.

J1은 `x61.pretty/Mini_PCIe_Full_CardEdge_A1.kicad_mod`에 연결했습니다. 설치 라이브러리의 소켓 footprint를 사용하지 않습니다. 앞뒤 접점 offset, 접점 면, 키 위치와 주요 치수를 `scripts/check_card_geometry.py`가 저장된 PCB에서 검증합니다. J1의 schematic UUID를 PCB에 연결했으므로 이후 회로도→PCB 갱신 시 association을 유지할 수 있습니다.

`x61_fpga.kicad_sym`은 LFE5UM-25F-8BG381C 검토용 심볼입니다. `sym-lib-table`을 통해 프로젝트에서 사용할 수 있습니다. 13개 unit의 ball 번호와 BGA footprint 번호 집합을 대조했지만 pin type/전압/기능 검토는 남아 있습니다. 심볼은 아직 회로도에 배치되지 않았습니다.

최초 생성은 `scripts/create_starter.py`, A1 기구 추가는 `scripts/add_card_edge.py`, FPGA 라이브러리 생성은 `scripts/import_fpga_pinout.py`로 수행했습니다. 이미 작업된 파일은 덮어쓰지 않습니다. 이후 KiCad에서 편집한 파일이 정본이며 생성 스크립트를 반복 실행하지 않습니다. `validate.ps1`은 현재 파일을 읽어 검증합니다.
