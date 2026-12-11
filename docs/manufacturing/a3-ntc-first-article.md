# A3 NTC 초도 제작 견적

열 검증용 초도품은 R172 464 kΩ과 R173 57.6 kΩ으로 견적한다. 센서 차단과 냉각 복귀 명목값은 59.8°C와 49.8°C다. R173을 71.5 kΩ으로 바꾸면 같은 PCB에서 65.6/55.5°C 조합을 시험할 수 있다. 기존 TMP303C판과 NTC판의 BOM·배치·전기검사 자료는 각각의 ZIP을 사용한다. [A3 NTC 제작·조립 견적 ZIP](../../review/a3-ntc-push-pull/A3-NTC-FIRST-ARTICLE-RFQ.zip) · [부품 교체와 검증 조건](../a3-ntc-push-pull.md#같은-pcb에서-교체-가능한-열-보호-저항) · [제작사 요청서](a3-ntc-factory-rfq.md)

## 제작사와 공정 확인

**PCBWay Advanced를 우선 견적 대상으로 선정했다.** 30.00 × 50.95 mm의 8층 맞춤 적층에 본체 ENIG, 접점 선택 전해 경질금 ≥30 µin 및 Ni ≥120 µin, 45° 모따기, Ø0.15 mm를 포함한 선택 비아 충전이 필요하다. PCBWay는 필요한 공정군을 공개한다. 모따기 0.15 ±0.05 mm/면과 완성 접점 두께 0.90–1.10 mm는 실제 공구·패널 공정도에서 확인해야 한다. JLCPCB는 전해 경질금 서비스를 제공하지 않으므로 A3에서는 공개 실장 요율을 예산의 참고값으로 썼다. [PCBWay 고급 공정표](https://www.pcbway.com/advanced-pcb-capabilities.html) · [선택 도금과 모따기 공차](https://www.pcbway.com/capabilities.html) · [JLCPCB 도금 지원](https://jlcpcb.com/blog/pcb-gold-plating-hard-gold-vs-enig)

| 재검사 항목 | NTC판 결과 |
| --- | --- |
| KiCad·CAM | 18장 회로도. ERC·DRC·미연결·회로도 대조 각각 0건. Gerber 15개, 도금 홀·슬롯 661개, 비도금 홀 2개. |
| 접점과 BGA | 외곽·키·금도금 접점 52개를 이전 SPI판과 대조했다. U1의 동박·마스크·페이스트 플래시는 층마다 381개가 일치한다. 최종 8층 명목 적층과 PCIe·REFCLK·USB 배선 객체 187개도 일치한다. |
| 홀과 작업 공구 | Ø0.15 mm 비아 154개, Ø0.20 mm 비아 503개를 드릴과 대조했다. Ø0.182/0.232 mm 보정 공구의 최소 홀 사이 간격은 0.302655 mm다. 내층 이종 동박까지 최소 0.213270 mm다. |
| 환형 링 | 공구 보정과 반경 방향 손실 20 µm를 적용한 3 mil 검토에서 405곳이 미달하며 그중 Type VII는 87곳이다. 외층을 명목 완성 홀 기준으로 계산하면 각각 374곳과 79곳이다. 총 Type VII 172곳의 좌표와 전체 비아 657개의 층별 랜드 치수를 제공한다. |
| 조립과 전기검사 | 286개 실장품, 98종 구매 품번, SMT 1,214접점, USB-C 탭 수작업 4접점. 422개 물리 넷 그룹에 IPC 검사 레코드 1,987개. |

`Checks/A3-NTC-drill-envelope.json`과 `CAM/A3-NTC-all-via-process.csv`는 제조 공차를 대입할 수 있는 기하 검토 자료다. 실제 드릴과 등록 공차, 환형 링 기준, 샘플 단면, 솔더마스크 정합, C3 모따기와 C4 임피던스는 제작사에 공정과 비용을 확인한다. 닫힌 X61에서의 열, USB-C 하면 공간과 PCIe 열거는 조립품으로 검증한다. [NTC 실물의 고온·단선·단락 시험](../a3-b1-bring-up.md#조정형-ntc-초도품)

## 수량별 예산

| 수량 | PCB·한국 운임 이력 | 양면 실장비 모델 | 부품비 모델 | 합계 |
| ---: | ---: | ---: | ---: | ---: |
| 5장 | $968.58 | $296.97–313.80 | $541.04–591.85 | **$1,806.59–1,874.23** |
| 10장 | $976.25 | $356.01–372.84 | $951.40–1,062.88 | **$2,283.66–2,411.97** |
| 20장 | $991.58 | $410.09–426.92 | $1,865.38–2,091.18 | **$3,267.05–3,509.68** |

베어보드와 운임은 2026-12-05 같은 외곽·적층의 PCBWay 공개 계산값이다. 실장비는 JLCPCB Standard 요율, 지그 두 개, 98개 공용 피더 또는 면별 합계 109회, 장당 X-ray 20개를 적용했다. 부품비는 현재 NTC BOM을 기준으로 공통 부품 관측가, 열회로 전용 부품의 공개 소량 단가와 일부 품목의 예산 가정을 합산했다. 주문 시 부가세·관세, 공정 추가비, 쿠폰 및 계측, 특수 스텐실·조립 취급, 부품 배송·로딩 여유, 전체 릴 구매비를 별도로 확인한다. 이 범위는 제작사가 NTC판에 회신한 견적을 포함하지 않는다. [수량별 산출 근거](../data/a3-ntc-first-article-budget.json) · [PCB·운임 이력](quote-observations.json) · [JLCPCB 실장비 요율](https://jlcpcb.com/help/article/pcb-assembly-price)

U45 `TLV1812DSGR`의 정확한 2 × 2 mm WSON 소량 재고와 가격은 견적 확인 항목이다. 같은 비교기의 VSSOP 소량 가격을 참고해 WSON 한 개당 $1.05–3.00을 배정했다. 두 패키지는 랜드가 다르다. 열회로의 일부 0402 저항은 개당 $0.05–0.20을 예산에 반영했다. TH1, U44와 신규 커패시터에는 동일 품번의 공개 소량 단가를 적용했다. [TI U45 WSON](https://www.ti.com/product/TLV1812/part-details/TLV1812DSGR) · [VSSOP 가격 참고](https://www.digikey.com/en/products/detail/texas-instruments/TLV1812DGKR/22106797) · [DigiKey TH1](https://www.digikey.com/en/products/detail/murata-electronics/NCU15WF104F6SRC/13693243)
