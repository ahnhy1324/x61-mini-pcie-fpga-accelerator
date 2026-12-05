# 8층 카드의 요청 적층과 검토 표시

현재 A3 PCB는 `card_stack_profiles.EIGHT_LAYER`의 **8층 맞춤 설계 단면**을 사용한다. 이는 공장 승인 단면이나 제조 release가 아니다. 현재 [8층 검토 PCB](../hardware/x61_accel/x61_accel-manual-review.kicad_pcb)의 저장된 두께와 층 순서를 사용한다. 6층 기록은 해당 시점의 CAD와 함께 보관한다. 동일 원본에서 CAM 동박 8개 층 및 드릴 650개를 재대조했다. 제조사 승인 적층과 쿠폰은 주문 검토 항목이다. [현행 CAM](../review/data/fabrication.json)

## 요청하는 8층 단면

아래 단위는 mm다. 유전체 수치는 동박을 제외한다.

| 층 | 재료 / 기능 | 두께 | 설계 Dk |
|---|---|---:|---:|
| F.Mask | 솔더마스크 모델 | 0.0152 | 파일에 저장된 값 사용 |
| F.Cu | 외층 | 0.0350 | — |
| D1 | 3313 prepreg | 0.0994 | 4.10 |
| In1.Cu | GND | 0.0350 | — |
| D2 | FR4 core | 0.1000 | 4.23 |
| In2.Cu | 추가 신호층 | 0.0350 | — |
| D3 | 2116 prepreg | 0.1200 | 4.45 |
| In3.Cu | CORE_1V1 / 신호 | 0.0350 | — |
| D4 | FR4 core | 0.1000 | 4.23 |
| In4.Cu | IO_1V8 / 신호 | 0.0350 | — |
| D5 | 2116 prepreg | 0.1200 | 4.45 |
| In5.Cu | 추가 신호층 | 0.0350 | — |
| D6 | FR4 core | 0.1000 | 4.23 |
| In6.Cu | GND | 0.0350 | — |
| D7 | 3313 prepreg | 0.0994 | 4.10 |
| B.Cu | 외층 | 0.0350 | — |
| B.Mask | 솔더마스크 모델 | 0.0152 | 파일에 저장된 값 사용 |

Cu 합계는 **0.2800**, 유전체 합계는 **0.7388**, **Cu+유전체는 1.0188 mm**다. 양면 mask를 더한 모델은 **1.0492 mm**다. 별개의 제조 요구인 **접점 완성 두께 1.00±0.10 mm**는 Au/Ni 등 모든 도금·금속화를 포함한다. 모델 합계에 단순히 ±10%를 붙여 접점 공차를 보증하지 않는다. 실제 압착·동박·도금 공차가 0.90–1.10 mm를 만족하도록 공장 CAM 단면을 확인해야 한다.

공칭 35 µm를 공정 최솟값으로 취급하지 않는다. PI 계산의 내층 최소 24.9 µm 등 사용 조건은 주문별 제조 검사·수락 조건과 함께 확인해야 한다. 0.100/0.120 mm 절연재와 외층 0.0994 mm 간격의 **전체 8층 조합은 프로젝트의 맞춤 요청**이며, 6층 공개 표의 일부 수치가 같다는 이유로 공장이 이 8층을 승인했다고 해석하지 않는다.

## 층 역할과 임피던스 범위

6층의 In2(CORE) / In3(IO) / In4(GND)는 8층에서 각각 **In3 / In4 / In6**이 된다. 새 In2/In5는 추가 신호층이다. 접지층은 In1/In6이며, 비접지 라우팅층은 F/In2/In3/In4/In5/B다.

F→In1, B→In6, In2→In1, In5→In6은 인접 GND 관계다. **In3/In4와 GND 사이에는 다른 신호층이 있다.** 따라서 In3→In1 또는 In4→In6의 단순 평면 투영 검사를 인접 기준면·내층 전송선 임피던스 보증으로 사용하지 않는다. 외층 PCIe/REFCLK 100Ω 및 USB 90Ω 목표도 실제 제조사의 etch·도금·mask·Dk·압착 간격과 쿠폰으로 확인해야 한다.

45°±7° bevel, 접점 끝 setback 0.25 mm MAX, selective hard gold, 부품 높이 및 filled/capped via 조건은 [공통 접점·제조 요구](card-fabrication-requirements.md)를 따른다. 실제 .4/.2 및 .35/.15 mm 관통 비아 목록은 최종 PCB/드릴에서 출력한다. **기존 6층 5/10/20장 견적은 8층 견적이 아니다.** 8층 수량별 금액·제작 기간·재료 및 공정 수락은 별도 확인해야 한다.

## 표시·도면 재생성

`scripts/card_stack_display.py`가 `card_stack_profiles`의 층 역할과 **입력 PCB의 실제 stackup**을 결합한다. 생성기 상수로 과거 6층 PCB를 새 단면처럼 표시하지 않는다. 원본 SHA와 모든 Cu 층 순서를 결과에 기록한다.

- `build_routing_review.py`: 실제 6개 또는 8개 Cu SVG를 순서대로 출력하고 receipt를 대조한다. 기존 배선·전원·접지 감사의 채택 조건은 유지한다.
- `build_review.py`: 카드의 실제 층수·합계·GND 역할과 승인 전 범위를 표시한다. 4층 벤치 표시와 검증은 별도 유지한다.
- `render_card_fabrication.py`: `--pcb`로 선택한 파일의 실제 13개(6층) 또는 17개(8층) 두께 행을 그린다. 기본 `--pcb`는 tracked 라이브 카드다. `--update-document`는 지정 문서의 도면 SHA 갱신을 명시적으로 요청하는 옵션이다.

[실제 6층·8층·4층 입력 검증 기록](data/card-stack-display-regression.json)에 원본과 스크립트 SHA, native 층 순서 대조 및 렌더링 범위를 저장했다. 6층 라이브의 실제 1.0324/1.0628 mm 모델도 그대로 표시해, 6층 생성기의 별도 1.0178/1.0482 mm 요구 이력으로 덮어 쓰지 않았음을 확인했다. 이 검증은 적층 표시와 출력 기능에 대한 것이며, 미완료 8층 배선을 완성한 것으로 취급하지 않는다.

예를 들어, 보관한 8층 후보를 사용한 실제 검토 명령은 다음과 같다. 최종 도면은 `$pcb`에 최종 채택 파일을 지정해 다시 생성한다. 아래 출력 성공은 배선 완료나 제조 승인을 뜻하지 않는다.

```powershell
$pcb = 'build/card-completion-eight-layer/result.kicad_pcb'
& 'C:/Program Files/KiCad/9.0/bin/python.exe' scripts/render_card_fabrication.py --pcb $pcb --output build/stack-review/card.svg --manifest build/stack-review/card.json --preview build/stack-review/card.png
& 'C:/Program Files/KiCad/9.0/bin/python.exe' scripts/build_routing_review.py --stack-preview $pcb --output-dir build/stack-review/layers --bounds 100 70 130 120.95
& 'C:/Program Files/KiCad/9.0/bin/python.exe' scripts/build_review.py --stack-preview $pcb --output build/stack-review/note.json
```
