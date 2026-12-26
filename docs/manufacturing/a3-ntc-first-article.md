# A3 NTC 초도 제작 견적

열 검증용 초도품은 R172 464 kΩ과 R173 57.6 kΩ으로 견적한다. 센서 차단과 냉각 복귀 명목값은 59.8°C와 49.8°C다. 실물 열 여유를 확인한 뒤 [하면 확대도와 작업표](a3-ntc-r173-rework.md)에 따라 R173을 71.5 kΩ으로 교체하면 같은 PCB에서 65.6/55.5°C 조합을 시험할 수 있다. 교체 부품은 기본 발주 BOM에서 제외한다. 기존 TMP303C판과 NTC판의 BOM·배치·전기검사 자료는 각각의 ZIP을 사용한다. [A3 NTC 제작·조립 견적 ZIP](../../review/a3-ntc-push-pull/A3-NTC-FIRST-ARTICLE-RFQ.zip) · [부품 교체와 검증 조건](../a3-ntc-push-pull.md#같은-pcb에서-교체-가능한-열-보호-저항) · [제작사 요청서](a3-ntc-factory-rfq.md)

초기 기동은 지그 R7 0.50 A 한도에서 [기동 전류 절차](a3-ntc-inrush.md)를 따른다. RFQ의 `Checks/`에 전류 측정 양식과 분석 도구가 있다. 기동 전류·역급전과 저전압 복귀를 확인한 후 열 시험으로 넘어간다.

열 시험은 RFQ의 양면 측정 지도와 `Checks/`의 NTC 전용 파형·온도 CSV를 사용한다. 고온·저온·센서 단선·단락을 B1에서 확인하고, 덮개를 닫은 X61에서 두 실장값의 정상 부하와 접합 온도를 비교한다. [초도 계측과 판정](a3-ntc-thermal-first-article.md) · [양면 측정 지도](../../review/a3-ntc-push-pull/A3-NTC-thermal-probe-map.svg)

기본형과 소량형의 회로도 1·14–18쪽을 정리했다. 16쪽은 U44부터 R116·TP35까지 직접 연결을 보여 주고, 18쪽은 고온·저온·센서 단선·단락의 출력 상태를 표시한다. 두 조립의 429개 넷과 326개 회로도 부품을 각각 직전 파일과 대조했다. `Checks/A3-NTC-schematic-review.json`에 결과가 있으며 회로도 정리 단계에서는 Gerber·드릴·BOM·실장 좌표와 STEP이 직전 패키지와 일치했다. [전원·열 회로 PDF](../../review/a3-ntc-push-pull/A3-NTC-power-thermal-sheets.pdf)

이후 In2 상단 전원 배선과 하면 JTAG·C144를 수정했다. 새 PCB에서 기본·소량 실장의 전체 ERC·DRC·미연결·회로도 불일치는 각각 0건이며 두 실장의 동박과 홀 형상이 같다. [동일 배율의 상·하면과 17개 제조 출력](../../review/index.html#ntc-cam) · [JTAG와 C144 상세](../a3-track-angle-review.md) · [비아 657개 지도와 공구별 비교](../../review/a3-ntc-push-pull/A3-NTC-vias.html)

## 제작사와 공정 확인

**PCBWay Advanced를 우선 견적 대상으로 선정했다.** 30.00 × 50.95 mm의 8층 맞춤 적층에 본체 ENIG, 접점 선택 전해 경질금 ≥30 µin 및 Ni ≥120 µin, 45° 모따기, Ø0.15 mm를 포함한 선택 비아 충전이 필요하다. PCBWay는 필요한 공정군을 공개한다. 모따기 0.15 ±0.05 mm/면과 완성 접점 두께 0.90–1.10 mm는 실제 공구·패널 공정도에서 확인해야 한다. JLCPCB는 전해 경질금 서비스를 제공하지 않으므로 A3에서는 공개 실장 요율을 예산의 참고값으로 썼다. [PCBWay 고급 공정표](https://www.pcbway.com/advanced-pcb-capabilities.html) · [선택 도금과 모따기 공차](https://www.pcbway.com/capabilities.html) · [JLCPCB 도금 지원](https://jlcpcb.com/blog/pcb-gold-plating-hard-gold-vs-enig)

| 재검사 항목 | NTC판 결과 |
| --- | --- |
| KiCad·CAM | 18장 회로도. ERC·DRC·미연결·회로도 대조 각각 0건. Gerber 15개, 도금 홀·슬롯 661개, 비도금 홀 2개. |
| 미세 배선 | 전 층 직선 트랙의 같은 축 중복 40쌍을 정리했다. [내층 6개](a3-ntc-inner-width.md)에 이어 [외층 양면](a3-ntc-outer-width.md)의 최소 트랙 폭도 0.1016 mm로 조정했다. [입력 전원](a3-ntc-vin.md), [PCIe·접지 수정](a3-ntc-returns.md), [외부 USB 전원 변경](a3-ntc-usb-feed.md)을 반영한 4,854개 선분에서 45° 예외는 0개다. 외층 5 mil 미만은 553개다. [층별 집계](../../review/a3-ntc-push-pull/A3-NTC-line-widths.csv)를 기준으로 기초 동박과 식각 조건을 제작사와 확인한다. |
| 접점과 BGA | 외곽·키·금도금 접점 52개를 이전 SPI판과 대조했다. U1의 동박·마스크·페이스트 플래시는 층마다 381개가 일치한다. 최종 8층 명목 적층을 유지했다. 직전 NTC와 대조한 PCIe·REFCLK·USB 트랙 169개는 동일하고 고속 신호 비아 19개의 홀은 Ø0.15 mm로 변경했다. |
| 홀과 작업 공구 | Ø0.15 mm 비아 348개, Ø0.20 mm 비아 309개를 드릴과 대조했다. Ø0.182/0.232 mm 보정 공구의 최소 홀 사이 간격은 0.294829 mm다. 내층 이종 동박까지 최소 0.228975 mm다. |
| 환형 링 | [서측 전원 경로와 충전 비아 16곳](a3-ntc-west.md)을 수정했다. 이어서 In1과 In5에서 랜드를 하나씩 더 넓혔다. 공구 보정과 반경 방향 손실 20 µm를 적용한 3 mil 검토에서 미달 비아는 397 → 388 → 386 → 383 → 375 → 283 → 267 → 265 → 162 → **0곳**, Type VII는 79 → 72 → 70 → 67 → 63 → 52 → 36 → 34 → **0곳**으로 감소했다. 외층을 명목 완성 홀 기준으로 계산해도 0곳이다. 공구 지름이 +40 µm라면 265곳이 미달한다. [일반 비아 162개 수정과 W20 변경](a3-ntc-via-finish.md)을 우선 확인한다. [이전 비아 103곳의 동박 보강과 공구 지름별 결과](a3-ntc-ring-margin.md)를 확인한다. [홀 92곳과 충전 범위 변경](a3-ntc-signal-drills.md) 후 Type VII 190곳의 좌표와 비아 657개의 층별 랜드 치수를 제공한다. |
| 조립과 전기검사 | 286개 실장품, 98종 구매 품번, SMT 1,214접점, USB-C 탭 수작업 4접점. 422개 물리 넷 그룹에 IPC 검사 레코드 1,987개. |

`Checks/A3-NTC-drill-envelope.json`과 `CAM/A3-NTC-all-via-process.csv`는 제조 공차를 대입할 수 있는 기하 검토 자료다. 실제 드릴과 등록 공차, 환형 링 기준, 샘플 단면, 솔더마스크 정합, C3 모따기와 C4 임피던스는 제작사에 공정과 비용을 확인한다. 닫힌 X61에서의 열, USB-C 하면 공간과 PCIe 열거는 조립품으로 검증한다. [NTC 실물의 고온·단선·단락 시험](../a3-b1-bring-up.md#조정형-ntc-초도품) · [최신 NTC판 장착 STEP과 실측 위치도](../a3-x61-fit.md#a3-ntc-초도판-장착-검사)

기본형과 소량 실장 옵션의 KiCad 외부 STEP 참조를 ZIP에 함께 넣었다. 로컬 KiCad 표준 3D 라이브러리와 함께 압축을 푼 프로젝트에서 조립 모델을 다시 내보낼 수 있다. PCIe 초기화가 늦을 경우의 커패시터 시험도 동일 CAM을 사용한다. 기본형과 시험형의 부품표 및 동일한 좌표에서의 계측 조건을 확인한다. [330 pF 시험 조립과 검증](a3-ntc-fast-ct-trial.md)

양면 실크와 마스크 개구를 다시 대조했다. 전체 기능 표기를 0.15 mm 획으로 맞췄으며 TP14·TP15에는 `OUT1`·`OUT2`를 인쇄한다. 일부 작은 참조번호는 더 얇으므로 조립 좌표와 함께 확인한다. [실크·마스크 재임포트 결과](first-article-silkscreen.md)

[상단 전원과 비아 8곳](a3-ntc-local-dfm.md#in2-상단-전원과-비아-8곳)의 변경 후 같은 KiCad 원본에서 Gerber 15개, 작업 파일과 드릴 2개를 다시 출력했다. DNP 패드는 실장용 스텐실에서 제외했다.

**단면 검사 위치**는 `Checks/A3-NTC-C2-section-samples.csv`와 `Checks/A3-NTC-C2-drill-web.csv`에 있다. 두 홀 규격에 대해 링이 가장 작은 제품 위치와 비교용 위치를 지정했다. 반경 손실 20 µm를 차감하면 Ø0.15 mm 표본 U11.44 USB_EECLK의 In5는 **78.0 µm**, Ø0.20 mm 표본 U1.M13 CORE_1V1의 In4는 **76.5 µm**다. 내층 이종 동박까지 명목 홀 기준 최솟값은 0.244975 mm로 상세 8층 표의 보정 전 기준 9 mil보다 16.375 µm 크다. 지름 +32 µm 보정 후 최솟값은 0.228975 mm다. 이때 9 mil 미만은 0곳이며 지름 +40 µm에서는 37곳으로 늘어난다. 실제 공구 및 정합 조건은 제작사 공정 검토에 적용한다. [PCBWay 상세 8층 공정표](https://www.pcbway.com/capabilities.html)

**NTC판 전용 C2 쿠폰**은 25 × 15 mm이며 링이 가장 작은 위치 두 곳과 대조 위치 두 곳의 8층 랜드 지름을 복제한다. Type VII 16개와 개방 홀 16개를 두고, 가공 여유가 가장 작은 드릴 쌍 두 종류를 각각 두 방향으로 배치했다. 쿠폰 DRC·미연결은 0건이고, Gerber 15장과 도금 홀 32개 및 동박층별 비아 플래시 256개를 독립 재검사했다. 제작사에는 제품과 같은 패널·공정에서 쿠폰을 가공하고 단면 사진과 링·도금·홀 사이 절연 폭 측정값을 회신하도록 요청한다. [절단 위치도](../../review/a3-ntc-push-pull/A3-NTC-C2-section-map.png) · [쿠폰 KiCad·Gerber·STEP·기록지 ZIP](../../review/a3-ntc-push-pull/A3-NTC-C2-via-coupon.zip) · [검사 기준과 원본 좌표](a3-ntc-c2-via-microsection.md)

## 이전 배선 변경 이력

아래 수치는 해당 변경 시점의 기록이다. 현행 제조 수치는 [8층 거버와 드릴 재검토](a3-ntc-usb-feed.md)를 기준으로 한다.

가장 좁았던 In5 감지선 옆 드릴 여유가 **0.21327 → 0.23735 mm**로 증가했다. 현행 RFQ의 기본 실장과 소량 실장은 해당 내층 변경과 C2 쿠폰을 공용으로 사용한다. [내층 공차와 CAM 검증](a3-ntc-local-dfm.md) · [In5 거버 전후](../../review/a3-ntc-push-pull/A3-NTC-drill-to-sense.svg)

후속 보강에서는 In2·In4의 Ø0.40 mm 랜드 네 곳을 Ø0.43 mm로 변경했다. 바로 옆 네 배선은 기존 0.100 또는 0.125 mm 폭으로 재배치했다. [네 위치의 제조 거버 전후](../../review/a3-ntc-push-pull/A3-NTC-padstack-followup.png) · [좌표와 링 대조](../data/a3-ntc-padstack-followup.json)

세 번째 보강은 In3·In4·In5의 충전 비아 세 곳과 두 인접 신호에 적용했다. 접지 기준면 아래 공백과 차동 배선, 외층 동박·마스크·스텐실 및 드릴 형상을 대조했다. [세 위치의 전후 거버와 공차](a3-ntc-local-dfm.md#신호-내층-세-곳-추가-보강)

In5 AUX 2.5 V 서쪽 인입은 0.22 mm 일정 폭과 포어로 정리했다. 변경 위치의 설계 홀–동박 간격은 최소 0.2355 mm이며 Ø0.232 mm 보정 공구를 적용하면 0.2195 mm다. 이 전원 배선 수정 당시에는 내층 최소 이격과 C2 단면 위치가 유지됐다. [전후 배선과 전압 강하](../pcb-trace-width-review.md#a3-ntc의-in5-aux-25-v-서쪽-인입)

In2의 코어 1.1 V 중앙 인입은 0.80 mm 일정 폭과 포어 두 곳으로 정리했다. 인접 동박까지 0.1391 mm, 명목 홀까지 0.3000 mm의 간격을 확인했다. [코어 전원 거버와 부하별 전압 강하](../pcb-trace-width-review.md#a3-ntc의-in2-코어-11-v-중앙-인입)

## 수량별 예산

아래 금액은 기존 예산이다. Ø0.15 mm 홀 총 194곳 증가(이전 92곳, 이번 102곳)와 Type VII 예방 충전 18곳의 추가 원가는 미확정이다. [PCBWay 공정표](https://www.pcbway.com/capabilities.html)에는 0.20 mm 미만 드릴의 추가 비용 가능성이 명시돼 있다. 소구경 공구는 기존 판에서도 사용했으며 증분 비용과 최소 주문 조건은 수량별로 확인한다.

| 수량 | PCB·한국 운임 이력 | 양면 실장비 모델 | 기본 부품비 모델¹ | 기본 조합 합계¹ | 소량 실장 조합 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 5장 | $968.58 | $296.97–313.80 | $543.76–584.82 | $1,809.31–1,867.20 | **$1,839.98–1,897.87** |
| 10장 | $976.25 | $356.01–372.84 | $952.46–1,044.44 | $2,284.72–2,393.53 | **$2,345.16–2,453.97** |
| 20장 | $991.58 | $410.09–426.92 | $1,867.51–2,054.31 | $3,269.18–3,472.81 | **$3,390.06–3,593.69** |

베어보드와 운임은 2026-12-05 같은 외곽·적층의 PCBWay 공개 계산값이다. 실장비는 JLCPCB Standard 요율, 지그 두 개, 98개 공용 피더 또는 면별 합계 109회, 장당 X-ray 20개를 적용했다. 부품비는 현재 NTC BOM을 기준으로 공통 부품 관측가, 열회로 전용 부품의 공개 소량 단가와 일부 품목의 예산 가정을 합산했다. 주문 시 부가세·관세, 공정 추가비, 쿠폰 및 계측, 특수 스텐실·조립 취급, 부품 배송·로딩 여유, 전체 릴 구매비를 별도로 확인한다. 이 범위는 제작사가 NTC판에 회신한 견적을 포함하지 않는다. [수량별 산출 근거](../data/a3-ntc-first-article-budget.json) · [PCB·운임 이력](quote-observations.json) · [JLCPCB 실장비 요율](https://jlcpcb.com/help/article/pcb-assembly-price)

¹ 기본 조합에는 정밀저항 3품번의 구매비가 빠져 있다. 기존에 관측된 최소 릴 바스켓을 모두 구매하면 세 품번에 $7,704.62가 별도로 든다. 기본 U1 `LFE5UM-25F-8BG381C`는 DigiKey와 Mouser 공개 자료에서 비재고와 공장 납기 40주를 표시한다. 기본 FPGA 가격은 구매 가능 수량을 확보하기 전의 모델이다. [기본 U1 DigiKey](https://www.digikey.com/en/products/detail/lattice-semiconductor-corporation/LFE5UM-25F-8BG381C/5358097) · [기본 U1 Mouser](https://www.mouser.com/en/ProductDetail/Lattice/LFE5UM-25F-8BG381C?qs=SElPoaY2y5J82lO7tUZJGA%3D%3D)

U45 `TLV1812DSGR`는 DigiKey 싱가포르의 공개 스냅샷에 920개, 컷테이프 코드 `296-TLV1812DSGRCT-ND`, 1개 S$2.06, 10개부터 개당 S$1.495로 표시됐다. 2026-12-10 ECB 교차환율을 써서 USD 예산에 넣었다. 해당 스냅샷과 별도로 한국 공급 수량·납기는 확인이 필요하다. 일부 0402 저항은 개당 $0.05–0.20을 배정했다. TH1, U44와 신규 커패시터에는 동일 품번 공개 단가를 적용했다. [DigiKey U45 WSON](https://www.digikey.sg/en/products/detail/texas-instruments/TLV1812DSGR/22119545) · [ECB 기준환율](https://www.ecb.europa.eu/stats/exchange/eurofxref/shared/pdf/2026/12/20261210.pdf)

## 소량 실장 조합의 검증 조건

`Small-Lot/`의 18장 회로도와 KiCad 프로젝트는 U1을 산업용 −7I로, R9를 Panasonic 8.66 kΩ ±0.10%·±10 ppm/°C로 바꾼다. U43의 SERDES·TX 분압 저항 네 개에는 Vishay 2.70 kΩ·2.40 kΩ, ±0.10%·±10 ppm/°C를 적용한다. 두 채널의 명목 저전압 차단점은 1.0625 V다. Mouser 공개 자료에 −7I 27개가 표시됐다. 한국 공급 수량과 리플로 여유분은 확인이 필요하다. 온도 검증 목표는 FPGA 접합 추정 상한 75°C로 적용한다. [Mouser U1 −7I](https://www.mouser.com/en/ProductDetail/Lattice/LFE5UM-25F-7BG381I?qs=SElPoaY2y5IcjkNtBRwM0g%3D%3D) · [A3 FPGA 핀맵과 속도 등급](../a3-fpga-ball-review.md#같은-핀맵의-구매-후보)

별도 프로젝트에서 ERC·DRC·미연결·회로도 대조가 모두 0건이고, 논리 넷 429개와 실장 위치 286개, Gerber 15개 및 PTH/NPTH 가공 형상이 일치한다. 베어보드와 스텐실은 ZIP 상단 자료를 사용한다. 실장은 `Small-Lot/Assembly/`의 BOM과 CPL을 사용한다. 이전 60 Ω 전원 모델에서 저항 조합의 TX 부하 감시 여유는 초기 +1.580 mV, 1,000시간 저항 변화 민감도 +0.494 mV, 8,000시간 민감도 −0.079 mV다. 이 수치는 기존 수동 PDN과 접지 모델에서 저항 사양을 바꾼 계산이다. 이 조합으로 제작한 첫 장에서 CORE/TX 과도 전압, U43의 차단·복귀 및 −7I의 PCIe 반복 열거를 확인해야 한다. [분압·장기 민감도 모델](a3-precision-resistor-options.md#60-ω-초도-소량-조립-옵션-d) · [실물 부하 스텝 판정](../a3-b1-bring-up.md#11-v-부하-스텝-판정)
