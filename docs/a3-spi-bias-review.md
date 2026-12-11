# A3 Master SPI 풀업과 소켓 여유 검토판

ECP5 구성 핀 표의 Master SPI 권장값에 맞춰 SPI_IO0–3을 각각 IO_1V8에 10 kΩ으로 풀업했다. R170과 R171을 IO0·IO1에 추가했고, IO2·IO3의 R25·R26을 4.7 kΩ에서 10 kΩ으로 바꿨다. 네 위치의 주문 품번은 Yageo RC0402FR-0710KL이다. R17/R19의 470 Ω 구성 스트랩과 R23 4.7 kΩ CS# 및 R24 1 kΩ MCLK는 유지했다. [Lattice 구성 핀 표 4.5](https://www.latticesemi.com/api/document/download?id=50462#page=14) · [Yageo 0402 치수와 사양](https://yageogroup.com/component-documentation/download/specsheet/RC0402FR-0710KL)

## 소켓 여유와 PCB 변경

- U6를 Winbond W25Q32JWZPIQ 6 × 5 mm에서 **W25Q32JWUUIQ 4 × 3 mm**로 바꿨다. 데이터시트 §3.2–3.3에서 1.7–1.95 V, 32 Mbit와 SPI 핀 1–8의 신호를 대조했다. §10.8의 0.8 mm 피치와 최대 0.60 mm 높이를 적용했다. 센터 랜드 두 곳은 하나의 논리 핀 U6.9로 GND에 연결했다. 새 U6 STEP은 제조사 도면 치수로 작성했다. [Winbond 핀맵과 패키지 도면](https://www.mouser.com/datasheet/2/949/w25q32jw_spi_revf_09042018-1489621.pdf#page=72)
- 두 0402 저항의 조립 외곽은 삽입 끝에서 각각 **5.76 mm**, STEP 본체는 **5.98 mm** 떨어진다. 5.60 mm 깊이를 가정하면 조립 외곽 여유는 각각 **0.16 mm**, 명목 본체 여유는 **0.38 mm**다. 저항 본체의 하면 돌출은 명목 0.435 mm다. U6 본체는 삽입 끝에서 7.0 mm 떨어진다. 기존 하면 부품 중 가장 가까운 R120 본체는 5.70 mm에서 시작한다. 5.60 mm는 하우징 깊이 검토 가정이다. 실제 X61 CN10 깊이·하부 높이와 삽입 공차는 장착 시험에서 대조한다. [Mini Card F1 삽입부 도면, Fig. 2-7](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=19)
- 기존 8층에서 SPI 풀업 분기는 0.125 mm, IO_1V8 분기는 0.150 mm 폭으로 수동 배선했다. R171.1의 Ø0.45/0.20 mm 전원 비아를 IPC-4761 Type VII 충전·평탄화·동 캡 대상으로 지정했다. 완성 홀에서 하면 랜드 경계까지 최소 0.100 mm, 다른 내층 동박까지 0.300 mm다. Ø0.232 mm 공구와 반경 방향 0.020 mm 손실 가정에서 링은 0.089 mm다. U6의 기존 랜드에서 빠진 세 곳을 반영해 전체 Type VII 지시점은 166곳이다.

## 회로·제조 출력 확인

- 회로도 17장 ERC, PCB DRC, 회로도 대조, 미연결이 모두 0건이다. 넷리스트의 425개 넷과 U6 핀 매핑을 확인했다. 회로도, BOM, CPL 및 STEP에 U6의 새 품번과 함께 실장품 275개가 반영됐다.
- Gerber 15개와 Excellon의 홀·슬롯 656개를 독립 파서로 다시 읽었다. U6 랜드 10개와 R170/R171 랜드 4개의 동박·솔더마스크·페이스트 좌표를 대조했다. 80 µm 스텐실에서 U6의 최소 개구 면적비는 1.00이다. IPC-D-356 검사 레코드는 1,955개다.
- PCIe·REFCLK의 트랙, 차동쌍 간격·길이 차와 신호 비아를 비교했다. 전원 감지 및 고속선 기준면 검사 창 60곳은 이전판과 일치한다. 초도품에서는 SPI 첫 읽기와 REFCLK에서의 노이즈를 보고, 냉간 부팅 때 INIT_N·DONE·PERST# 및 Detect의 시간 관계를 기록한다.

초도 PCB의 1차 개선 이후 비아 174개의 층별 랜드를 추가 보강했다. 여덟 동박층의 비아를 Gerber에서 다시 확인했고, 엔지니어링 ZIP·초도 견적 ZIP·330 pF 시험 ZIP은 같은 개선 PCB를 사용한다. [비아 랜드 비교와 검증](manufacturing/a3-spi-via-rings.md)

편집 가능한 KiCad 파일과 검증 결과를 [A3 SPI 엔지니어링 ZIP](../review/a3-spi-bias/A3-SPI-BIAS-ENGINEERING.zip)에 묶었다. ZIP의 IPC·Gerber·BOM·CPL·STEP은 이 배치에서 함께 생성했다. C1–C4 검사 쿠폰과 5·10·20장 견적 요청서는 최신 배치의 CAM을 기준으로 갱신했다. 업체 CAM 심사, U6 조달 확인 및 X61 실측은 발주 승인 전에 확인한다. [초도 견적 ZIP](../review/a3-spi-bias/A3-SPI-FIRST-ARTICLE-RFQ.zip) · [공정 수치와 예상 비용](manufacturing/a3-spi-first-article.md)

U6의 JLCPCB 부품 코드는 C2760370이다. 공급사 페이지에 등록된 품번이며, DigiKey의 W25Q32JWUUIQTR은 공급 종료로 표시된다. JLCPCB에서 확보할 수량과 조립 단가는 확인이 필요하다. 10 kΩ 저항 네 위치의 Mouser 공개 단가로 계산한 부품 소계는 5·10·20장에 각각 USD 0.22·0.44·0.88이다. [JLCPCB U6](https://jlcpcb.com/partdetail/WinbondElec-W25Q32JWUUIQ/C2760370) · [DigiKey U6 공급 상태](https://www.digikey.com/en/products/detail/winbond-electronics/W25Q32JWUUIQTR/12143360) · [Mouser 저항 단가](https://www.mouser.com/en/ProductDetail/YAGEO/RC0402FR-0710KL?qs=I1mnnYJTTsxUoNwrUsQExA%3D%3D)
