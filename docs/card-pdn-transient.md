# A3 페라이트 후단 부하 과도응답

[현행 저상형 A3의 동박 재추출, 양쪽 TX 볼과 비드 비교](a3-current-pdn.md)

## U46 시험판의 CORE·SERDES 전압 여유

U46 검토 ZIP의 KiCad PCB에서 C12, FB3–FB5 및 FPGA 인접 커패시터 사이의 양전원 동박 저항을 다시 추출했다. 최소 동박·85°C 조건의 두 FEM 메시에서 전달저항 행렬의 최대 차이는 **0.241 mΩ**였다. XML과 구매 BOM에서 TDK MPZ1608S121ATDH5, C25의 47 µF, C26/C27/C77/C78의 22 µF, C161의 100 nF, U43 LTC2962를 대조했다. U3 R9/R139/R10은 8.66 kΩ/64.9 Ω/10 kΩ이고 명목 전압은 **1.123494 V**다. Lattice의 CORE·VCCA·VCCHTX 권장 범위는 1.045–1.155 V다. [실장·동박·코너별 계산](data/a3-u46-pdn.json) · [Lattice 권장 전압](https://www.latticesemi.com/api/document/download?id=50461#page=51) · [TDK 비드](https://product.tdk.com/en/search/emc/emc/beads/info?part_no=MPZ1608S121ATDH5)

합계 300 mA를 CORE·SERDES·RX·TX에 배분하고, 각 분기의 최대값을 300/100/30/60 mA로 뒀다. 0.5/10 µs 인가·해제, 4 mV 피크 리플, 비드 등가 L 180–390 nH와 DCR 15–60 mΩ을 적용했다. 넓은 비교는 유효 용량 두 조합마다 128조건이다. 아래 C161 포함 비교는 TX의 T10 감시점과 3개 L 분포, 2개 공통 DCR 가정을 사용했다. 직류 감시 문턱에 대한 순간 전압을 비교하며, U43의 펄스 응답 시간과 레귤레이터의 실제 제어 루프는 계측이 필요하다. [비교 모델과 감시 회로](a3-power-monitor-review.md) · [TI DCS-Control 및 출력 필터](https://www.ti.com/lit/ds/symlink/tps62825.pdf#page=12)

| 낮은 유효 용량 · C161 적용 | TX 1.155 V 상한 여유 | TX 감시 문턱 여유 |
| --- | ---: | ---: |
| U3 등가 35 mΩ · 19.19 µF | +0.721 mV | +0.692 mV |
| U3 등가 45 mΩ · 19.19 µF | +1.223 mV | −3.834 mV |
| U3 등가 45 mΩ · 36 µF | +1.869 mV | −3.234 mV |

낮은 용량 조합은 C25/C26/C27에 12/5/5 µF, C77/C78에 각각 5 µF를 적용했다. 같은 128조건 계산에서 R139 조정만으로 얻은 최선의 상·하한 균형은 현행 64.9 Ω이었다. 45 mΩ은 소스 모델의 민감도 시험점이다. U3 출력 용량을 36 µF까지 높여도 그 조건에서 TX 감시 여유가 음수였다. U3 설정 및 C10 1.2 nF와 기본 BOM은 유지한다. C10은 TI의 식 12 µs/R하단과 일치한다. 실물에서 U3의 C12 양단과 FPGA 인근 C81/C79/C80, U43의 TP37를 공통 트리거로 측정해 상류 응답과 각 비드 후단 링잉을 구분한다. [TX 여유 비교 그림](../review/a3-direct-monitor/a3-u46-tx-transient-margin.png) · [1.1 V 부하 스텝 계측 순서](a3-b1-bring-up.md#11-v-부하-스텝-판정) · [TI Cff 식 5](https://www.ti.com/lit/ds/symlink/tps62825.pdf#page=12)

## 이전 직류 예산 기반 모델

A3의 직류 전압 예산에 페라이트 후단의 부하 스텝을 더했다. 0.5 µs 부하 변화에서 `SERDES_1V1`과 `TX_1V1`이 최악 하강 문턱을 밑도는 모델 조건이 있다. 리셋 발생 여부와 상한 초과 여부는 실물에서 확인한다. [감도 그래프](../review/assets/artwork/card/coordinate-overlays/serdes-pdn-sensitivity.png) · [계산 결과](data/card-pdn-transient.json) · [전원 분기 모델](data/card-pdn-ports.json)

| 레일 | 측정 지점 | 부하 스텝 | 시험한 유효 용량 | 가장 작은 하강 여유 |
|---|---|---:|---:|---:|
| SERDES_1V1 | C25.1 / U1.U6 / NT3 | 100 mA | 3 / 6 / 9 µF | −26.824 mV |
| TX_1V1 | C27.1 / U1.T10 / NT6 | 60 mA | 3.378 / 4.220 / 6.490 µF | −3.984 mV |
| RX_1V1 | C26.1 / U1.T8 / NT5 | 30 mA | 3.378 / 4.220 / 6.490 µF | +12.145 mV |
| AUX_2V5 | C23.1 / U1.P15 / NT4 | 80 mA | 3 / 6 / 9 µF | +19.419 mV |
| SERDES_2V5 | C24.1 / U1.V11 / NT7 | 40 mA | 3 / 6 / 9 µF | +43.254 mV |

1.2 µH 가정에서 C25 유효 용량이 6 µF일 때 하강 여유는 −9.318 mV, 9 µF일 때 −1.421 mV다. C27은 4.220 µF에서 −0.438 mV, 6.490 µF에서 +5.484 mV다. 부하 해제 때 같은 가지가 반대 방향으로 링잉할 수 있다. SERDES_1V1의 3 µF 조건에서 해제 오버슈트는 약 54 mV이므로 하강 감시 신호와 별개로 FPGA 전압 상한을 함께 계측한다. [ECP5 전원 권장 범위](https://www.latticesemi.com/view_document?document_id=50461)

## 계산 조건

- 부하와 커패시터 위치를 실제 양극 동박의 전달 저항 행렬로 모델링했다. 동박 저항 모델에서 C25.1–U1.U6는 44.094 mΩ, C27.1–U1.T10은 6.722 mΩ이다. 최신 A3 변경의 동박 형상 차이는 In2의 USB_MAIN_3V3에 한정된다.
- 페라이트와 상류 동박은 45 + 15 mΩ, 유효 직렬 L은 450–1,200 nH, 커패시터 ESR은 벌크 12 mΩ 및 볼별 35 mΩ으로 가정했다. 0.5 µs 및 10 µs 부하 인가·해제, 고정된 상류 전압을 적용했다. 열간 직류 모델의 복귀 문턱에는 **10 mV 최대 SENSE 히스테리시스**가 이미 들어 있다. 이 값을 최소 분압 이득으로 환산해 복귀 문턱에서 차감하면 하강 문턱의 보수적 상한을 얻는다. 표는 이 문턱에 대한 부하 상태 여유에서 부하 과도에 따른 추가 강하를 뺀 값이다. [TI TPS386000 전기 특성](https://www.ti.com/lit/ds/symlink/tps386000.pdf#page=7)
- C23–C25는 유효 용량 시나리오다. C26/C27은 Murata 곡선에서 얻은 온도·DC 바이어스 조건의 추정값이다. 별도 1–20 MHz 소신호 계산의 페라이트는 제조사 25°C, 0 A 모델이다. 온도·전류에 따른 임피던스, 벅 제어 루프, 접지·패키지 인덕턴스 및 감시기의 펄스 응답은 실물 검증 항목이다. [C26/C27 추정 근거](data/card-c26-c27-murata.json) · [Murata 페라이트 SPICE](https://www.murata.com/tool/data/spicedata/netlist-ferritebead) · [ADI 비드 공진과 감쇠 예제](https://www.analog.com/en/resources/app-notes/an-1368.html)

## 검증 순서

1. X61에서 분리한 카드와 전류 제한이 있는 벤치에서 시작한다. FB3/FB5 앞, C25/C27의 (+)와 인접 접지, FB3/FB5 후단의 볼 근처 디커플링 C81/C80, `ALL_RAILS_OK`, `PROGRAM_N`을 짧은 접지로 관측한다. C78은 별도 TX 전원 볼 T7 근처다. 상류·후단 반복 측정의 트리거와 시험 조건을 고정한다.
2. 부하 인가·해제, 세 벅 시동 및 과열 복귀에서 최소·최대 전압, 링잉 주기, 정상 범위 밖에 머무른 시간과 리셋 유무를 기록한다. C6/C10/C15는 실장값으로 시작하며 pF급 또는 DNP 시험은 한 번에 한 부품만 바꿔 전후를 비교한다.
3. 같은 0603 자리에 가능한 47 µF Murata GRM188R60J476ME15 계열은 1.155 V/10 mVrms 곡선에서 공차·추가 감산 후 약 16.2–18.5 µF의 검토 후보이고, 최대 높이는 1.0 mm다. 정상 복귀와 해제 오버슈트 비교, 조달 및 X61 하면 공차 확인이 먼저다. 0402 22 µF 후보도 같은 방식으로 TX 가지에서 비교할 수 있다. 최신 BOM은 실물 확인을 위해 기존 필터 구성을 사용한다. [Murata 47 µF 특성](https://ds.murata.com/simsurfing/mlcc.html?partnumbers=%5B%22GRM188R60J476ME15%22%5D) · [Murata 0402 22 µF 특성](https://ds.murata.com/simsurfing/mlcc.html?partnumbers=%5B%22GRM155R60J226ME11%22%5D)

재현에는 NumPy와 SciPy가 필요하다. Murata BLM18 SPICE ZIP을 구해 선택 인수 `--bead-zip`에 주면 실측 기반 소신호 모델을 함께 계산한다. 47 µF 검토 후보는 제조사 전형 곡선의 온도 구간 최솟값에 0.8 × 0.95 × 0.95를 적용했다.

실제 CORE 동박을 공유하는 3개 분기, 커패시터·비드 교체와 별도 RC 감쇠 비교는 [A3 필터 후보 검증](card-serdes-filter-qualification.md)에 있다.

```text
python scripts/check_card_pdn_transient.py --output build/a3-pdn-transient.json
```
