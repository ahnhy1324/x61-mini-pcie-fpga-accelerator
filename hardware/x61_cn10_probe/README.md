# X61 CN10 계측 카드 M1.2

[KiCad 프로젝트](cn10_probe_card.kicad_pro)에는 X61 WWAN 3.3 V 접점과 1.5 V 접점 6·28·48번, 옵션 접지 37·43번과 PERST#/CLKREQ#를 독립 측정하는 수동 2층 PCB가 있습니다. 시험 순서, 계측점과 제조 조건은 [M1 계측 절차](../../docs/manufacturing/x61-cn10-probe.md)에 있습니다.

기판 원본은 KiCad Python으로 `scripts/build_cn10_probe_card.py --output hardware/x61_cn10_probe`를 실행해 재생성할 수 있습니다. `scripts/package_cn10_probe_card.py --cli <kicad-cli> --step-python <OCP가 설치된 Python> --output build/x61-cn10/package --review review/x61-cn10-m1`가 KiCad 검사와 독립적인 거버·드릴 대조를 실행합니다. 패키징에는 A3 P2D와 P2E 검토 ZIP, Shapely 2, Gerbonara 1.5, resvg-py, Open CASCADE STEP 판독용 OCP가 필요합니다. 표준 KiCad의 TestPoint 라이브러리를 사용하며 Mini Card 풋프린트와 52핀 심볼은 프로젝트에 포함되어 있습니다.
