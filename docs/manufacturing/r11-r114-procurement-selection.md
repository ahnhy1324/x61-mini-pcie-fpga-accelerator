# R11·R114 소량 조달용 동등 사양 부품 적용

2026-09-06에 R11은 **KOA RN73R1ETTP1292B25**, R114는 **YAGEO RT0402BRD0757K6L**로 생성 소스·회로도·BOM을 갱신했다. 명목 저항, 0.1% 공차, 25ppm/K, 0402 land와 모든 연결은 유지한다. native PCB 속성 반영은 최종 배선 통합에서 수행하며 이 작업에서는 PCB를 저장하지 않았다.

| Ref | 적용 MPN / 값 | 공식 정격·온도 | 최대 몸체 / 기존 모델 | 2026-09-06 공개 조달 관측 |
|---|---|---|---|---|
| R11 | RN73R1ETTP1292B25 / 12.9kΩ | 0.063W, 최대 사용전압50V, −55…155°C | 1.10×0.55×0.40mm; stock 1.00×0.50×0.35mm는 명목 몸체와 일치 | [DigiKey](https://www.digikey.com/en/products/detail/koa-speer-electronics-inc/RN73R1ETTP1292B25/10000459): 재고4,739, MOQ1; $0.10(1개), $0.069(10개) |
| R114 | RT0402BRD0757K6L / 57.6kΩ | 0.0625W, 최대 사용전압50V, −55…155°C | 1.10×0.55×0.35mm; 기존 높이0.35mm 모델을 **최대높이의 보수적 패키지 표현**으로 유지, 명목0.30mm와 구분 | [DigiKey](https://www.digikey.com/en/products/detail/yageo/RT0402BRD0757K6L/1069333): 재고19,835, MOQ1; $0.11(1개), $0.083(10개) |

KOA의 `1E/T/TP/1292/B/25`는 0402·Sn·paper tape·12.9kΩ·0.1%·25ppm/K다. `1E` 높이는0.35±0.05mm이며 표준 사용 범위에서85°C까지 정격 전력을 표시한다. [KOA RN73R 공식 규격 p1–2](https://www.koaspeer.com/pdfs/RN73R.pdf)

YAGEO의 `0402/B/R/D/07/57K6/L`는 0402·0.1%·paper tape·25ppm/K·7인치 reel·57.6kΩ·주문 suffix다. 높이는0.30±0.05mm다. 저항 수치는 소량 판매 여부와 별도로 제조사 규격으로 대조했다. [YAGEO RT v17 공식 규격 p2·4·5](https://yageogroup.com/content/datasheet/asset/file/PYU-RT_1-TO-0-01_ROHS_L)

실제 분압에서 R11은 AUX 최대2.625V와 FB 최소0.594V를 써도 약0.321mW, R114는 보수적으로 **3.6V 전체를 저항 양단에 걸어도0.225mW**다. 이 계산은 순간 과전압 보증이 아니다. 두 부품은0–85°C 부품 온도·50V 이하 사용 조건과 정격 전력의 충분한 여유를 갖는다. 초기 공차와 TCR 수치를 낮추지 않았고, 기존 60K AUX/입력 및 65K CORE/IO 설계 계산을 그대로 유지했다. 납땜·노화 변화는 별도 조립품 검증 항목이다.

기존 R11 Vishay의 확인 페이지는 비재고 MOQ10,000, R114 Panasonic의 확인 페이지는 재고2개여서 소량 조달성이 낮았다. 전자는 다른 유통사의 소량 공급이 없다는 뜻이 아니며 후자도 전 세계 재고2개라는 뜻이 아니다. [이전 R11 관측](https://www.digikey.ro/en/products/detail/vishay-dale/TNPW040212K9BEED/7653993), [이전 R114 관측](https://www.digikey.com/en/products/detail/panasonic-industry/ERA-2AEB5762X/3063857)

동결8층 후보에서 R11은 F(121.95,83.05), R114는 B(125.15,100.8)mm다. 두 최대 몸체 모두 기존 courtyard 안에 들어가고 다른 부품 courtyard까지 각각 최소0.590/0.330mm다. Mini Card 부품 높이 한도 F2.4/B1.35mm에서 몸체만 뺀 여유는2.00/1.00mm이며 솔더 stand-off·기울기·실제 호스트 간섭은 포함하지 않는다. stock 모델은 제조사 exact STEP가 아니다.

적용 후 **native ERC0, 421개 net의 전체(ref,pin) partition 동일, 모든 전원·입력 계산 수치 동일**을 확인했다. BOM299행/명시MPN48행도 유지했다. 소스 변경은 두 Ref의 제조사·MPN·datasheet·최대높이 메타데이터에 한정했고 원본 PCB·land·모델·규칙·project bytes는 보존했다. [검증·SHA 데이터](../data/card-procurement-r11-r114.json)

이 조달 검토는 주문이나 재고 예약이 아니다. 가격 수량 단계와 전체 BOM의 미산정 항목은 [현재 부품비](component-price-check.md)를 따른다.
