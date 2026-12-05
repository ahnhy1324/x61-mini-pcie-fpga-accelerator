# A3 기존 부품 자리를 활용한 120 Ω SERDES 필터

FB3–FB5에 TDK MPZ1608S121ATDH5를 적용하고, C77/C78 두 자리의 용량을 높인 8층 시험판을 만들었다. 시험판은 기존 배선·비아를 유지한 채 하면의 비드 3개와 커패시터 5개 랜드를 수정한다. C161을 추가한 후속 시험판은 TX 국부 바이패스의 배치와 연결을 확인하기 위한 판본이다. [기본 후보 KiCad와 ERC·DRC·넷리스트](../review/a3-compact-filter/A3-compact-filter-KiCad-review.zip) · [하면 아트워크·드릴 검사용 ZIP](../review/a3-compact-filter/A3-compact-filter-CAM-excerpt.zip) · [하면 조립 3D](../review/a3-compact-filter/assembly-bottom.png) · [C161 추가 후보와 검증 자료](../review/a3-compact-filter/A3-compact-filter-TX-bypass-review.zip)

## PCB에서 확인한 내용

| 위치 | 시험 품번 | 실제 패드 길이 × 폭 · 패드 간격 | 높이 상한 |
| --- | --- | --- | --- |
| FB3/FB4/FB5 | TDK MPZ1608S121ATDH5, 120 Ω @ 100 MHz | 0.60 × 0.80 mm · 0.80 mm | 0.75 mm |
| C25 | Murata GRM188R60J476ME15D, 47 µF 6.3 V | 0.80 × 0.95 mm · 0.75 mm | 1.00 mm |
| C26/C27/C77/C78 | Murata GRM155R60J226ME11D, 22 µF 6.3 V | 0.50 × 0.62 mm · 0.46 mm | 0.70 mm |

