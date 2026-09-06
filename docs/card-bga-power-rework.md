# BGA CORE·IO 전원 인출과 커패시터 교환

L8 CORE와 L6/L7 IO 전원 볼의 인출을 확보하기 위해 C42/C59의 위치를 교환하고 C64를 회전했다. CORE·AUX Kelvin 감시선의 짧은 구간만 폭100 µm로 조정했다. 재사용 코드는 [route_card_bga_power_rework.py](../scripts/route_card_bga_power_rework.py), 정적 기하는 [card-bga-power-rework.json](data/card-bga-power-rework.json)이다.

이 문서는 **고정된 검토 snapshot**을 설명한다. 입력은03 `a7954e3999997e3923dddedcadea44f6f1d20b8116a75a45c883a8b11d8c8aa9`, 검토 출력은cap-swap `cc2fa51815b448a5d5b805e3ad20b951ed5655551f92bca820fa62ba28f69185`다. 이후 병렬 GND/rail 통합 결과의 검사를 대신하지 않는다.

| 변경 | 실제 결과 |
|---|---|
| C42 / C59 | 동일 100n 0402 부품의 위치·회전 교환. C42 B180 `(111.52,100.4)`, C59 B0 `(112.68,99.25)` mm |
| C64 | B `(113,100.72)`에서90°→270° 회전. CORE terminal이 L8 직결 비아와 접촉하고 GND는 새 가지로 연결 |
| L8 | `(113,100.4)` Ø.4/.2 through filled/capped via. C59의 .18 mm 가지와 C64.1도 연결 |
| L7 / L6 | L7 `(112.2,100.4)` Ø.4/.2 through filled/capped via. L6는F .125 mm, .8 mm 직선으로 L7과 공유 |
| KELVIN_CORE_1V1 | F100 µm neck1.510392 mm. 나머지 감시선125 µm 유지 |
| KELVIN_AUX_2V5 | F100 µm neck2.310266 mm. 나머지 감시선125 µm 유지 |

원래 구리 중 C42 IO 인출1트랙, C64 CORE 인출1트랙, CORE/AUX Kelvin 각1트랙을 교체한다. 새 구리는11트랙과2비아이며, net/layer/width/endpoints를 데이터에 저장했다. 단순히 새 구리를 덧붙이면 원래 가지가 충돌하므로 네 제거 항목도 함께 적용해야 한다.

## 독립 검사와 남은 조건

[독립 감사](data/card-bga-rework/independent-audit.md)와 [기계 판독 결과](data/card-bga-rework/independent-audit.json)는 1,273개 실제 pad의 net parity 오류0, 기존 네 제거 트랙 외 구리의 UUID/기하 불변,304개 footprint의 전체 표현식 불변을 확인했다. 변경 세 부품의 값·pin/net·footprint·높이는 같다.

L8/C59.1/C64.1은 실제 CORE filled island와 regulator 출력 L2.2에 연결되고, L6/L7/C42.1은 IO filled island와 L1.2에 연결된다. 각 source 그룹은 CORE37pads/IO75pads이며 다른 전원 가지는 아직 미완료다. 8 Kelvin의 두 단자·전체 구리 연결과 분기 구조,16 local SENSE/CT,U8 CT,4 output Kelvin 및 기존 CORE 직결 비아4개를 보존했다.

**C42.2 GND `(111.04,100.4)`와 C59.2 GND `(113.16,99.25)`는 이 snapshot에서 비아에 도달하지 않는다.** 위치 교환 전에도 미배선이었던 GND 지점이다. 별도 GND delta를 병합하고 실제 연결을 확인하기 전에는 이 두 커패시터의 bypass loop가 완성됐다고 표시하면 안 된다. C64.2의 새 접지 가지는 실제 비아에 연결된다.

