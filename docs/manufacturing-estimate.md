# 제작업체 비교와 잠정 견적

저상형 A3와 B1.9의 최신 구매 BOM에 적용한 5·10·20장 합산 계획값, FPGA·정밀저항 조달 제약과 독립 호스트 비용은 [현행 A3와 B1.9 예산](manufacturing/current-board-budget.md)에 있다.


현행 **TPS259470A 저상형 A3**의 공구 직경과 144개 소구경 비아·40개 Type VII 검사에는 [현행 제작·조립 검토](manufacturing/a3-tps3898-rfq.md)와 [현행 비아 원자료](data/a3-tps3898-drill-envelope.json)를 사용한다. 아래 140개 비아·39개 Type VII 표는 이전 TPS2553 시험판의 계산 기록이다.

## TPS2553 A3와 B1의 견적 및 업체 선정

이 페이지에서 A3는 메인 브랜치의 TPS2553 8층 판본을 가리킨다. TPS259470A 저상형과 TMP303C의 BOM·CAM은 각 시험 ZIP에서 확인한다. [저상형 시험판](a3-u2-low-profile.md)

A3는 **PCBWay Advanced PCB**, B1은 **JLCPCB**를 기준으로 비교했다. PCBWay에서 A3 현행 8층, 1.0 mm급, 최소 CAD 홀 0.15 mm에 맞춰 공개 계산기를 실행했다. B1 가격은 2026-09-05 관측 이력이다. A3는 2026-12-05에 조사했고, 한화는 2026-12-04 ECB 교차환율 **$1 ≈ 1,319.85원**을 적용했다. [공개 계산기](https://www.pcbway.com/HighQualityOrderOnline.aspx) · [ECB 환율 발표 자료](https://www.bancaditalia.it/compiti/operazioni-cambi/cambio/cambi_rif_20261204/?com.dotmarketing.htmlpage.language=1)

| 수량 | A3 PCBWay 기판 | 한국 DHL | A3 기판과 운임 | B1 JLCPCB 기판 이력 |
| ---: | ---: | ---: | ---: | ---: |
| 5장 | 946.58 | 22.00 | **968.58 / 약 127.8만원** | 87.18 |
| 10장 | 954.25 | 22.00 | **976.25 / 약 128.9만원** | 98.98 |
| 20장 | 969.58 | 22.00 | **991.58 / 약 130.9만원** | 122.48 |

A3 계산기 표시는 생산 11–12일과 DHL 운송 3–5영업일이다. 마감은 접점 Au 30 µin/Ni 120 µin과 실장부 ENIG 2 µin이며, 45° 베벨, 내·외층 1 oz, 맞춤 적층, 임피던스 관리, Via in pad, 임피던스 및 단면 검사 보고서를 선택했다. 최종 도면을 검토한 업체 가격, 부품·실장·세금은 별도다. 제조 데이터는 로컬에서 준비했다. [수량별 검토 화면](../review/manufacturing.html) · [옵션과 체크 내역](manufacturing/quote-observations.json)

**[현행 A3 CAM·견적 ZIP](../review/a3-routed-cam-rfq.zip)**은 현재 원본의 Gerber 15개, Excellon 2개, IPC-D-356, 적층도 및 Type VII 검토 대상 166개 좌표를 담는다. 업체에서 도금 후 0.90–1.10 mm 접점 두께, 베벨 단면, 완성 동박, 0.15 mm 홀 충전·동 캡과 임피던스 실측을 회신하도록 [영문 가공 명세](manufacturing/a3-routed-cam-rfq.md)에 기록했다.

**[현행 B1.2 CAM·조립 견적 ZIP](../review/b1-cam-assembly-rfq.zip)**에 4층 Gerber, PTH/NPTH Drill, IPC-D-356, BOM 35개와 SMT·관통홀 배치 좌표를 담았다. B1.2은 단면 SMT 31부품/152접점, PTH 4부품/175접점과 임시 feeder 14종이다. 기존 공개 조립 요율에 대입한 작업비 소계는 5/10/20장에 $92.39/$109.14/$142.64다. 기판·부품·배송·세금은 별도다. 위 표의 기판값은 기존 가격 이력이다. [B1.2 계산 입력](manufacturing/assembly-cost-model.json) [영문 제작·실장 명세](manufacturing/b1-review-package.md)

## 실제 도면 기준으로 확인할 가공 조건

| 조건 | 현행 A3 CAD와 업체 비교 |
| --- | --- |
| 완성 접점 두께 | CAD의 동박+유전체 1.0188 mm에 최소 Au/Ni를 양면에 적용하면 1.02642 mm다. 최대 1.10 mm까지 여유는 0.07358 mm이며, 유전체 압착과 도금 최대치를 합친 공차는 공급사 확인이 필요하다. |
| 키와 베벨 | 키 폭 1.50 mm는 PCBWay 공개 분리 베벨 간격 5 mm보다 작다. 공개 모따기 높이 공차 ±0.127 mm를 삽입축 길이에 적용하면 양의 베벨 길이와 0.25 mm 완성 접점 이격을 함께 보증할 수 없다. 각 면의 삽입축 베벨 길이 **0.15 ±0.05 mm**로 가공 가능한지와 공구 진입·이탈 경로를 확인한다. [가공 확대 도면](../review/assets/manufacturing/a3-contact-bevel.svg) |
| 최소 홀·충전 | Ø0.15 mm CAD 비아 140개 중 39개는 Type VII 충전·동 캡 대상이다. Ø0.15 mm를 가공 툴로 해석하고 홀 벽을 16 µm 도금하면 개구는 도금 후 약 Ø0.118 mm다. 업체가 공개한 Ø0.15 mm 완성 홀 및 최소 CNC 충전 조건을 적용할 때는 가공 전·도금 후·수지 충전 후의 치수 정의를 명확히 해야 한다. |
| USB-C 슬롯 | 네 슬롯의 CAD 치수는 0.50 × 1.80 mm 두 개와 0.50 × 2.05 mm 두 개다. 슬롯 폭의 도금 보정과 실드 탭 삽입 공차를 확인한다. |

이전 TPS2553 A3의 Ø0.15 mm 비아 140곳 중 50곳에 Ø0.390 mm 랜드를 사용했다. 이 중 22곳은 Type VII다. FPGA 전면 접지도 정리한 TPS2553 판에서 작은 비아만 Ø0.182 mm로 보정한 KiCad 복제는 환형 링 **90건**, 홀–동박 **207건**이다. Ø0.190 mm 복제는 환형 링 90건, 홀–동박 205건이다. 두 복제 모두 홀–홀 위반은 0건이다. [TPS2553 보정 시험](data/a3-drill-compensation-trials.json) · [비아 랜드 확대](data/a3-via-land-review.json)

### 보정 드릴과 두 랜드 규격의 치수 여유

Gerber X2 8개 동박층마다 Ø0.350 mm 랜드 90개와 Ø0.390 mm 랜드 50개를 확인했다. Excellon의 PTH·NPTH 홀과 슬롯 651개를 CAD의 지름·좌표·슬롯 축과 대조했다. 가장 큰 CAD–Excellon 중심차는 0.675 µm다. Ø0.15 mm 비아 중 39곳이 Type VII 대상이며 모재 드릴, 도금 직후 내경, 수지 충전과 동 캡을 순서대로 검토한다. [140개 좌표별 CSV](data/a3-drill-envelope.csv) · [보정 위치 지도](../review/assets/manufacturing/a3-drill-envelope.svg)

| Ø0.150 mm 설계 홀에 적용한 공구 | Ø0.150 mm 개구가 되는 예시 홀 벽 도금 | Ø0.350 / Ø0.390 mm 랜드 명목 링 | 3 mil 링까지 남는 반경 여유¹ | 두 비아 클래스 보정 시 최소 홀–홀 이격 |
| ---: | ---: | ---: | ---: | ---: |
| 0.182 mm | 16 µm | 0.084 / 0.104 mm | 7.3 / 27.3 µm | 0.26800 mm |
| 0.190 mm | 20 µm | 0.080 / 0.100 mm | 3.3 / 23.3 µm | 0.26000 mm |
| 0.200 mm | 25 µm | 0.075 / 0.095 mm | −1.7 / 18.3 µm | 0.25000 mm |

¹ 공구 외경 기준 환형 링에서 Ø0.150 mm 비아의 최대 Excellon 중심차 0.5 µm를 차감했다. PCBWay 공개표의 3 mil을 계산 기준으로 사용했다. 실제 공급사의 링 측정 기준, 홀 벽 도금의 상한, 내층 등록과 식각 공차는 개별 승인이 필요하다. 반경 손실을 20 µm로 가정하면 Ø0.182 mm 공구에는 Ø0.3744 mm 랜드가 필요하다. 고정된 주변 동박과 0.130 mm를 띄우면서 해당 크기로 확대할 공간이 부족한 곳은 **45개**, 그중 **Type VII 8개**다. [PCBWay Advanced 공정표](https://www.pcbway.com/advanced-pcb-capabilities.html) · [Type VII 공정](https://www.pcbway.com/pcb_prototype/PCB_Via_Covering.html)

두 규격에 +32 µm를 적용하면 전체 최소 홀 간격은 **0.26800 mm**이며 홀–홀 위반은 0건이다. +50 µm의 최솟값은 명목 기준과 같은 0.25000 mm다. 두 규격을 +32 µm 보정한 복제의 KiCad 보고서에는 환형 링 199건이 기록됐으며, 원형 랜드와 공구 치수 전수 계산에서는 프로젝트의 명목 링 0.100 mm에 미달한 비아가 **595개**다. 여기에 Ø0.232 mm 공구와 Ø0.400 mm 랜드를 쓴 큰 비아 505개가 포함된다. TPS2553 배포 원본의 DRC·미연결·회로도 대조는 각각 0건이다. Ø0.182 mm 공구에서 타 넷 동박까지의 명목 최단 거리는 0.214 mm다. [TPS2553 공구별 계산](data/a3-drill-envelope.json) · [KiCad 보고와 전수 치수 비교](data/a3-drill-compensation-trials.json)

PCBWay 공개 계산값에는 이 특수 가공의 수락 여부가 확인되지 않았다. Eurocircuits의 특수 45° 베벨 조건에서 내층 동박 최소 이격은 1.00 mm이고 A3는 **1.55 mm**다. 같은 지침의 접점 뿌리 기준 2.00 mm 이격에 비해 A3 최인접 외층 비접점 패드는 **2.28 mm**, 도금 비아 홀은 **0.25 mm**다. Eurocircuits를 검토할 경우 이 비아에 해당 조건이 적용되는지와 예외 공정을 확인해야 한다. 0.15 mm Type VII와 0.50 mm 도금 슬롯도 함께 검토한다. ALLPCB 공개표의 최소 도금 슬롯 폭은 0.70 mm다. [PCBWay 공정 한계](https://www.pcbway.com/advanced-pcb-capabilities.html) · [PCBWay 베벨 공차](https://www.pcbway.com/helpcenter/ordering_parameter_instruction/Edge_Connector.html) · [Eurocircuits 특수 베벨](https://www.eurocircuits.com/technical-guidelines/pcb-design-guidelines/edge-connectors/) · [ALLPCB 가공 능력](https://www.allpcb.com/advanced_pcb_manufacturing_capability.html) · [TPS2553 접점·비아 검사 수치](data/a3-routed-fabrication-edge.json)

## 과거 계산기에 입력한 설계

| 항목 | 과거 6층 카드 A3 | 벤치 B1 |
|---|---|---|
| 기판 외형 | 30.00 × 50.95mm | 150.00 × 108.00mm |
| 층수 / CAD 공칭 두께 | 6층 / 1.00mm | 4층 / 1.60mm |
| 현재 기준 적층 | PCBWay 맞춤 6층 요구: 외측 .0994mm / core .250mm / 중앙2116 .109mm | JLC04161H-3313 |
| 외층 / 내층 구리 | 공칭 1oz / 1oz; 내층 완성 최소24.9µm 요구 | 공칭 1oz / 0.5oz |
| 차동 임피던스 | PCIe·REFCLK 100Ω, USB 90Ω | Mini PCIe·REFCLK 100Ω, CEM·USB 90Ω |
| 비아 직경 / 드릴 | 0.40 / 0.20mm | 0.55 / 0.30mm |
| via-in-pad | 있음. 수지 충전 후 평탄화·동도금 필요; 최종 개수는 배선 완료 후 확정 | 없음 |
| 카드 접점 / 모따기 | 경질 금도금 비교안, 최종 기구 도면과 가공 승인 필요 | 해당 없음 |
| 비용 비교용 색 / 표면 | 녹색 mask, 흰색 silk, 실장부 ENIG | 녹색 mask, 흰색 silk, ENIG |
| 부품 데이터 | 현재 307개 footprint = 회로 항목 299개 + 구리 NetTie 8개; 실제 실장 267부품 | 53개 footprint; 실제 실장 29부품 |
| 견적 시점 상태 | 배치·배선 통합 진행 중 | 2019 track / 107 via, 미배선·DRC·parity 0 |

외형은 `Edge.Cuts` 중심선 좌표로 측정했다. KiCad bounding box가 포함하는 선 두께 0.05mm를 기판 크기에 더하지 않았다. 계산기에 치수·가공 옵션을 입력할 당시 카드 원본 SHA-256은 `01189a751d6478421e0d05cb3efeb9e48755dad806e3fb23419b15cf97a1042b`, 벤치는 `f82191691c1b502319171362d8304d9c743cbb595db46e2e503ec0e0ba2f2b65`였다. 이후 카드 열 보호 회로 및 벤치 커패시터 선정 정보를 반영했으며, 현재 원본은 아래 조립비 재계산에 기록했다. 치수와 비교용 가공 옵션은 같지만 최종 배선·제조 파일로 재견적해야 한다. 적층·배선 근거는 [카드 전원 설계](card-power-design.md), [벤치 배선 검증](bench-routing.md), [제조사 카드 적층 원본](../hardware/x61_accel/jlc-primary-sources/card-stackup-selected.json)에 있다.

**맞춤 적층의 제조 승인 조건:** 카드 내층을1oz, 중앙2116 유전체를0.109mm로 선택했다. 금속 양 표면 사이 명목 합계1.0178mm, mask 포함 CAD 모델1.0482mm이며, 접점의 도금 포함 완성 두께는1.00±0.10mm를 요구한다. 공개 계산기의 내층1oz와 동박 중량은 같지만 외측 .0994mm와 core .250mm 조합, 내층 완성동박 최소24.9µm, 실제 재료와 압착 두께는 CAM 승인을 받아야 한다. 원래 JLC의1.03mm±10% 조건을 현재 제조 요구로 사용하지 않는다. [적층 선택 근거](card-stackup-selection.md), [제조 도면](card-fabrication-requirements.md).

## 업체별 적합성

| 쟁점 | JLCPCB | PCBWay | 이번 설계에 미치는 영향 |
|---|---|---|---|
| 경질 금도금 | electroplated hard gold 미제공 | ENIG + 선택적 hard gold 제공 | 카드 반복 탈착용 후보는 PCBWay |
| 폭 30mm 카드의 모따기 | 단일판 또는 패널의 양변 ≥50mm 조건 | edge connector와 bevel 옵션 제공 | JLC는 패널 도면과 finger 접근성 검토 필요 |
| filled/capped VIP | 6층 이상 지원; 작은 드릴/비아 조합은 추가비 가능 | resin-filled/capped 및 VIP 별도 옵션 | 카드에 필요, 벤치에 불필요 |
| 임피던스 | 현재 설계에 사용한 공식 적층 존재 | 제어 가능하나 동일 적층 보장 아님 | 제조사 변경 시 계산·coupon 조건 재승인 |

JLCPCB는 경질 금도금 미제공을 명시한다. ENIG 접점은 같은 도금 공정이 아니므로 경질 금도금 견적의 저가 대체품으로 합산하지 않는다. [JLCPCB hard-gold 안내](https://jlcpcb.com/blog/hard-gold-pcb-finish)

JLCPCB의 gold finger 안내는 chamfer 대상 단일판 또는 패널에 양변 50mm 이상을 요구하고, 패널 안쪽 V-cut에 접한 finger는 chamfer할 수 없다고 설명한다. 따라서 카드 30 × 50.95mm를 그대로 입력한 ENIG 기판 가격은 완성된 chamfer 카드 가격이 아니다. 최소 50mm 이상의 패널에 finger edge를 외곽으로 유지하는 별도 패널 설계가 필요하다. [JLCPCB gold fingers](https://jlcpcb.com/help/article/jlcpcb-gold-fingers)

JLCPCB는 6층 이상에서 filled/capped via와 via-in-pad를 지원하지만, 0.2/0.25mm 드릴에 via 직경 0.45mm 미만인 조합은 추가비 대상으로 안내한다. 현재 카드의 0.4/0.2mm 비아가 이 조건에 들어간다. [JLCPCB 제작 능력](https://jlcpcb.com/capabilities/pcb-capabilities)

PCBWay는 ENIG와 선택적 hard gold, 20°/30°/45°/60° bevel, 임피던스 제어를 제공한다. 다만 0.4/0.2mm 비아의 공칭 annular ring은 0.1mm이므로 세부 가공 등급과 완성 링 허용치를 CAM에서 확인해야 한다. [PCBWay 제작 능력](https://www.pcbway.com/capabilities.html) 카드의 최종 모따기 목표는 Mini Card 도면에 따라45°±7°다.

## 과거 공개 계산기 가격 기록

모든 기판 가격은 **한 장 단가가 아닌 해당 수량 전체의 USD 금액**이다. 환산은 2026-09-04 ECB 기준 EUR/USD 1.1622와 EUR/KRW 1569.38의 교차환율, **USD 1 = 약 1,350.35원**을 사용한다. 실제 카드 결제 환율·수수료 및 세관 과세환율은 다르다. [ECB 기준환율](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html)

| 업체 / 조건 | 5장 기판 | 10장 기판 | 20장 기판 | 기록 상태 |
|---|---:|---:|---:|---|
| PCBWay 과거 6층 카드: bevel 45° + VIP | $810.12 / 약 109.4만원 | $815.33 / 약 110.1만원 | $825.75 / 약 111.5만원 | 6층 계산기 이력; 제작 10–11일 |
| PCBWay 현재 8층 카드 / 최소 드릴0.15mm | 위 현행 표 참조 | 위 현행 표 참조 | 위 현행 표 참조 | 2026-12-05 잠정 계산 |
| JLCPCB 카드: ENIG + 가공 가능한 패널 | 견적 미산출 | 견적 미산출 | 견적 미산출 | 패널 크기·bevel 조건 미확정 |
| JLCPCB 벤치 | $87.18 / 약 11.8만원 | $98.98 / 약 13.4만원 | $122.48 / 약 16.5만원 | 기존 적층 기준; 제작 3–4일, 배송 미확인 |
| PCBWay 벤치 | 미확인 | 미확인 | 미확인 | 공개 계산 결과 미수집 |

PCBWay 카드 입력은 **30 × 50.95mm, 6층, 1.0mm, S1000H TG150, 3/3mil, 최소 홀0.2mm, 녹색/흰색, 외층1oz, 계산기 내층1oz, 접점 hard gold Au30µin/Ni120µin, 실장부 ENIG1µin, Custom stackup, Impedance control, bevel45°, Via in pad**다. 2026-09-06 실제 UI의45° 선택과 수량별 계산 완료 가격을 확인했다. 이전30° 관측과 가격 차이는 없었다. 내층1oz는 변경한 설계 요구와 같지만 유전체 두께·완성동박 하한·최종 VIP 목록의 CAM 승인이 남아 있어 맞춤 적층의 확정 가격으로 사용하지 않는다. [제조 요구와 단면도](card-fabrication-requirements.md)에 도금 포함 접점 두께1.00±0.10mm, bevel45°±7°,100/90Ω,VIP 가공 조건을 기록했다. [PCBWay 공식 계산기](https://www.pcbway.com/orderonline.aspx)

이 카드 가격에서 5장을 10장으로 늘리는 차액은 $5.21에 불과하다. 이는 이 조건의 가격이 수량에 단순 비례하지 않는다는 관찰이며, 특정 공정에 고정비 얼마가 배분되었다는 증거는 아니다. PCBWay는 VIP에 수지 충전 및 도금 공정이 추가되어 시간과 비용이 늘어난다고 설명하고, 계산기에서는 특별 옵션의 추가비가 파일 검토 후 바뀔 수 있다고 안내한다. 초기의 All vias filled 조건을 Via in pad로 바꾸고 30° bevel을 적용한 후에도 5장 $810.12는 동일했다. 이 비교에서 가격 차이는 $0이었으며, 각 공정의 내부 고정비가 0이라는 뜻은 아니다. 최초 옵션과 가격도 견적 JSON의 history에 보존했다. [PCBWay VIP 공정](https://www.pcbway.com/pcb_prototype/PCB_Via_in_Pad.html), [가격 구성 설명](https://www.pcbway.com/pcb_prototype/Talking_about_the_Composition_of_PCB_Price.html)

PCBWay의 공개 안내상 gold finger와 bevel 자체는 추가비가 없지만, 이를 **경질 금도금 두께와 VIP까지 무료라는 의미로 해석하지 않는다**. [PCBWay bevel 주문 안내](https://www.pcbway.com/helpcenter/ordering_parameter_instruction/If_my_design_include_gold_finger_and_I_need_to_do_bevelling__what_should_I_do_.html)

다른 옵션을 기준값으로 복구하면서 하나씩 바꾼 5장 계산에서는 다음 차액을 확인했다. **가공을 빠뜨린 조건을 현재 설계의 주문 대안으로 제시하지 않는다.**

| 5장 조건 변경 | 변경 후 기판값 | 기준 $810.12 대비 | 해석 |
|---|---:|---:|---|
| All vias filled → Via in pad | $810.12 | $0.00 | 가공 범위 선택 차액 없음. 최종 VIP 범위 승인 필요 |
| Custom stackup만 해제 | $810.12 | $0.00 | 화면 차액 없음. 실제 적층 승인이 불필요하다는 의미 아님 |
| Via in pad만 해제 | $668.12 | −$142.00 | VIP 옵션의 가격 영향. 현재 보드는 해당 공정 필요 |
| 접점만 Hard gold 30µin → ENIG 1µin | $478.79 | −$331.33 | VIP·Custom·30° bevel 유지. 도금 내구 사양이 다름 |

JLCPCB 벤치 5장 입력은 **150 × 108mm, 4층, 1.6mm, JLC04161H-3313, 외층 1oz/내층 0.5oz, ENIG 1µin, 임피던스 ±10%, 최소 홀 0.3mm, 일반 plugged via, 외형 ±0.1mm**다. $87.18은 engineering $25 + ENIG $18.30 + board $10 + impedance $32.84 + production-file 확인 $1.04의 합계이며, 화면 무게는 0.40kg였다. 10장 $98.98의 내역은 $25 + $20.20 + $19.90 + $32.84 + $1.04, 20장 $122.48은 $25 + $23.90 + $39.70 + $32.84 + $1.04다. 10/20장 무게는 0.68/1.25kg, 제작 기간은 모두 3–4일로 표시되었다. 부품·실장이나 한국 배송비가 포함된 금액은 아니다. 국가 선택 목록이 표시되지 않아 한국 배송 계산을 완료하지 못했다. [JLCPCB 공식 계산기](https://cart.jlcpcb.com/quote)

## 부품과 실장 비용

현재 5/10/20장 **완성 PCBA 총액은 미확정**이다. 양면 BGA/QFN 조립, 구매 가능한 정확한 품번, DNP 제외, connector 수작업, panel/tooling과 검사 조건이 필요하다. [카드 BOM](../hardware/x61_accel/bom-a2.csv)과 [벤치 BOM](../hardware/pcie_interface_bench/bom.csv)의 footprint 개수를 그대로 실장 수량이나 solder-joint 수량으로 사용하지 않는다. FPGA 소프트웨어·bitstream 작성 및 기능 검증 비용은 이번 범위에서 제외한다.

JLCPCB의 2026-08-20 공개 요금표에서 Standard 양면 조립의 setup $51.12와 stencil $16.42를 더하면 **$67.54, 약 91,203원**이다. 이는 고정비 중 두 항목만의 합계다. SMT 기본 단가는 $0.0016/joint, feeder는 $1.53/종이며, 부품·X-ray·치구·수작업·취급 비용 등은 별도다. 5/10/20장 전체 조립비나 완성품 단가로 제시하지 않는다. [JLCPCB PCBA 요금표](https://jlcpcb.com/help/article/pcb-assembly-price)

다음은 9월에 같은 요금표에 당시 CAD에서 센 접점 수를 대입한 **실장 공정 일부의 예상 소계**다. 업체가 이 보드를 수락하거나 해당 금액으로 제작한다는 견적이 아니며 상한도 아니다. 열 보호 3부품과 Kelvin 구리 feature 8개가 반영된 카드의 수량은 **양면 SMT 267부품/1,163접점**, USB shell PTH 4접점, feeder 74종, leadless 14개 X-ray를 가정했다. USB 커넥터 하나가 SMT와 PTH 양쪽에 포함되므로 실장 부품은 267개다. 벤치는 단면 SMT 25부품/134접점과 PTH 전용 4부품/175접점으로 실제 실장 29부품, feeder 11종이다.

카드의 paste aperture는 1,197개다. QFN exposed pad의 여러 stencil 창을 하나의 실제 납땜 land로 묶고, 서로 떨어진 동일 번호 connector anchor는 각각 세어 접점 1,163개를 구했다. DNP 2개, testpoint 28개, edge/pogo feature 2개 및 **구리 전용 NT1–8을 제외**했다. NT에는 BOM/POS 제외 속성이 있고 paste/PTH가 없으므로 구매 부품·feeder·실장 접점에 넣지 않는다. 이 CAD 기준이 업체의 최종 청구 접점 수와 같다는 보증은 아니다.

| JLC Standard 부분 비용 모형 | 5장 | 10장 | 20장 |
|---|---:|---:|---:|
| 카드 | $245.14 / 약 33.1만원 | $289.07 / 약 39.0만원 | $332.14 / 약 44.9만원 |
| 벤치 | $87.80 / 약 11.9만원 | $104.55 / 약 14.1만원 | $138.05 / 약 18.6만원 |

소계에는 setup, stencil, feeder, rigid fixture 2개, placement 확인, SMT, 수작업 및 해당 X-ray를 넣었다. 최소 SMT $0.48/장을 적용했고 feeder 종류는 PCB의 MPN 필드가 있으면 해당 품번, 없으면 값과 footprint로 묶었다. 양면별 feeder 재설정이나 실제 조달 reel 분류는 아직 확정하지 않았다. **부품, 기판, pre-reflow·취급·포장·보관 비용의 추가 적용, 배송, 세금은 제외**했다. 패널·공정·부품 승인 후 달라진다. 계산 입력과 소계는 [assembly-cost-model.json](manufacturing/assembly-cost-model.json)에 보관한다. **PCBWay 기판값과 JLC 실장비를 합쳐 동일 업체의 완성품 견적으로 만들지 않는다.**

조립비 재계산의 카드 SHA-256은 `8ec413adcd1a2238f2f830ecb2f4c0da6b9566ba4e9c3749aed8a7811e181d04`, 벤치는 `c052e161d1450efefd093163056535b0d9e39da75821e7f3c348db3ba2a30252`다. [재현 스크립트](../scripts/calculate_assembly_cost.py)는 기존 6개 비용 시나리오를 먼저 재현한 뒤 실제 CAD를 다시 센다. `--verify-model-only`로 요금 계산만 확인할 수 있고, KiCad Python에서 `--output docs/manufacturing/assembly-cost-model.json`을 주면 수량·원본 SHA를 갱신한다. 벤치의 커패시터 품번·높이 필드 변경은 실장 수와 납땜 접점 수를 바꾸지 않았고 계산 금액도 같다. 위 9월 이력은 당시 PCB의 수치다. 현행 A3에서 SMT 269부품, 1,168접점, 페이스트 개구 1,207개, 수작업 PTH 4접점, 임시 feeder 92종을 확인했다. 같은 공개 요금 모형의 공정 일부 소계는 5/10/20장 기준 **$280.07 / $331.39 / $379.64**다. [현행 계산](manufacturing/assembly-cost-model.json) · [조립 견적 BOM·CPL 및 조달 검토](manufacturing/a3-routed-procurement.md)

부품 가격은 실제 주문 수량 단계에 맞춘다. FPGA의DigiKey90개 가격을5개 단가로 쓰지 않으며, 아래 전체 부품비 범위에서는 Mouser의MOQ1 색인 가격을 조건부 계획값으로 사용했다. 품절·이전 색인과 대표 수동소자 예산을 분리해 계산하며, 조달 가능한 확정 견적이나 상한으로 표시하지 않는다. [현재 부품 가격·범위 근거](manufacturing/component-price-check.md)

PCBWay 조립 계산기는 기판과 부품비를 별도로 취급하고 파일 검토 후 정확한 비용을 정한다. 따라서 bare-PCB 가격에 홈페이지의 “조립 시작가”만 더해 완성품 예산으로 사용하지 않는다. [PCBWay 조립 견적](https://www.pcbway.com/quotesmt.aspx?f=ff)

당시 299행 BOM(명시MPN49행/21종)은 DNP2·구리 기능30행을 제외해 카드당267개를 실장한다. [전체 부품비 계산](manufacturing/component-price-check.md)은90개 Ref의 표시단가와177개 Ref의 대표가격 예산을 합쳐 **5장 $489.78–630.84, 10장 $881.46–1,255.19, 20장 $1,735.23–2,510.37**(원화 5장 66.1–85.2만원 / 10장 119.0–169.5만원 / 20장 234.3–339.0만원)로 산정했다. 기판·실장·배송·세금·임의 여분은 제외하며, R12 최소 주문10개 때문에5장 시나리오에서 남는5개 비용은 포함했다. R115의 실제 품번 선정을 반영해 Stackpole10k는 카드당10개를 합산했다. 대표177개는 정확한 선정품 견적이 아니며, 표시가격 중 품절·이전 색인도 구분했다. 벤치4종 $39.33은2026-09-05 관측 이력이다. **현행 A3 기판의 공개 계산값은 이 문서 상단에 있으며, 완성 PCBA 총액은 미확정이다.**

## 배송·세금과 총액 계산

PCBWay 카드의 한국행 SF Express는 **5/10/20장 모두 $10.15, 약 13,706원 / 3–5영업일**로 표시되었다. 5장 화면에는 DHL **$21.96 / 3–5일**, FedEx IP **$16.15 / 4–7일**도 있었다. 20장 기준 기판 $825.75 + SF $10.15 = **$835.90, 약 112.9만원**이다. 부품·실장·세금은 빠져 있다. 이는 운송 예상이며 제조 10–11일과 별도다. 조립 여부·주소·패널·중량이 달라지면 다시 계산하며, 다른 업체나 PCBA에도 동일하게 적용하지 않는다. [PCBWay 계산기](https://www.pcbway.com/orderonline.aspx)

예산 합계는 `기판 + 부품 + 실장·검사·치구 + 국제운임·보험 + 관세·부가세·통관비 + 결제수수료`다. 아직 숫자가 없는 항목을 0원으로 간주하지 않는다. 한국 수입 부가세의 일반 계산식은 과세가격에 관세 등 해당 세액을 더한 금액의 10%이며, 과세가격에는 국제 운임·보험 등이 포함된다. 실제 관세율·면세 여부는 물품 분류와 수입 조건에 따라 정해지므로 이 문서에서는 PCB/PCBA를 임의 세번으로 확정하거나 무조건 면세로 처리하지 않는다. [관세청 예상세액 안내](https://customs.go.kr/kcs/ad/tax/BuyTaxCalculation.do)

## 확정 견적으로 바꾸는 조건

1. 카드 최종 배선·filled VIP 목록과 적층/완성 두께/접점 도금·bevel 도면을 고정한다.
2. 동일 수량과 동일 제조 옵션으로 기판 비용을 다시 계산하고, 옵션 변경 차액을 기록한다.
3. 승인된 제조 파일·BOM·좌표 데이터로 CAM 및 부품 조달·양면 실장·검사 견적을 받는다. 이번 조사에서는 파일을 전송하지 않았다.
4. 한국 배송지와 수입 조건에 맞는 운임·세금·통관비를 합산한다. 최종 발주는 별도의 작업이다.
