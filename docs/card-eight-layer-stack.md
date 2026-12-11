# 8층 카드의 요청 적층과 검토 표시

저상형 A3 PCB는 `card_stack_profiles.EIGHT_LAYER`의 **8층 맞춤 단면**을 사용한다. 현행 60 Ω 비드 구성의 견적 패키지에는 동박 8층, 드릴·슬롯 656개 및 요청 적층 도면 `Drawings/A3-requested-stack-and-contact-profile.svg`가 들어 있다. 아래 단면은 KiCad 원본의 설계값이다. 가공 전 실제 압착 단면과 양면 차동 TDR 조건을 검토한다. [현행 KiCad 원본](../hardware/x61_accel_a3/x61_accel.kicad_pcb) · [60 Ω 비드 구성 RFQ](../review/a3-60r-first-article-rfq.zip) · [접점·가공 검증](data/a3-tps3898-fabrication-edge.json) · [차동 임피던스 검토](outer-pair-impedance.md)

## 요청하는 8층 단면

아래 단위는 mm다. 유전체 수치는 동박을 제외한다.

| 층 | 재료 / 기능 | 두께 | 설계 Dk |
|---|---|---:|---:|
| F.Mask | 솔더마스크 모델 | 0.0152 | 설계 입력 미지정 |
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
| B.Mask | 솔더마스크 모델 | 0.0152 | 설계 입력 미지정 |

Cu 합계는 **0.2800**, 유전체 합계는 **0.7388**, **Cu+유전체는 1.0188 mm**다. 양면 mask를 더한 모델은 **1.0492 mm**다. 별개의 제조 요구인 **접점 완성 두께 1.00±0.10 mm**는 Au/Ni 등 모든 도금·금속화를 포함한다. 모델 합계에 단순히 ±10%를 붙여 접점 공차를 보증하지 않는다. 실제 압착·동박·도금 공차가 0.90–1.10 mm를 만족하도록 공장 CAM 단면을 확인해야 한다. 최소 양면 Au/Ni 두께만 더한 산술 명목값은 **1.02642 mm**다. 이 상태에서 상한까지 0.07358 mm가 남는다. 공급사는 압착·도금의 최소 및 최대와 측정 위치를 함께 제시해야 한다.

공칭 35 µm를 공정 최솟값으로 취급하지 않는다. PI 계산의 내층 최소 24.9 µm 등 사용 조건은 주문별 제조 검사·수락 조건과 함께 확인해야 한다. 0.100/0.120 mm 절연재와 외층 0.0994 mm 간격의 **전체 8층 조합은 프로젝트의 맞춤 요청**이다. C4는 같은 명목 단면에서 양면 TDR을 측정할 구조이며, 업체가 제품과 쿠폰의 동박 분포 및 압착 후 외층 절연 간격을 함께 검토한다. [C4 거버와 구조](../review/A3-C4-tdr-coupon.zip) · [계측 조건](manufacturing/a3-c4-tdr-coupon.md)

## 층 역할과 임피던스 범위

6층의 In2(CORE) / In3(IO) / In4(GND)는 8층에서 각각 **In3 / In4 / In6**이 된다. 새 In2/In5는 추가 신호층이다. 접지층은 In1/In6이며, 비접지 라우팅층은 F/In2/In3/In4/In5/B다.

F→In1, B→In6, In2→In1, In5→In6은 인접 GND 관계다. **In3/In4와 GND 사이에는 다른 신호층이 있다.** 따라서 In3→In1 또는 In4→In6의 단순 평면 투영 검사를 인접 기준면·내층 전송선 임피던스 보증으로 사용하지 않는다. 외층 PCIe/REFCLK 100Ω 및 USB 90Ω 목표도 실제 제조사의 etch·도금·mask·Dk·압착 간격과 쿠폰으로 확인해야 한다.

45°±7° bevel, 접점 끝 setback 0.25 mm MAX, selective hard gold, 부품 높이 및 filled/capped via 조건은 [공통 접점·제조 요구](card-fabrication-requirements.md)를 따른다. 실제 .4/.2 및 .35/.15 mm 관통 비아 목록은 최종 PCB/드릴에서 출력한다. **기존 6층 5/10/20장 견적은 8층 견적이 아니다.** 8층 수량별 금액·제작 기간·재료 및 공정 수락은 별도 확인해야 한다.

## 골드핑거와 키 홈의 가공 공차

