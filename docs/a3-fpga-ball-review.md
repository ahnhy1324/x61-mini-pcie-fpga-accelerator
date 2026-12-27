# A3 FPGA 전원·NC 볼 검토

**현재 [R4.10 설계 ZIP](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4.zip)의 검사 결과는 `Checks/R4-U1.json`이다.** 434개 넷의 회로도와 PCB를 세 핀표 및 Gerber X2와 다시 대조했다. U1은 LFE5UM-25F-8BG381C다. 381개 중 전원 49개, 접지 도달 87개, 사용 신호 23개, 고립 랜드 222개다. 접지 87개에는 미사용 수신단 두 개가 포함된다. 전원 레일별 도달 위치, 핀 번호, 기능과 좌표는 JSON의 `rails`와 `balls`를 참조한다. [온도·기동·조립 검증](manufacturing/a3-ntc-r4.md)

## 이전 견적판의 부품 비교

이전 A3 NTC 기본형의 U1은 **Lattice LFE5UM-25F-8BG381C**이고 소량 조립형은 **LFE5UM-25F-7BG381I**다. 기종 핀표와 두 패키지 이전표의 LFE5UM-25 열이 **381개 볼의 번호·기능·뱅크·대체 기능·차동 극성**에서 일치한다. 두 KiCad 프로젝트 모두 같은 볼과 PCB 랜드에 연결된다. 상면 랜드는 0.80 mm 피치, Ø0.40 mm 표면실장 동박이다. 랜드와 겹치는 선택 관통 비아에 Type VII 수지 충전·평탄화·동도금 캡을 적용한다. [기종 핀표 50490](https://www.latticesemi.com/api/document/download?id=50490) · [caBGA381 이전표 50488](https://www.latticesemi.com/api/document/download?id=50488) · [UM/UM5G 이전표 52309](https://www.latticesemi.com/api/document/download?id=52309)

[A3 NTC의 P2 벡터 시트](../review/a3-ntc-push-pull/A3-NTC-P2-sheets.pdf) · [A3 NTC 볼별 검사](data/a3-ntc-fpga-balls.json) · [동일 볼 배열의 상면 지도](../review/a3-direct-monitor/a3-fpga-ball-map.svg)

## 같은 핀맵의 구매 후보

Lattice 주문표에서 `LFE5UM-25F-8BG381I`와 `LFE5UM-25F-7BG381I`는 기준품과 같은 **LFE5UM-25** 소자 및 **BG381** 핀맵을 사용한다. 새 KiCad XML의 U1 핀 381개를 볼 검토표와 대조했다. 이 계열은 CORE·VCCA·VCCHTX에 모두 1.045–1.155 V를 사용한다. 산업용 I 등급의 권장 접합 온도는 −40–100°C이고 기준품 C는 0–85°C다. 카드의 열 보호 및 최초 시제품 판정 온도는 기존 기준을 적용한다. [Lattice 전원 및 접합 온도](https://www.latticesemi.com/api/document/download?id=50461#page=51) · [Lattice 주문 코드](https://www.latticesemi.com/api/document/download?id=50461#page=99) · [산업용 주문표](https://www.latticesemi.com/api/document/download?id=50461#page=103)

속도 등급이 같은 **−8I**는 우선 대체 견적 대상이다. 재고가 표시된 **−7I**는 PCB 변경 없이 장착 가능한 시제품 후보이며, ECP5UM의 PCIe 2.5 GT/s 전기 규격을 적용한다. Lattice의 PCIe x1 예시도 −7에서 평가했으나 다른 용량의 소자다. 대상 −7I에서 시험용 구성의 타이밍, B1/X61 첫 열거, 반복 기동과 전원·열 파형이 확인되면 해당 품번을 적용할 수 있다. `LFE5U` 계열은 SERDES가 없고 `LFE5UM5G` 계열은 CORE·VCCA 전압이 달라 현행 A3에는 적용할 수 없다. [Lattice PCIe 전기 사양](https://www.latticesemi.com/api/document/download?id=50461#page=78) · [Lattice IP Guide 표 A.3](https://www.latticesemi.com/api/document/download?id=50509#page=79) · [가격과 수급](manufacturing/current-board-budget.md#a3-조달-제약)

## PCB 납땜 랜드

Lattice는 381/554/756볼 0.80 mm caBGA의 패키지 측을 솔더마스크 정의(SMD)로 기재하고, PCB도 같은 SMD 형태에 Ø0.30 mm 개구를 우선 권장한다. 같은 표의 NSMD 권장 동박 랜드는 Ø0.26 mm다. 이전 KiCad NSMD 랜드는 동박 Ø0.40 mm·마스크 Ø0.55 mm였다. 현행은 동박 Ø0.40 mm를 유지하고 PCB 마스크가 둘레를 덮도록 Ø0.30 mm로 수정했다. 인접 볼 사이의 명목 마스크 폭은 0.50 mm다. [Lattice FPGA-TN-02024-5.7 표 3.1–3.2](https://www.latticesemi.com/api/document/download?id=671#page=13) · [거버 전후 비교](../review/assets/artwork/card-tps3898/A3-BG381-apertures.png)

개구 지름이 명목값일 때 마스크 정합 25 µm와 동박 가장자리 손실 10 µm를 가정하면 마스크가 동박을 덮는 반경이 최소 15 µm다. 0.10 mm 스텐실에서 원형 Ø0.30 mm 개구의 면적비는 0.75다. 이 직경에서 0.66 면적비에 해당하는 두께는 약 0.114 mm다. 스텐실과 페이스트 전사량은 실장사와 확인하고, 첫 판에서 인쇄량과 BGA 접합을 SPI 및 X-ray로 확인한다. [TI 원형 개구의 면적비](https://www.ti.com/lit/an/spraav2a/spraav2a.pdf#page=7) · [수치와 Type VII 위치](data/a3-low-profile-bga-assembly.json)

PCBWay Advanced 공개 마스크 정합 ±2 mil을 반경 50.8 µm로 대입하고 식각 반경 손실 10 µm와 개구의 반경 증가 5 µm를 더하면 최악 방향에서 동박을 덮는 여유가 **−15.8 µm**다. 초도 검사 목표는 식각 후 동박 외경 **0.380 mm 이상**, 개구 지름 **0.290–0.310 mm**, 두 중심의 **반경 편차 25 µm 이하**다. 세 조건을 동시에 만족하면 계산상 둘레 전체에 **최소 10 µm** 겹침이 남는다. 같은 생산 패널에서 일반 랜드와 Type VII 동 캡을 재현하는 C1 쿠폰과 실제 U1 위치를 각각 검사한다. [층별 쿠폰과 측정 절차](manufacturing/a3-c1-mask-coupon.md) · [PCBWay Advanced 마스크 정합](https://www.pcbway.com/oem/quality-control.html)

## 전원과 접지

| KiCad 넷 | U1 볼 | 확인한 공급원·기준점 | 전원–GND를 함께 확인한 바이패스 |
| --- | ---: | --- | --- |
| CORE_1V1 | 20 | L2.2 | C71 |
| IO_1V8 | 18 | L1.2 | C74 |
| AUX_2V5 | 4 | FB1.2 | C73 |
| SERDES_1V1 | 2 | FB3.2 | C81 |
| SERDES_2V5 | 2 | FB2.2 | C83 |
| RX_1V1 | 1 | FB4.2 | C79 |
| TX_1V1 | 2 | FB5.2 | C80 |
| GND | 87 | TP11.1, In1·In6 GND 포어 | 해당 없음 |

트랙, 비아, 패드와 저장된 포어를 포함한 전도 경로에서 **전원 49개와 접지 87개 볼**이 기준점에 연결된다. GND 87개는 전용 GND 85개와 미사용 SERDES 수신 입력 2개다. VCCIO 뱅크 **0·1·2·3·6·7·8**의 전원 볼 수는 각각 **2·2·3·3·3·3·2개**이며 18개가 모두 IO_1V8에 연결된다. 뱅크 8의 구성 및 JTAG 경로를 포함해 활성 신호는 23개다. 공급원 검사는 PCB 연결과 대표 바이패스 경로를 확인한다. 보드 실물의 전원 시퀀스·과도응답은 브링업 항목이다. [Lattice 하드웨어 체크리스트 §3.6–4](https://www.latticesemi.com/api/document/download?id=50482#page=12) · [전원·열 계측](a3-b1-bring-up.md)

## NC와 미사용 SERDES

| 처리 | 볼 수 | 검사 결과 |
| --- | ---: | --- |
| 미사용 사용자 I/O | 191 | KiCad NC 표시와 고립 랜드 |
| 제조사 전용 NC | 26 | KiCad NC 형식과 고립 랜드 |
| RESERVED | 2 | W10·W11 고립 랜드 |
| 미사용 SERDES 출력과 RX 전원 | 3 | W8·W9 TX 출력 및 T9 RX 전원 개방 |

의도적으로 개방한 **222개**는 각 볼 전용 미연결 넷이며, PCB에서 해당 넷의 트랙·비아·포어 할당과 랜드에 맞닿는 다른 상면 동박·드릴이 없다. DCU0의 사용 채널 0은 T8에 RX_1V1을 받는다. 같은 DCU의 미사용 채널 1은 Y7·Y8 입력을 GND에 두고 T10의 TX 전원은 연결한다. DCU 공용 T6·U6에는 SERDES_1V1, V10·V11에는 SERDES_2V5를 공급한다. caBGA381의 이 기종 핀표에는 DCU1 전원 볼이 없다. [Lattice 하드웨어 체크리스트 §3.8](https://www.latticesemi.com/api/document/download?id=50482#page=12)

계열 데이터시트 §4.3.1의 LFE5UM/LFE5UM5G-25 공용 표는 caBGA381의 NC 수를 8개로 표기한다. 볼 단위 판정에는 이 부품의 핀표와 두 이전표가 모두 일치한 **NC 26개**를 적용했다. NC와 RESERVED 처리 규정은 데이터시트 §4.1을 적용했다. [계열 핀 수 요약](https://www.latticesemi.com/api/document/download?id=50461#page=97) · [NC·RESERVED 규정](https://www.latticesemi.com/api/document/download?id=50461#page=93)

## 검증 재현

A3 NTC 견적 ZIP의 기본형과 소량형을 각각 열어 **429개 넷**을 새로 내보냈다. 두 형식 모두 18장 ERC, PCB DRC, 미연결, 회로도–PCB 차이가 각각 0건이다. U1의 품번은 각 BOM·CPL과 맞고, 381개 볼의 할당과 실제 전원 경로는 두 형식에서 일치한다. 독립 Gerber 파서로 상면 동박·마스크·페이스트에서 **381개씩**의 중심을 대조했다. 동박은 Ø0.40 mm이며 마스크 및 페이스트 개구는 각각 Ø0.30 mm다. P2 벡터 발췌에는 원본 시트 4·7·8·14·15와 각각의 제목란을 포함했다. [현행 KiCad·회로도·Gerber ZIP](../review/a3-ntc-push-pull/A3-NTC-FIRST-ARTICLE-RFQ.zip) · [이전 SPI판 검증 기록](data/a3-spi-fpga-balls.json)

KiCad Python과 기존 감사 도구의 Shapely·Gerbonara 의존성으로 스크립트를 실행한다. `--rfq`에 초도 ZIP, `--pinout`·`--migration-um`·`--migration-um5g`에 세 Lattice CSV를 전달한다. `--p2-pdf`를 추가하면 동일한 KiCad에서 다섯 시트를 다시 내보낸다. [볼 검사 도구](../scripts/check_a3_fpga_balls.py)
