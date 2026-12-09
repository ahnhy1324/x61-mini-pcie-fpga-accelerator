# A3 배선 완료판 조달과 실장 견적

현행 A3의 검토 BOM 301행, 검토 CPL 271행과 KiCad PCB를 대조했다. 조립 견적용 BOM과 CPL에는 같은 **269개 실장 Ref**가 들어 있다. J1 골드핑거와 J2 포고 랜드는 기판의 동박 구조다. R1/R2는 DNP이며, PCB 테스트포인트와 구리 전용 넷타이에는 구매 부품이나 배치 좌표를 지정하지 않았다. [조립 BOM·CPL](../../review/a3-routed-assembly-quote.zip) · [KiCad·회로·제조 검토본](../../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip)

## 소량 조달 결과

견적 BOM의 `Quote MPN`은 269개 실장 Ref 전체를 채웠다. KiCad의 지정품번 84개와 값·풋프린트를 다시 대조한 기존 지정 30개에 더해, 남은 155개를 **19종의 저항·커패시터**로 지정했다. 새 항목은 원본 CAD 해시, Ref, 값, 풋프린트와 대조하며 원본 `MPN` 필드와 별도로 추적한다. 예를 들어 R40은 온도와 공차를 포함해 872.36–901.64 kΩ인 887 kΩ을 지정했으며 TI의 855–920 kΩ 범위 안이다. R43의 USB 출력 방전용 100 Ω에는 0402 펄스 대응품을 지정했다. 10 µF 네 곳은 Murata의 0603 X7R 부품과 최대 높이 1.00 mm를 대조했으며, 바이어스와 온도에서의 실효 용량, 돌입 및 리플은 조립 후 계측 항목이다. [19종의 Ref별 지정 근거](a3-routed-passive-selections.json) · [R40 TI 권장 범위](https://www.ti.com/lit/ds/symlink/tusb320lai.pdf#page=6) · [방전 저항 사양](https://www.vishay.com/en/product/20043/) · [10 µF Murata 도면](https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM188Z71A106KA73-01A.pdf#page=2)

이전 부품비 기준판에서 추가·변경된 실장 항목 **34개**를 모두 조회했다. U1은 실제 품명과 같은 주문 품번을 명시한 변경이다. 동일 MPN인 기존 부품도 합산해 현재 BOM의 **23종·36개 Ref**를 수량 계산에 반영했다. 공개 페이지의 수량과 가격은 2026-12-06~09 조회 기록이며 공급 예약과 한국 배송을 확인해야 한다. [유통사별 관측 기록](a3-routed-procurement-observations.json)

| 대상 | 확인 결과 |
| --- | --- |
| U1 FPGA `LFE5UM-25F-8BG381C` | Mouser는 MOQ 1, 단가 $34.92, 비재고·공장 리드타임 40주를 표시했다. DigiKey는 MOQ 90, $45.199/개, 리드타임 40주다. 5~20개 즉시 공급을 확인하지 못했다. [Mouser](https://www.mouser.com/en/ProductDetail/Lattice/LFE5UM-25F-8BG381C?qs=SElPoaY2y5J82lO7tUZJGA%3D%3D) · [DigiKey](https://www.digikey.com/en/products/detail/lattice-semiconductor-corporation/LFE5UM-25F-8BG381C/5358097) |
| R104/R110 `RG1005V-242-P-T1` | 2.40 kΩ ±0.02%, ±5 ppm/°C. DigiKey 비재고, 22주 및 MOQ 1,000 릴이다. 별도 미국 표시 단가 $1.04782를 대입하면 릴당 약 **$1,047.82**다. 5/10/20장 필요량은 10/20/40개다. [포장과 리드타임](https://www.digikey.in/en/products/detail/susumu/RG1005V-242-P-T1/1248654) · [USD 표시 단가](https://www.digikey.com/en/products/detail/vishay/MCS04020D2401BE100/2801722) |
| R105/R111 `RG1005V-2151-P-T1` | 2.15 kΩ ±0.02%, ±5 ppm/°C. 독립 공급사의 RFQ 목록은 확인했으며 공인 채널의 소량 가용성과 가격은 미확인이다. [부품 목록](https://www.ic-components.es/products/Susumu/RG1005V-2151-P-T1.jsp) |
| U43 `LTC2962HUD#PBF` | DigiKey에 정확한 H 등급 튜브 품번이 등록돼 있고 조회 스냅샷에는 71개, $9.56/개, 10개부터 $7.436/개가 표시된다. 튜브 실장 또는 재포장 비용을 조립 견적에서 확인한다. [DigiKey](https://www.digikey.com/en/products/detail/analog-devices-inc/LTC2962HUD-PBF/9555593) |
| R9, R114, C25, C79/C161 | R9는 정확한 품번의 소량 가격과 재고를 확정하지 못했다. R114 KOA RN73R1ETTP5832B25의 미국 DigiKey 표시는 소량 잘라낸 테이프 기준 1개 $0.13, 10개부터 $0.108/개다. C25 및 C79/C161은 유통사·지역 스냅샷이 달라 실제 주문 가능 수량을 재확인해야 한다. [R9](https://www.newark.com/panasonic/era2vrw8661x/res-8k66-0-05-63mw-0402-thin-film/dp/67AH6070) · [R114](https://www.digikey.com/en/products/detail/koa-speer-electronics-inc/RN73R1ETTP5832B25/10005839) · [C25](https://www.lcsc.com/product-detail/C140782.html) · [C79/C161](https://www.digikey.com/en/products/detail/tdk/C0603X7S1A104K030BC/3648561) |

U8의 WSON TPS3808G18DRVR는 DigiKey에 소량 포장 품번이 등록돼 있다. 지역별 재고가 달라 실제 수량과 단가는 견적에서 다시 확인한다. TI가 명시한 소형 릴 포장 품번은 TPS3808G18DRVT다. [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/TPS3808G18DRVR/1979166) · [TI 품번과 포장](https://www.ti.com/product/TPS3808/part-details/TPS3808G18DRVR)

U14는 확장 온도 등급 93LC56BT-E/MNY를 지정했다. 미국 DigiKey의 2026-12-09 공개 페이지에 컷테이프 $0.50, 재고 3,573개가 표시됐다. [DigiKey U14](https://www.digikey.com/en/products/detail/microchip-technology/93LC56BT-E-MNY/3072353)

U31은 TI가 동일 전기 사양으로 분류하는 두 WSON 포장 중 소형 릴 `TPS2553DRVT`를 지정했다. Mouser 미국 스냅샷에 재고 223개와 컷테이프 $1.36(1개), $1.12(10개 이상)가 표시됐다. 조립 견적에서 한국 공급분과 실장업체의 컷테이프 취급 비용을 확인한다. [Mouser U31](https://www.mouser.com/en/ProductDetail/Texas-Instruments/TPS2553DRVT?qs=QZKT0uTfj2IMCN%252BRB%2FbCgg%3D%3D) · [TI 포장 품번](https://www.ti.com/product/TPS2553/part-details/TPS2553DRVR)

U40 TPS22919DCKR의 소량 단가는 Mouser 공개 목록의 스냅샷에서 1개 $0.26, 10개부터 $0.174로 확인했다. C93과 같은 TDK 1 µF는 DigiKey에서 1개 $0.12, 10개부터 $0.069로 표시됐다. [U40 가격 목록](https://www.findchips.com/search/tps22919dckr) · [C93 DigiKey](https://www.digikey.com/en/products/detail/tdk/C1608X7R1C105K080AC/634395)

SERDES/TX 분압기의 조달 대체품은 같은 풋프린트와 저항값 외에도 공차·온도계수·납땜 후 편차를 만족해야 한다. 앞선 비교에서 ±0.05%, ±10 ppm/°C 쌍을 적용한 TX 검출 여유가 음수였으므로 이 가격 조사에서는 선정 부품을 변경하지 않았다. 45K FPGA도 핀·사용 뱅크·전력·기동 조건을 다시 검증해야 하는 별도 후보로 취급한다. [기존 감시 오차 예산과 선정 근거](../card-direct-monitor.md#회로와-문턱)

## 수량별 계획값

| 수량 | 공개 가격이 있는 30개 Ref의 부품비 소계 | 현행 PCB의 실장 공정비 일부 |
| ---: | ---: | ---: |
| 5장 | $265.06 | $280.07 |
| 10장 | $502.70 | $331.39 |
| 20장 | $994.39 | $379.64 |

부품 소계는 내역별 MOQ와 주문 배수를 반영한다. 백오더의 표시 가격은 포함하고 2.40 kΩ 릴과 가격 미확인 품목은 소계에서 제외했다. **카드 1장당 269개 실장 Ref의 완전한 부품비는 미확정**이다. 실장 공정비에는 보존된 JLCPCB 공개 요금 모형을 적용했다. A3 원본에서 양면 SMT 269개, 납땜 접점 1,168개, 페이스트 개구 1,207개, USB-C 수작업 관통 접점 4개, 잠정 공급 그룹 92종을 확인했다. 두 비용은 서로 다른 출처의 계획값으로 실제 완성품 견적은 업체가 CAM, 자재, 실장 및 검사를 함께 검토한 뒤 확정한다. [실장 공정 계산 원자료](assembly-cost-model.json) · [JLCPCB 실장 요금표](https://jlcpcb.com/help/article/pcb-assembly-price)