Gerber의 윤곽 중심선에서 키 폭 **1.50 mm**, 깊이 **4.00 mm**, 반원 끝 **R0.75 mm**를 확인했다. 양면 접점은 각 26개이며 폭 0.60 mm, 피치 0.80 mm, 끝 이격 0.15 mm다. 가공 후 키 폭과 깊이 공차는 각각 ±0.10 mm다. 베벨 구간은 CAM Y=−120.95 mm에서 X=102.15–110.40 및 111.90–127.85 mm다. 두 구간 끝에서 가장 가까운 접점까지의 횡방향 거리는 최소 0.60 mm다. [접점 확대 도면](../review/assets/manufacturing/a3-tps3898-contact-bevel.svg) · [현행 Gerber 대조 원자료](data/a3-tps3898-fabrication-edge.json) · [Mini Card Rev. 1.2 Fig. 2-5·2-6](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=17)

베벨은 기판 면에서 45°±7°다. 삽입축 기준 베벨 길이의 **견적 목표**는 각 면 0.15±0.05 mm로 잡았다. 컷이 0.20 mm일 때 완성 접점 이격 상한 0.25 mm까지 0.05 mm가 남는다. 완성 이격은 가공 길이와 별도로 양면을 측정한다. 가장 가까운 내층 동박은 베벨 전 끝에서 1.55 mm 떨어져 있어, 0.20 mm 가공 투영 뒤에도 1.35 mm가 남는다. 가장 가까운 외층 비접점 패드는 접점 뿌리선에서 2.28 mm, 최근접 도금 비아 홀 가장자리는 0.25 mm다. 후자는 베벨 전 끝에서는 2.80 mm다.

PCBWay 공개 공차 ±5 mil(±0.127 mm)을 삽입축 가공 길이에 적용하면, 베벨 길이가 양수가 되려면 목표가 0.127 mm보다 커야 하고 0.25 mm를 넘지 않으려면 목표가 0.123 mm 이하여야 한다. 공개 조건만으로 두 요구를 함께 보증할 수 없다. 또한 키 홈 1.50 mm는 공개 분리 베벨 간격 5 mm보다 좁다. 두 구간에 적용할 공정과 공구 경로를 회신받고, 첫 제품에서 도금 포함 두께·베벨 각도·완성 접점 이격·키 치수와 버를 확인한다. [PCBWay 베벨 공차](https://www.pcbway.com/helpcenter/ordering_parameter_instruction/Edge_Connector.html) · [PCBWay 공정표](https://www.pcbway.com/advanced-pcb-capabilities.html)

발주 검토에는 면당 25.70 mm를 먼저 모따기한 뒤 키를 라우팅하는 순서와, 마스크를 연속 개구로 바꿀 경우의 배선 노출 검사도 포함한다. [현행 A3 가공 순서와 마스크 검토](manufacturing/a3-tps3898-rfq.md#키를-나중에-가공하는-모따기-순서)

## 표시·도면 재생성

`scripts/card_stack_display.py`가 `card_stack_profiles`의 층 역할과 **입력 PCB의 실제 stackup**을 결합한다. 생성기 상수로 과거 6층 PCB를 새 단면처럼 표시하지 않는다. 원본 SHA와 모든 Cu 층 순서를 결과에 기록한다.

- `build_routing_review.py`: 실제 6개 또는 8개 Cu SVG를 순서대로 출력하고 receipt를 대조한다. 기존 배선·전원·접지 감사의 채택 조건은 유지한다.
- `build_review.py`: 카드의 실제 층수·합계·GND 역할과 승인 전 범위를 표시한다. 4층 벤치 표시와 검증은 별도 유지한다.
- `render_card_fabrication.py`: `--pcb`로 선택한 파일의 실제 13개(6층) 또는 17개(8층) 두께 행을 그린다. 기본 `--pcb`는 tracked 라이브 카드다. `--update-document`는 지정 문서의 도면 SHA 갱신을 명시적으로 요청하는 옵션이다.

[실제 6층·8층·4층 입력 검증 기록](data/card-stack-display-regression.json)에 원본과 스크립트 SHA, native 층 순서 대조 및 렌더링 범위를 저장했다. 6층 라이브의 실제 1.0324/1.0628 mm 모델도 그대로 표시해, 6층 생성기의 별도 1.0178/1.0482 mm 요구 이력으로 덮어 쓰지 않았음을 확인했다. 이 검증은 적층 표시와 출력 기능에 대한 것이며, 미완료 8층 배선을 완성한 것으로 취급하지 않는다.

현행 A3 도면은 아래 명령으로 재현한다.

```powershell
$kicad = 'C:/Program Files/KiCad/9.0/bin/python.exe'
$pcb = 'hardware/x61_accel_a3/x61_accel.kicad_pcb'
& $kicad scripts/check_a3_fabrication_edge.py --output build/a3-edge.json
& $kicad scripts/render_card_fabrication.py --pcb $pcb --edge-audit build/a3-edge.json --output build/a3-stack.svg --manifest build/a3-stack.json
& $kicad scripts/render_a3_bevel.py build/a3-edge.json build/a3-contact-bevel.svg
```
