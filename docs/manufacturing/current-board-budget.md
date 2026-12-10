# 현행 A3와 B1.2 제작·조달 예산

2026-12-10에 A3 60 Ω 초도 조립과 B1.2 독립 호스트 캐리어의 구매 BOM을 CPL과 대조했다. A3는 장당 **273개 실장·89개 주문 품번**, B1.2는 **43개 실장·18개 주문 품번**이다. 수량별 구매액에는 MOQ, 주문 배수와 단가 구간을 적용했다. A3 FB3–FB5의 새 컷테이프 단가와 2026-12-09까지 기록한 다른 품목의 관측값을 사용했다. [A3 초도 견적 ZIP](../../review/a3-60r-first-article-rfq.zip) · [B1.2 견적 ZIP](../../review/b1-cam-assembly-rfq.zip) · [공개 단가 기록](current-bom-price-observations.json)

## 수량별 계획값

금액은 주문 전체의 USD다. 기판가는 A3의 2026-12-05 PCBWay Advanced 옵션 입력값과 B1의 2026-09-05 JLCPCB 관측값이다. A3에는 당시 한국 DHL $22를 반영했다. 실장비는 공개 Standard PCBA 요율을 사용한 비교값이다. A3에는 양면 SMT 1,184접점·수작업 4접점 및 장당 X-ray 21부품을, B1.2에는 단면 SMT 176접점·수작업 175접점을 적용했다. 표의 실장비에는 두 지그, 품번당 피더 1개와 스텐실이 들어가며, 업체가 청구할 추가 취급비는 별도다. [기판 가격 이력](quote-observations.json) · [JLCPCB 실장 요율](https://jlcpcb.com/help/article/pcb-assembly-price#fee-details-and-explanations)

| 보드 | 수량 | 기판과 확인된 운임 이력 | 실장 모델 | 부품 예산 | 합산 계획값 |
| --- | ---: | ---: | ---: | ---: | ---: |
| A3 | 5장 | $968.58 | $285.41 | $530.00–565.68 | **$1,783.99–1,819.67** |
| A3 | 10장 | $976.25 | $313.06 | $934.33–1,016.29 | **$2,223.64–2,305.60** |
| A3 | 20장 | $991.58 | $401.96 | $1,831.60–1,998.27 | **$3,225.14–3,391.81** |
| B1.2 | 5장 | $87.18 | $98.51 | $86.11–89.11 | **$271.80–274.80** |
| B1.2 | 10장 | $98.98 | $115.26 | $166.31–173.06 | **$380.55–387.30** |
| B1.2 | 20장 | $122.48 | $148.76 | $321.50–336.00 | **$592.74–607.24** |

A3 장당 198개는 동일 품번의 공개 단가, 일반 수동소자 70개는 대표 단가 범위를 사용했다. 고정밀 저항 5개는 소량 공급 미확인으로 표에서 뺐다. B1.2는 동일 품번 가격 34개와 일반 수동소자 대표 단가 9개를 합쳤다. 공개 단가에는 이전에 기록한 가격과 백오더 표시가가 포함된다. PCBWay의 모따기·Type VII·C1/C2 별도 가공 및 계측, B1.2 운임, 부품 배송, 세금, 추가 검사와 외부 호스트 장비는 추가 비용이다. 양산 견적은 각 업체가 실제 파일과 자재를 검토한 뒤 확정한다. [통합 가격 비교](../../review/manufacturing.html#current-budget) · [재계산 코드](../../scripts/current_manufacturing_budget.py)

## A3 조달 제약

- **U1 FPGA** `LFE5UM-25F-8BG381C`는 Mouser에서 소량 최소 1개·비재고·공장 리드타임 약 40주가 표시됐다. 이번 재확인에서 Mouser 가격표는 비어 있어 $34.92/개는 기존 표시가를 조건부로 반영했다. DigiKey는 MOQ 90개, $45.199/개로 트레이 비용 $4,067.91이며 제조사 리드타임 40주다. [Mouser U1](https://www.mouser.com/en/ProductDetail/Lattice/LFE5UM-25F-8BG381C?qs=SElPoaY2y5J82lO7tUZJGA%3D%3D) · [DigiKey U1](https://www.digikey.com/en/products/detail/lattice-semiconductor-corporation/LFE5UM-25F-8BG381C/5358097)
- **U1 소량 시제품 대체 견적**은 `LFE5UM-25F-7BG381I`를 사용한다. 2026-12-09 확인한 Mouser Korea 공개 재고는 **27개**, 첫 단가는 **₩64,048.1**, 5·10·20개 소계는 반올림해 **₩320,241 / ₩640,481 / ₩1,280,962**다. DigiKey 미국 표시는 **30개**, **$38.39/개**다. 이 단가로 계획표의 기존 $34.92 U1 가격을 대체하고 Panasonic R9 컷테이프를 더하면 5·10·20장에 각각 **$20.00 / $39.10 / $78.20**가 추가된다. 두 감시 쌍의 조달 비용, 예비분과 세금은 별도다. 같은 속도 등급 `LFE5UM-25F-8BG381I`는 DigiKey에서 비재고·MOQ 90·40주로 표시된다. [Mouser Korea U1 −7I](https://www.mouser.kr/en/ProductDetail/Lattice/LFE5UM-25F-7BG381I?qs=sGAEpiMZZMvwLjDpJZyitJNdMN%2FKEQTHqSYfkM%2FcXXOHrRttrp%2F4BQ%3D%3D) · [DigiKey U1 −7I](https://www.digikey.com/en/products/detail/lattice-semiconductor-corporation/LFE5UM-25F-7BG381I/5358096) · [DigiKey U1 −8I](https://www.digikey.com/en/products/detail/lattice-semiconductor-corporation/LFE5UM-25F-8BG381I/5358098) · [핀맵과 적용 조건](../a3-fpga-ball-review.md#같은-핀맵의-구매-후보)
- **R104·R110 / R105·R111** 저항의 5·10·20장 필요량은 품번별 10·20·40개다. 2.40 kΩ `RG1005V-242-P-T1`의 지역별 MOQ와 USD 표시 단가를 조합한 릴 예산은 **약 $1,047.82**다. 2.15 kΩ `RG1005V-2151-P-T1`의 미국 DigiKey 표시는 **3,000개·$3,856.80·22주**다. 정밀 저항의 컷테이프·공장 잔량 공급을 확인할 때 저항값, **±0.02%, ±5 ppm/°C**와 로트 추적성을 확인한다. [2.40 kΩ MOQ](https://www.digikey.in/en/products/detail/susumu/RG1005V-242-P-T1/1248654) · [2.40 kΩ USD 가격](https://www.digikey.kr/ko/cross-reference?search=ERA-2AED242X) · [2.15 kΩ MOQ·가격](https://www.digikey.com/en/products/detail/susumu/RG1005V-2151-P-T1/1250771)
- **R9** `ERA-2VRW8661X`(8.66 kΩ, ±0.05%, ±10 ppm/°C)는 Newark에 구분자 없는 동일 주문 코드로 등록됐다. 10,000개 릴은 **$2,800**, 같은 MOQ의 컷테이프 표시는 **$7,770**이다. 공개 소량 재고를 확인하지 못했다. 릴 3건을 각각 구매하는 공개 가격 사례는 **$7,704.62**가 추가된다. 공급 보장이나 최종 견적에는 해당하지 않는다. [Newark R9](https://www.newark.com/panasonic/era2vrw8661x/res-8k66-0-05-63mw-0402-thin-film/dp/67AH6070)
- **시제품 대체 견적**에 Panasonic `ERA-2ARB8661X`(R9만 교체)와 세 Stackpole 소량 품번을 추가했다. Panasonic R9 컷테이프의 공개 표시가 기준 5·10·20장 추가 비용은 **$2.65 / $4.40 / $8.80**이다. Stackpole 세 품번의 공개 EUR 단가를 5개 위치에 적용한 금액은 **€17.20 / €34.40 / €68.80**이며 비재고다. 공차 비교와 첫 제품 전압 시험 조건은 별도 명세에 기록했다. [조달 후보·계산](a3-precision-resistor-options.md)
- **A3 전원·열 부품**의 기준은 U2 `TPS259470ARPWR`, U42 `TMP303CDRLR`, U44 `TPS3898ADRYR`다. U2와 U42는 컷테이프 표시 가격을 확인했다. U8 `TPS3808G18DRVR`은 공개 재고 스냅샷이 서로 다르다. TI가 U44와 동일한 소자로 명시한 소형 릴 포장 `TPS3898ADRYT`는 DigiKey 공개 스냅샷에서 컷테이프 재고 **576개** 및 **$2.06/개**(10개부터 $1.518/개)로 표시됐다. A형은 ENABLE 전환에도 지연을 걸기 때문에 P형으로 바꾸면 고온 기동 차단 검증 조건이 달라진다. [DigiKey U2](https://www.digikey.com/en/products/detail/texas-instruments/TPS259470ARPWR/14123984) · [Mouser U42](https://www.mouser.com/en/ProductDetail/Texas-Instruments/TMP303CDRLR?qs=yajEpaT76uRQVC3SRE6%2Fkw%3D%3D) · [TI U44 포장 호환](https://www.ti.com/product/TPS3898/part-details/TPS3898ADRYR) · [DigiKey U44 소량 포장](https://www.digikey.com/en/products/detail/texas-instruments/TPS3898ADRYT/2797952)

## 소량 초도 옵션 D

현행 60 Ω CAM으로 견적을 요청할 수 있는 소량 조립안이다. U1을 −7I로 적용하고 R9 및 U43 감시 저항 네 개를 함께 바꾼다. 가격은 FPGA $38.39/개, R9 컷테이프, 위쪽 Vishay $0.550/개와 아래쪽 Vishay $0.517/개를 사용했다. 5·10·20장 기준 부품 구매량은 각각 FPGA와 R9 5·10·20개 및 각 분압 저항 10·20·40개다. 실제 출고에 필요한 예비 수량, 실장 자재 여유분, 배송과 세금은 추가다. [옵션 D 품번과 수치](a3-precision-resistor-options.md#60-ω-초도-소량-조립-옵션-d) · [업체용 옵션 명세](a3-small-lot-factory-option.md) · [수량별 재계산](../../scripts/current_manufacturing_budget.py)

| 수량 | 저항 5개 위치의 주문 소계 | 위 A3 합계 대비 추가 | 옵션 D 합산 계획값 |
| --- | ---: | ---: | ---: |
| 5장 | $13.32 | +$30.67 | **$1,814.66–1,850.34** |
| 10장 | $25.74 | +$60.44 | **$2,284.08–2,366.04** |
| 20장 | $51.48 | +$120.88 | **$3,346.02–3,512.69** |

기판과 실장비에 같은 요율을 적용했다. 기준 A3 합계에 이미 들어간 U1 표시가와 −7I 표시가의 차액만 더했다. 이 옵션의 회로도, BOM 및 CPL은 초도 ZIP의 `Quote-Option-Small-Lot/`에서 함께 사용한다. 첫 제품의 전원 파형과 −7 타이밍 승인, 실제 자재 확보가 주문 조건이다. [통합 견적 비교](../../review/manufacturing.html#current-budget) · [초도 ZIP](../../review/a3-60r-first-article-rfq.zip)

## B1.4 시제품

B1 최신 시제품의 4층 외곽과 관통홀 실장 수량을 기존 캐리어 가격과 대조했다. 5장 $381–392, 10장 $570–593, 20장 $938–985를 계획 범위로 본다. 시제품 제작 파일과 적용한 부품·검사비 범위는 B1.4 문서에 있다. [B1.4 예산 근거](b1-mini-monitor.md#제작-예산)

## B1.2 캐리어와 독립 호스트

리셋 게이트 두 개는 TI SN74LVC1G57DBVR이다. DigiKey 공개 컷테이프 가격은 10개부터 $0.236, 25개부터 $0.2092다. 5·10·20장에 게이트만 각각 $2.36, $4.72, $8.37을 반영했다. [DigiKey 주문 품번](https://www.digikey.com/en/products/detail/texas-instruments/SN74LVC1G57DBVR/571187)

B1.2의 C1–C5에 지정된 TDK `C2012X7R1H105K125AB`는 DigiKey 공개 스냅샷에서 백오더로 표시됐다. Newark에 **같은 품번**의 컷테이프 MOQ 5·배수 5와 재고가 표시돼 예산에 적용했다. 한국 구매 비교 경로는 element14 Korea다. [Newark USD 단가](https://www.newark.com/tdk/c2012x7r1h105k125ab/multilayer-ceramic-capacitor-c/dp/05X9890) · [element14 Korea](https://kr.element14.com/tdk/c2012x7r1h105k125ab/cap-1-f-50v-10-x7r-0805/dp/2346944)

호스트 한 세트 국내 표시가 기준은 **159,200원(부가세 전)**이다. Pi 5 2GB 127,000원, Pi 전용 27 W 전원 16,400원, 검증용 PCIe FFC가 포함된 표준 SC1166 15,800원을 더했다. 한 대의 Pi에서 소켓을 번갈아 시험한다. 별도 전류 제한형 DUT 전원, 부팅용 microSD, 베이스와 체결 부품, 배송 비용은 이 소계에 추가된다. [Pi 5 2GB](https://www.devicemart.co.kr/goods/view?no=15521158) · [27 W 전원](https://www.devicemart.co.kr/goods/view?no=15502416) · [SC1166](https://www.devicemart.co.kr/goods/view?no=15467195) · [벤치 전원과 기구](../bench-mechanical-design.md)
