# A3 전원 손실 개선을 위한 내층 1 oz 선택

**내층 nominal 35 µm와 중앙 2116 prepreg 0.109 mm를 채택했다.** 전원 배선의 공정 최소 IR 계산에는 내층 **24.9 µm**를 사용한다. 외층 고속선의 reference 간격 0.0994 mm와 두 core의 유전체 0.2500 mm는 유지한다. 생성기 `scripts/card_layout_rules.py`에 반영했으며, 전체 단면의 제조사 승인·coupon 검사·실물 검증이 완료됐다는 뜻은 아니다. [제조 요구와 단면 도면](card-fabrication-requirements.md), [근거/수치 JSON](data/card-stackup-selection.json)

기존 배선에서는 AUX 출력 최소값과 감시기 release 최대값 사이의 여유가 작았다. 얇은 내층의 주간선 저항을 줄이는 것이 필요했고, 내층 1 oz는 PCBWay 계산기에서 사용한 Cu 조건과도 일치한다. 단면 이름만 변경하는 대신 Cu·중앙 유전체·비아 층별 길이·PI 최소 조건을 함께 수정한다.

## 채택한 단면과 변하지 않는 외층 h

|항목|이전 계산 단면|채택한 맞춤 단면|
|---|---:|---:|
|F/B Cu|35 µm|35 µm nominal|
|내층 4개 Cu|각 15.2 µm|각 **35 µm nominal**, PI 최소 **24.9 µm**|
|D1 / D5|각 0.0994 mm, Dk4.1|동일|
|D2 / D4|각 0.2500 mm 유전체, Dk4.23|동일|
|D3|0.2028 mm, Dk4.4|**2116 RC58%, 0.1090 mm, Dk4.45**|
|Cu+유전체|1.0324 mm|**1.0178 mm**|
|양면 mask 포함 모델|1.0628 mm|**1.0482 mm**|

내층 Cu 합은 79.2 µm 늘어나고 중앙 절연재는 93.8 µm 줄어, metal-to-metal 합이 14.6 µm 줄어든다. 새 Cu 중심 z(F/In1/In2/In3/In4/B, mm)는 **0.0175 / 0.1519 / 0.4369 / 0.5809 / 0.8659 / 1.0003**이다. 외층 Cu의 안쪽 표면과 가장 가까운 GND의 바깥 표면 사이 간격은 양쪽 모두 0.0994 mm로 유지된다. 아래쪽 절대 z는 변하지만 상대 h가 바뀌는 것은 아니다.

이에 따라 동일 외층 Cu·Dk·mask·etch·w/g 모델에서 외층 microstrip 차동 임피던스의 1차 값은 같다. 이전 JLC 계산의 PCIe/REFCLK 99.570 Ω, USB 89.584 Ω는 설계 참고로 유지하며 PCBWay 측정값이라고 부르지 않는다. 실제 공정 단면을 넣은 업체 계산과 coupon이 필요하다. 내부 In2–In3 간격은 0.109 mm로 줄어들므로, 그 사이 broadside 신호 중첩은 별도 점검한다. 같은 면적의 평행판 C 근사는 Dk 변화까지 포함하면 이전의 약 **1.882배**다. 이는 완성 SI 모델이 아니며, 실제 비아와 reference 면의 기하를 반영한 감사가 필요하다.

## 중앙 0.109 mm를 선택한 근거

