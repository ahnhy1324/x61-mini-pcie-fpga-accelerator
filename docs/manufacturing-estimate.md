# 제작업체 비교와 잠정 견적

조사일: **2026-09-05, 한국 시간**. 카드 A3와 인터페이스 벤치 B1의 **기판 제작비를 부품비·실장비·배송 및 세금과 분리**한다. 아래 금액은 치수와 옵션을 입력한 공개 계산 결과이며, Gerber/CAM 검토를 마친 확정 견적이 아니다. 계정 가입, CAD/BOM 업로드, 장바구니 추가, 주문 및 결제는 하지 않았다.

[수량별 견적 비교 화면](../review/manufacturing.html)에서 5·10·20장 가격을 전환할 수 있다. 숫자와 옵션은 [견적 관찰 기록](manufacturing/quote-observations.json)에 구조화했다.

현재 선정안은 **반복 탈착용 카드에는 PCBWay를 우선 검토하고, 벤치는 JLCPCB를 우선 비교**하는 것이다. 카드의 반복 탈착용 비교안에는 경질 금도금과 모따기 가공을 선택했고 PCBWay가 이를 제공한다. 벤치는 이미 JLCPCB 적층으로 배선했고 별도의 edge finger나 filled via-in-pad가 없다. 가격 비교 결과와 CAM 적층 승인이 최종 업체 결정을 바꿀 수 있다.

## 견적에 사용한 실제 설계

| 항목 | 카드 A3 | 벤치 B1 |
|---|---|---|
| 기판 외형 | 30.00 × 50.95mm | 150.00 × 108.00mm |
| 층수 / CAD 공칭 두께 | 6층 / 1.00mm | 4층 / 1.60mm |
| 현재 기준 적층 | JLC06101H-3313 | JLC04161H-3313 |
| 외층 / 내층 구리 | 공칭 1oz / 0.5oz | 공칭 1oz / 0.5oz |
| 차동 임피던스 | PCIe·REFCLK 100Ω, USB 90Ω | Mini PCIe·REFCLK 100Ω, CEM·USB 90Ω |
| 비아 직경 / 드릴 | 0.40 / 0.20mm | 0.55 / 0.30mm |
| via-in-pad | 있음. 수지 충전 후 평탄화·동도금 필요; 최종 개수는 배선 완료 후 확정 | 없음 |
| 카드 접점 / 모따기 | 경질 금도금 비교안, 최종 기구 도면과 가공 승인 필요 | 해당 없음 |
| 비용 비교용 색 / 표면 | 녹색 mask, 흰색 silk, 실장부 ENIG | 녹색 mask, 흰색 silk, ENIG |
| 부품 데이터 | 현재 307개 footprint = 회로 항목 299개 + 구리 NetTie 8개; 실제 실장 267부품 | 53개 footprint; 실제 실장 29부품 |
| 견적 시점 상태 | 배치·배선 통합 진행 중 | 2019 track / 107 via, 미배선·DRC·parity 0 |

외형은 `Edge.Cuts` 중심선 좌표로 측정했다. KiCad bounding box가 포함하는 선 두께 0.05mm를 기판 크기에 더하지 않았다. 계산기에 치수·가공 옵션을 입력할 당시 카드 원본 SHA-256은 `01189a751d6478421e0d05cb3efeb9e48755dad806e3fb23419b15cf97a1042b`, 벤치는 `f82191691c1b502319171362d8304d9c743cbb595db46e2e503ec0e0ba2f2b65`였다. 이후 카드 열 보호 회로 및 벤치 커패시터 선정 정보를 반영했으며, 현재 원본은 아래 조립비 재계산에 기록했다. 치수와 비교용 가공 옵션은 같지만 최종 배선·제조 파일로 재견적해야 한다. 적층·배선 근거는 [카드 전원 설계](card-power-design.md), [벤치 배선 검증](bench-routing.md), [제조사 카드 적층 원본](../hardware/x61_accel/jlc-primary-sources/card-stackup-selected.json)에 있다.

**두께의 미해결 차이:** JLC 카드 적층 원본의 완성 두께 표시는 **1.03mm ±10%**, 즉 0.927–1.133mm다. 이는 현재 기구 목표인 0.9–1.1mm 보증과 동일하지 않다. 계산기에서 1.0mm를 고르는 것만으로 이 차이가 해결되지 않으므로 완성 두께를 별도 승인받아야 한다. PCBWay의 계산기 내층 기본 1oz 역시 현재 설계의 0.5oz와 다르다. `Custom stackup`과 `Impedance control`을 요청하고 실제 재료·압착 두께·구리 두께에 맞춰 폭과 간격을 재검증해야 한다.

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

