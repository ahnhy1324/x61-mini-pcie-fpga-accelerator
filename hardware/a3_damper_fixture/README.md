# A3 SERDES 감쇠 시험 PCB

X61에서 분리한 A3의 SERDES·RX·TX 1.1 V 분기에서 100 µF 폴리머의 감쇠 효과를 비교하는 수동 시험 PCB다. 한 장을 한 분기에 연결한다. 기판은 8.05 × 5.20 mm, 2층, 완성 두께 0.60 mm 명목이다. 앞면 0.60 mm 전원선 중심 길이는 2.076 mm, 하면 1.60 mm 접지선은 4.555 mm이며, 접지 비아는 네 개다.

![조립 3D에서 확인한 극성 및 연결 패드](../../review/a3-damper-fixture/assembly.png)

## 자료

- [KiCad 프로젝트](a3_damper_fixture.kicad_pro) · [회로도](a3_damper_fixture.kicad_sch) · [PCB](a3_damper_fixture.kicad_pcb)
- [Gerber·PTH/NPTH·BOM·CPL ZIP](../../review/a3-damper-fixture/a3-damper-fixture-cam.zip) · [앞면 Gerber](../../review/a3-damper-fixture/top-gerber.png) · [하면 Gerber](../../review/a3-damper-fixture/bottom-gerber.png) · [조립 STEP](../../review/a3-damper-fixture/assembly.step)
- [ERC·DRC·넷·CAM 대조 결과](../../review/a3-damper-fixture/validation.json) · [본체 감쇠 검토](../../docs/card-serdes-damper-review.md)

C1은 Vishay T58A0107M6R3C0200, 100 µF·6.3 V의 A0 케이스다. 양극 패드와 본체 양극 띠를 두 개의 `+` 표시가 있는 쪽으로 맞춘다. STEP의 C1은 같은 3216 케이스 크기의 근사 모델이다. [Vishay T58 도면과 권장 랜드](https://www.vishay.com/docs/40189/t58.pdf#page=18)

## 배선과 계측

| 대상 분기 | 시험 PCB TP1 `+` | 시험 PCB TP2 `G` |
| --- | --- | --- |
| SERDES | A3 C81.1 | 같은 C81의 인접 GND 패드 |
| RX | A3 C79.1 | 같은 C79의 인접 GND 패드 |
| TX | A3 C80.1 | 같은 C80의 인접 GND 패드 |

1. 외부 벤치에서 카드 전원을 끈 뒤 극성과 연결을 확인한다. 기존 MLCC는 실장한 상태로 두고, 한 쌍의 연결선을 나란히 배치한다. 자유 리드는 각 5 mm 이하를 목표로 한다. 실제 연결 길이와 R/L을 기록한다. TP1과 TP2는 감쇠 부품의 두 단자다.
2. 전류를 제한하고 낮은 부하에서 기준 파형과 감쇠 적용 파형을 비교한다. 카드의 레일에서 1.045–1.155 V와 보호 동작을 확인하며 시험을 진행한다. 이 비교에서 커패시터의 유효 용량·ESR과 연결 R/L을 함께 측정한다.
3. 전체 부하 과도 시험은 U3 트림과 저전압 감시기 시험 구성이 확인된 뒤 Variant E 절차로 수행한다. [시험 변경표](../x61_accel/a3-serdes-filter-bench-rework.csv) · [측정 지점과 모델 조건](../../docs/card-serdes-damper-review.md#외부-벤치에서-비교할-지점)

## 검증 범위

KiCad ERC·DRC·미연결·회로도–PCB 불일치는 각 0건이다. 독립 Gerber 판독에서 7층 파일을 읽고 앞면 동박 패드 및 마스크 개구 각 4개, 동박 선폭 및 양 끝점, 외곽 8구간, PTH 4개, 페이스트 개구 2개를 대조했다. Gerber 판독 도구는 생략된 하면 페이스트·실크와 Excellon 헤더에 대한 메시지를 기록했다. PTH 도구 지름과 네 좌표는 원본과 일치했다. 제작 후 쿠폰과 연결선을 포함한 감쇠 성능은 계측으로 확인한다.

KiCad 9.0.7에서 프로젝트와 동일한 이름의 PCB·회로도에 대해 ERC/DRC JSON과 XML 넷리스트를 내보낸다. Gerber는 F.Cu, B.Cu, F.Mask, B.Mask, F.Silkscreen, F.Paste, Edge.Cuts를 선택하고 드릴은 mm 십진표기로 PTH와 NPTH를 분리한다. 조립 STEP와 PNG를 함께 내보낸 뒤 [검증·패키징 스크립트](../../scripts/package_card_damper_fixture.py)를 실행한다. [KiCad 원본 생성 스크립트](../../scripts/build_card_damper_fixture.py)에 배치와 배선 좌표를 수록했다.
