# CORE·IO 분압 저항 정밀도 개선

2026-09-06: **R7/R10/R101/R103/R105/R109/R111의 같은 10kΩ 하단 저항 7개를 Stackpole RNCF0402TKY10K0으로 통일했다.** R9의 TE 8.87kΩ 선택을 유지한다. 명목 전압·감시 문턱·부하는 그대로이며, 초기 공차와 온도 오차를 줄였다. 이전 Panasonic 7개 선택은 이 선택으로 대체한다. 회로도·BOM·생성 소스에 적용했고 PCB 구리는 변경하지 않았다.

## 구매품과 공식 규격

| 기능 | 상단/하단 ref | 명목 저항값 |
|---|---|---|
| IO regulator | R6/R7 | 20.8k/10kΩ |
| CORE regulator | R9/R10 | 8.87k/10kΩ |
| IO 감시 | R100/R101 | 33.6k/10kΩ |
| CORE 감시 | R102/R103 | 16.7k/10kΩ |
| SERDES1V1 감시 | R104/R105 | 16.7k/10kΩ |
| RX1V1 감시 | R108/R109 | 16.7k/10kΩ |
| TX1V1 감시 | R110/R111 | 16.7k/10kΩ |

**Stackpole RNCF0402TKY10K0**은 10kΩ ±0.01%, ±5ppm/K, 0402다. 공식 RNCF 7/8/2022 개정 p2의 ultrahigh precision 표가 0402/5ppm/0.01%에서 49.9Ω–20kΩ를 포함하고, p8의 T/K/Y/10K0은 공차/포장/TCR/저항값 코드와 일치한다. p3 body는 nominal1.00×.50×.30mm, max1.05×.55×.35mm다. 0.1W@70°C, working50V, −55…155°C이며 85°C 보수 선형 derating은 약82mW다. 실제 하단 저항 전력은 regulator36.7µW, supervisor17.2µW 이하라 전압·전력 정격 여유가 크다. [Stackpole 공식 규격 p2·3·8](https://stackpole-europe.com/specs/SEI-RNCF.pdf)

**2026-09-06 직접 열린 DigiKey exact 제품**은 695개 재고와 CT MOQ1을 표시했다. CT 단가는 1개$1.87, 10개$1.547, 50개$1.3582, 100개$1.2879다. 20장×7개=140개는 표시 재고 이내다. Digi-Reel의 더 낮은 단가에는 별도$7 비용이 있으므로 이번 계산은 CT 단가를 썼다. 재고는 예약이나 주문 확약이 아니다. [DigiKey exact MPN·가격·재고](https://www.digikey.com/en/products/detail/stackpole-electronics-inc/RNCF0402TKY10K0/5432232)

**R9 TE/Holsworthy RN73C1E8K87BTDF**의 8.87kΩ ±0.1%, ±10ppm/K, 0402, max1.05×.55×.35mm 선택은 유지한다. 공식 exact 제품은 active이며 Mouser 검색 색인은 425개를 표시했다. 이 재고는 직접 열린 페이지 확인보다 낮은 증거 등급으로 비용 자료에 남겼다. [TE exact 제품](https://www.te.com/en/product-5-1879131-3.html), [제조사 작성 RN73 규격](https://www.mouser.com/datasheet/3/2640/1/ENG_DS_1773270_P1.pdf), [Mouser exact 제품](https://www.mouser.lt/lt/ProductDetail/TE-Connectivity-Holsworthy/RN73C1E8K87BTDF?qs=sGAEpiMZZMtlubZbdhIBIIenWIH7rhEv3IlCUPqH%252BVY%3D)

16.7k/20.8k/33.6k 0402 상단을 10ppm으로 바꾸는 exact 소량 재고는 미확인이다. 상단6개는 기존0.1%/25ppm을 유지한다. 주문 코드나 E192 범위만으로 구매 가능하다고 간주하지 않았다. 구매·계정 생성·판매자 문의는 하지 않았다.

## 실제 배치와 모델

동결8층 후보52ba9f85…ded의 7개 위치를 읽기 전용으로 검사했다. 최대 body는 모두 기존 courtyard 안에 있으며 자기 경계 여유 최소.195mm, 가장 가까운 다른 부품 courtyard까지.330mm다. footprint와 패드를 변경할 필요가 없다.

| ref | 면 | 중심 x,y mm | 최대 body 높이 mm | 높이 한도까지 body 여유 mm |
|---|---|---|---:|---:|
| R7 | F | 102.05, 81.10 | .35 | 2.05 |
| R10 | F | 111.55, 81.60 | .35 | 2.05 |
| R101 | B | 103.35, 101.55 | .35 | 1.00 |
| R103 | B | 104.45, 101.55 | .35 | 1.00 |
| R105 | B | 105.55, 101.55 | .35 | 1.00 |
| R109 | B | 121.85, 102.80 | .35 | 1.00 |
| R111 | B | 122.95, 102.80 | .35 | 1.00 |

F2.4/B1.35mm 한도는 [제조 조건](card-fabrication-requirements.md)을 따른다. 여유는 솔더 stand-off·기울기·실제 호스트를 포함하지 않는다. 기존 R0402 모델1.00×.50×.35mm는 Stackpole nominal.30mm보다 높은 **보수적인 package envelope**로 유지하며 exact 제조사 STEP로 표시하지 않는다. R9의 .35mm 모델도 TE 최대 body envelope로 유지한다. 최신 조립 후보에서 실제 높이를 최종 확인한다.

## 같은 명목값에 적용한 개별 최악 오차

14개 모두 온도차65K를 유지한다. Stackpole 하단7개 `eb=.0001+65×5e−6=.000425`, R9 TE `et=.001+65×10e−6=.00165`, 유지 상단6개 `.001+65×25e−6=.002625`다. 65K는 프로젝트의 보수 설계 가정이며 제조사 초기 저항 시험이20°C라는 새 주장으로 쓰지 않는다. Stackpole의 공식 TCR시험은 +25/−55/+25/+125/+25°C다. [Stackpole p3](https://stackpole-europe.com/specs/SEI-RNCF.pdf)

기존 식을 그대로 사용한다: `lo=Rt(1−et)/[Rb(1+eb)]`, `hi=Rt(1+et)/[Rb(1−eb)]`.

`fall_min=.396(1+lo)−25nA·Rt(1+et)`, `fall_max=.404(1+hi)+25nA·Rt(1+et)`, `rise_max=.414(1+hi)+25nA·Rt(1+et)`.

`reg_min=.594(1+lo)−50nA·Rt(1+et)`, `reg_max=.606(1+hi)+50nA·Rt(1+et)`.

`복귀 여유=reg_min−ripple_peak−기존 비드 할당−rise_max`. CORE peak4mV/IO8mV 및 비드 `.025Ω×1.25×분기전류`를 유지한다. IC 정확도·히스테리시스·누설·부하를 줄이지 않았다. [TPS386000](https://www.ti.com/lit/ds/symlink/tps386000.pdf), [TPS62825A](https://www.ti.com/lit/ds/symlink/tps62825a.pdf)

| 복귀 여유 mV | 이전 Panasonic7+TE | 채택 Stackpole7+TE | 개선 |
|---|---:|---:|---:|
| CORE | 6.548644 | **7.432759** | +.884115 |
| IO | 4.679113 | **6.583854** | +1.904741 |
| SERDES1V1 | 3.423644 | **4.307759** | +.884115 |
| RX1V1 | 5.611144 | **6.495259** | +.884115 |
| TX1V1 | 4.673644 | **5.557759** | +.884115 |

비드 할당은 이미 차감되었다. 공통·국소 구리, 불리한 GND 차이와 추가 오차가 위 여유를 공유한다. 비드를 두 번 차감하지 않는다. 명목CORE1.1322V/IO1.848V, falling1.068V/1.744V는 같고 AUX·입력/U33/R114는 수치상 그대로다.

| 채택65K 최악값, V | CORE/1.1V 공통 | IO |
|---|---:|---:|
| Regulator 최소 DC | 1.119340961 | 1.824710535 |
| Regulator 최대 DC | 1.145082064 | 1.871368829 |
| 감시 최소 falling | 1.054885235 | 1.721661311 |
| 감시 최대 falling | 1.081157245 | 1.766424157 |
| 감시 최대 rising | 1.107908202 | 1.810126681 |

FPGA 하한 대비 최소 falling 여유는 CORE9.885235/IO11.661311mV이며, 상한 대비 DC+리플 여유는5.917936/10.631171mV다. 초기공차 기준으로 하한 보호와 상한 여유도 개선된다. 물리 전원망의 200991 후보 결과와 비교한 값은 [검토 데이터](data/card-io-tx-precision-review.json)에 **다른 담당자가 보고한 결과**로 구분했다. 이 조달 작업에서 FEM를 새로 실행한 것은 아니다.

## 조립·수명 조건과 검증

**위 계산은 초기 공차+TCR만 포함하며 무조건적인 생산·수명 합격 판정이 아니다.** 공식 납땜 열 시험은260±5°C/10s 후 최대 ±0.05% 저항 변화를 허용한다. 이 변화는 초기 ±0.01%와 별도다. 독립 검토에서 선택7개에500ppm를 추가한 민감도는 CORE falling 약−.078mV, IO rising 약−.299mV로 일부 여유를 소진했다. 노화·납땜·오염 누설을 초기 공차 안에 숨기지 않는다. [Stackpole 납땜·내구 조건 p3](https://stackpole-europe.com/specs/SEI-RNCF.pdf)

조립 후 분압비와 부하별 falling/rising·출력 상한을 측정하여 위 설계 경계가 실제 조립품에 유지되는지 확인하고, 필요한 후속 드리프트 예산을 검증 계획에 포함한다. 실제 분압비 측정은 병렬 IC 경로의 영향을 분리해야 한다. 이 작업은 명목값을 낮추거나 부하를 줄여 미달을 숨기지 않았으며 실제 물리 경로 보강과 병행한다.

생성 소스·회로도3장·`a2-connectivity.json`·`bom-a2.csv`의 선택7개 속성이 일치한다. BOM299행/명시MPN48개, 승인 metadata21ref 범위를 유지한다. **421net 전체 pin partition 불변, native ERC0**, 보호된 PCB/footprint/model/rule/project16파일 바이트 불변을 확인했다. PCB·PDF·리뷰 전체 재생성은 하지 않았다. 실제 통합 PCB 속성은 기존 `sync_card_metadata.py`로 최종 동기화한다.

5/10/20장에 필요한 Stackpole35/70/140개 CT 부품비는 **$54.145/$95.074/$180.306**이다. R9를 포함한8정밀저항 소계는 **$59.895/$103.174/$196.506**이며 배송·세금·여분은 제외한다. [부품 가격 구분과 부분 합계](manufacturing/component-price-check.md)

[현재 계산·높이·SCH 적용·해시](data/card-io-tx-precision-review.json), [이전 Panasonic 선택의 역사 데이터](data/card-divider-precision-review.json). 원래 상세 계산 및 부분 교체 비교는 `build/card-io-tx-precision-review/`에 보존했다.
