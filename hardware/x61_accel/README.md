# KiCad A0 범위

`x61_accel.kicad_pro`는 KiCad 9 프로젝트입니다.

회로도는 실제 52핀 Mini PCIe J1 심볼과 신호 label/NC, 이후 설계할 블록 설명을 담습니다. FPGA 및 전원회로는 아직 없습니다. 심볼은 회로도 내부에 내장되어 있습니다.

PCB는 6 copper layer, 1.0 mm 두께의 **초기 검토 설정**과 30 × 50.95 mm 사각형 참고 외곽, Dwgs.User의 배치 검토 구역으로 구성합니다. 실제 stackup은 미정입니다. 부품·패드·배선·키 홈·고정홀이 없으며 장착/제작 가능한 카드가 아닙니다. 17 × 17 mm FPGA 영역은 후보 패키지 크기 참고 표시이고 footprint가 아닙니다.

J1의 PCB footprint는 의도적으로 미지정입니다. KiCad 설치 라이브러리의 `Connector_PCBEdge:BUS_PCI_Express_Mini*`를 검사한 결과 소켓 footprint였으므로 카드 금도금 접점 대신 넣지 않았습니다. 정식 규격 도면을 확보한 뒤 프로젝트 전용 카드 edge footprint를 만들어야 합니다.

생성에 사용한 스크립트는 `scripts/create_starter.py`입니다. 이미 존재하는 CAD 파일에는 덮어쓰기를 거부합니다. 이후 KiCad GUI에서 편집한 파일이 정본이며 생성 스크립트를 다시 실행할 필요가 없습니다.
