# RX/TX 비드·bulk 근접 배치와 전원 배선

2026-09-06 후보 `e2ff6be0e28b104a5518aac7fec4e1047219382f6e049115a7447891b77134f5`는 원본 `6dc855ba…`의 RX/TX 장거리 경로를 짧게 만든 국소 배치·배선 검토본이다. **전체 카드 제작 완료본은 아니다.** 307 footprints, 전기 번호가 있는 1273 pads, 1765 tracks/369 vias이며 146개 미연결이 남는다. KiCad native error0과 RX5/5·TX7/7·CORE51/51·IO88/88·GND340/340 실제 공급원 연결을 확인했다. 고속 신호 reference gap은0이다. [수치·검토 경계](data/card-rx-tx-near-layout.json)

FB4/FB5와 C26/C27를 BGA 가까이 옮겼고, 핀별 C78/C79/C80 100nF는 유지했다. 모두 B면이며 FB4 `(109,105.5)`, FB5 `(112,107.25)`, C26 `(108.3,108.05)`, C27 `(113.3,107.75)`다. C79는 `(108.28,107)`, C80은 `(118.65,106.98)`로 이동했다. C79 공급 pad→T8의 XY 거리는 약4.972mm, C80→T10은 약4.405mm이며 이 값은 전체 전기 루프 길이나 ESL의 보증이 아니다.

기존 약10mV의 비드 이후 구리 강하 때문에 배치를 바꿨다. 아래는 85°C, 외층35µm/내층15.2µm, via barrel 도금20µm의 명시 구리 저항망이다. 패드·annulus의 추가 전류 확산 지름길을 제외한 보수망이며 공유 via barrel을 중복 병렬 할인하지 않았다. RX.03A와 TX 합계.06A를 유지하고 TX 두 볼의 균등 부하는 가정하지 않았다.

| 경로 | 보수적 DC drop |
|---|---:|
| FB4.2→RX T8, .03A | 1.462mV |
| FB5.2→TX T10 감시점, TX 합계.06A의 임의 비음수 분배 | 최대0.674mV |
| FB5.2→TX T7, 동일 총부하 조건 | 최대1.149mV |
| CORE In2 접점 `(112.775,108.75)`→FB4.1, RX.03/TX.06 동시 | 0.641mV |
| 같은 접점→FB5.1, 동일 동시 부하 | 0.281mV |

기존 ripple/비드 강하를 이미 차감한 [복귀 여유](card-rail-drop-budget.md)에서 위 명시 구리만 추가 차감하면 RX 약1.502mV, TX의 실제 감시점 T10 약1.711mV가 남는다. **regulator에서 선택한 CORE plane 접점까지의 손실·GND 전위차·제조 공정 하한은 아직 이 값에 포함되지 않았다.** TX T7의 최댓값을 T10의 감시 문턱에 무조건 대입하지 않는다. 이 결과는 전체 전원 PI/과도응답 합격이 아니다. 현행 총 CORE 전류 범위는 [운전 범위](card-input-operating-envelope.md)를 따른다.

C26/C27는 Murata GRM155R60J106ME05D 10µF±20%/6.3V/X5R/0402, 높이 최대0.7mm로 선택했다. 제조사 동시 DC·온도·AC 모델에 공차·노화·모델 여유를 적용한 0..85°C screening은 개당4.220µF다. Lattice의 nominal10µF 권고는 유지하되 권장0603 대신0402를 선택한 예외와 실효10µF 미보증을 명시한다. [정확품번 특성 검토](card-c26-c27-murata.md)

