# 저상형 A3의 1.1 V 전원·노이즈 검토

이 문서는 저상형 60R 판의 1.1 V 전원 설계 기록이다. 현재 NTC 판은 [기동 조건](manufacturing/a3-ntc-inrush.md)과 [2.5 V 전원·C24 배치 비교](manufacturing/a3-ntc-aux-pdn.md)를 함께 확인한다.

당시 KiCad PCB의 `CORE_1V1`, `SERDES_1V1`, `RX_1V1`, `TX_1V1` 동박을 다시 해석했다. U3 출력의 C12에서 FB3–FB5와 U1.N9까지, 각 비드 후단에서 디커플링과 FPGA 볼까지 저항 전달행렬을 구했다. TX의 T7과 T10은 서로 다른 볼이므로 두 위치를 따로 계산했다. 최신 넷리스트에서 해당 포트·실장품을 확인했다. [PCB에서 추출한 포트와 저항](data/a3-current-pdn-ports.json) · [현행 회로도 Sheet 2](../review/a3-direct-monitor/A3-60R-schematic.pdf#page=2) · [감시 회로 Sheet 15](../review/a3-direct-monitor/A3-60R-schematic.pdf#page=15)

## PCB에서 확인한 전원 경로

85°C, 외층 28 µm·내층 24.9 µm·홀 벽동 16 µm를 사용했다. 트랙이 포어와 겹치는 부분은 하나의 도체로 계산했다. 0.024 mm²와 0.012 mm² 두 메시의 전달저항 원소 최대 차이는 **0.241 mΩ**이다. 직전 저상형 A3와 비교해 C12.1–U1.N9은 21.317 → 20.541 mΩ로 줄었다. In2.Cu 중앙 공급부를 정리하면서 FB3.2–U1.U6은 15.387 → 15.024 mΩ로 줄었다. 아래는 미세 메시에서 해당 볼이나 비드에만 1 A를 인가했을 때의 전압강하를 저항으로 표시한 값이다.

| 전원 경로 | 동박 저항 |
| --- | ---: |
| C12.1 → FB3.1 / FB4.1 / FB5.1 | 9.138 / 36.650 / 30.971 mΩ |
| C12.1 → U1.N9 | 20.541 mΩ |
| FB3.2 → U1.U6 | 15.024 mΩ |
| FB4.2 → U1.T8 | 21.865 mΩ |
| FB5.2 → U1.T10 / U1.T7 | 4.936 / 12.532 mΩ |

T7과 T10의 TX 동박 경로 차이 **7.596 mΩ**는 TX에 60 mA를 배정한 단일 볼 모델에서 **0.456 mV**에 해당한다. T10은 NT6가 U43으로 읽는 위치다. T7은 C161 가까이에서 별도로 계측한다. [C161 실장 위치](../review/assembly.html?board=card-a3&ref=C161) · [이전 PCB 모델](data/a3-u46-pdn.json)

## 비드의 전압과 노이즈 비교

동시에 허용한 총 부하는 300 mA이며 각 분기의 상한은 CORE/SERDES/RX/TX 순서로 300/100/30/60 mA다. 서로 다른 시점의 부하 인가·해제를 포괄하도록 0.5/10 µs 에지 응답을 조합했다. 각 구성과 소스 저항에서 세 비드의 L·DCR 독립 상하 조합 64개를 계산했다. 19.19 µF 상류 저장 용량, 부하측 유효 벌크 12/5/5 µF, C77/C78 각각 5 µF와 U3 피크 리플 4 mV를 적용했다. U43 최대 하강 문턱과 기존 접지 전압차 예산 및 0.5 mV 추가 예산을 적용했다. 45 mΩ은 민감도 조건이며 U3의 실제 출력 임피던스는 주파수·동작점·온도에 따라 달라진다. [재현 코드](../scripts/check_a3_pdn_options.py) · [모델 입력과 코너별 결과](data/a3-current-pdn-comparison.json) · [TI 출력 LC 및 과도응답](https://www.ti.com/lit/ds/symlink/tps62825.pdf#page=13)

![A3 필터별 TX 감시 여유와 2.2 MHz 전달량](../review/assets/artwork/card-tps3898/a3-current-pdn-options.png)

| 비드 구성 | TX 상한 여유¹ | T10 감시 여유 35 / 45 mΩ | 45 mΩ에서 네 레일 중 최저 감시 여유 | RX / TX 2.2 MHz 전달량² |
| --- | ---: | ---: | ---: | ---: |
| 현행 FB3–FB5 120 Ω | +0.707 mV | +1.096 / −3.443 mV | −3.443 mV · TX | −44.64 / −52.45 dB |
| FB5만 100 Ω Y101 | +2.356 mV | +2.327 / −2.152 mV | −3.028 mV · RX | −44.64 / −51.02 dB |
| FB4·FB5 100 Ω Y101 | +2.343 mV | +2.407 / −2.070 mV | −2.070 mV · TX | −43.21 / −51.02 dB |
| FB4·FB5 60 Ω Y600 | +5.829 mV | +6.439 / +2.154 mV | −0.497 mV · CORE | −38.06 / −45.85 dB |
| FB3–FB5 60 Ω Y600 | +5.867 mV | +6.895 / +2.787 mV | +0.727 mV · CORE | −38.06 / −45.85 dB |

¹ 등가 소스 5/35 mΩ에서 TX 권장 상한 1.155 V까지의 최소 거리. ² TDK의 상온 전형 등가회로와 PCB 저항으로 계산한 전압 전달량. 더 음수인 값이 감쇠가 크다. 이 계산은 필터 간 노이즈 전달 차이를 보여 주며 방사 EMI·PCIe 오차율이나 U43 펄스 검출을 예측하지 않는다. [TDK 등가회로](https://product.tdk.com/system/files/dam/technicalsupport/tvcl/pdf/beads_automotive_power_mpz1608_ecm.pdf#page=1) · [Lattice 권장 120 Ω 필터](https://www.latticesemi.com/api/document/download?id=50482#page=10) · [LTC2962 펄스 응답](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc2962-2963-2964.pdf#page=15)

## 초도 비교 조립

비교 기준 조립은 Lattice가 제시하는 FB3–FB5의 120 Ω을 사용한다. FB4·FB5만 60 Ω으로 교체한 초기 모델은 45 mΩ에서 RX·TX 여유가 양수이고 CORE 감시 여유는 −0.497 mV였다. RX·TX의 2.2 MHz 전달은 각각 약 6.58 dB, 6.60 dB 증가한다. 후속 시차 부하와 C25 비교는 아래에 있으며, 첫 제작 견적은 **세 비드를 모두 TDK MPZ1608Y600BTD25로 실장**하는 구성으로 정했다. SERDES 아날로그 필터 감쇠가 약 6.6 dB 줄어드는 계산이므로 실물 리플과 링크를 점검한다. [후속 시차 부하 결과](#실제-c25-품번의-용량과-부하-여유) · [첫 제작 견적](manufacturing/a3-tps3898-rfq.md) · [TDK Y600 치수·정격](https://product.tdk.com/en/search/emc/emc/beads/info?part_no=MPZ1608Y600BTD25)

FB4·FB5는 현행 하면에 각각 **0.60 × 0.80 mm 두 랜드, 0.80 mm 간격**을 사용한다. Y600의 권장 랜드와 일치한다. 최대 본체 높이는 **0.95 mm**로 하면 Mini Card 높이 한도까지 몸체 기준 0.40 mm가 남는다. 시제품에서 C12·C79·C80·C161의 로컬 접지 기준 전압과 TP37·TP5·TP1을 부하 파형과 함께 기록한다. 2.2 MHz 및 고조파, 1.1 V 극값, 기동·재기동, 그리고 B1과 X61의 PCIe 상태를 두 실장 구성에서 비교한다. [TDK 권장 랜드](https://product.tdk.com/en/system/files/dam/doc/product/emc/emc/beads/catalog/beads_automotive_power_mpz1608_en.pdf#page=6) · [초도 계측 순서와 합격 기준](a3-b1-bring-up.md#11-v-부하-스텝-판정)

| 관측점 | 면 | KiCad 절대 좌표 (mm), 전원 패드 / 인접 GND 패드 |
| --- | --- | --- |
| C12 · U3 출력 | 상면 | (115.300, 83.425) / (115.300, 84.975) |
| C81 · SERDES | 하면 | (111.400, 105.200) / (112.360, 105.200) |
| C79 · RX | 하면 | (109.000, 107.725) / (109.000, 108.275) |
| C80 · TX T10 인접 | 하면 | (118.170, 106.980) / (119.130, 106.980) |
| C161 · TX T7 인접 | 하면 | (114.350, 107.405) / (114.350, 106.855) |

TX 부하·관측을 모두 T7로 옮긴 민감도에서 35 mΩ 조건의 T10과 같은 문턱을 적용하면 현행 구성 **+0.641 mV**, 60 Ω RX·TX 구성 **+5.984 mV**다. 이는 T7의 국부 전압을 비교하는 계산이며 실제 U43 감시 입력은 T10에서 읽는다. 금속 프로브의 접지 루프나 계측 노이즈가 극값에 영향을 주므로 전압 범위와 U43 동작은 같은 시간축에서 별도로 판정한다.

## TX T10 볼 인접 커패시터 시험판

C80을 **22 µF·6.3 V Murata GRM155R60J226ME11D**와 제조사 범위의 0.50 × 0.62 mm 랜드로 바꿨다. C170 **100 nF TDK C0603X7S1A104K030BC**를 바로 옆에 놓고 C80의 접지 귀환을 공유했다. T7의 C161은 100 nF다. 새 하면 전원 포어는 1.314 mm²이며 C170의 다른 홀까지 포어 기준 최단 이격은 0.2505 mm다. C80과 C170의 코트야드 간격은 **0.045 mm**고, 아래쪽 몸체 높이 상한은 각각 **0.70 / 0.33 mm**다. 조립업체가 해당 배치의 실장과 초도 검사 조건을 확인해야 한다. [Murata 리플로우 랜드 표](https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM155R60J226ME11-01A.pdf#page=27) · [TDK 사양 및 랜드](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C0603X7S1A104K030BC) · [배치와 제조 검토 ZIP](../review/a3-direct-monitor/A3-TX-C80-C170-REVIEW-ONLY.zip)

시험판에서 T10·T7 각각의 포트를 두 메시로 추출했다. 각 실장 조건은 소스 5/35/45 mΩ 각각에서 비드 L·DCR 독립 조합 64개를 계산했다. 표는 상류 19.19 µF, C80의 유효 용량 5 µF 조건이다. T7 여유는 T10과 같은 문턱으로 비교한 국부 전압이다. [동박·전압 원자료 및 재현 입력](../review/a3-direct-monitor/A3-TX-C80-C170-REVIEW-ONLY.zip)

| 실장 | T10 감시 여유 35 / 45 mΩ | T7 국부 여유 35 / 45 mΩ | 45 mΩ 최저 채널 | T10 2.2 MHz 전달 |
| --- | ---: | ---: | ---: | ---: |
| 기본판 120 Ω | +1.097 / −3.442 mV | +0.641 / −3.898 mV | −3.898 mV · TX | −52.45 dB |
| C80·C170 시험판 120 Ω | +3.602 / −0.900 mV | +3.146 / −1.356 mV | −2.199 mV · RX | −54.07 dB |
| C80·C170 시험판, FB4·FB5만 60 Ω | +8.083 / +3.818 mV | +7.627 / +3.363 mV | −0.037 mV · CORE | −47.47 dB |

C12를 47 µF로 바꾼 조합도 계산했다. 상류 유효 용량 25.75 µF, FB4·FB5 60 Ω에서 CORE의 최저 여유는 **+0.096 mV**로, 실물 오차를 감안하면 채택 근거가 부족하다. C80과 C12의 용량은 DC 바이어스와 온도를 고려한 수동 모델 입력이다. U3 제어 루프의 응답, U43의 실제 펄스 검출, 고주파 실장 기생 성분, 실물 PCIe·EMC 결과가 필요하다. 이 판은 기본판과 같은 조건에서 비교할 시제품 후보로 보관한다. [Murata C80 특성](https://ds.murata.com/simsurfing/mlcc.html?partnumbers=%5B%22GRM155R60J226ME11%22%5D) · [TI U3 출력 LC 표](https://www.ti.com/lit/ds/symlink/tps62825a.pdf#page=13) · [초도 파형 판정](a3-b1-bring-up.md#11-v-부하-스텝-판정)

ERC·DRC·회로도 대조·미연결은 각각 0건이다. 425개 넷을 대조해 C170.1이 TX_1V1, C170.2가 GND에 추가된 것을 확인했다. 독립 Gerber에서 하면 동박·마스크·페이스트만 형상이 달라졌다. 홀·슬롯 656개와 접지 기준면 검사 창 60곳이 일치한다. [회로도 6쪽·Gerber·BOM/CPL·STEP 포함 ZIP](../review/a3-direct-monitor/A3-TX-C80-C170-REVIEW-ONLY.zip) · [검토 화면](../review/environment.html#a3-tx-local-caps) · [코너 계산 스크립트](../scripts/check_a3_tx_local_capacitors.py)

## RX 1.1 V C171 추가 시험판

RX 전원 트랙에 C171을 추가했다. 하면의 0201 삼성전기 **CL03X106MS5C6WC**는 명목 **10 µF·2.5 V X6S**, 몸체 높이 최대 0.55 mm다. 랜드는 0.34 × 0.38 mm, 중심 간 0.62 mm다. C171 양전원 랜드는 기존 RX 트랙 위에 있고, 접지는 C26.2까지 **0.15 mm 폭과 0.804 mm 길이**로 이어진다. C26과 코트야드가 0.040 mm 떨어져 있어 초도 조립에서 납땜 상태를 확인한다. [삼성전기 부품 사양](https://product.samsungsem.com/mlcc/CL03X106MS5C6W.do) · [삼성전기 리플로우 접지 랜드 표](https://www.mouser.com/catalog/specsheets/Samsung_10-17-2024_SpecSheet_CL03Z105MSR6PN_20241017.pdf#page=34) · [배치 전후](../review/environment.html#a3-rx-bypass)

저장된 PCB를 메시로 추출하니 FB4.2에서 U1.T8까지 **21.917 mΩ**, C171 전류의 T8 전달저항은 양전원 모델에서 약 0 mΩ다. C171과 기존 C79가 연결된 하면 가지는 FB4.2를 지난 뒤 T8로 향하는 내층 경로와 갈라진다. T8 비아 바로 아래 후보는 CORE·GND 구리와 충돌했다. C171은 FB4 뒤의 전원 변동을 줄이는 위치이며 T8 직결 바이패스의 효과는 이 결과에 포함되지 않는다. [동박·CAM·전압 모델](data/a3-rx-c171-review.json)

| 45 mΩ 소스와 120 Ω 비드 | RX T8 감시 여유 | TX T7 국부 여유 | RX 2.2 MHz 전달 |
| --- | ---: | ---: | ---: |
| C80·C170 TX 시험판, C171 없음 | −2.199 mV | −1.356 mV | −44.64 dB |
| C171 유효 1 µF | −1.791 mV | −1.346 mV | −44.99 dB |
| C171 유효 2 µF | −1.364 mV | −1.277 mV | −45.98 dB |
| C171 유효 4 µF | −0.802 mV | −1.053 mV | −47.12 dB |

위 표는 U3 상류 유효 19.19 µF, C26·C80 유효 5 µF를 적용했다. 삼성전기의 명목 10 µF에서 실제 유효 용량은 확인되지 않아 1/2/4 µF로 비교했다. C26 유효 10 µF, C171 유효 4 µF, U3 상류 유효 25.75 µF를 함께 가정해도 TX T7은 −0.268 mV다. FB4·FB5만 60 Ω, C171 유효 2 µF 조건에서는 RX와 TX T7이 각각 +2.775 / +3.375 mV이지만 CORE는 +0.007 mV다. 전압 여유와 조립·조달 결과를 확인할 때까지 기본 제작판과 함께 비교할 별도 시험판으로 보관한다. [커패시터 바이어스 자료](https://weblib.samsungsem.com/mlcc/mlcc-ec-data-sheet.do?partNumber=CL03X106MS5C6W) · [전체 코너와 기준판](data/a3-rx-c171-review.json)

ERC·DRC·회로도 대조·미연결은 각각 0건이다. 425개 넷에서 추가된 핀은 C171.1의 RX_1V1과 C171.2의 GND다. Gerber 15개를 독립 파서로 대조했고, 변경은 하면 동박·마스크·페이스트에 국한됐다. 기존 접지 기준면 검사 창 60개와 드릴·슬롯 656개가 일치한다. [275개 실장 BOM/CPL·KiCad·CAM·회로도·STEP ZIP](../review/a3-direct-monitor/A3-RX-TX-C171-REVIEW-ONLY.zip)

## T7·T10 분산 부하와 감시 판정

현행 A3와 C80·C170·C171 시험판의 실제 동박에서 두 TX 볼을 하나의 전달행렬로 추출했다. 메시 간 차이는 최대 0.04474 mΩ이며, 한 볼의 부하를 0으로 두면 기존 한 볼 모델의 전달행렬과 맞는다. 총 CORE 계통 부하 한도는 300 mA, **T7+T10의 TX 합은 60 mA**다. 소스 등가 저항은 5/35/45 mΩ, U3 상류 유효 용량은 19.19 µF, 에지는 0.5/10 µs로 두었다. 각 구성과 소스에서 비드의 L·열간 DCR 끝값 64개 조합을 계산했다. [동박 포트 행렬](data/a3-tx-shared-copper.json) · [채널·코너별 결과](data/a3-tx-shared-load.json)

**동기 램프**는 두 전류 한도를 전환 중에도 지킨다. **분기별 최악 시점 상계**는 인가 전과 인가 후의 전류에 한도를 적용하고, 분기마다 각자 가장 불리한 시점을 허용한다. 이 상계에서는 전환 중 총전류가 순간적으로 한도를 넘을 수 있다. TP37이 실제로 내려가는지는 파형으로 판정한다. 아래 T10 값은 정적 감시 문턱에 대한 여유이며, T7은 U43 감시 입력에서 떨어져 있어 FPGA의 1.045 V 하한과 비교한다. [Lattice ECP5 표 3.2](https://www.latticesemi.com/api/document/download?id=50461#page=51) · [LTC2962 과도 감지 특성](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc2962-2963-2964.pdf#page=15)

| 45 mΩ 소스 | 동기 T10 감시 여유 | 분기별 상계 T10 감시 여유 | 분기별 상계 T7 동작 하한 여유 | 분기별 상계 최저 감시 여유 |
| --- | ---: | ---: | ---: | ---: |
| 현행 기본판, 120 Ω | +7.62 mV | −7.86 mV | +11.32 mV | −7.86 mV · T10 |
| 기본판, FB4·FB5 60 Ω | +11.67 mV | −1.33 mV | +17.85 mV | −1.33 mV · T10 |
| 기본판, FB3–FB5 60 Ω | +12.06 mV | −0.53 mV | +18.65 mV | −0.53 mV · T10 |
| C80·C170, 120 Ω | +10.22 mV | −5.13 mV | +14.05 mV | −5.13 mV · T10 |
| C80·C170·C171, 120 Ω | +10.06 mV | −5.09 mV | +14.09 mV | −5.09 mV · T10 |
| C80·C170·C171, FB4·FB5 60 Ω | +13.30 mV | +0.45 mV | +19.64 mV | +0.006 mV · CORE |

![TX 두 볼 부하의 동기 램프와 분기별 최악 시점 감시 여유](../review/assets/artwork/card-tps3898/a3-tx-shared-load.png)

현행 120 Ω 기본판의 **5 mΩ 소스**에서도 확인할 조건이 있다. 동기 램프에서 전체 레일 상한까지 최소 +2.77 mV가 남는다. 분기별 최악 시점 상계에서는 TX가 1.155 V를 최대 1.06 mV 넘는 것으로 묶인다. 비교 시험판은 이 상계의 TX 최저 여유를 개선하지만, 45 mΩ에서 가장 유리한 시험 구성도 CORE에 0.006 mV만 남는다. U3 실제 루프 응답, 패키지 기생 성분, 감시 펄스 폭, 실물 EMI·PCIe를 계측한 뒤 기본 실장 변경을 판단한다. FB4·FB5를 60 Ω으로 바꾸면 같은 랜드를 쓰며 스위칭 리플 전달이 늘어나는 비교 결과도 적용한다. [TDK MPZ1608Y600BTD25](https://product.tdk.com/en/search/emc/emc/beads/info?part_no=MPZ1608Y600BTD25) · [초도 부하 시험](a3-b1-bring-up.md#11-v-부하-스텝-판정)

## 전류 제한을 유지한 시차 부하

전환 전·중간·전환 후 상태 세 곳에서 **총 300 mA와 T10+T7 60 mA**를 지킨다. 0.5 또는 10 µs의 같은 길이 램프 두 개에 0–64 µs의 시작 시차 12개를 적용했다. 두 램프가 겹칠 때도 순간 전류가 세 상태의 가중 평균이므로 두 한도를 유지한다. 가능한 전류 상태의 극점 24개에서 0.1 µs 간격으로 전압 극값을 찾았다. 실장별 소스 5/35/45 mΩ에서 비드 코너 64개를 적용했다. 대표 파형을 직접 다시 적분해 기본판의 RX·SERDES·T10 극값을 확인했다. [전체 계산과 전류 상태](data/a3-pdn-staggered.json)

| 실장·유효 용량 조건 | 전체 소스의 최저 감시 여유 | 전체 소스의 최저 1.155 V 상한 여유 |
| --- | ---: | ---: |
| 현행 120 Ω | −4.22 mV · RX | −4.98 mV · SERDES |
| 기본 PCB · FB4·FB5 60 Ω | +2.10 mV · SERDES | −4.49 mV · SERDES |
| 기본 PCB · FB3 100 Ω 및 FB4·FB5 60 Ω | +4.76 mV · SERDES | −1.68 mV · SERDES |
| 기본 PCB · FB3–FB5 60 Ω | +4.97 mV · RX | +3.54 mV · SERDES |
| C80·C170·C171 시험 PCB · FB4·FB5 60 Ω | +1.69 mV · SERDES | −4.78 mV · SERDES |
| 기본 PCB · FB4·FB5 60 Ω 및 C25 유효 24 µF 가정 | +5.53 mV · SERDES | +2.77 mV · SERDES |

![총 300 mA와 TX 60 mA를 지키는 RX 저전압 및 SERDES 상한 초과 파형](../review/assets/artwork/card-tps3898/a3-pdn-staggered.png)

현행 기본판의 45 mΩ T10 여유는 **+1.06 mV**이며, RX 채널은 **−4.22 mV**다. 5 mΩ에서는 부하가 해제될 때 SERDES가 **1.15998 V**까지 올라간다. 아래 CSV는 두 전류 한도를 지킨 시뮬레이션 파형이다. RX의 감시 문턱 미달과 실제 U43 차단은 펄스 폭을 포함해 판정한다. [RX 저전압 CSV](data/a3-pdn-staggered-rx-min.csv) · [SERDES 상한 CSV](data/a3-pdn-staggered-serdes-max.csv) · [T10 최저 전압 CSV](data/a3-pdn-staggered-tx-min.csv) · [LTC2962 펄스 응답](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc2962-2963-2964.pdf#page=15)

기본 PCB에서 세 비드를 60 Ω으로 바꾸는 실장과 **FB3 120 Ω을 유지하면서 C25 용량을 확보**하는 실장을 비교한다. 전자는 기존 랜드를 사용하고 FB3의 2.2 MHz 감쇠가 약 6.6 dB 줄어든다. 후자의 24 µF는 **1.1 V 바이어스, 온도, 실장 후 상태의 유효 용량 목표**다. 현재 C25의 47 µF 명목값만으로 충족을 판단할 수 없다. 현행 C25는 제조사 전형 곡선에 공차와 감산을 적용하면 1.155 V·10 mVrms·−20~85°C에서 19.25 µF다. FB3–FB5 60 Ω 비교 조립본의 KiCad·CAM·BOM/CPL과 3D를 준비했다. 실제 C25 유효 용량, U3 루프 응답, U43 감시, EMI와 PCIe를 계측한 뒤 실장을 확정한다. [비교 조립본과 C25 검토](manufacturing/a3-60ohm-comparison.md) · [Murata 수치](data/a3-c25-capacitance-screen.json) [Lattice 권장 FB3 필터](https://www.latticesemi.com/api/document/download?id=50482#page=11) · [C25 Murata 바이어스 자료](https://ds.murata.com/simsurfing/mlcc.html?oripartnumbers=%5B%22GRM188R60J476ME15D%22%5D&partnumbers=%5B%22GRM188R60J476ME15%22%5D&rgear=suaykx&rgearinfo=com)

## 실제 C25 품번의 용량과 부하 여유

현행 BOM의 C25는 Murata GRM188R60J476ME15D다. −55~85°C 및 −20~85°C에서 1.155 V 바이어스, 10 mVrms 전형 데이터에 공차 20%와 추가 여유 5%를 곱하면 유효 용량은 **17.03 / 19.25 µF**다. 12 µF는 기존 보수 시험값이다. 이 값들은 FB3 뒤의 C25에만 적용하며, U3 출력의 C12·C13·C14 저장 용량은 기존 **19.19 µF**로 유지했다. 전류 상한 300 mA, TX 합 60 mA와 같은 동박·시차 조건에서 비드 조합별 64개 코너 및 소스 5/35/45 mΩ을 대조했다. [제조사 곡선 판독값](data/a3-c25-capacitance-screen.json) · [코너와 직접 재적분한 부하 상태](data/a3-c25-load-margins.json) · [Murata 부품 사양](https://www.mouser.com/datasheet/2/281/1/GRM188R60J476ME15_01A-1985737.pdf#page=1)

| 비교 조립 | 최저 U43 하강 문턱 여유 · 17.03 / 19.25 µF | 최저 1.155 V 상한 여유 · 17.03 / 19.25 µF |
| --- | ---: | ---: |
| 기본 FB3–FB5 120 Ω | −3.91 / −3.79 mV · RX | −2.17 / −2.03 mV · RX |
| FB4·FB5만 60 Ω | +5.39 / +5.52 mV · RX | −0.79 / +0.51 mV · SERDES |
| FB3–FB5 60 Ω | +5.32 / +5.46 mV · RX | +4.03 / +4.09 mV · TX T10 |

12 µF까지 포함하면 기본 조립은 최저 전압을 보호하는 데 U3를 **4.22 mV 이상 올려야** 하고, 상한을 지키는 데 **4.98 mV 이상 내려야** 한다. FB4·FB5만 60 Ω으로 바꿔도 12 µF에서는 저전압 여유가 허용하는 하향 폭이 2.10 mV인 데 비해 상한에 필요한 하향 폭은 4.49 mV다. U3 출력의 이상적 DC 오프셋을 옮기는 민감도에서 두 조합 모두 가능한 범위가 없다. 이 계산은 기존 전압·리플 여유를 일괄 이동시키며, 저항 변경 후 루프 응답은 별도 변수다.

세 비드를 60 Ω으로 실장한 판은 세 C25 조건 모두에서 두 여유가 양수다. 당시 첫 제작 견적 대상으로 기존 C25를 사용한 이 판을 선정했다. 초도품에서는 C79의 저전압과 TP37, C80의 T10 피크, C81의 2.2 MHz 리플·고조파를 같이 기록한다. 120 Ω 기준판과 같은 부하·온도에서 비교하고, X61 장착 상태에서 PCIe 재기동과 오류를 확인한다. [60 Ω 초도 견적 ZIP](../review/a3-60r-first-article-rfq.zip) · [실물 판정과 측정점](a3-b1-bring-up.md#11-v-부하-스텝-판정)

외부 작업대의 시차 부하는 L1로 재현한다. L1 R2에서 실제 부가 전류를 기록하고, A3의 로컬 커패시터 양단에서 전압을 잰다. 두 A3 조립본의 부하·계측 패드 9쌍은 KiCad에서 좌표·넷·마스크 개구를 대조했다. A3 내부 TX 볼 전류의 독립 설정은 모델에서 사용한 조건이며, L1에서 재현하는 것은 TX 공통 분기 부하다. [L1 설계와 실물 연결](../hardware/a3_pulse_load/README.md) · [검증된 A3 패드 지도](../review/a3-pulse-load/L1-A3-pads.svg)

## 재계산

저장된 동박 포트에서 과도·소신호 계산을 재현하려면 NumPy와 SciPy가 설치된 Python과 KiCad CLI를 사용한다. 비교 결과는 T10 부하 960조건과 T7 부하 256조건을 포함한다. [포트 추출 기록](data/a3-current-pdn-ports.json) · [코너 및 결과](data/a3-current-pdn-comparison.json)

```sh
kicad-cli sch export netlist --format kicadxml --output /tmp/a3-pdn.xml hardware/x61_accel_a3/x61_accel.kicad_sch
OPENBLAS_NUM_THREADS=1 python3 scripts/check_a3_pdn_options.py --ports docs/data/a3-current-pdn-ports.json --netlist /tmp/a3-pdn.xml --pcb hardware/x61_accel_a3/x61_accel.kicad_pcb --output /tmp/a3-pdn-comparison.json --jobs 4
OPENBLAS_NUM_THREADS=1 python3 scripts/check_a3_tx_shared_load.py --meshes docs/data/a3-tx-shared-copper.json --output /tmp/a3-tx-shared-load.json --jobs 4
OPENBLAS_NUM_THREADS=1 python3 scripts/check_a3_pdn_staggered_load.py --meshes docs/data/a3-tx-shared-copper.json --output /tmp/a3-pdn-staggered.json --waveforms /tmp/a3-pdn-waves --jobs 4
OPENBLAS_NUM_THREADS=1 python3 scripts/check_a3_c25_margin.py --output /tmp/a3-c25-load-margins.json --jobs 4
OPENBLAS_NUM_THREADS=1 python3 scripts/check_a3_tx_recovery.py
```
