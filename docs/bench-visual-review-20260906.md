# B1 배선·제조 산출물 직접 검토 — 2026-09-06

검토한 실제 기판의 SHA256은 `57490802a70ce50ab4c00e7dfa4f31b554c997e67d47b13a1f47e59efbeec424`이다. 기판은 53개 풋프린트, 2019개 트랙, 107개 비아이며, KiCad DRC·미연결·회로도 대조 모두 0건이다. 이 기록은 벤치에만 적용되며, 가속카드 전체 배선 검토를 대신하지 않는다.

자동 검사 후 실제 KiCad 구리층 및 3D 이미지, 다시 읽은 Gerber와 드릴 맵을 직접 열어 아래 항목을 확인했다. 작은 형상의 모든 치수를 눈으로 보증하는 검사가 아니므로, 원본 CAD/CAM의 수치 대조 결과를 함께 사용한다.

| 직접 본 산출물 | 확인 결과 |
|---|---|
| F.Cu / B.Cu 원본 플롯과 Gerber 앞·뒷면 대조 | 전원 트렁크, 차동선, 제어선과 접속부의 위치·형상이 대응한다. 앞면/뒷면 방향도 맞는다. |
| In1.Cu / In2.Cu 원본과 Gerber | 두 접지면은 기판 전체에 이어진다. 커넥터 관통홀의 안티패드는 실제 구리 제외 영역으로 보이며, 이미 보고된 CEM 접속부의 기준면 공백을 숨기지 않았다. |
| F.Mask / B.Mask | 상면 SMT 패드와 양면 관통홀 패드가 열리고, 하단 면에는 SMT 개구가 없다. |
| F.Paste / B.Paste | 상면 SMT와 소켓 실장 패드에 개구가 있다. 하단 페이스트는 하단 SMT가 없어 빈 것이 맞다. |
| F.Silkscreen / B.Silkscreen 및 3D top/bottom/oblique | 전원 단자 극성, 슬롯 용도, 한 DUT 사용 및 전원 차단 안내가 보인다. 아래의 두 가림 문제를 수정한 화면을 다시 확인했다. |
| PTH / NPTH 드릴 맵 | PTH 0.3mm 107개, 0.7mm 164개, 1.0mm 4개, 1.3mm 7개. NPTH는 소켓 위치결정 홀과 장착 홀 10개로 대응한다. CAM 재읽기 대조에서 빠진 구멍과 추가 구멍은 없다. |

JP2 단자 몸체에 가렸던 `REGULATED / CURRENT LIMITED DC ONLY` 안내를 (179, 65)mm로 옮겼다. JP1 참조 문자는 (108, 75)mm로 옮겼다. 수정 후 두 표기가 부품 밖에서 읽히며 DRC도 0건이다. [두 실크 좌표만 바뀌었다는 비교 기록](data/bench-silkscreen-review.json)에 원본·수정 SHA와 이전 전압강하 계산을 재사용한 이유를 남겼다. 구리·패드·홀·부품 배치는 동일하고, Gerber·드릴·3D·STEP·기구 조립 산출물은 수정한 기판으로 다시 생성했다.

[앞면 CAD/Gerber 대조](../review/assets/artwork/bench/REVIEW_ONLY_top-comparison.png), [뒷면 대조](../review/assets/artwork/bench/REVIEW_ONLY_bottom-comparison.png), [상면 3D](../review/assets/3d/bench-top.png), [CAM 수치 검사](../review/data/fabrication.json), [환경 검토](bench-environment-review.json)를 함께 검토할 수 있다.

이 결과는 제조품의 PCIe 신호 품질·ESD·열 시험 결과가 아니다. 전류 제한이 있는 외부 정전압 전원, 가벼운 저전력 DUT 한 개, 전원 차단 상태의 카드/FFC 교체라는 B1 사용 조건을 유지한다. 실제 FFC, 임피던스 쿠폰, 전원 과도응답, 온도 상승 및 실물 삽입 시험은 제작 후 확인한다.
