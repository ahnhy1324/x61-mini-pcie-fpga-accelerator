# B1.11 제작·조립 예상 견적

초도 견적은 150 × 108 mm, 4층 B1.11의 `MINI-3V3-CEM-AUX` 조합 한 종류를 기준으로 한다. 조립 BOM과 CPL은 127개 실장 위치가 일치한다. 기판 제작과 양면 실장은 JLCPCB Standard 공정을 우선 견적 대상으로 두고, Samtec·TE 소켓과 정밀 부품의 사급 접수 및 관통홀 조립비를 확인한다. 가격은 동일 외곽의 B1.10 예산에 B1.11 추가분을 더한 계획값이다. [통합 실장 제조 ZIP](../../review/b1-cem-release-timer/B1.11-POPULATION-OPTIONS.zip) · [B1.10 공통비 근거](b1-12v-monitor.md#조달과-양면-조립-견적) · [JLCPCB Standard 공개 요율](https://jlcpcb.com/help/article/pcb-assembly-price)

| 수량 | B1.10 기준 예산 | B1.11 추가분 | B1.11 계획 합계 |
| ---: | ---: | ---: | ---: |
| 5장 | $732.12–754.05 | $39.65–42.65 | **$771.77–796.70** |
| 10장 | $1,064.64–1,110.94 | $57.02–63.02 | **$1,121.66–1,173.96** |
| 20장 | $1,843.85–1,932.99 | $106.39–118.39 | **$1,950.24–2,051.38** |

B1.11 추가분은 U22의 USD 공개 컷테이프 가격 이력 1개 $6.28, 10개부터 $4.818에, 신규 수동소자와 옵션 저항의 순증 비용 합계로 장당 $0.10–0.70을 배정했다. 새 부품과 제거한 부품을 함께 반영하면 SMT는 장당 **12접점 증가**한다. 제조 ZIP의 BOM·CPL과 번호가 있는 페이스트 패드로 SMT를 집계했다. 고유 품번은 60→65개이며 면별로는 상면 52→56개, 하면 11→12개다. 공용 또는 면별 피더 모두 순증 5회로 계산해 $1.53 × 5를 더했다. 새 타이머는 리드가 측면에 있는 TSOT-23으로, 기존 X-ray 두 곳을 그대로 예산에 반영했다. 배송·세금·호스트·기구·하네스와 부품 구매 여유분은 별도다. 실제 견적에는 사급과 실장 부품 납기가 포함되어야 한다. [U22 USD 공개 가격 이력](https://www.digikey.com/en/products/detail/analog-devices-inc/LTC6994IS6-1-TRMPBF/2399242) · [타이머 패키지와 주문표](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc6994-1-6994-2.pdf#page=2)

## 발주 전 부품 확인

- **U22**는 BOM의 `LTC6994IS6-1#TRMPBF`를 기준으로 한다. DigiKey 한국 공개 스냅샷에는 컷테이프 1개 **₩9,046**, 10개부터 **₩6,939.8**, 표시 재고 0개가 있었다. Analog Devices 주문표에서 `LTC6994IS6-1#TRPBF`는 동일 산업 온도 사양·TSOT-23·마킹의 표준 테이프 릴 주문형이다. 조립사 견적에는 이 품번의 컷테이프 공급과 한국 납기를 포함한다. [DigiKey 한국](https://www.digikey.kr/ko/products/detail/analog-devices-inc/LTC6994IS6-1-TRMPBF/2399242) · [ADI 포장별 주문표](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc6994-1-6994-2.pdf#page=2) · [element14 컷테이프](https://kr.element14.com/analog-devices/ltc6994is6-1-trpbf/delay-block-1-timer-tsot-23/dp/4023700)
- **R67**의 `RT0603BRD071ML`은 지역별 확인 자료에 공급 공백이 있었다. 컷테이프를 확보하기 어려우면 같은 0603·1 MΩ·±0.1%·±25 ppm/°C인 Stackpole `RNCF0603BKE1M00`으로 견적할 수 있다. 동일 공차를 적용해 U22 DIV 계산 범위 0.34059–0.34622 × V+를 유지한다. 조립 작업표에는 선택한 실제 품번을 적는다. [기본 R67](https://www.digikey.in/en/products/detail/yageo/RT0603BRD071ML/5927906) · [대체 R67](https://www.digikey.com/en/products/detail/stackpole-electronics-inc/RNCF0603BKE1M00/6261986) · [DIV 설계](b1-cem-release-timer.md#회로와-시간-예산)

견적 회신에는 4층의 실제 적층, 90/100 Ω 차동 배선의 보정 폭과 시험비, 두 커넥터의 관통홀 실장 방법, BOM 사급 범위, 한국 배송·세금을 구분한다. U22와 R67의 재고·가격은 발주 시 다시 확인한다. [B1.11 회로와 초도 검증](b1-cem-release-timer.md)