SPI 직렬 종단 R16은 YAGEO **RC0201FR-0733RL**, 33Ω±1%, TCR±200ppm/°C, −55..125°C, 높이 최대0.26mm로 선택했다. 제조사 RC_L Rev12 Fig10-2의70→125°C 선형 derating을 적용하면85°C 허용 전력은36.36mW다. 25→85°C TCR와 초기 공차의 보수적 결합 범위는32.278..33.730Ω이다. 예를 들어1.89V·100MHz·20pF를 가정한 전체 충방전 에너지 상한 `CV²f=7.144mW`는 이 전력보다 작지만, 해당20pF·100MHz를 실제 검증된 클록 조건이라고 주장하지 않는다. 실제 파형/부하로 RMS 전력과 펄스 스트레스를 확인한다. 25V 최대 working voltage만 보고33Ω에25V를 연속 인가해서는 안 된다. [정확품번 명세](https://www.yageogroup.com/component-documentation/download/specsheet/RC0201FR-0733RL), [제조사 RC_L Rev12, p7](https://media.digikey.com/pdf/Data%20Sheets/Yageo%20PDFs/RC_Series_L_Suffix_Rev12_DS.pdf)

R16 B면 `(106.65,106.1)`에서 FPGA 소스→저항까지 실제 구리2.961mm/1via, 저항→flash는7.327mm/2via다. R20 PROGRAM_N 10k pullup은 비드가 비운 `(119.55,92.2)`로 옮겼다. R24 1k pullup의13.066mm 분기는 명시적으로 남으며 구성 클록의 IBIS/파형·반사·setup/hold 검증을 완료한 것은 아니다. R22/R26/R56도 이동했으므로 삭제된 일반 신호 구리는 전체 라우팅에 재반영해야 한다. 원래 PCIe/REFCLK/USB 차동·Kelvin/FB/SW 구리는 변경하지 않았다.

0201 저항은 이 보드의 새로운 실장 크기다. 부품 수와 전기 납땜단자는 늘지 않지만 새로운 정확품번 feeder, 0201 취급·스텐실·검사 조건 및 실장업체의 해당 옵션 가격 확인이 필요하다. 기존33Ω0402는 다른 ref에 남으므로 하나의 feeder를 단순 대체한다고 계산하지 않는다. KiCad stock0201 land에는 번호 없는 paste-only PAD2개가 있어 전체 PAD 객체가1322→1324가 되지만 전기단자는1273 그대로다. stock footprint와 stock0201 STEP을 연결한 패키지 모델이며 제조사 공차 envelope는 별도0.26mm로 관리한다. 새공정 할증/최종 PCBA 가격은 확정하지 않았다.

재현은 `build/card-completion-rx-tx/apply_delta.py`와 `delta.json`을 사용한다. 원본59개 구리를 명시적으로 제거하고62개를 추가하며11개 ref만 이동·교체한다. 남긴 원래 구리는 UUID·넷·층·폭·기하가 정확히 같고 전체 번호 있는 pad net은 동일하다. `apply_delta.py`는 입력 기하를 검사하며 다른 작업과 중복 제거가 있으면 조용히 무시하지 않고 실패한다. root의 합친 보드에서 native DRC·fill·전원 source graph를 다시 실행해야 한다.

Native KiCad F/B 전체와 F/B/In1–4 확대 export를 직접 시각검토했다. RX/TX 비드 분리, bulk와100nF 연결, 접지 plane의 antipad 주변 연속성을 확인했고 apparent crossing은 실제 층과 net graph로 대조했다. 전원면이 단순히 같은 net 이름이라는 이유로 연결됐다고 처리하지 않았다. 추가 개선안은 C27의 기존 GND VIP를 이용해 Y8/Y7 귀환을0.446/1.246mm로 줄이는 `ground-short-option-delta.json`이다. **V7/W7의 기존 수직 공유 귀환은 보존**해야 한다. 이 파생안도 전원·GND graph, reference gap0, native error0을 통과했으며 메인 e2ff 파일은 동결했다.

후속 독립 검사에서 e2ff 후보의 **HOST_TX_N via (111.6,108.82) → 가장 가까운 GND via (113.3,107.27)가 2.30054mm**로, 프로젝트의 고속 층전환 귀환 거리 상한2.0mm를 초과한 점을 확인했다. 위 reference gap0은 이 별도 거리 조건의 합격을 의미하지 않는다. 이 국소 후보의 고속 귀환 검증은 미통과이며 최종 통합본에서 합법적인 GND stitching via 추가와 거리 재검증이 필요하다. 후속 통합 보정은 이 동결 후보의 검증 결과와 구분해 기록한다.

검토 이미지: [앞면 전체](data/card-rx-tx-near-layout/F-full.png), [뒷면 전체](data/card-rx-tx-near-layout/B-full.png), [RX/TX 앞면 확대](data/card-rx-tx-near-layout/F-rx-tx.png), [뒷면 확대](data/card-rx-tx-near-layout/B-rx-tx.png), [In2 전원면 확대](data/card-rx-tx-near-layout/In2-rx-tx.png), [In4 GND 확대](data/card-rx-tx-near-layout/In4-rx-tx.png).

R16 공개 가격 확인(2026-09-06): DigiKey 재고2,746,392개, cut-tape MOQ1, 1개$0.10/10개$0.034씩이다. 5장에 필요한5개와5개 여유로10개를 구하면 부품 자체$0.34이며 배송·세금·실장 loss 및0201 공정 할증은 제외한다. Digi-Reel의$7 재포장비는 cut-tape 가격에 합치지 않았다. [가격·재고 원문](https://www.digikey.com/en/products/detail/yageo/RC0201FR-0733RL/1948893)