2026-09-06 내려받은 [PCBWay 현재 공식 적층 HTML](https://www.pcbway.com/multi-layer-laminated-structure.html)의 298개 구조를 파싱했다. **6층 표 3/7/14**에는 inner 1 oz·잔동 70%에서 중앙 L3–L4 단일 **2116 RC58% / Dk4.45**, 원재료 0.1300 mm→압착 **0.1090 mm** 사례가 있다. 이 사례들의 외층은 2 oz이고 전체 두께와 core가 다르므로, 본 카드 전체가 동일 표준이라는 근거는 아니다.

처음 검토한 D3=0.1236 mm는 Cu+유전체 합 1.0324 mm를 보존하는 산술 목표였으나, 공개 표에서 같은 중앙 PP 사례를 찾지 못했다. 실제 공개한 중앙 두께를 근거로 **0.109 mm를 채택**했다. 외층 PP의 0.1195 mm를 중앙 압착 값으로 복사하지 않았다. [PCBWay 원재료 설명](https://www.pcbway.com/pcb_prototype/Cost_cores_Foil___Prepreg_for_PCBs.html)에도 2116의 브랜드별 0.109 / 0.115 mm가 열거되지만, 원재료 설명 자체는 특정 회로의 압착 공차를 보증하지 않는다.

D1/D5 0.0994 mm·Dk4.1과 D2/D4 유전체 0.2500 mm는 맞춤 조건으로 남는다. 0.2500 mm에 양면 35 µm Cu를 포함한 **core 총량은 0.3200 mm**다. 제조사가 이 재료와 최종 잔동률로 전체 구조를 계산하고 승인해야 한다. 6층 표 16번·74번으로 임의 치환하지 않는다.

## 최소 Cu와 손실 계산의 한계

[PCBWay의 Cu 중량 안내](https://www.pcbway.com/helpcenter/ordering_parameter_instruction/What_is_the_PCB_Copper_Weight_.html)는 1 oz를 35 µm로 표시한다. 반면 [제조업체 Summit의 IPC-6012F 설명](https://summitinterconnect.com/wp-content/uploads/2024/01/IPC-6012-Rev-F-Summit-Interconnect-10.pdf), 인쇄 p16은 1 oz 내층의 nominal 34.3 µm, 원박 minimum 30.9 µm, 공정 감량 6 µm, **완성 minimum 24.9 µm**를 제시한다. [NCAB의 설명](https://www.ncabgroup.com/faq/how-much-finished-copper-can-be-expected/)도 같은 값을 제시한다. 공급자 자료와 PDF 표를 확인했으며, 이 근거를 PCBWay가 본 주문을 수락한 것으로 해석하지 않는다.

같은 폭·길이·온도에서 내층만 비교하면 nominal 35 µm의 저항은 종전 15.2 µm의 **0.434286배**, 최소 24.9 µm에서도 **0.610442배**다. 외층·비아·접점·비드에는 이 비율을 일괄 적용하지 않는다. 실제 공유 branch network와 새 z에 따른 barrel 길이를 계산해야 한다. 임의 전류 균등분배도 보증으로 사용하지 않는다.

동료의 DRC 오류 0 `safe-wide2` 후보에 **inner 24.9 µm / outer 28 µm / barrel 16 µm**, 85°C 조건을 넣은 별도 screen은 RAW+AUX **10.099367 mV**, RAW+SERDES **8.553025 mV**다. RAW 0.1205 A, AUX 0.0805 A의 보수 할당을 썼다. AUX 허용 21.634802 mV와 비교할 때 비드·GND offset·선폭 감량·기타 공정 오차를 추가해야 한다. 이 표의 외층 28 µm와 barrel 16 µm는 **공학적 수락 조건**이며 아직 해당 주문의 제조 보증은 아니다. 최종 PCB와 공정 입력이 고정된 뒤 그 PCB SHA에 계산을 다시 연결한다.

## 완성 접점 두께와 제조 확인

Mini Card 접점은 **도금/금속화를 포함해 1.00±0.10 mm**다. Cu+유전체 1.0178 mm 및 mask 포함 모델 1.0482 mm는 공차 보증값이 아니다. 접점에는 mask가 없으며 selective Ni/Au와 제조 편차를 포함해 **0.90–1.10 mm**가 되도록 CAM 구조를 맞춘다. [PCI-SIG Mini Card Rev1.2 Fig2-6, 인쇄 p18](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf)

PCBWay의 [일반 두께 공차](https://www.pcbway.com/pcb_prototype/PCB_Manufacturing_tolerances.html)는 1 mm 이상에 ±10%를 열거하지만, 이를 계산 단면 1.0178 mm에 붙이면 최대 1.11958 mm여서 접점 상한보다 크다. nominal 1.0 mm 주문의 **최종 접점 1.00±0.10 mm**로 요구를 명확히 하고 도금 상하한과 납품 측정값을 확인한다. 45±7° bevel과 접점 끝–카드 끝 0.25 mm MAX도 별도 가공 요구로 유지한다.

계산기의 inner 1 oz / bevel 45°와 일치하므로 이전 Cu 선택의 불일치는 해소한다. 그러나 맞춤 외층/core·압착·공차·VIP·coupon 조건을 현재 가격으로 제조사가 최종 승인한 것은 아니다. 견적의 preliminary 표시를 유지한다. 실제 발주·계정 가입·업체 메시지·CAD 업로드는 이 작업에서 하지 않았다.
