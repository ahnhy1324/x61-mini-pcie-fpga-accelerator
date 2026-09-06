# 카드 전체 부품비 예산 — 2026-09-06

**실장267개 전부를 포함하는 부품비 설계예산은 5장 66.1–85.2만원 / 10장 119.0–169.5만원 / 20장 234.3–339.0만원이다.** 기판·실장·배송·세금·임의 여분을 제외한 부품 예산이며, R12의 최소 주문 때문에 생기는5장 시나리오의 잔여5개는 포함했다. 정확한 부품 또는 BOM Value로 식별한90개 Ref의 공개 표시가격에, 나머지177개 Ref의 값·패키지별 대표가격 예산을 더했다. 품절·오래된 색인 가격도 포함하므로 즉시 구매 가능한 확정 견적이나 가격 상한은 아니다.

현재 **8층·최소드릴0.15mm 카드의 기판 견적은 미확보**다. 이전6층 $810.12 등은 이 부품비에 더해 현재 완성품 가격으로 사용하지 않는다.

| 카드 수량 | 실장 개수 | 90 Ref 표시가격 소계 | 177 Ref 별도 예산 범위 | 전체 부품 예산 USD | 원화 참고 |
|---:|---:|---:|---:|---:|---:|
| 5 | 1,335 | $457.86 | $31.91–109.90 | **$489.78–630.84** | **66.1–85.2만원** |
| 10 | 2,670 | $837.11 | $44.34–219.80 | **$881.46–1,255.19** | **119.0–169.5만원** |
| 20 | 5,340 | $1,653.69 | $81.55–439.60 | **$1,735.23–2,510.37** | **234.3–339.0만원** |

전체 범위의 하단은 **표시가격의 실제 수량 단계 + 대표 부품의 수량별 단가**다. 상단은 표시가격 항목도 관측된1개 구매 단가를 적용하는 분산구매 시나리오에, 아래 대표 부품별 상단 예산을 더한다. 따라서 두 번째·세 번째 열의 상단만 더한 값과 전체 상단은 다르다. 가격·재고·실장 여분·조달 부품 선정에 따라 실제 구매액은 범위를 넘을 수 있다. 원화는2026-09-04 ECB 교차환율 USD1≈1,350.35원을 사용하며 결제·세관 환율과 다르다. [ECB](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html)

현재 [BOM](../../hardware/x61_accel/bom-a2.csv)은 **299행, 명시MPN49행/21종**이다. DNP R1/R2, TP28개, J1 카드엣지·J2 pogo 구리 접점을 제외해267개를 센다. 별도 구리 NetTie8개도 구매하지 않는다. 가격90 Ref 중48개는 명시MPN,42개는 Value로 식별했다. 대표가격177 Ref는 일반 수동소자176개와 정확한 단가를 찾지 못한 명시품 C94 한 개다. 계산기가 대표품의 MPN을 BOM에 선정하지 않는다.

22개 승인 변경 Ref의 최종 선택을 현재 회로도·connectivity·BOM과 대조했다. 최근 AUX5개 선택에 더해 R115를 같은 명목10kΩ의 Stackpole RNCF0402TKY10K0로 지정했다. R115는 일반 정밀저항 추정 예산에서 제외하고 실제 품번 가격에 포함했다. 이 부품비 계산기는 회로도·PCB를 수정하지 않는다. [가격 관측 원본](card-price-observations-20260906.json), [299행 대응·계산 결과](card-component-cost-20260906.json), [R115 적용 근거](../data/card-r115-selection.json), [R12 규격·구매 조건](../card-r12-precision-procurement.md)

## 직접 관측한 가격의 범위

아래는5장 필요/주문 수량에 해당하는 가격 단계다. 전체48개 부품/포장 그룹이90개 실장 Ref를 포함한다. 10/20장 가격 단계도 계산 JSON에 보관한다. ‘최근 페이지’는 조사일에 열어 읽은 공개 자료를 뜻하며, 별도 crawler 날짜·재고 한계는 원본에 남겼다. 당일 공급 예약이나 한국 배송 확인을 뜻하지 않는다.