각 랜드는 해당 제조사 권장 치수 또는 범위로 맞췄다. C27을 0603으로 확대하는 별도 시험판에서는 FB5 인근 CORE 트랙과 비아에 대한 쇼트 3건, 홀·구리 간격 6건, 마스크 연결 3건, 코트야드 겹침 2건이 발생했다. 위 시험판은 C27의 0402 크기를 유지한다. [TDK 권장 랜드](https://product.tdk.com/en/system/files/dam/doc/product/emc/emc/beads/catalog/beads_automotive_power_mpz1608_en.pdf#page=6) · [Murata 0603 랜드](https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM188R60J476ME15-01A.pdf#page=27) · [Murata 0402 주문 사양](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/7201/GRM155R60J226ME11D.pdf)

KiCad 9.0.7에서 **ERC·DRC·미연결·회로도 불일치 각 0건**, 원본과 422개 넷의 핀 집합 일치를 확인했다. 트랙과 비아 6,436개는 원본과 일치했다. 회로도 XML·PCB에서 변경 품번과 제조사·높이·데이터시트를 대조해 변경분 BOM 8행을 시험판 ZIP에 넣었다. Gerbonara로 하면 동박·마스크·페이스트의 변경 랜드 16개 위치와 동박 개구 크기를 대조했다. Excellon의 헤더 종료 후 G90에 대해 파서 메시지가 나왔으며 PTH 651개와 NPTH 2개의 드릴 지름, 좌표, 슬롯 끝점이 원본과 일치했다. 3D에는 동일 패키지의 KiCad 외형을 사용한다. [좌표·CAM·파일 해시](data/card-serdes-compact-artwork.json)

## 전압과 필터 성능

TDK·Murata 모두 120 Ω 정격이다. TDK의 0.26 µH 전형 등가 모델과 현행 Murata의 모델은 2.2 MHz에서 임피던스가 각각 약 3.59 Ω과 12.70 Ω이다. 같은 100 MHz 정격에서 부하 스텝 대역과 벅 스위칭 성분의 동작이 달라진다. TDK의 45 mΩ 명시 DCR 상한과 온도 여유를 고려해 15–60 mΩ을 시나리오로 사용했다. 180–390 nH와 유효 용량·ESR은 시험 입력값이다. [TDK 등가회로](https://product.tdk.com/system/files/dam/technicalsupport/tvcl/pdf/beads_automotive_power_mpz1608_ecm.pdf#page=1) · [TDK 품번 사양](https://product.tdk.com/en/search/emc/emc/beads/info?part_no=MPZ1608S121ATDH5) · [Murata 모델](https://www.murata.com/tool/data/spicedata/netlist-ferritebead)

시험판의 CORE/SERDES/RX/TX 양극 구리에서 저항 행렬을 재추출했다. 최대 삼각형 면적을 0.020→0.005 mm²로 줄인 두 해석 사이의 행렬 원소 최대 변화는 **0.523 mΩ**이다. 300 mA 합계, 부하 에지 0.5/10 µs, 5/35 mΩ 소스 임피던스와 두 저장 용량, 분기별 L 및 혼합 DCR을 적용했다. 각 행 128조건의 네 레일 최솟값이다. U3의 1.123494 V 설정과 증폭 감시기 적용을 가정한다. [새 동박 포트 데이터](data/card-serdes-compact-ports.json) · [전체 민감도](data/card-serdes-compact-filter.json) · [감시 회로](card-core-monitor-candidate.md)

| 비드와 유효 용량 | 1.155 V 상한 | 저전압 하강 문턱 | 부하 중 복귀 문턱 |
| --- | ---: | ---: | ---: |
| TDK · C77/C78 70 nF, 벌크 16.179/7.025/7.025 µF | −0.184 mV | +1.114 mV | −0.688 mV |
| TDK · C77/C78 7 µF, 벌크 16.179/7.025/7.025 µF | **+3.053 mV** | **+4.613 mV** | **+2.811 mV** |
| TDK · C77/C78 7 µF, 벌크 12/5/5 µF | +1.462 mV | +3.261 mV | +1.459 mV |
| TDK · C77/C78 5 µF, 벌크 12/5/5 µF | +0.703 mV | +2.039 mV | +0.237 mV |
| 현행 Murata 120 Ω · C77/C78 7 µF, 벌크 16.179/7.025/7.025 µF | −9.783 mV | −6.416 mV | −8.218 mV |

현행 감시기를 적용한 두 번째 행의 최악 복귀 여유는 **−45.338 mV**다. 같은 행의 2.2 MHz 전달량은 SERDES/RX/TX **−51.00/−44.04/−52.58 dB**이며, 현행 A3는 **−49.17/−56.34/−57.03 dB**다. 특히 RX의 전달량이 **12.31 dB** 늘어난다. 두 계산 모두 스위칭 주파수와 부하 스텝에 대한 수동 모델이다. U3의 실제 제어 루프, 비드의 바이어스·온도 변화 및 리턴 임피던스는 실물 확인 대상으로 남는다. [전압 극값과 주파수별 원자료](data/card-serdes-compact-filter.json)

## TX 국부 100 nF 배치

전압 계산의 기본 후보에서 C78의 100 nF 자리는 고용량 부품이 사용하며 C79/C80/C81은 그대로 실장한다. C80은 T10 인접이다. 후속 판본은 T7 쪽 바이패스를 보완하려고 하면 **(114.35, 107.13) mm**에 C161 100 nF를 배치한다. TX 쪽은 기존 TX 비아까지 **0.345 mm**, 접지 쪽은 **1.222 mm**를 모두 0.15 mm 일정 폭으로 배선했다. 기존 TX 비아가 T7과 T10에 연결되는 고주파 경로와 1.222 mm 접지 경로는 임피던스 측정에 포함한다. [Lattice 전원별 권장 바이패스](https://www.latticesemi.com/api/document/download?id=50482#page=10)

C161은 기존 C79와 같은 TDK C0603X7S1A104K030BC이며, 제조사 랜드 범위에 들어오는 0.25 × 0.30 mm 동박과 0.30 mm 패드 간격을 사용한다. 제한된 조립 공간에서 랜드 외곽에 한쪽당 0.10 mm 코트야드 여유를 두었다. 기본 라이브러리의 페이스트 개구를 유지하고, 실제 부품 실장 시 주변 부품과 재작업 노즐 여유를 확인한다. 8층 기판에서 새 비아 없이 트랙 3개를 추가했고, ERC·DRC·미연결·회로도 불일치 각 0건이다. 넷 변경은 TX_1V1에 C161.1, GND에 C161.2가 더해진 두 곳이다. 하면 Gerber의 동박·마스크·페이스트와 드릴을 다시 대조했다. 위 전압 표에 C161의 효과는 포함되지 않는다. [TDK 부품·랜드](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C0603X7S1A104K030BC) · [핀·배선·CAM 증빙](data/card-serdes-compact-artwork.json) · [C161 주파수별 임피던스](card-core-monitor-placement.md#c161의-t7t10-주파수-응답)

## 재현과 실물 검증

[시험판 생성기](../scripts/stage_card_serdes_compact_filter.py)에 KiCad stock footprint 디렉터리를 `--footprints`로 넣고 `--output build/a3-compact`로 실행한다. C161을 함께 넣으려면 별도 출력 폴더에서 `--tx-bypass`를 사용한다. 원본과 같은 이름으로 생성된 KiCad 프로젝트에서 ERC·DRC·넷리스트를 다시 내보낼 수 있다. [전압 비교 스크립트](../scripts/check_card_serdes_compact_filter.py)의 `--candidate-pcb`에는 C161을 담기 전의 PCB를, `--candidate-ports`에는 같은 PCB의 포트 JSON을, `--bead-zip`에는 Murata BLM18 SPICE ZIP을 넣는다. [핀·패드와 모델 조건](data/card-serdes-compact-artwork.json)

실물 확인은 전류 제한형 벤치에서 시작한다. T7/T10을 각각 C78.1/C80.1로, RX는 C79.1로 관측하고 2.2 MHz와 고조파, 부하 해제·인가, 장착 온도에서의 비드 DCR, C77/C78 유효 용량과 접지 리턴을 대조한다. 시험판은 현행 U3와 감시 회로를 담고 있다. 표의 양수 여유를 확인할 때는 별도 감시 회로와 U3 설정이 함께 필요하다.
