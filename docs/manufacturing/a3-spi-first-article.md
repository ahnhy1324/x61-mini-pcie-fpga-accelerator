# A3 SPI 최신판 제조 견적과 검증

[초도 견적 ZIP](../../review/a3-spi-bias/A3-SPI-FIRST-ARTICLE-RFQ.zip)에 8층 KiCad, 회로도 17장, 거버 15개, PTH·NPTH, IPC-D-356, 275개 실장 BOM·CPL, 조립 STEP, 검사표 및 C1–C4 쿠폰을 포함했다. 외부 업체에는 ZIP의 `START-HERE-A3-SPI-FIRST-ARTICLE.md`를 먼저 읽도록 안내한다. 이전 273개 실장 견적의 PCB·BOM은 해당 판본의 이력이다. [업체용 영문 RFQ](a3-spi-factory-rfq.md) · [회로·아트웍·3D 검토](../../review/index.html#a3-spi-bias)

초도 BOM의 C140·C143·C146은 1 nF다. 동일 PCB의 냉간 부팅 비교 시험에는 해당 위치에 330 pF 세 개를 실장한다. 시험용 BOM과 CPL은 시험 ZIP에 있으며 수량별 견적은 1 nF 초도판 기준이다. [330 pF 시험과 검증](a3-fast-ct-trial.md)

## PCBWay Advanced 선정과 공정 여유

A3의 첫 견적 대상으로 PCBWay Advanced를 선정했다. 공개 공정표에 **ENIG와 선택 하드골드 조합**, 0.15 mm 기계 드릴, 45° 모따기가 있다. 짧은 키와 양면 모따기, 그 위치의 도금 버스 제거 및 Type VII 공정은 패널 도면과 단면으로 심사한다. 공개 MISRC 주문 사례에서 고객이 비아 충전 범위를 명확히 해야 했던 점을 반영해, 작업 대상 166곳을 좌표로 지정했다. [PCBWay 공정표](https://www.pcbway.com/advanced-pcb-capabilities.html) · [PCBWay 접점 마감·모따기 표](https://www.pcbway.com/capabilities.html) · [MISRC 주문자 사례](https://www.reddit.com/r/vhsdecode/comments/1hsfo8r/)

PCBWay의 얇은 엣지 카드 구매 후기는 삽입과 수령 상태를 사진으로 남겼으나 도금 종류와 두께의 성적서는 제시하지 않았다. JLCPCB에서 조립한 구매자가 X-ray에서 비아 위치의 접합부 공극을 봤다는 사례도 있다. 사진으로는 공극의 원인과 충전 단면을 판정하기 어렵다. A3에서는 C3 접점 양면의 Au/Ni 측정, C2 충전 단면, U1/U6 실제 접합의 X-ray를 각각 요청한다. [PCBWay 엣지 카드 실물 후기](https://irq5.io/2018/04/07/pcbway-pcb-review/) · [실장 구매자의 X-ray 사례](https://www.reddit.com/r/PrintedCircuitBoard/comments/1mpg00e/)

- 독립 CAM에서 골드핑거 52개, U1 동박·마스크·페이스트 381개씩, 홀·슬롯 656개를 대조했다. IPC-D-356은 1,955개 위치와 418개 물리 그룹을 제공한다. 원 KiCad 논리 검사 파일에는 425개 넷을 보존했다.
- Ø0.182/0.232 mm 보정 공구에서 최소 홀 간격은 0.302655 mm, 내층 이종 동박 이격은 0.213270 mm다. 반경 방향 20 µm를 차감한 3 mil 링 검토에서 기준 미만 비아는 510개에서 **472개**로, 그중 Type VII는 114개에서 **95개**로 줄었다. C2의 두 최소 간격 쌍은 최신 CAM과 일치한다. 업체에는 보정 공구, 실측 링, 등록 공차와 단면 성적을 요청한다. [비아 랜드 개선과 공정 한계](a3-spi-via-rings.md)
- 양면 스텐실 0.080 mm에서 상면 581개, 하면 646개 개구를 확인했다. 두 면 모두 개구 면적비 0.66 미만은 0곳이다. R171.1은 Type VII 충전·평탄화·동 캡을 지정하고 U6 아래 두 GND 랜드에는 구멍이 없다. USB-C 실드는 별도 납땜 4점이다.
- 실제 X61 CN10은 5.60 mm 깊이 가정과 대조해야 한다. R170·R171 본체는 삽입 끝에서 5.98 mm, R120 본체는 5.70 mm 떨어진다. R120·R22·U22의 KiCad 조립 외곽은 5.60 mm 가정 구역에 걸친다. 본체·납땜·소켓을 각각 확인한다. 냉간 부팅 계산의 PCIe Detect 여유는 PERST# 100 ms 가정에서 +35.93~+40.82 ms, 1 ms 가정에서 −63.07~−58.18 ms다. 실제 X61에서 SPI·INIT_N·DONE·REFCLK·PERST#와 Detect를 동시 측정해 확인한다.

## 5·10·20장 잠정 예산

| 수량 | 기판·한국 DHL 과거 공개 계산 | 부품 모델 | 실장 공정 모델 | 합계 |
| ---: | ---: | ---: | ---: | ---: |
| 5장 | $968.58 | $537.41–573.09 | $286.98 | **$1,792.97–1,828.65** |
| 10장 | $976.25 | $946.25–1,028.21 | $314.67 | **$2,237.17–2,319.13** |
| 20장 | $991.58 | $1,855.44–2,022.11 | $403.65 | **$3,250.67–3,417.34** |

기판과 운임은 같은 외곽의 2026-12-05 PCBWay 공개 계산 이력이다. 실장은 JLCPCB Standard 공개 요율을 90개 임시 피더 그룹, 양면, SMT 접점 1,189개, 수작업 4점과 장당 X-ray 21개에 적용했다. 실제 PCBWay 조립 단가, 지그·검사 추가비, 쿠폰, 세금 및 사급 자재 취급비는 견적에서 확인한다. U6는 LCSC 카탈로그 공개 기록의 단가를 적용해 5·10·20개가 각각 $16.45, $28.83, $57.66이다. 공급사에 현재 수량, 납기와 로트 추적을 요청한다. [이전 기판 계산 내역](a3-tps3898-rfq.md#수량별-예산-기준) · [공개 실장 요율](https://jlcpcb.com/help/article/pcb-assembly-price) · [LCSC C2760370](https://www.lcsc.com/product-detail/FLASH_Winbond-Elec-W25Q32JWUUIQ_C2760370.html) · [품목별 계산 데이터](../data/a3-spi-first-article-budget.json)

합계는 정밀 저항 3개 품번의 전량 릴 구매를 제외한 계획값이다. 이전 조사에서 R9와 R104/R105/R110/R111의 최소 릴 합계는 **$7,704.62**였다. 업체가 정확한 소량 자재를 확보할 수 있는지, 공급자와 수량을 가격과 별도로 확인해야 한다. −7I와 대체 분압 저항을 사용한 과거 옵션 D는 별도 판본이며 이번 ZIP의 BOM은 기본 부품을 지정한다. [정밀 저항 조달 근거와 대체 옵션](current-board-budget.md#소량-초도-옵션-d)
