# A3 전원 저항 후보와 소량 조달

R9는 R139·R10과 함께 U3의 CORE 출력 **1.123494 V**를 설정한다. 이 출력은 FB3–FB5를 통해 SERDES·RX·TX에 공급된다. R104/R105와 R110/R111은 U43의 SERDES·TX 저전압 문턱을 각각 정한다. 현행 회로도에서 XML 넷리스트를 새로 내보내 연결과 주문 품번을 대조했다. KiCad의 ERC, DRC, 미연결, 회로도–PCB 불일치는 각각 0건이다. [전원 감시 회로와 프로브 위치](../a3-power-monitor-review.md) · [판정 데이터](../data/a3-precision-resistors.json)

## 조달 후보

| 실장 위치 | 품번과 사양 | 제작 견적에 제시할 조건 |
| --- | --- | --- |
| R9 | Panasonic `ERA-2ARB8661X`, 8.66 kΩ ±0.10%, ±10 ppm/°C | 시제품 견적 후보. DigiKey 미국 공개 페이지의 컷테이프 표시가 기준 5·10·20개에 각각 **$2.65 / $4.40 / $8.80**. 재고 표시와 한국 도착일은 발주 시 재확인. |
| R9 | Stackpole `RNCF0402AKY8K66`, 8.66 kΩ ±0.05%, ±5 ppm/°C | 전압 여유가 더 큰 후보. Mouser 소량 컷테이프는 비재고. 견적에서 실제 납기와 배수 확인. |
| R104/R110, R105/R111 | Stackpole `RNCF0402AKY2K40` 및 `RNCF0402AKY2K15`, 2.40 kΩ·2.15 kΩ, 각각 ±0.05%, ±5 ppm/°C | SERDES 쌍을 먼저 견적. 두 채널 모두 적용할 경우 R9까지 Stackpole인 조합을 별도 견적. Mouser 공개 스냅샷에는 최소 1개 및 공장 납기 **19–25주**가 표시된다. |
| R9 | Panasonic `ERA-2AEB8661X`, 8.66 kΩ ±0.10%, ±25 ppm/°C | TX 상한과 감시 여유 계산에서 탈락. |

