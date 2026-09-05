# 주요 부품 공개 가격 확인 — 2026-09-05

**5장분의 확인된 일부 부품 소계는 벤치 USD39.33, 카드 전원 IC 3종 USD29.52다. 전체 BOM 가격이나 완성품 가격은 아니다.** FPGA의 최신 소량 재고, 품절된 FT232HQ, 독립 벤치용 추가 전원·FFC가 미확정이므로 전체 합계는 산출하지 않았다. 가격·재고는 공개 웹페이지 관측이며 예약 또는 공급 확약이 아니다. [기계 판독 데이터](component-price-check.json)에 수량·포장·검증 방식과 입력 BOM 해시를 기록했다.

기준은 벤치 PCB5장·카드 PCB5장, 여분0개다. 조립 손실분·PCB·스텐실·실장·재릴링·운송·한국 부가세/관세·기구 가공비는 제외했다. USD 공개 가격을 환산하지 않았다. 판매처가 미국 배송에만 표시하는 tariff를 한국 견적에 임의 가산하지 않았다. 장바구니·주문·가입·문의 전송은 하지 않았다.

## 벤치의 현재 선택 부품

| 부품 / 용도 | 5장 수량 | 적용 USD 단가 | 금액 | 공개 재고 / 포장·MOQ | 출처 |
|---|---:|---:|---:|---|---|
| Samtec PCIE-164-02-F-D-TH / JC1 | 5 | 3.7600 | 18.80 | 250개, Tube, 1개 가격단계 | [DigiKey](https://www.digikey.com/en/products/detail/samtec-inc/PCIE-164-02-F-D-TH/6561619) |
| TE 2041262-1 / JM1 | 5 | 1.3900 | 6.95 | 11,871개, Cut Tape, 1개 가격단계 | [DigiKey](https://www.digikey.com/en/products/detail/te-connectivity-amp-connectors/2041262-1/5431235) |
| Hirose FH12-16S-0.5SH(55) / JH1·JH2 | 10 | 0.4278 | 4.278 | 11,817개, MOQ1·배수1, 10개 가격단계 | [LCSC](https://www.lcsc.com/product-detail/C596731.html) |
| Vishay WSLP1206R0100FEA / R7…R11 | 25 | 0.3720 | 9.30 | 401,511개, Cut Tape, MOQ1, 25개 가격단계 | [DigiKey](https://www.digikey.com/en/products/detail/vishay-dale/WSLP1206R0100FEA/1883279) |

위4행만 **USD39.328 ≈39.33**. 모두 당일 페이지를 다시 열어 재고·단가를 확인했다. JH의 정확한(55) suffix는 기구 문서 기준이며 CSV의 MPN 칸은 아직 비어 있다. LCSC의 제조사 공인 판매점 여부까지 별도로 감사한 결과는 아니다. JP1/JP2 터미널, 헤더, 일반 저항·커패시터·LED, 나사·스페이서 및 가공 부품은 이 소계에 포함되지 않는다.

## 카드의 주요 IC

| 부품 / 용도 | 5장 수량 | 적용 USD 단가 | 금액 | 공개 재고 / 상태 | 출처 |
|---|---:|---:|---:|---|---|
| TPS62825ADMQR / U3·U4·U5 | 15 | 0.991 | 14.865 | 2,915개, Cut Tape MOQ1, 10개 가격단계 | [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/TPS62825ADMQR/13627455) |
| TPS62162DSGR / U32 | 5 | 1.860 | 9.30 | 19,698개, Cut Tape MOQ1 | [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/TPS62162DSGR/2833447) |
| TPS2116DRLR / U33 | 5 | 1.070 | 5.35 | 66,675개, Cut Tape MOQ1 | [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/TPS2116DRLR/15205127) |

위3행만 **USD29.515 ≈29.52**. TPS62825ADMQ의 R은 포장 suffix이며 필수인 A forced-PWM와 DMQ footprint를 유지한 가격이다. 일반 TPS62825DMQ로 바꾼 가격이 아니다. 나머지 전원/논리 IC와 MLCC·인덕터·플래시·USB-C 등은 포함되지 않는다.

| 현 선택 부품 | 5장 수량 | 참고 단가 / 금액 | 조달 상태 |
|---|---:|---|---|
| LFE5UM-25F-8BG381C | 5 | USD34.90 / 174.50 | [Mouser](https://www.mouser.com/ProductDetail/Lattice/LFE5UM-25F-8BG381C?qs=SElPoaY2y5J82lO7tUZJGA%3D%3D) 색인에 재고485개·1개 가격단계. 색인 약2개월 경과, 직접 페이지 재검증 실패. **조건부 참고값** |
| FT232HQ-REEL / U11 | 5 | USD4.09 / 20.45 | [DigiKey](https://www.digikey.com/en/products/detail/ftdi-future-technology-devices-international-ltd/FT232HQ-REEL/2614626) 재고0, 2027-02-19/03-16 입고 예상. 즉시 조달 합계에서 제외 |
| TPS2553DBVR / U2·U31 | 10 | USD0.798 / 7.98 | [Mouser](https://www.mouser.com/en/ProductDetail/Texas-Instruments/TPS2553DBVR?qs=QZKT0uTfj2LY8QSfRgrLvA%3D%3D) 재고0, 2026-09-22 입고 예상. 색인3일 경과 |
| TPS386000RGPR / U20·U21 | 10 | USD2.303 / 23.03 | [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/TPS386000RGPR/5143343) 당일 재고0 |

FPGA의 Mouser [분류 페이지](https://www.mouser.co.il/c/semiconductors/integrated-circuits-ics/embedded-processors-controllers/fpga-field-programmable-gate-array/?tradename=ECP5)는 Min1/Mult1을 표시한다. 공장 Tray90개와 소매 MOQ를 구분했다. [DigiKey의 동일 FPGA](https://www.digikey.com/en/products/detail/lattice-semiconductor-corporation/LFE5UM-25F-8BG381C/5358097)는 상시 재고 품목이 아니며 가격단계가90개부터이므로 그 단가×5를 실제 구매비로 쓰지 않았다.

FT232HQ는 [TRAY](https://www.digikey.com/en/products/detail/ftdi-future-technology-devices-international-ltd/FT232HQ-TRAY/4006919)도 재고0이다. [LCSC의 당일 페이지](https://www.lcsc.com/product-detail/C82158.html)도 품절로 바뀌어, 이전 색인에 남아 있는 재고34개·USD21.1572를 채택하지 않았다. [Farnell](https://uk.farnell.com/ftdi/ft232hq-reel/interface-usb-uart-fifo-48qfn/dp/1870925)도 주문 후2027년 납기 표시다. 미래 입고일은 확정 납기가 아니다.

### 포장만 다른 변경 후보 — 현재 BOM에 적용하지 않음

| 현 부품 → 후보 | 5장 수량 | USD 단가 / 금액 | 당일 재고 / 구매 조건 |
|---|---:|---|---|
| TPS2553DBVR → TPS2553DBVT | 10 | 0.985 / 9.85 | 1,471개, Cut Tape MOQ1·10개 가격단계, [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/TPS2553DBVT/1984893) |
| TPS386000RGPR → TPS386000RGPT | 10 | 2.728 / 27.28 | 3,329개, Cut Tape MOQ1·10개 가격단계, [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/TPS386000RGPT/2171108) |

후보2행은 합계USD37.13이며 기존 R 행과 중복 합산하지 않는다. TI의 [TPS2553 포장 부록](https://www.ti.com/lit/ds/symlink/tps2553.pdf)은 DBV6·동일2553마킹에서 R3000개/T250개를, [TPS386000 포장 부록](https://www.ti.com/lit/ds/symlink/tps386000.pdf?ref_url=https%253A%252F%252Fwww.ti.com%252Fproduct%252FTPS386000%252Fpart-details%252FTPS386000RGPR&ts=1778223929471)은 동일 TPS386000/RGP20에서 R3000개/T250개를 열거한다. TPS2553-1이나 TPS386040처럼 동작이 다른 부품은 이 후보에 포함하지 않았다.

## 독립 벤치를 구성하는 외부 구매품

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

## 선택 계측 장비 — 직접 구성비에서 제외

[RIGOL DP832의 RIGOL 직송 DigiKey Marketplace](https://www.digikey.com/en/products/detail/rigol-technologies/DP832/10468135)는 USD449·당일재고2대·약3일 발송으로 표시한다. 스테이션1대의 개발용 전원 후보일 뿐 필수 PCB BOM 가격에 더하지 않았다. 5대 즉시 확보로 계산하지 않았고, 한국 배송·정확도·저전류 제한 오차·실제 케이블 전압강하의 최종 적합성은 별도 검토다.

다음 견적 갱신에서는 FPGA의 최신 MOQ1 공급, FT232HQ 납기, 선택 포장 suffix의 BOM 반영 여부, 독립 rail 전원과 정확 FFC를 먼저 닫아야 한다. 그 뒤 남은 BOM을 제조사가 요구하는 실장 여분과 함께 계산할 수 있다.
