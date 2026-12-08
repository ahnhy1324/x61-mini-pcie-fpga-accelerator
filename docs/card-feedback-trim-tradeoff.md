# A3 전원 피드백 보정

A3 전원 회로도, BOM과 8층 PCB에 부품 세 자리를 반영했다. IO U4는 **R6 20.5 kΩ**과 하단 R7 10 kΩ에 병렬인 **R138 523 kΩ**을 사용한다. CORE U3는 상단 R9 8.87 kΩ에 **R139 64.9 Ω**을 직렬로 연결한다. 명목 출력은 각각 **1.85352 V**, **1.13609 V**다. IO에서 사용한 0402 및 두 0201의 정확한 주문 번호를 BOM에 기록했다. [전원 회로도 2페이지](schematics/history/x61-accelerator-A3-baseline.pdf#page=2) · [A3 BOM](../hardware/x61_accel/bom-a2.csv) · [R6](https://www.digikey.jp/en/products/detail/panasonic-industry/ERA-2ARB2052X/5162284) · [R138](https://www.digikey.com/en/products/detail/yageo/RC0201FR-07523KL/5280576) · [R139](https://www.digikey.com/en/products/detail/yageo/RC0201FR-0764R9L/5280623)

R138은 뒷면 (103.800, 81.150) mm에 있고 인접 코트야드까지 0.210 mm다. FB를 연결하는 0.35/0.15 mm 관통 비아는 (103.900, 82.000) mm에 있으며 실장 랜드 밖에 있다. 뒷면 USB buck 스위칭 동박과 FB의 최소 이격은 0.885 mm다. 이 비아 주변의 In1과 In6 접지 동박에서 각 0.446 mm²가 빠지고 두 면 모두 하나의 연결 영역을 유지한다. 기존 PCIe·USB의 트랙 중심선과 새 공극의 교차는 0 mm다. 기존 FB_U4 중심선은 국부 공극과 총 0.613 mm 겹친다. R139는 전면 (113.450, 84.910) mm에 있고 인접 코트야드까지 0.090 mm다. [동박 확대 전후](../review/routing.html#feedback-trim) · [위치·동박 및 검사 기록](data/card-manual-review/feedback-trim-applied-20261205.json)

C6/C10은 1.2 nF C0G다. TI의 12 µs/Rbottom 식에서 IO 하단 등가는 9.812 kΩ이고 목표는 1.223 nF다. 실장 명목은 목표보다 1.88% 낮다. CORE 하단 10 kΩ의 목표는 1.200 nF다. [TPS62825A §8.2.2.2](https://www.ti.com/lit/ds/symlink/tps62825a.pdf#page=12)

## 피드백 보정 판본의 정적 검증

현재 PCB는 불필요한 동박과 선폭을 정리한 후속 버전이다. [현재 전원망 계산](card-rail-drop-budget.md#a3-현행-8층-동박에서-재계산)

최소 동박·85°C, 정적 최대 부하, 비드 35 mΩ 모델에 레귤레이터 공차·TCR·납땜열·할당 리플과 PCB 공급·리턴 경로를 포함했다. 전원 감시기 하단 Stackpole의 납땜 변화 항도 포함했고 기존 감시기 상단의 초기 공차·TCR 모델을 유지했다. 35 mΩ는 Murata 지정 시험 후 DCR 한도다. [비드 사양 p.3](https://datasheet.lcsc.com/datasheet/pdf/2d503a4b167da9bb5d0eb4a3fa711314.pdf?productCode=C17141#page=3) · [Panasonic 납땜 사양](https://api.pim.na.industrial.panasonic.com/file_stream/main/fileversion/1101#page=3) · [TE 정밀 저항 사양](https://www.te.com/commerce/DocumentDelivery/DDEController?Action=srchrtrv&DocFormat=pdf&DocLang=English&DocNm=1773270&DocType=Data+Sheet&PartCntxt=5-1879131-3#page=4)

| 전원 | 복귀 여유 (mV) | 저전압 검출 여유 (mV) | 출력 상한 여유 (mV) |
| --- | ---: | ---: | ---: |
| CORE_1V1 | +3.843 | +3.023 | +1.057 |
| IO_1V8 | +2.983 | +1.858 | +3.564 |
| SERDES_1V1 | +1.859 | +4.275 | +1.057 |
| RX_1V1 | +1.244 | +4.029 | +1.057 |
| TX_1V1 | +0.862 | +3.547 | +1.057 |

TX 복귀 여유는 비드 45 mΩ에서 +0.262 mV, 55 mΩ에서 −0.338 mV이며 같은 조건에서 약 49.4 mΩ가 경계다. CORE 계열 출력 상한 여유는 1.057 mV다. 조립 보드에서 비드의 열간 DCR, 부하 인가와 해제, 기동·재기동, FB 경로의 누설 및 리플을 확인해야 한다. AUX 두 전원은 기존 별도 모델의 범위다. 기존 전원 감시기 상단의 납땜열·노화와 제조사 적층·임피던스 쿠폰, X61 실물 장착 검증도 남아 있다. [A3 제작 요구](card-fabrication-requirements.md)

KiCad ERC 오류·경고 0건, DRC 규칙 오류·미연결·회로도 불일치 0건이다. 보정 적용 당시 DRC 경고는 48건이었다. 해당 PCB의 Gerber 8개 동박층, 드릴·슬롯 673개와 PCB 조립 STEP을 내보냈다. [통합 검토](../review/index.html) · [CAM 출력 검사](../review/data/fabrication.json)

## 이전 후보 비교

두 전원에 각각 직렬 또는 각각 병렬 저항을 쓰는 안을 먼저 계산했다. CORE 직렬 0201의 전면 배치는 성립했고 IO 전면 후보는 코트야드와 동박 이격에 걸렸다. 20.8 kΩ/2.4 MΩ 조합은 해당 상단 저항의 납땜 시험 한도를 크게 잡으면 상한과 복귀 조건을 놓친다. 채택안의 IO 상단과 병렬 저항은 구매 가능한 주문 번호와 실제 납땜 시험 사양을 기준으로 바꿨다. [초기 후보의 전원 계산](data/card-manual-review/trim-resistor-post-core-en-20261205.json)