공식 native DRC는 오류0/sliver0, **via_dangling64개와 global 미연결346개**다. PCIe·USB의 실제 reference-plane 공백 기하는 전후 같지만 기존 `FPGA_TX_P`의0.0156854 mm 공백이 launch 허용영역 밖으로 검출되는 HS audit 실패도 그대로다. DRC0은 이 검토 항목을 종결하지 않는다.

## 100 µm 감시선의 전압 강하

기존 프로젝트의 copper 모델 `ρ20=1.724e-8 Ωm`, `α=.00393/K`, 두께35 µm,85°C를 사용했다. CORE 분압기는16.7k+10k, AUX는50.5k+10k다.

| 감시선 | 100 µm 구간 저항 | 명목 divider 전류 | 구간 DC 강하 | 동일 길이125 µm 대비 증가 |
|---|---:|---:|---:|---:|
| CORE,1.1 V 기준 | 9.340 mΩ | 41.199 µA | .3848 µV | .0770 µV |
| AUX,2.5 V 기준 | 14.287 mΩ | 41.322 µA | .5904 µV | .1181 µV |

이 수치는 감시선의 명목 DC screening이며 제조 편차·입력 누설·유도 노이즈·GND 전위차를 포함한 최종 오차 보증이 아니다. 이 neck는 전체 CORE 부하 전류가 흐르는 공급 경로가 아니다. 기존 [전압 강하 예산](card-rail-drop-budget.md)의 ripple/GND-offset/복귀 가정을 변경하지 않는다. 위상 정합보다는 고임피던스 입력의 잡음 유입과 실제 접지 기준 검사가 관련된다.

## helper 적용 범위

`prepare(board)`는 import 때 CAD를 읽거나 쓰지 않는다. 호출 시 정적 JSON을 읽고, 호출자가 넘긴 메모리 보드에서만 네 트랙 교체·세 footprint 위치변경·13개 구리 추가를 수행한다. 반환은 `(report, retired_objects)`이며 두 번째 객체를 save까지 보유한다.

- 제거는 UUID 대신 **현재 net·층·폭·양 끝 좌표의 exact match**로 검증한다. 다른 기하를 임의로 삭제하지 않는다.
- 세 footprint의 값/footprint/pad-net/크기/드릴과 전후 위치를 검사한다. 기존 C64의 옛 GND terminal에 새 가지가 있으면 회전을 거부한다.
- 새 track/via 및 이동한 pad/courtyard를 실제 native pad polygon, 다른 구리, via drill clearance와 비교한다. 충돌 시 추가 구리를 제거하고 원래 footprint/구리를 복구하며 입력 pad/구리 UUID·기하가 같음을 확인한다.
- 완전히 적용된 동일 기하는 두 번째 호출에서 `ALREADY_APPLIED`로 반환하고 구리를 중복 추가하지 않는다. 부분 적용은 실패한다.
- KiCad `BuildConnectivity`가 잘못 겹친 fixture 구리의 net을 자동 변경하는 부작용을 피하려고 이 helper의 사전검사는 기하를 직접 읽는다.

[검증 fixture 결과](data/card-bga-rework/rework-helper-tests.json)는03→검토출력의 모든 pad/copper 기하 동일, idempotence, foreign copper 충돌 원복, C64 옛 GND 가지 거부를 확인했다. 이 사전검사는 zone refill/native DRC/net parity/Kelvin 및 reference-plane 검사 전체를 대신하지 않는다. 병렬 rail/GND delta를 함께 반영한 보드에서 반드시 다시 수행한다.

## 실제 배선 전후

상면/하면 이미지의 좌표 및 색상은 같은 검토 snapshot에서 비교해야 한다. 아래 네 이미지는 root가 저장한 native PCB 배선 보기다.

| | 전 | 후 |
|---|---|---|
| F.Cu | ![F.Cu before](data/card-bga-rework/before-front.png) | ![F.Cu after](data/card-bga-rework/after-front.png) |
| B.Cu | ![B.Cu before](data/card-bga-rework/before-back.png) | ![B.Cu after](data/card-bga-rework/after-back.png) |