Mouser EUR 스냅샷의 1개 단가 €0.688을 세 Stackpole 품번에 적용하면 다섯 실장 위치에 5·10·20장 각각 **€17.20 / €34.40 / €68.80**이다. 소량 가격의 단순 합계이며 배송, 실장 여유분과 릴 수수료는 별도다. 현행 조립 BOM의 품번 교체는 시제품 파형과 업체의 실장 확인 뒤 승인한다. [Panasonic 10 ppm 사양](https://industrial.panasonic.com/ww/products/pt/high-precision-chip-resistors/models/ERA2ARB8661X) · [DigiKey 컷테이프](https://www.digikey.com/en/products/detail/panasonic-industry/ERA-2ARB8661X/5695901) · [Panasonic 25 ppm 품번](https://www.digikey.com/en/products/detail/panasonic-industry/ERA-2AEB8661X/2026138) · [Mouser 8.66 kΩ](https://nl.mouser.com/nl/ProductDetail/SEI-Stackpole/RNCF0402AKY8K66?qs=LnCj936TGbVgZ38t%252BP2zUQ%3D%3D) · [Mouser 2.40 kΩ](https://eu.mouser.com/en/ProductDetail/SEI-Stackpole/RNCF0402AKY2K40?qs=LnCj936TGbWl4I8o4WaiHA%3D%3D) · [Mouser 2.15 kΩ EUR](https://nl.mouser.com/en/ProductDetail/SEI-Stackpole/RNCF0402AKY2K15?qs=LnCj936TGbVVzGZxUE4pUw%3D%3D) · [Mouser 2.15 kΩ 최신 납기 표시](https://www.mouser.com/en/ProductDetail/SEI-Stackpole/RNCF0402AKY2K15?qs=LnCj936TGbVVzGZxUE4pUw%3D%3D)

## 전압 여유 비교

U3에 초기 저항 공차, 65 K 온도 변화, R9의 납땜 시험 최대 변화 Panasonic 0.10% 및 Stackpole 0.05%를 독립 최악값으로 더했다. U43 쌍은 기존과 같은 0.05% + 0.05 Ω 납땜 예산 및 비교기 ±0.5%·입력 전류 ±15 nA를 적용했다. 현재 Susumu 쌍의 하강 문턱은 **1.051651–1.064642 V**, Stackpole 쌍은 **1.051319–1.064980 V**다. 10 ppm Panasonic R9를 적용하면 U3의 모델 하한은 **0.257 mV 하락**, 상한은 **0.263 mV 상승**한다. [Panasonic ERA-A 납땜 시험](https://api.pim.na.industrial.panasonic.com/file_stream/main/fileversion/1101#page=3) · [Panasonic ERA-V 납땜 시험](https://industry.panasonic.eu/storage/imported/industrial.panasonic.com/cdbs/www-data/pdf/RDM0000/RDM0000C331.pdf#page=3) · [Stackpole 치수와 납땜 시험](https://www.mouser.com/datasheet/2/385/SEI_RNCF-3077647.pdf#page=3) · [Susumu RG 사양](https://www.susumu.co.jp/common/pdf/n_catalog_partition23_en.pdf) · [LTC2962 전기 특성](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc2962-2963-2964.pdf#page=3)

표는 C161을 포함한 기존 U46 보드의 수동 PDN 모델에서 상류 및 GND 모델을 고정하고 저항 사양에 따른 변화만 계산했다. 낮은 유효 용량과 U3 등가 5/35 mΩ에서 1.155 V 상한까지의 거리와 순간 최저전압에서 U43 최대 하강 문턱까지의 거리를 각각 표시했다. 이전 GND 메시를 고정한 저속 저전압 검출 여유는 Stackpole 쌍을 쓸 때 SERDES **+0.738 mV**, TX **+0.359 mV**다. [저전압 검출 회로](../a3-power-monitor-review.md#저전압-문턱과-pcb-감지점) · [현행 PCB 동박 및 비드 비교](../a3-current-pdn.md) · [수치 재현 코드](../../scripts/check_a3_precision_resistors.py)

| 조합 | TX 1.155 V 상한 여유 | TX U43 문턱 여유 | TX 문턱 여유, 45 mΩ 민감도 |
| --- | ---: | ---: | ---: |
| 현행 실장 BOM | +0.721 mV | +0.692 mV | −3.834 mV |
| Panasonic 10 ppm R9 | +0.459 mV | +0.434 mV | −4.091 mV |
| Stackpole R9 | +1.155 mV | +1.116 mV | −3.410 mV |
| 현행 R9 + Stackpole SERDES·TX 두 쌍 | +0.721 mV | +0.354 mV | −4.172 mV |
| Panasonic 10 ppm R9 + Stackpole 두 쌍 | +0.459 mV | +0.097 mV | −4.429 mV |
| Stackpole R9 + Stackpole 두 쌍 | +1.155 mV | +0.778 mV | −3.747 mV |
| Panasonic 25 ppm R9 | −0.054 mV | −0.067 mV | −4.593 mV |

Panasonic 10 ppm R9와 Stackpole TX 쌍을 조합하면 계산상 **0.097 mV**만 남아 견적 후보에서 제외했다. 현행 BOM을 포함해 모든 조합이 45 mΩ 민감도에서 TX 문턱 아래로 내려간다. 이 모델에는 U3의 능동 제어 루프, U43의 펄스 응답, 부품 노화와 실측 오차가 남아 있다. 최신 PCB의 실제 시험에서 C12·C80·C161과 TP37·TP5·TP1을 공통 트리거로 잡고, 부하 스텝 중 전압 극값과 의도치 않은 리셋을 확인한다. [브링업 및 판정 절차](../a3-b1-bring-up.md#11-v-부하-스텝-판정)

## 60 Ω 초도 소량 조립 옵션 D

U1은 `LFE5UM-25F-7BG381I`, R9는 `ERA-2ARB8661X`를 견적에 넣었다. U43의 두 분압기는 상단 R104/R110에 Vishay `TNPW04022K70BYEP` 2.70 kΩ, 하단 R105/R111에 `TNPW04022K40BYEP` 2.40 kΩ을 쓴다. 두 저항은 각각 ±0.10%, ±10 ppm/°C, 0402, 최대 0.40 mm다. 명목 문턱은 1.0625 V다. 공개 컷테이프 표시에서 상단 2,674개, 하단 1,000개, R9 17,174개가 확인된 경로를 가격 계산에 사용했다. 한국 공급·로트·실장 여유분은 업체 회신으로 확인한다. [Vishay 상단 Mouser](https://www.mouser.com/en/c/passive-components/resistors/?maximum+operating+temperature=%2B+155+C&packaging=Cut+Tape&temperature+coefficient=10+PPM+%2F+C&tolerance=0.1+%25) · [Vishay 하단 DigiKey](https://www.digikey.com/en/products/detail/vishay-dale/TNPW04022K40BYEP/18891210) · [Panasonic R9 DigiKey](https://www.digikey.com/en/products/detail/panasonic-industry/ERA-2ARB8661X/5695901) · [U1 핀과 등급](../a3-fpga-ball-review.md#같은-핀맵의-구매-후보)

출력 1.045–1.155 V, 시차 부하 최대 300 mA, 소스 5·35·45 mΩ 및 C25 유효 12·17.03·19.25 µF를 대조했다. 저항은 초기 공차, 65 K 온도 변화, 리플로 2회 각각의 납땜 내열 시험 변화량을 더했다. 1,000시간 행은 Vishay 정격 시험 ±(0.05% + 0.01 Ω)과 Panasonic R9의 85°C 정격 시험 ±0.10%를 추가한 민감도다. 8,000시간 행은 Vishay를 ±(0.10% + 0.02 Ω)로 확대하고 Panasonic은 1,000시간 값으로 고정했다. GND 모델의 분압비 변화 영향을 이전 두 메시에서 대조한 뒤 0.05 mV를 배정했다. 부하 모델에는 새 분압기 전류의 영향을 위해 0.02 mV를 더 차감했다. [Vishay 시험값](https://www.vishay.com/docs/28758/tnpw_e3.pdf#page=12) · [Panasonic 시험값](https://industrial.panasonic.com/cdbs/www-data/pdf/RDM0000/AOA0000C307.pdf#page=3) · [계산 코드](../../scripts/check_a3_first_article_sourcing.py) · [채널별 코너](../data/a3-first-article-sourcing.json)

| 60 Ω 옵션 D | TX 느린 저전압 검출 여유 | 정상 부하 감시 최저 여유 | 정상 부하 상한 최저 여유 |
| --- | ---: | ---: | ---: |
| 초기 조립 | +3.838 mV | +1.580 mV | +2.731 mV |
| 변경 저항 1,000시간 민감도 | +3.277 mV | +0.494 mV | +2.205 mV |
| Vishay 8,000시간 민감도 | +2.716 mV | −0.079 mV | +2.205 mV |

감시 최저값은 C25 12 µF 및 45 mΩ의 TX T10이다. 같은 저항값의 ±25 ppm/°C Vishay와 Yageo는 TX 저속 검출에서 각각 −1.557 mV, −6.626 mV여서 견적 옵션에서 제외했다. 60 Ω의 안정된 부하에서는 옵션 D의 T10 복귀 여유가 +11.364 mV다. 120 Ω 과도 모델에서 얻은 −5.692 mV는 이전 구성의 결과로 보관한다. 60 Ω 실물의 느린 하강과 U5 재기동은 별도로 계측한다. [60 Ω 복귀 및 TX 단독 비교](../a3-power-monitor-review.md#60-ω-실장의-tx-저전압-복귀) 장기 드리프트, 동작 온도에서의 능동 루프와 리플로 후 편차는 첫 제품에서 확인해야 한다. [복귀 및 부하 시험](../a3-b1-bring-up.md#11-v-부하-스텝-판정) · [이전 120 Ω 모형](../data/a3-routed-review.json)

별도 17장 회로도와 PCB에서 ERC·DRC·미연결·회로도 대조 각 0건, 넷 425개 일치, 실장 좌표·면·회전 273개 일치를 확인했다. Gerber 15개와 PTH/NPTH 2개의 플롯·가공 명령이 기본 60 Ω CAM과 일치해 같은 CAM과 기구 모델을 사용한다. 견적 ZIP의 `Quote-Option-Small-Lot/`에 해당 회로도, BOM/CPL, 판정 및 품번별 검사 조건을 넣었다. [60 Ω 초도 견적 ZIP](../../review/a3-60r-first-article-rfq.zip) · [업체용 옵션 D 설명](a3-small-lot-factory-option.md) · [수량별 계획값](current-board-budget.md#소량-초도-옵션-d)

KiCad Python 3.11에서 아래 순서로 회로도·PCB와 검증 자료를 재생성할 수 있다. 각 명령은 저장소 루트에서 실행한다. [옵션 D KiCad 생성 코드](../../scripts/stage_a3_first_article_sourcing.py)

```text
python scripts/check_a3_first_article_sourcing.py
python scripts/stage_a3_first_article_sourcing.py build/a3-first-article-sourcing --kicad-cli kicad-cli
python scripts/stage_a3_first_article_sourcing.py build/a3-tx-rework --tx-only --kicad-cli kicad-cli
python scripts/build_a3_first_article_rfq.py
python scripts/build_manufacturing_review.py
```

## 실장 확인

R9는 상면, 감시 저항 네 개는 하면이다. KiCad의 0402 패드는 각각 **0.54 × 0.64 mm**, 패드 사이 **0.48 mm**, 전체 길이 **1.56 mm**다. Panasonic ERA-2A와 Stackpole RNCF0402의 최대 몸체 높이는 각각 **0.40 mm**, **0.35 mm**다. Panasonic 후보의 몸체 높이와 Mini Card 상면 높이 한도 2.40 mm의 차이는 2.00 mm다. Panasonic의 일반 0402 권장 예시보다 현행 패드 바깥 길이와 폭이 크므로, 첫 제품의 0402 필렛과 양면 리플로 뒤 부품 위치를 검사한다. [A3 상·하면 높이](../a3-x61-fit.md) · [Panasonic 0402 본체 도면](https://api.pim.na.industrial.panasonic.com/file_stream/main/fileversion/1101#page=3) · [Panasonic 권장 랜드](https://industrial.panasonic.com/cdbs/www-data/pdf/RDM0000/DMM0000COL17.pdf#page=1) · [Stackpole 0402 본체 도면](https://www.mouser.com/datasheet/2/385/SEI_RNCF-3077647.pdf#page=3)
