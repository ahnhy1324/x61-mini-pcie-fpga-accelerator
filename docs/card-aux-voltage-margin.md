# AUX 전압·감시 분압 적용값

[현재 A3 NTC 견적판 및 C24 시험판의 전원·접지 동박, 부하 과도응답과 검증 조건](manufacturing/a3-ntc-aux-pdn.md)을 사용한다. 아래는 이전 60R 판의 계산 기록이다.

## A3 60R 당시의 부품과 PCB 수치

U5는 R11 KOA `RN73R1ETTP1292B25`와 R12 Panasonic `ERA2VRW3921X`로 명목 2.574490 V를 설정한다. 두 감시 채널의 실장 분압은 R106/R112 Stackpole `RNCF0402TKY10K0` 10 kΩ과 R107/R113 KOA `RN73R1ETTP1981B25` 1.98 kΩ이다. 명목 하강 문턱은 `0.400 × (1 + 10000/1980) = 2.420202 V`다. C15는 60R BOM의 3.3 nF C0G를 사용한다. [60R 초도 BOM](../review/a3-60r-first-article-rfq.zip) · [60R Sheet 14](../review/a3-direct-monitor/A3-60R-schematic.pdf#page=14) · [60R 동박과 접지 계산](a3-power-monitor-review.md#실제-동박에서의-저전압-검출-여유)

60R 당시 8층 동박과 세 접점 입력을 적용했다. 85°C, 내층 동박 24.9 µm, 외층 28 µm, 비아 도금 16 µm, 리플 8 mV 및 저항의 초기·온도·납땜열 오차를 사용했다. C17.1에서 FB1.1과 FB2.1까지 0.005 mm² 최대 삼각형 면적으로 판본 간 비교를 했고, 60R의 공급망은 0.00125 mm²까지 더 세분해 큰 손실값을 택했다. 바뀐 구간의 구리 손실은 각 경로에서 약 1.01 mV 감소했다. [60R 모델의 코너와 넷](data/a3-review-findings.json)

| 부하점 | C17에서 비드 앞 동박 강하, 수정 전 → 후 | 복귀 여유, 35 mΩ 비드 | 최소 완만한 하강 여유 | 2.625 V 상한 여유 |
|---|---:|---:|---:|---:|
| U1.P15 / AUX_2V5 | 7.807 → 6.800 mV | +2.616 mV | +5.595 mV | +5.104 mV |
| U1.V11 / SERDES_2V5 | 7.860 → 6.853 mV | +4.419 mV | +7.279 mV | +5.104 mV |

U1.P15와 U1.V11의 Kelvin 경로와 SENSE 구리 저항을 합산했다. 공통 입력 하락, 기동 과도응답 및 C15가 영향을 주는 부하 스텝은 실장 시험에서 확인한다. 아래 부품표와 예산은 최초 15 kΩ/2.98 kΩ 안의 변경 기록이다.

## 초기 적용 기록

2026-09-06 기존 0402 저항 6개와 C15의 값을 변경했다. U5 출력은 **2.574490V**, 두 AUX 감시 분압은 **15kΩ/2.98kΩ**다. 부품을 추가하지 않으며 U33 TPS2117과 R114 57.6kΩ 입력 보호값을 유지한다. 생성 소스·회로도·BOM에는 적용했으며, PCB의 부품값/property 반영과 최종 전압 강하 검사는 배선 통합 단계에서 수행한다.

## 실제 부품

| Ref | 값 / 제조사 MPN | 제조사 최대 몸체 높이 | 확인 자료 |
|---|---|---:|---|
| R11 | 12.9kΩ, KOA **RN73R1ETTP1292B25** | 0.40mm | [실제 유통품](https://www.digikey.com/en/products/detail/koa-speer-electronics-inc/RN73R1ETTP1292B25/10000459), [제조사 규격](https://www.koaspeer.com/pdfs/RN73R.pdf) |
| R12 | 3.92kΩ, YAGEO **RT0402BRD073K92L** | 0.35mm | [실제 유통품](https://www.digikey.com/en/products/detail/yageo/RT0402BRD073K92L/5138874), [제조사 규격](https://yageogroup.com/content/datasheet/asset/file/PYU-RT_1-TO-0-01_ROHS_L) |
| R106, R112 | 15kΩ, Vishay **TNPW040215K0BEED** | 0.40mm | [실제 유통품](https://www.digikey.com/en/products/detail/vishay-dale/TNPW040215K0BEED/1606442), [TNPW 규격](https://www.vishay.com/docs/28758/tnpw_e3.pdf) |
| R107, R113 | 2.98kΩ, Cal-Chip **RN04B2981CT10-25** | 0.40mm | [실제 유통품](https://www.digikey.com/en/products/detail/cal-chip-electronics-inc/RN04B2981CT10-25/28246232), [제조사 2025 규격](https://calchip.com/wp-content/uploads/2025/06/RN-SERIES-061825.pdf) |
| C15 | 3.3nF ±2%, 50V C0G, Murata **GRM1555C1H332GE01D** | 0.55mm | [실제 유통품](https://www.digikey.com/en/products/detail/murata-electronics/GRM1555C1H332GE01D/16033452), [제조사 reference specification](https://pim.murata.com/asset/pim4/ceramicCapacitorSMD/GRM1555C1H332GE01-01A-EN_PDF_CERAMICCAPACITORSMD) |

6개 저항은 모두 초기 ±0.1%, TCR ±25ppm/K를 만족한다. Cal-Chip 높이는 유통표의 0.35mm 대신 제조사 `0.35±0.05mm`의 상한을 썼다. 모두 기존 0402 land에 들어가며 3D stock 모델은 명목 패키지 표현을 유지한다. 모델 높이가 제조사 최대 높이 검사를 대신하지 않는다. R11은 동일12.9kΩ/0.1%/25ppm의 KOA 재고품으로 갱신했다. [조달 변경 및 수치 불변 검증](manufacturing/r11-r114-procurement-selection.md)을 참고한다. 어느 부품도 구매하거나 주문하지 않았다.

## 전압과 배선 손실 예산

각 저항에 초기0.1%와 25ppm×60K를 독립적으로 더한 ±0.25%를 적용한다. U5의 VFB 594–606mV와 보수적 FB bias ±50nA, 감시기의 396–404mV·최대10mV 히스테리시스·±25nA bias를 포함한다. [TPS62825A §6.5](https://www.ti.com/lit/ds/symlink/tps62825a.pdf), [TPS386000 §6.5](https://www.ti.com/lit/ds/symlink/tps386000.pdf)

| 항목 | 계산값 |
|---|---:|
| U5 출력 nominal / DC 하한–상한 | 2.574490 / 2.538349–2.610877V |
| 8mV peak 리플을 더한 상한 / FPGA2.625V까지 여유 | 2.618877V / 6.123mV |
| 감시 falling 하한–상한 / 최대 rising | 2.378971–2.448126V / 2.508714V |
| FPGA 최소2.375V 대비 falling 하한 여유 | **3.971mV** |
| 최저 DC에서 리플을 뺀 뒤 정상 복귀에 남는 전체 손실 예산 | **21.635mV** |

마지막 21.635mV는 **L3부터 비드까지 공통 구리 + 비드 자체 + 비드 뒤 부하까지 구리 + 불리한 접지 기준 차이·기타 오차**가 공유한다. 과거의 2.5mV 비드/국소 배선 통합 할당을 쓰면 공통 경로 등에19.135mV가 남지만, 실제 국소 배선을 따로 계산할 때2.5mV를 다시 더하거나 실제 배선 대신 쓰지 않는다. 구리 계산은 실제 최소 구리 두께·식각 후 폭·비아 도금과 온도 조건을 사용해야 한다.

감시기와 FPGA의 접지 전위가 다르면 falling도 이동한다. 특히 `FPGA_GND−supervisor_GND`가 양수이면 FPGA 기준의 차단 전압이 낮아지므로 **3.971mV를 모두 초과해서 쓸 수 없다**. 이 숫자는 허용 가능한 남은 최대값이지 실제 접지 오차를 검증한 값이 아니다. 저항의 납땜 후 변화·장기 노화, 과도응답을 포함하는 추가 오차는 별도 확인한다. FPGA 권장 범위 근거는 [Lattice 데이터시트 §3.2](https://www.latticesemi.com/view_document?document_id=50461)다.

3개 낮아진 분압의 최대 소모를 약0.449mA로 계산하고 **0.5mA**를 추가 AUX 국소 전류 경계로 배정했다. 최대1.313mW는 기존150mW overhead 안에 포함하며 전력 예산에 중복 추가하지 않는다. 배선과 dropout에는 이 전류를 별도로 포함한다. 임의 FPGA 소프트웨어의 실제 소비전력 예측은 아니다.

## C15와 입력 dropout

TI 식 `Cff=12µs/Rbottom`의 목표는3.0612nF다. 같은 0402의 확인된 C0G3.3nF를 선택하여 **명목 RC12.936µs, 목표 대비+7.8%**가 된다. 초기 공차만 넣은 RC는12.665–13.208µs다. 3.0nF C0G0402의 실제 제조사 품번을 확인하지 못한 상태에서 품번을 만들지 않았다. TI가 별도의 허용 RC 편차를 명시한 것은 아니므로 이 반올림 선택의 기동·부하 과도응답과 ripple을 조립 시험에서 확인한다. C6/C10은 기존1.2nF를 유지한다. [TPS62825A §8.2.2.2, 식5](https://www.ti.com/lit/ds/symlink/tps62825a.pdf)

갱신된 입력 손실 모델은 main0.451224A, U5 VIN2.827410V, 입력 loaded 복귀 여유18.081mV다. TI의100% duty 식은 `VINmin=VOUT+IOUT×(RHS+RL)`이며 고정200mV dropout 보증은 없다. RHS100mΩ의 설계 검증 경계와 L3의85°C DCR screen50.218mΩ, 출력0.1205A·리플을 적용하면 필요한 U5 VIN은 **2.636979V**, 정상 상태 여유는190.431mV다. 최악 INPUT falling에서 분포 손실14.721mV와 별도5mV 국소 오차를 차감한 여유는 **7.441mV**다. 고정200mV라는 별도 가정을 넣는 비교에서는 정상 상태에8.532mV만 남는다. 제조사 최대 RHS 보증이나 모든 급변 공급 파형의 보증으로 표현하지 않는다. [입력 모델과 운전 범위](card-input-operating-envelope.md)

## 적용 검증

변경된17장 회로도의 native ERC는0이며, 전후421개 net의 모든 `(ref,pin)` 연결이 같다. 변경 대상은 전원7개 ref와 병행 승인된 C26/C27/R16의10개 ref다. 후자3개는 [Murata C26/C27](card-c26-c27-murata.md)와 배선 소형화 변경이다. 원본 PCB SHA `8ec413adcd1a2238f2f830ecb2f4c0da6b9566ba4e9c3749aed8a7811e181d04`와 기존 PCB/footprint/모델/rule/project 파일 바이트는 이 작업에서 변경하지 않았다. 변경된 값·구매 정보와 net 검증 결과는 [적용 기록](data/card-aux-schematic-application.json)에 보관한다.

계산은 [소스](../scripts/calculate_card_aux_margin.py)와 [전체 수치](data/card-aux-voltage-margin.json), 제조사 PDF의 URL·SHA는 [근거 목록](data/card-aux-component-sources.json)으로 재확인한다. 최종 배선이 위 전압 강하 예산을 충족하는지와 실장 과도응답 검증을 구분한다.

```powershell
& 'C:/Program Files/KiCad/9.0/bin/python.exe' scripts/calculate_card_aux_margin.py --output docs/data/card-aux-voltage-margin.json
& 'C:/Program Files/KiCad/9.0/bin/python.exe' scripts/calculate_card_operating_envelope.py --output docs/data/card-input-operating-envelope.json
```
