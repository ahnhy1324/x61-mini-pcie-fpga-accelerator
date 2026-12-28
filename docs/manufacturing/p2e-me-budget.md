# E.1h 가속카드와 B1.14-ME 지그 제작 예산

**설계 검토용 추정치이며 발주 보류 상태다.** 새 KiCad 패키지의 실장품과 납땜 접점을 다시 세었다. 기판은 이전에 같은 크기와 층수로 계산한 가격을 대입했다. 적용할 수 있는 부품 단가와 특수 공정비는 견적을 받아야 한다. 업체에 이 판본을 전송하거나 주문하지 않았다.

[수량과 조달 조건 비교](../../review/manufacturing.html#p2e-budget) · [품번별 단가와 참조번호](../data/p2e-me-budget.json) · [카드 제조 검토서](a3-p2e-rfq.md) · [지그 조립 구분](b1-14-me.md)

## 예상액

금액은 USD로 표시한 주문 전체 소계다. **가속카드 5장과 지그 5장은 합계 $2,720.43–2,838.19**다. 카드와 지그는 따로 주문하며 수량을 다르게 선택할 수 있다. 예를 들어 카드 10장과 지그 5장은 $3,229.17–3,426.93이다. 다음 표에서는 정밀저항 잔량을 다른 주문에 쓸 수 있는 조립사가 실제 소모량만 청구하고 FPGA를 소량으로 살 수 있다고 가정한다.

| 설계 | 수량 | 기판 | 반영한 운임 | 양면 실장 | 부품 | 소계 |
|---|---:|---:|---:|---:|---:|---:|
| E.1h | 5 | 946.58 | 22 | 324.58–346.00 | 615.32–680.16 | **1,908.48–1,994.74** |
| E.1h | 10 | 954.25 | 22 | 354.54–375.96 | 1,086.43–1,231.27 | **2,417.22–2,583.48** |
| E.1h | 20 | 969.58 | 22 | 451.25–472.67 | 2,137.76–2,430.48 | **3,580.59–3,894.73** |
| B1.14-ME | 5 | 87.18 | 별도 | 229.72–234.31 | 495.05–521.96 | **811.95–843.45** |
| B1.14-ME | 10 | 98.98 | 별도 | 247.94–252.53 | 833.83–896.92 | **1,180.75–1,248.43** |
| B1.14-ME | 20 | 122.48 | 별도 | 300.79–305.38 | 1,636.20–1,763.52 | **2,059.47–2,191.38** |

M1.2 무부하 계측 카드, 지그 배송, 부품 운임, VAT·관세, 특수 스텐실, 소량 할증과 로딩 여유분, 재작업, 측정 쿠폰과 단면 검사, 조립 후 시험, 별도 전원·기구·케이블은 소계에서 제외했다. [호스트 비용 이력](current-board-budget.md#독립-호스트-비용)의 Pi 5 2GB, 27 W 어댑터와 FFC 포함 키트 한 세트는 부가세 전 159,200원이다. 지그 한 장마다 호스트를 구매할 필요는 없다.

## 소량 구매 가능성이 낮은 품목

발주 전에 조립사에 **정확한 품번으로 소량 공급할 수 있는지** 먼저 묻는다. 단가 표시는 재고 예약이나 납기 보장이 아니다. 아래 조건은 독립적으로 적용하며 소계에 이미 들어간 수량의 비용을 빼고 바꾼다.

- R104·R110의 [2.40 kΩ](https://www.digikey.in/en/products/detail/susumu/RG1005V-242-P-T1/1248654) 1,000개 약 $1,047.82, R105·R111의 [2.15 kΩ](https://www.digikey.com/en/products/detail/susumu/RG1005V-2151-P-T1/1250771) 3,000개 $3,856.80, R9의 [8.66 kΩ](https://www.newark.com/panasonic/era2vrw8661x/res-8k66-0-05-63mw-0402-thin-film/dp/67AH6070) 10,000개 약 $2,800을 각각 전량 구매하면 합계 $7,704.62다. 세 품번의 5장 사용분 $24.74를 빼면 카드 5장 소계가 **$9,588.36–9,674.62**로 바뀐다. [릴 단가와 포장 이력](current-board-budget.md#A3-조달-제약)을 적용했다.
- R12는 이 판본에서 **3.09 kΩ, 0.01%, 2 ppm/°C**다. [Mouser 영국의 RNCF0402TKW3K09](https://www.mouser.co.uk/en/ProductDetail/SEI-Stackpole/RNCF0402TKW3K09?qs=IPgv5n7u5QY16dlaMm7EHQ%3D%3D)은 비재고로 1,000개에 £1,170이 표시됐다. 표는 소량 사급을 가정한 $1.50–4.00/개다. 릴 구매 시 5장 소계에서 $7.50–20.00을 빼고 £1,170과 부대비를 더한다. 통화가 달라 USD 소계와 분리했다.
- U1은 상용 온도 등급 [LFE5UM-25F-8BG381C](https://www.mouser.com/en/ProductDetail/Lattice/LFE5UM-25F-8BG381C?qs=SElPoaY2y5J82lO7tUZJGA%3D%3D)의 과거 소량 표시가 $34.92를 썼다. [DigiKey 트레이](https://www.digikey.com/en/products/detail/lattice-semiconductor-corporation/LFE5UM-25F-8BG381C/5358097)의 90개 표시액은 시점별로 다르다. [기존 조달 기록](a3-routed-procurement.md)의 높은 예시 $4,067.91을 적용하면 5장 사용분 $174.60을 빼고 **$3,893.31**을 추가한다. 산업용 조립이나 저항 하위 정밀도 대체는 적용하지 않았다.

## 산출 근거

| 원본 | 실장 / 주문 품번 | 품번 단가 / 추정 / 릴 안분 | SMT / 수작업 접점 | 피더 공용 / 면별 | X선 가정 |
|---|---:|---:|---:|---:|---:|
| [카드 설계 ZIP](../../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2E.zip) | 300 / 111 | 69 / 39 / 3 | 1,260 / 4 | 111 / 125 | 23 |
| [지그 설계 ZIP](../../review/b1-cem-release-timer/B1.14-ME.zip) | 133 / 75 | 43 / 32 / 0 | 464 / 177 | 70 / 73 | 2 |

- **카드**는 선택 경질금, 0.15 mm 공칭 홀 344개, Type VII 186곳과 지정 적층을 함께 검토할 수 있는 [PCBWay Advanced](https://www.pcbway.com/advanced-pcb-capabilities.html)를 우선한다. [기판비 기록](quote-observations.json)의 2026-12-05 30 × 50.95 mm, 8층 가격을 사용했다. 현재 가공도에 대한 드릴·충전·모따기·임피던스 추가비는 미확정이다.
- **지그**는 150 × 108 mm, 4층, 공칭 드릴 0.30 mm로 [JLCPCB](https://cart.jlcpcb.com/quote)의 2026-09-05 B1.2 가격을 대입했다. 조립은 R32를 제외하고 R30을 실장한 B1.14-ME에 맞췄다.
- 두 보드 모두 [JLCPCB Standard 공개 요율](https://jlcpcb.com/help/article/pcb-assembly-price)을 실장비 비교에만 썼다. 양면 준비·스텐실·지그 두 개·배치 확인·수작업 기본료 합계 $87.99에 피더당 $1.53, SMT 접점당 $0.0016와 수작업 접점당 $0.0164, 주문 전체의 X선 검사 수량별 요금을 더했다. 카드 USB-C는 신호부를 SMT, 고정용 슬롯 4개를 수작업으로 계산했다. 조립사가 실제 적용할 검사 대상은 확인 전이다.
- [계산 코드](../../scripts/p2e_me_budget.py)는 KiCad 9의 PCB에서 실장 접점을 세고 CPL과 BOM의 부품 번호를 대조한다. 기본 BOM만 집계한다. 품번별 `mpn_snapshot`은 공개 가격 이력, `estimate`는 동급품 또는 단가 범위 추정, `reel_share`는 릴 단가를 필요량에 곱한 금액이다. 일부 추정 행의 출처는 동급 부품의 비교 가격이다. 주문 가능성을 보장하는 값은 없다.
- 가격을 보완한 주요 품목은 [U46](https://www.digikey.com/en/products/detail/texas-instruments/TPS22997RYZR/17748408), [U47·U48](https://www.mouser.com/en/ProductDetail/Texas-Instruments/TPS3895ADRYR?qs=m3hcUkkclSPvYyX4jp1yqA%3D%3D), [U7](https://www.digikey.com/en/products/detail/texas-instruments/TLV4041R5DBVR/13174019), [D6](https://www.digikey.com/en/products/detail/nexperia-usa-inc/BAV70M-315/1966137), [R107·R113](https://www.digikey.com/en/products/detail/stackpole-electronics-inc/RNCF0402TKY2K00/7721876)과 [지그 U23](https://www.digikey.com/en/products/detail/analog-devices-inc/LTC6995IS6-2-TRMPBF/3913086)이다. 재고와 납기는 국내 배송 조건으로 다시 확인한다.