| Ref / 부품 | 5장 필요 / 주문 | 단가 USD | 소계 USD | 관측 상태 | 가격 출처 |
|---|---:|---:|---:|---|---|
| U1 / LFE5UM-25F-8BG381C | 5 / 5 | 34.9 | 174.5 | 재고485; 색인만 확인 | [Mouser](https://www.mouser.com/ProductDetail/Lattice/LFE5UM-25F-8BG381C?qs=SElPoaY2y5J82lO7tUZJGA%3D%3D) |
| U3, U4, U5 / TPS62825ADMQR | 15 / 15 | 0.991 | 14.865 | 재고2,915; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/TPS62825ADMQR/13627455) |
| U32 / TPS62162DSGR | 5 / 5 | 1.86 | 9.3 | 재고19,698; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/TPS62162DSGR/2833447) |
| U33 / TPS2117DRLR | 5 / 5 | 1.5 | 7.5 | 재고15,315; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/TPS2117DRLR/21737520) |
| U2, U31 / TPS2553DBVR | 10 / 10 | 0.786 | 7.86 | 재고0; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/TPS2553DBVR/2047900) |
| U20, U21 / TPS386000RGPR | 10 / 10 | 2.303 | 23.03 | 재고0; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/TPS386000RGPR/5143343) |
| U8 / TPS3808G18DBVR | 5 / 5 | 1.96 | 9.8 | 재고8,269; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/TPS3808G18DBVR/666720) |
| U13 / TPS7A2033PDQNR | 5 / 5 | 0.33 | 1.65 | 재고0; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/TPS7A2033PDQNR/13245684) |
| U12 / TUSB320LAIRWBR | 5 / 5 | 1.83 | 9.15 | 재고16,179; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/TUSB320LAIRWBR/5722618) |
| U42 / TMP302ADRLR | 5 / 5 | 0.43 | 2.15 | 재고13; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/TMP302ADRLR/2232594) |
| J3 / CX90M-16P | 5 / 5 | 2.93 | 14.65 | 재고663; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/hirose-electric-co-ltd/CX90M-16P/9559135) |
| R7, R10, R101, R103, R105, R109, R111, R106, R112, R115 / RNCF0402TKY10K0 | 50 / 50 | 1.3582 | 67.91 | 재고695; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/stackpole-electronics-inc/RNCF0402TKY10K0/5432232) |
| R9 / RN73C1E8K87BTDF | 5 / 5 | 1.15 | 5.75 | 재고425; 색인만 확인 | [Mouser](https://www.mouser.com/c/passive-components/resistors/?case+code+-+in=0402&resistance=8.87+kOhms) |
| C15 / GRM1555C1H332GE01D | 5 / 5 | 0.11 | 0.55 | 재고161,019; 이전 캐시 | [DigiKey](https://www.digikey.com/en/products/detail/murata-electronics/GRM1555C1H332GE01D/16033452) |
| C26, C27 / GRM155R60J106ME05D | 10 / 10 | 0.052 | 0.52 | 재고274,757; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/murata-electronics/GRM155R60J106ME05D/11500168) |
| R16 / RC0201FR-0733RL | 5 / 5 | 0.1 | 0.5 | 재고2,746,392; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/yageo/RC0201FR-0733RL/1948893) |
| C79 / C0603X7S1A104K030BC | 5 / 5 | 0.11 | 0.55 | 재고18; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/tdk/C0603X7S1A104K030BC/3648687) |
| U11 / FT232HQ | 5 / 5 | 3.85 | 19.25 | 수량 미공개; 색인만 확인 | [FTDI manufacturer direct](https://ftdichip.com/products/ft232hq/) |
| R11 / RN73R1ETTP1292B25 | 5 / 5 | 0.1 | 0.5 | 재고4,739; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/koa-speer-electronics-inc/RN73R1ETTP1292B25/10000459) |
| R114 / RT0402BRD0757K6L | 5 / 5 | 0.11 | 0.55 | 재고19,835; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/yageo/RT0402BRD0757K6L/1069333) |
| U6 / W25Q32JWZPIQ | 5 / 5 | 1.83 | 9.15 | 재고0; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/winbond-electronics/W25Q32JWZPIQ/8568189) |
| U14 / 93LC56BT-I/OT | 5 / 5 | 0.32 | 1.6 | 재고22,907; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/microchip-technology/93LC56BT-I-OT/572825) |
| U15 / SN74AXC4T774RSVR | 5 / 5 | 1.57 | 7.85 | 재고21,036; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/SN74AXC4T774RSVR/10715369) |
| U16 / TMUX1574RSVR | 5 / 5 | 0.78 | 3.9 | 재고330,200; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/TMUX1574RSVR/9954225) |
| U7, U41 / SN74LVC1G07DCKR | 10 / 10 | 0.069 | 0.69 | 재고0; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/SN74LVC1G07DCKR/377457) |
| U9 / SN74LVC2G06DCKR | 5 / 5 | 0.21 | 1.05 | 재고35,297; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/SN74LVC2G06DCKR/486426) |
| U10 / SN74LVC2G17DCKR | 5 / 5 | 0.2 | 1 | 재고1,240; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/SN74LVC2G17DCKR/479737) |
| U30, U18 / SN74LVC1G98DCKR | 10 / 10 | 0.129 | 1.29 | 재고28,813; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/SN74LVC1G98DCKR/571199) |
| U17, U19 / SN74LVC1G97DCKR | 10 / 10 | 0.149 | 1.49 | 재고309; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/SN74LVC1G97DCKR/571198) |
| U22 / SN74HCS08PWR | 5 / 5 | 0.4 | 2 | 재고3,626; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/SN74HCS08PWR/11502273) |
| U40 / TPS22918DBVR | 5 / 5 | 0.55 | 2.75 | 재고0; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/TPS22918DBVR/5994601) |
| D4 / TPD4E05U06DQAR | 5 / 5 | 0.78 | 3.9 | 재고264,512; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/TPD4E05U06DQAR/3996774) |
| D5 / TPD1E10B06DYAR | 5 / 5 | 0.5 | 2.5 | 재고221,124; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/TPD1E10B06DYAR/15854100) |
| D1, D2, D3 / APT1608LSECK/J3-PRV | 15 / 15 | 0.322 | 4.83 | 재고130,257; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/kingbright/APT1608LSECK-J3-PRV/5177431) |
| Y1 / ABM8N-12.0000MHZ-8-B1U-T3 | 5 / 5 | 0.65 | 3.25 | 재고350; 색인만 확인 | [Symmetry Electronics](https://www.symmetryelectronics.com/products/abracon/abm8n-12-0000mhz-8-b1u-t3/) |
| L1, L2, L3 / DFE201610P-R47M=P2 | 15 / 15 | 0.184 | 2.76 | 재고65,286; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/murata-electronics/DFE201610P-R47M-P2/5247223) |
| L4 / DFE201610P-2R2M=P2 | 5 / 5 | 0.22 | 1.1 | 재고13,672; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/murata-electronics/DFE201610P-2R2M-P2/5247220) |
| FB1, FB2, FB3, FB4, FB5 / BLM18SG121TN1D | 25 / 25 | 0.0844 | 2.11 | 재고0; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/murata-electronics/BLM18SG121TN1D/1016155) |
| FB20, FB21 / BLM15AG601SN1D | 10 / 10 | 0.045 | 0.45 | 재고1,352,458; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/murata-electronics/BLM15AG601SN1D/584454) |
| C7, C8, C9, C11, C12, C13, C16, C17, C18 / CL10A226MPCNUBE | 45 / 45 | 0.141 | 6.345 | 재고0; 색인만 확인 | [Mouser](https://www.mouser.com/ProductDetail/Samsung-Electro-Mechanics/CL10A226MPCNUBE?qs=xZ%2FP%252Ba9zWqb22pdWLbNrIg%3D%3D) |
| C132, C133, C137, C139, C138 / CL21A226MOCLRNC | 25 / 25 | 0.217 | 5.425 | 재고0; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/samsung-electro-mechanics/CL21A226MOCLRNC/5961264) |
| C134, C135, C90, C91 / C1608X7R1A225K080AC | 20 / 20 | 0.101 | 2.02 | 재고405,967; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/tdk/C1608X7R1A225K080AC/2443999) |
| C14 / C1608X7R1C105K080AC | 5 / 5 | 0.12 | 0.6 | 재고1,566,092; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/tdk-corporation/C1608X7R1C105K080AC/634395) |
| C96 / CL10A475KP8NNNC | 5 / 5 | 0.1 | 0.5 | 재고0; 색인만 확인 | [DigiKey](https://www.digikey.com/en/products/detail/samsung-electro-mechanics/CL10A475KP8NNNC/3886702) |
| C147 / C0603C123F3GACTU | 5 / 5 | 2.13 | 10.65 | 재고5,026; 최근 페이지 | [DigiKey](https://www.digikey.com/en/products/detail/kemet/C0603C123F3GACTU/8572414) |
| C152 / GRT1555C1H131FA02D | 5 / 5 | 0.11 | 0.55 | 재고91,846; 최근 페이지 | [DigiKey](https://www.digikey.com/es/products/detail/murata-electronics/GRT1555C1H131FA02D/16033897) |
| R12 / ERA2VRW3921X | 5 / 10 | 0.648719 | 6.48719 | 재고9,690; 최근 페이지; KRW 관측 환산 | [element14 Korea](https://kr.element14.com/panasonic/era2vrw3921x/res-3k92-0-05-0-063w-0402/dp/3601700) |
| R107, R113 / RN73R1ETTP1981B25 | 10 / 10 | 0.108 | 1.08 | 재고6,704; 최근 페이지 | [DigiKey](https://www.digikey.com/es/products/detail/koa-speer-electronics-inc/RN73R1ETTP1981B25/10001965) |

FPGA $34.90은 약2개월 된 Mouser 색인의 조건부 가격이며 직접 갱신에 실패했다. 같은 FPGA DigiKey90개 가격을5개 단가로 적용하지 않았다. R9 TE·Y1도 색인 가격이다. R107/R113은 현재 열람한 KOA 컷테이프 가격으로 교체했다. C15는 이전 캐시, C7/C8 등 CL10A226MPCNUBE는 Mouser 색인상 품절이며 DigiKey에는 단종 표시도 있어 공급·수명주기 재확인이 필요하다. 이 가격들은 신뢰 가능한 즉시 조달 소계에서 제외했다.

최근 열람 페이지의 재고가 해당 주문 수량 이상인 표시가격 **부분집합**은5/10/20장 $195.05/$325.50/$638.08이다. 전체 부품비에 다시 더하지 않는다. 나머지 전체가 품절이라는 뜻도 아니다. 예를 들어 U6 flash, U40 slew switch, FB1–5 bead는 가격은 있으나 해당 판매처 재고0으로 관측했다. 구매 포장 변경·승인 대체품 선정이 필요한 항목은 별도 확인해야 한다.

10개10kΩ는 **Stackpole RNCF0402TKY10K0,0.01%/5ppm**이다. 기존9개와 R115를 합쳐5/10/20장에50/100/200개이며, CT 단가1.3582/1.2879/1.2879달러, 소계 **$67.910/$128.790/$257.580**이다. 5장도50개 수량 구간에 들어가므로 저항 한 개 추가와 단가 할인이 함께 반영된다. 공개재고695개는20장분을 포괄하지만 예약은 아니다. R12는 MOQ10/10개 단위 ₩876/개로 주문10/10/20개를 계산하며, USD는 ECB 계획환율로 환산한 값이다. R107/R113 KOA는10/20/40개에 $0.108/개를 적용했다. [Stackpole 공식 규격](https://stackpole-europe.com/specs/SEI-RNCF.pdf), [실제 품번 가격](https://www.digikey.com/en/products/detail/stackpole-electronics-inc/RNCF0402TKY10K0/5432232), [R115 선정](../data/card-r115-selection.json)

주요 부품 식별은 [TPS62825A](https://www.ti.com/lit/ds/symlink/tps62825a.pdf), [TPS2117](https://www.ti.com/lit/ds/symlink/tps2117.pdf), [TPS386000](https://www.ti.com/lit/ds/symlink/tps386000.pdf), [SN74AXC4T774](https://www.ti.com/lit/ds/symlink/sn74axc4t774.pdf), [TMUX1574](https://www.ti.com/lit/ds/symlink/tmux1574.pdf), [ABM8N](https://abracon.com/datasheets/ABM8N.pdf)의 실제 부품·패키지와 대조했다. A forced-PWM, DMQ 및 지정 메모리/크리스털 사양을 비용 절감을 위해 바꾸지 않았다.

## 아직 MPN별 견적이 없는177개 Ref

대표 부품의 가격은 전기·DC-bias·높이·신뢰성 승인이나 대체품 채택이 아니다. 하단은 **같은 BOM Value와 footprint 그룹별 필요 수량**의 CT 가격 단계이며, 값이 다른 저항들을 한 품번처럼 합쳐 할인하지 않는다. 상단의1개 단가 또는2배 배수는 부품 선택·분산구매 변동을 보기 위한 설계 가정으로, 판매자가 보장한 최대 가격이 아니다.

| 예산 종류 | 카드당 Ref 수 | 대표 가격 근거 | 상단 가정/개 |
|---|---:|---|---:|
| 일반 저항0402 / 값별 | 63 | [RC0402FR-0710KL](https://www.digikey.com/en/products/detail/yageo/RC0402FR-0710KL/726523) | $0.1 |
| 100n·10n X7R0402 | 82 | [GRM155R71A104KA01D](https://www.digikey.com/en/products/detail/murata-electronics/GRM155R71A104KA01D/2610881) | $0.1 |
| 1n·1.2n C0G0402 | 10 | [GRM1555C1H102JA01D](https://www.digikey.com/en/products/detail/murata-electronics/GRM1555C1H102JA01D/702509) | $0.1 |
| 12p C0G1%0402 | 2 | [GRT1555C1H131FA02D](https://www.digikey.com/es/products/detail/murata-electronics/GRT1555C1H131FA02D/16033897) | $0.22 |
| 1u10V X7R0402 | 8 | [GRM155Z71A105KE01D](https://www.digikey.com/en/products/detail/murata-electronics/GRM155Z71A105KE01D/16707019) | $0.1 |
| 10u10V X7R0603 | 5 | [GRM188Z71A106KA73D](https://www.digikey.com/en/products/detail/murata-electronics/GRM188Z71A106KA73D/13401725) | $0.28 |
| 미선정 .1%/25ppm 저항0402 | 6 | [TNPW040215K0BEED](https://www.digikey.com/en/products/detail/vishay-dale/TNPW040215K0BEED/1606442) | $0.52 |
| C94 명시품, 단가 미확인 | 1 | [CL21A226MOCLRNC](https://www.digikey.com/en/products/detail/samsung-electro-mechanics/CL21A226MOCLRNC/5961264) | $0.72 |

C94는 CL21A475KOCLRNC 4.7u16V X5R0805를 그대로 유지하고, 같은 제조사22u16V X5R0805 가격으로 예산만 잡았다. C0G1% 12p와 .1%/25ppm 정밀저항의 상단은 각각 대표1개 가격의2배다. 나머지 일반 저항·커패시터의 상단은 대표1개 단가이며, 실제 값별 가격과 소량 조달 분할이 다를 수 있다. 별도 승인 없이 모든 일반부품을 이 대표품으로 바꾸지 않는다.

## FT232HQ의 소량 포장과 품절 구분

[FTDI 제조사 직접 판매 페이지](https://ftdichip.com/products/ft232hq/)의 오늘 색인은 **FT232HQ qty1–259 컷테이프**, TRAY260–2999, REEL3000개 이상을 명시하며1–9개$3.85/10–49개$3.70과 Buy Now를 표시한다. 직접 열기는403 응답이어서 재고 수량과 한국 배송은 미확인이다. 계획 소계에는 이 공식 컷테이프 가격을 조건부로 사용했다. Reel 품절만으로 시제품 조달 전체가 불가능하다고 판단하지 않는다.

[DigiKey REEL](https://www.digikey.com/en/products/detail/ftdi-future-technology-devices-international-ltd/FT232HQ-REEL/2614626)과 [TRAY](https://www.digikey.com/en/products/detail/ftdi-future-technology-devices-international-ltd/FT232HQ-TRAY/4006919)는 각각 재고0을 표시했다. TRAY는 소매MOQ1/$4.09도 표시하므로 제조사 트레이 크기260과 구분한다. Mouser REEL도 재고0이었다.2027년 예상 입고일은 확정 납기가 아니다. FT232HL LQFP나 PD기능이 있는 다른 칩으로 대체하지 않았다. [FT232H 공식 규격](https://ftdichip.com/wp-content/uploads/2020/07/DS_FT232H.pdf)

TPS2553DBVR·TPS386000RGPR·TPS7A2033PDQNR의 재고0은 해당 조회 판매처에 한정한다. TMP302의13개와 C79의18개 재고는20장분을 충족하지 못하며 다른 marketplace 재고와 가격을 임의 합산하지 않았다. 원래 R114의 재고2개와 R11의MOQ10,000 문제는 위 동일 사양 채택으로 해소한 설계 선택이며, 새 재고를 예약했다는 뜻은 아니다.

### 포장만 다른 후보 — 선택 BOM에 미적용

| 기존 → 후보 | 5장 필요 수량 | 적용 USD 단가 / 금액 | 최근 페이지 재고 | 근거 |
|---|---:|---|---:|---|
| TPS2553DBVR → TPS2553DBVT | 10 | 0.985 / 9.85 | 1,471 | [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/TPS2553DBVT/1984893) |
| TPS386000RGPR → TPS386000RGPT | 10 | 2.728 / 27.28 | 3,329 | [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/TPS386000RGPT/2171108) |

TI 포장 부록의 DBV6 및 RGP20 동일 디바이스에서 R3000/T250 차이를 확인했다. 후보$37.13을 선택 부품 소계에 더하지 않았고, 동작이 다른TPS2553-1/TPS386040은 후보가 아니다. 구매 포장 변경을 채택하면 BOM의 포장 식별도 동기화해야 한다.



## 재현·검증

`python scripts/calculate_component_cost.py --verify --self-test`는299행 BOM 및 회로도22개 확정 변경, DNP/구리 제외,48개 가격 그룹과177개 예산 Ref의 중복·누락0, 수량별 tier/MOQ/재고 분리 및 R12 MOQ 잔여 개수의 비용 포함을 검사한다. 신규 관측 검토 후 `--write`는 계산 JSON만 갱신한다. 네트워크·회로도·PCB·주문·HTML에는 쓰지 않는다. 대표가격은 정확품번 견적으로 분류되지 않으며, 필요한 가격 단계가 없으면 전체 예산을0원으로 통과시키지 않는다. 현재8층 기판값은 계속 미확정이다.

## 벤치 선택 부품 — 2026-09-05 관측 유지

| 부품 / 용도 | 5장 수량 | 적용 USD 단가 | 금액 | 공개 재고 / 포장·MOQ | 출처 |
|---|---:|---:|---:|---|---|
| Samtec PCIE-164-02-F-D-TH / JC1 | 5 | 3.7600 | 18.80 | 250개, Tube, 1개 가격단계 | [DigiKey](https://www.digikey.com/en/products/detail/samtec-inc/PCIE-164-02-F-D-TH/6561619) |
| TE 2041262-1 / JM1 | 5 | 1.3900 | 6.95 | 11,871개, Cut Tape, 1개 가격단계 | [DigiKey](https://www.digikey.com/en/products/detail/te-connectivity-amp-connectors/2041262-1/5431235) |
| Hirose FH12-16S-0.5SH(55) / JH1·JH2 | 10 | 0.4278 | 4.278 | 11,817개, MOQ1·배수1, 10개 가격단계 | [LCSC](https://www.lcsc.com/product-detail/C596731.html) |
| Vishay WSLP1206R0100FEA / R7…R11 | 25 | 0.3720 | 9.30 | 401,511개, Cut Tape, MOQ1, 25개 가격단계 | [DigiKey](https://www.digikey.com/en/products/detail/vishay-dale/WSLP1206R0100FEA/1883279) |

위4행만 **USD39.328 ≈39.33**. 모두 2026-09-05 페이지를 다시 열어 재고·단가를 확인했다. JH의 정확한(55) suffix는 기구 문서 기준이며 CSV의 MPN 칸은 아직 비어 있다. LCSC의 제조사 공인 판매점 여부까지 별도로 감사한 결과는 아니다. JP1/JP2 터미널, 헤더, 일반 저항·커패시터·LED, 나사·스페이서 및 가공 부품은 이 소계에 포함되지 않는다.


## 독립 벤치의 외부 구매품 — 2026-09-05 관측 유지

PCB 제조 수량5장과 완전한 시험 스테이션5대는 다르다. Pi·전원·케이블은 우선 **스테이션1대분** 기준이다. 하나의 Pi와 케이블을 MINI/CEM 고정 위치 사이에서 전원을 끈 뒤 옮긴다.

| 항목 | 1대 참고 가격 | 5대 조건 | 검증과 남은 조건 |
|---|---:|---|---|
| Raspberry Pi5 2GB SC1110 | USD65.00 | 산술상325.00, 5개 재고 보장 아님 | [PiShop US](https://www.pishop.us/product/raspberry-pi-5-2gb/) 당일 IN STOCK, 수량 비공개. RAM2GB는 가격 후보 |
| 공식27W USB-C EU White SC1152 | USD12.00 | 산술상60.00, 잠정값 | [Mouser](https://www.mouser.com/ProductDetail/Raspberry-Pi/SC1152?qs=HoCaDK9Nz5co1o6bzxkXGQ%3D%3D) 약2개월 색인 재고918. [Newark](https://www.newark.com/raspberry-pi/sc1152/power-supply-usb-c-5-1v-5-a-wht/dp/82AK3954) 색인 USD12.80·1037개; 두 판매처의 최신 직접 가격·재고 검증은 미완. 한국 배송 버전 최종 확인 |
| 12V 어댑터 후보 MEAN WELL GST25A12-P1J | USD14.30 | 5개 단가13.60 →68.00 | [DigiKey](https://www.digikey.com/en/products/detail/mean-well-usa-inc/GST25A12-P1J/7703648) 당일862개·MOQ1. 12V2.08A25W. AC전원코드와 DC변환배선 별도 |
| Active Cooler SC1148 | USD10.95 | 산술상54.75, 5개 재고 보장 아님 | [PiShop US](https://www.pishop.us/product/raspberry-pi-active-cooler/) 당일 색인 IN STOCK, 수량 비공개; 기구 간섭 확인 후 선택 |
| SanDisk32GB + OS64, PiShop1337-1 | USD19.95 | 산술상99.75, 재고 미확정 | [PiShop US](https://www.pishop.us/product/class-10-microsd-card-with-raspberry-pi-os-bookworm-32gb/) 공개 가격. 정확 SanDisk MPN·재고량 미공개인 부팅 미디어 후보 |
| 규격에 맞는 PCIe FFC | 미확정 | 스테이션당1개 | 16↔16극·0.5mm·반대 면 접점·50mm 이하·90Ω±10% 제어임피던스의 정확 MPN/가격 확인 필요 |

현재 B1 캐리어에는12V→3.3V/1.5V 변환기와 조정 가능한 rail 전류 제한기가 없다. **12V 어댑터를 추가하는 것만으로 독립 벤치 전원이 완성되지는 않는다.** 추가 전원 보드/모듈의 회로·MPN·가격은 미선정이다. GST25A12-P1J는 현재 PCB BOM의 확정품이 아닌 후보이며, IEC C14용 한국 전원코드와 중심양극2.1mm jack→JP터미널 배선이 필요하다. 어댑터의2.08A 정격은 CEM12V 초기0.5A 사용 범위를 포괄하지만, 프로젝트 rail별 전류 제한·기동순서·부하단 허용전압을 검증했다는 뜻은 아니다.

FFC는 일반 카메라 케이블 가격으로 대체하지 않는다. [Raspberry Pi 공식 규격](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf)을 적용한다. 저렴한 [Pimoroni PIM702 50mm](https://www.adafruit.com/product/5931)는16↔18접점 전용이므로 현재16핀FH12에 대한 선정품에서 제외했다. 벤치 baseplate·bracket·jaw와 나사·스페이서·절연부품 가공/구매비도 별도다.

## 선택 계측 장비 — 2026-09-05 관측, 직접 구성비 제외

[RIGOL DP832의 RIGOL 직송 DigiKey Marketplace](https://www.digikey.com/en/products/detail/rigol-technologies/DP832/10468135)는 USD449·당일재고2대·약3일 발송으로 표시한다. 스테이션1대의 개발용 전원 후보일 뿐 필수 PCB BOM 가격에 더하지 않았다. 5대 즉시 확보로 계산하지 않았고, 한국 배송·정확도·저전류 제한 오차·실제 케이블 전압강하의 최종 적합성은 별도 검토다.

다음 견적 갱신에서는 FPGA의 최신 MOQ1 공급, FT232HQ 납기, 선택 포장 suffix의 BOM 반영 여부, 독립 rail 전원과 정확 FFC를 먼저 닫아야 한다. 현재 전체 부품비 예산의 대표가격177개를 실제 승인 품번과 제조사가 요구하는 실장 여분으로 치환해 구매 견적을 확정해야 한다.