PCBWay는 ENIG와 선택적 hard gold, 20°/30°/45°/60° bevel, 임피던스 제어를 제공한다. 다만 0.4/0.2mm 비아의 공칭 annular ring은 0.1mm이므로 세부 가공 등급과 완성 링 허용치를 CAM에서 확인해야 한다. [PCBWay 제작 능력](https://www.pcbway.com/capabilities.html)

## 공개 계산기 가격 기록

모든 기판 가격은 **한 장 단가가 아닌 해당 수량 전체의 USD 금액**이다. 환산은 2026-09-04 ECB 기준 EUR/USD 1.1622와 EUR/KRW 1569.38의 교차환율, **USD 1 = 약 1,350.35원**을 사용한다. 실제 카드 결제 환율·수수료 및 세관 과세환율은 다르다. [ECB 기준환율](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html)

| 업체 / 조건 | 5장 기판 | 10장 기판 | 20장 기판 | 기록 상태 |
|---|---:|---:|---:|---|
| PCBWay 카드: bevel 30° + VIP | $810.12 / 약 109.4만원 | $815.33 / 약 110.1만원 | $825.75 / 약 111.5만원 | 계산기 결과; 제작 10–11일 |
| JLCPCB 카드: ENIG + 가공 가능한 패널 | 견적 미산출 | 견적 미산출 | 견적 미산출 | 패널 크기·bevel 조건 미확정 |
| JLCPCB 벤치 | $87.18 / 약 11.8만원 | $98.98 / 약 13.4만원 | $122.48 / 약 16.5만원 | 기존 적층 기준; 제작 3–4일, 배송 미확인 |
| PCBWay 벤치 | 미확인 | 미확인 | 미확인 | 공개 계산 결과 미수집 |

PCBWay 카드 입력은 **30 × 50.95mm, 6층, 1.0mm, 3/3mil, 최소 홀 0.2mm, 녹색/흰색, 외층 1oz, 계산기 내층 1oz, 접점 hard gold Au 30µin / Ni 120µin, 실장부 ENIG 1µin, Custom stackup, Impedance control, bevel 30°, Via in pad**다. Au 30µin는 비교 견적용 선택값이며 최종 도금 도면의 확정값은 아니다. 기존 내층 0.5oz 요구와 계산기의 1oz 차이는 위 두께·적층 승인 항목에 남겨둔다. 초기 시도에서는 bevel 값이 `No`에 머물렀지만, 후속 UI 선택에서 `Yes (30°)` 적용을 확인하고 5/10/20장 모두 재계산했다. **위 현재 견적에는 30° 모따기와 VIP 옵션을 선택했다.** 최종 도면과 충전·동도금 범위는 CAM 승인 대상이다. [PCBWay 공식 계산기](https://www.pcbway.com/orderonline.aspx)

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

다음은 같은 요금표에 CAD에서 센 접점 수를 대입한 **실장 공정 일부의 예상 소계**다. 업체가 이 보드를 수락하거나 해당 금액으로 제작한다는 견적이 아니며 상한도 아니다. 열 보호 3부품과 Kelvin 구리 feature 8개가 반영된 카드의 수량은 **양면 SMT 267부품/1,163접점**, USB shell PTH 4접점, feeder 74종, leadless 14개 X-ray를 가정했다. USB 커넥터 하나가 SMT와 PTH 양쪽에 포함되므로 실장 부품은 267개다. 벤치는 단면 SMT 25부품/134접점과 PTH 전용 4부품/175접점으로 실제 실장 29부품, feeder 11종이다.

카드의 paste aperture는 1,197개다. QFN exposed pad의 여러 stencil 창을 하나의 실제 납땜 land로 묶고, 서로 떨어진 동일 번호 connector anchor는 각각 세어 접점 1,163개를 구했다. DNP 2개, testpoint 28개, edge/pogo feature 2개 및 **구리 전용 NT1–8을 제외**했다. NT에는 BOM/POS 제외 속성이 있고 paste/PTH가 없으므로 구매 부품·feeder·실장 접점에 넣지 않는다. 이 CAD 기준이 업체의 최종 청구 접점 수와 같다는 보증은 아니다.

| JLC Standard 부분 비용 모형 | 5장 | 10장 | 20장 |
|---|---:|---:|---:|
| 카드 | $245.14 / 약 33.1만원 | $289.07 / 약 39.0만원 | $332.14 / 약 44.9만원 |
| 벤치 | $87.80 / 약 11.9만원 | $104.55 / 약 14.1만원 | $138.05 / 약 18.6만원 |

소계에는 setup, stencil, feeder, rigid fixture 2개, placement 확인, SMT, 수작업 및 해당 X-ray를 넣었다. 최소 SMT $0.48/장을 적용했고 feeder 종류는 PCB의 MPN 필드가 있으면 해당 품번, 없으면 값과 footprint로 묶었다. 양면별 feeder 재설정이나 실제 조달 reel 분류는 아직 확정하지 않았다. **부품, 기판, pre-reflow·취급·포장·보관 비용의 추가 적용, 배송, 세금은 제외**했다. 패널·공정·부품 승인 후 달라진다. 계산 입력과 소계는 [assembly-cost-model.json](manufacturing/assembly-cost-model.json)에 보관한다. **PCBWay 기판값과 JLC 실장비를 합쳐 동일 업체의 완성품 견적으로 만들지 않는다.**

조립비 재계산의 카드 SHA-256은 `8ec413adcd1a2238f2f830ecb2f4c0da6b9566ba4e9c3749aed8a7811e181d04`, 벤치는 `c052e161d1450efefd093163056535b0d9e39da75821e7f3c348db3ba2a30252`다. [재현 스크립트](../scripts/calculate_assembly_cost.py)는 기존 6개 비용 시나리오를 먼저 재현한 뒤 실제 CAD를 다시 센다. `--verify-model-only`로 요금 계산만 확인할 수 있고, KiCad Python에서 `--output docs/manufacturing/assembly-cost-model.json`을 주면 수량·원본 SHA를 갱신한다. 벤치의 커패시터 품번·높이 필드 변경은 실장 수와 납땜 접점 수를 바꾸지 않았고 계산 금액도 같다. 기존 기판 가격의 관찰 기록과 옵션은 이번 조립비 재계산에서 변경하지 않았다.

부품 가격도 주문 수량 조건을 맞춰야 한다. 예를 들어 정확한 FPGA `LFE5UM-25F-8BG381C`의 DigiKey 공개 페이지는 조사 시점에 비재고 주문품이며 **90개 가격 $34.727/개**만 표시했다. 이를 5개 구매 단가로 적용하지 않는다. 소량 부품 조달·재고 확인 전에는 완성 카드의 부품비 범위를 임의로 제시하지 않는다. [DigiKey 해당 FPGA](https://www.digikey.com/en/products/detail/lattice-semiconductor-corporation/LFE5UM-25F-8BG381C/5358097)

PCBWay 조립 계산기는 기판과 부품비를 별도로 취급하고 파일 검토 후 정확한 비용을 정한다. 따라서 bare-PCB 가격에 홈페이지의 “조립 시작가”만 더해 완성품 예산으로 사용하지 않는다. [PCBWay 조립 견적](https://www.pcbway.com/quotesmt.aspx?f=ff)

주요 IC·커넥터와 Pi·전원·FFC의 공개 재고 및 가격은 [부품 조달 확인](manufacturing/component-price-check.md)에 따로 기록했다. 5장분 일부 소계는 벤치 4종 $39.33, 카드 전원 IC 3종 $29.52이며 전체 BOM이나 완성품 가격이 아니다. FT232HQ의 현재 품절과 FPGA 소량 재고 재확인도 이 문서에 표시했다.

## 배송·세금과 총액 계산

PCBWay 카드의 한국행 SF Express는 **5/10/20장 모두 $10.15, 약 13,706원 / 3–5영업일**로 표시되었다. 5장 화면에는 DHL **$21.96 / 3–5일**, FedEx IP **$16.15 / 4–7일**도 있었다. 20장 기준 기판 $825.75 + SF $10.15 = **$835.90, 약 112.9만원**이다. 부품·실장·세금은 빠져 있다. 이는 운송 예상이며 제조 10–11일과 별도다. 조립 여부·주소·패널·중량이 달라지면 다시 계산하며, 다른 업체나 PCBA에도 동일하게 적용하지 않는다. [PCBWay 계산기](https://www.pcbway.com/orderonline.aspx)

예산 합계는 `기판 + 부품 + 실장·검사·치구 + 국제운임·보험 + 관세·부가세·통관비 + 결제수수료`다. 아직 숫자가 없는 항목을 0원으로 간주하지 않는다. 한국 수입 부가세의 일반 계산식은 과세가격에 관세 등 해당 세액을 더한 금액의 10%이며, 과세가격에는 국제 운임·보험 등이 포함된다. 실제 관세율·면세 여부는 물품 분류와 수입 조건에 따라 정해지므로 이 문서에서는 PCB/PCBA를 임의 세번으로 확정하거나 무조건 면세로 처리하지 않는다. [관세청 예상세액 안내](https://customs.go.kr/kcs/ad/tax/BuyTaxCalculation.do)

## 확정 견적으로 바꾸는 조건

1. 카드 최종 배선·filled VIP 목록과 적층/완성 두께/접점 도금·bevel 도면을 고정한다.
2. 동일 수량과 동일 제조 옵션으로 기판 비용을 다시 계산하고, 옵션 변경 차액을 기록한다.
3. 승인된 제조 파일·BOM·좌표 데이터로 CAM 및 부품 조달·양면 실장·검사 견적을 받는다. 이번 조사에서는 파일을 전송하지 않았다.
4. 한국 배송지와 수입 조건에 맞는 운임·세금·통관비를 합산한다. 최종 발주는 별도의 작업이다.
