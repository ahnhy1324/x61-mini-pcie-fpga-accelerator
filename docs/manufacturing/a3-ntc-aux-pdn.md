# A3 NTC 2.5 V 전원과 감시 회로

**2026-12-27 · NTC-AUX-EVAL · 제작 보류.** 8층과 외곽, PCIe 신호 배선을 유지했다. 대표 조건의 AUX 상향 피크는 C24만 옮긴 경우 25.59 mV에서 10.04 mV로 줄었다. 576개 부하·소자 조합에서 최저 상한 여유는 0.61 mV에 불과하다. B1 기동 요구량은 바이어스 보정 시 492.4 mA, 명목 용량 시 559.0 mA다. 실측 전에는 B1.11 첫 시험의 R7 총전류 한도 500 mA를 올리지 않는다.

[검토 화면](../../review/index.html#ntc-aux) · [현행 AUX 시험판 KiCad·PDF·STEP·CAM](../../review/a3-ntc-push-pull/A3-NTC-AUX-ENGINEERING.zip) · [수치 결과](../data/a3-ntc-aux-trim.json) · [기존 견적판](../../review/a3-ntc-push-pull/A3-NTC-FIRST-ARTICLE-RFQ.zip)

시험판 ZIP은 기본 실장 1종이다. C24만 옮긴 중간판은 비교 계산으로만 남겼다. 기존 견적판 부품표와 제조 원본은 변경하지 않았다. 시험판에서 R173은 기존 57.6 kΩ이고 60/50°C를 유지한다. 열보호 변경으로 전원 마진을 보완할 수는 없다.

## 변경 회로와 배선

![실제 Gerber와 드릴에서 읽은 네 구역](../../review/a3-ntc-push-pull/A3-NTC-AUX-details.svg)

| 시트 | 실제 실장 | 연결과 근거 |
|---|---|---|
| 2 | R11 10 kΩ, R12 3.09 kΩ, R180 348 kΩ | R12 ∥ R180 = 3062.804 Ω. U5는 0.6 × (1 + 10000 / 3062.804) = 2.558989 V |
| 2 | C15 3.9 nF C0G 2%, C17·18 각 10 µF X7R | [TI 식 5와 표 8-3](https://www.ti.com/lit/ds/symlink/tps62825a.pdf#page=12)의 12 µs / 3062.804 Ω = 3.918 nF. L3 0.47 µH 유지. [비드 앞 유효 용량 10 µF 이상](https://www.ti.com/lit/ds/symlink/tps62825a.pdf#page=14) |
| 5 | FB1·FB2 MPZ1608S121ATDH5 | [TDK 규격](https://product.tdk.com/en/search/emc/emc/beads/info?part_no=MPZ1608S121ATDH5) 120 Ω @ 100 MHz, 2 A, DCR 최대 45 mΩ. 공통 입력 B.Cu를 0.50 mm로 통일하고 출력 패드 위치를 유지 |
| 14·15 | R106·112 10 kΩ 유지, R107·113 2 kΩ, R181·182 332 kΩ | 각 하단 2 kΩ ∥ 332 kΩ = 1988.024 Ω. U20.7과 U20.8의 기준은 각각 0.4 × (1 + 10000 / 1988.024) = 2.412048 V |

기존 견적판 2장의 CORE 공칭 주석 1.1361 V는 R139 64.9 Ω과 R9 8.66 kΩ의 직렬 합, R10 10 kΩ으로 계산한 0.6 × (1 + 8724.9 / 10000) = 1.123494 V와 달랐다. 시험판 주석을 1.12349 V로 정정했다. 코어의 실장값은 유지했다.

R180은 U5 피드백, R181은 AUX 감시, R182는 SerDes 감시 하단에만 병렬 연결했다. 기존 Kelvin 탭과 감시 상단 저항은 유지했다. R182는 기존 SENSE 비아를 통해 상면에 놓았다. F.Cu와 B.Cu의 새 분압 배선은 0.15 mm, 직선·45°다. R11과 C15 사이 0.03 mm 단차와 피드백 예각을 없애 T자로 연결했고 UB3·SRC·SLT·VOK는 같은 X에 정렬했다. 보정 저항 패드는 미실장용이 아니다. R180을 빼면 공칭 출력이 약 17.2 mV 내려가 복귀 여유가 소진된다.

부품 확인 링크는 [Stackpole 10 kΩ](https://www.digikey.com/en/products/detail/stackpole-electronics-inc/RNCF0402TKY10K0/5432232), [2 kΩ](https://www.digikey.com/en/products/detail/stackpole-electronics-inc/RNCF0402TKY2K00/7721876), [Panasonic 3.09 kΩ](https://industrial.panasonic.com/sa/products/pt/high-precision-chip-resistors/models/ERA2VRW3091X), [Yageo 348 kΩ](https://www.digikey.com.br/en/products/detail/yageo/RC0201FR-07348KL/5280471), [332 kΩ](https://www.digikey.com/en/products/detail/yageo/RC0201FR-07332KL/5280465), [Murata 3.9 nF](https://www.digikey.com/en/products/detail/murata-electronics/GRM1555C1H392GE01D/16033593), [10 µF](https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM188Z71A106KA73-01A.pdf#page=2)다. 0201 저항과 비드의 변경 가격 및 납기는 새 견적 대상이다.

## 시험판 전압 여유

초기 허용오차, 65°C 온도 변화, 실장 편차를 합산했다. RNCF는 0.01% + 5 ppm/°C × 65 + 0.05%, ERA는 0.05% + 10 ppm/°C × 65 + 0.10%, RC0201은 1% + 200 ppm/°C × 65 + 0.5%와 0.05 Ω을 가정했다. 각 병렬 저항의 두 끝값을 직접 합성한 뒤 큰 상대 오차를 양방향에 적용했다. 이 범위는 장기 드리프트와 공급사 로트 검증을 포함하지 않는다.

- [U5 PWM 기준](https://www.ti.com/lit/ds/symlink/tps62825a.pdf#page=5) 594–606 mV, FB 바이어스 ±50 nA를 적용한 DC 범위는 **2.526497–2.591641 V**다. 피크 리플 8 mV와 비교용 예비량 0.5 mV를 별도로 뺐다.
- [TPS386000 전기 특성](https://www.ti.com/lit/ds/symlink/tps386000.pdf#page=7)의 396–404 mV, ±25 nA, 최대 히스테리시스 10 mV를 적용하면 하강은 2.383665–2.440521 V, 최대 복귀는 2.500924 V다.
- 실제 8층의 구리·비아 메시를 다시 계산했다. 기존 GND 단자와 R180·181·182 귀환을 분리했다. 거친 메시와 미세 메시의 복귀 여유 차이는 각각 0.038, 0.069 mV다. 기존 부하 모델의 입력 분포와 150 mW 부대 소모 가정을 유지했다.

| 미세 메시 기준 | AUX / P15 | SerDes / V11 |
|---|---:|---:|
| 45 mΩ에서 복귀 여유 | +2.494 mV | +3.927 mV |
| 65 mΩ 가정에서 복귀 여유 | +0.889 mV | +3.123 mV |
| 느린 하강 감지 여유 | +1.205 mV | +3.847 mV |
| 576조합의 최대 상향 / 하향 | 23.63 / 37.14 mV | 14.83 / 25.65 mV |
| 상한 2.625 V까지 남는 최소 여유 | **+0.612 mV** | +9.415 mV |
| 부하 인가 시 감시 탭과 최대 하강 문턱의 최소 차이 | +40.66 mV | +50.40 mV |

두 분기마다 유효 벌크 3·5·9 µF, DCR 15·65 mΩ, 등가 L 180·390 nH, 벌크 ESR 4·25 mΩ을 독립 조합했다. 24 × 24 = 576개 표본이다. 부하는 각각 80·40 mA, 에지 0.5 µs다. 감시와 피드백에 같은 249 kΩ을 쓰면 상한 여유가 −6.52 mV, 309 kΩ은 −1.65 mV였다. 348 kΩ과 332 kΩ으로 분리하면 여유가 양수가 된다. 대표 조건의 해석적 램프 응답은 SciPy 시간 응답과 최대·최소 모두 0.01 mV 이내에서 일치한다.

**실측을 요구하는 이유**는 계산 범위 밖에서 바로 실패하기 때문이다. 3 µF·15 mΩ·390 nH·ESR 4 mΩ에서 0.1 µs 에지의 AUX 상승폭은 23.82 mV다. 0.5 µs에서 두 벌크가 2 µF라면 29.37 mV가 된다. 리플만 8 mV에서 10 mV로 올려도 576조합의 최저 여유는 −1.39 mV다. 이 모델은 U5의 폐루프, 납땜 후 MLCC의 주파수별 특성, 분포 인덕턴스와 반복 스텝을 보증하지 않는다. 2.2 MHz에서 기존 C24 재배치 단독안 대비 V11 전달이 −57.30 dB에서 −46.45 dB로 나빠지는 점도 주의한다. FB1·FB2 앞뒤의 스위칭 리플과 공진을 동시에 측정한다.

## 시험판 기동 한계

B1.11 3.3165 V, AUX 120 mA, 95%까지 1 ms 기준이다. 전체 52.6 µF의 바이어스 보정값은 29.35 µF다. C17·18은 합계 14.27 µF로 계산되며 이 값의 **70.1% 이상**을 온도·공차·노화 후에도 유지해야 한다. B1에서 계산한 기동 말기 허용 총용량은 접점 55 mΩ과 75 mΩ에서 각각 32.01, 31.31 µF다. 저온에서 용량이 커져도 기동 전류를 넘길 수 있다.

| 조건 | 55 mΩ | 75 mΩ |
|---|---:|---:|
| 25°C C(V) 보정 | 492.4 mA | 494.4 mA |
| 명목 용량 | 559.0 mA | 561.5 mA |
| 명목 +20% | 589.4 mA | 592.2 mA |
| 명목 +20%, 0.75 ms | 650.8 mA | 654.3 mA |

부하와 충전전류를 합친 제한 전 요구치다. 전류 제한 시 실제 상승시간과 기동 성공 여부는 파형으로 판정한다. 75 mΩ에서 보정값 기준 95%까지 최소 0.937 ms가 필요하다. 부하를 줄이거나 기동 전류 한도를 임의 변경해 시험 결과를 통과로 기록하지 않는다.

### 전류 측정 오차와 판정

시험판 ZIP의 Checks/AUX-inrush-capture.csv는 빈 양식이다. 같은 폴더의 check_a3_ntc_inrush_capture.py는 CORE 1.123494 V와 AUX 2.558989 V를 10%·90% 구간 식별에 사용한다. 측정 채널과 원본 보존은 [기동 문서](a3-ntc-inrush.md)를 따른다. R7의 차동전압과 저항을 같은 단위 접두어로 넣으면 상한 전류는 (최대 mV + 전압 절대오차) / (측정 mΩ − 저항 절대오차) A다.

10.00 ±0.10 mΩ, ±0.05 mV라는 예를 그대로 대입하면 492.44 mA는 502.47 mA, 494.38 mA는 504.43 mA까지 가능하다. 두 경우 모두 REVIEW다. 75 mΩ 접점의 예측값이 관측되면 같은 저항 오차 조건에서 전압 오차가 6.19 µV 미만이어야 500 mA 미만으로 구분할 수 있다. 차동 계측기의 오프셋·이득·공통 모드 영향과 션트의 실제 온도에 따른 저항 오차를 포함한다. 평균화로 과도 피크를 지우지 않는다.

## 무엇을 옮겼나

[표 3.1의 ECP5 전원 권고](https://www.latticesemi.com/api/document/download?id=50482#page=10)에 따라 VCCAUX와 VCCAUXA를 별도 120 Ω @ 100 MHz 비드로 분리하고 각각 벌크와 핀별 100 nF를 유지했다. 표의 10 µF는 설계 출발값이다. 시험판의 C24는 이미 C77에 쓰는 22 µF X5R을 선택했다. 2.6 V에서의 유효 용량은 명목값보다 작다. 동일 부품의 25°C, 0.5 Vrms 자료에서 2.6145 V일 때 7.29 µF, 10 mVrms에서는 7.01 µF다. 고온과 노화까지 포함한 보장값은 없다. [Murata 부품표](https://static6.arrow.com/aropdfconversion/4c0f276007c1992926909eb9afdade403a8740fb/grm155r60j226me11.pdf#page=2) · [SimSurfing](https://ds.murata.com/simsurfing/mlcc.html?lcid=en-us) · [TDK 100 nF](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C0603X7S1A104K030BC)

| 항목 | 기존 NTC 견적판 | NTC-AUX-EVAL 기본 실장 |
|---|---|---|
| Sheet 5 C24 | GRM188Z71A106KA73D, 0603 | GRM155R60J226ME11D, 0402 |
| Sheet 6 C82·C83 | GRM155R71A104KA01D, 0402 | C0603X7S1A104K030BC, 0201 |
| C24.1–V10 / V11 직선거리 | 33.05 / 33.23 mm | 0 / 0.80 mm. 기판 반대쪽 |
| C24.1–V10 / V11 양극 동박 | 138.89 / 141.45 mΩ | 1.96 / 4.52 mΩ |
| C82.1–V10 / C83.1–V11 양극 동박 | 1.96 / 7.36 mΩ | 4.46 / 9.06 mΩ |
| FB2–C24 In3.Cu 분기 | 23.18 mm | 삭제. FB2–V10 In4.Cu 유지 |
| 비아 / PTH / NPTH / Type VII | 657 / 661 / 2 / 190 | 656 / 660 / 2 / 190 |

0603을 그대로 넣을 만한 인근 빈자리는 FPGA_TX와 HOST_TX의 드릴·차동선이 차지한다. 그 넷은 유지했다. 23개 요소를 지우고 B.Cu 0.18 mm 선분 6개로 전원과 접지를 연결했다. 전원 분기는 45°로 꺾고, C24·82·83의 GND 패드는 X 115.56 mm에 정렬했다. 세 부품의 접지가 한 경로를 공유한다. C82·83 각각의 고주파 경로가 길어지는 대가가 있어 핀 근방 실측이 필요하다. 견적판의 NT4는 P15이고 가장 가까운 커패시터는 **C76**이다. C73은 P6 쪽이다. NT7은 V11이다.

![전후 Gerber와 드릴](../../review/a3-ntc-push-pull/A3-NTC-C24-Gerber.svg)

[시험판 하면 3D 렌더](../../review/a3-ntc-push-pull/A3-NTC-C24-bottom.png)에서 중앙 가로 0402 아래에 0201 두 개가 보인다. Gerber 그림은 상면 투영, 3D는 실제 하면 방향이다.

## 비교 기준인 기존 견적판의 정적 여유

R11 12.9 kΩ과 R12 3.92 kΩ, 0.600 V 기준으로 U5는 2.574490 V다. 기존 오차 계산은 2.537801–2.611432 V이다. 두 감시기의 상·하단은 각각 10 kΩ 및 1.98 kΩ이다. 0.400 V 하강 기준에 대입하면 2.420202 V다. 최저 하강 2.387615 V, 최고 하강 2.453006 V, 최고 복귀 2.513718 V를 사용했다. [TPS386000 사양](https://www.ti.com/lit/ds/symlink/tps386000.pdf#page=7) · [TPS62825A](https://www.ti.com/lit/ds/symlink/tps62825a.pdf#page=5) · [ECP5 동작 범위 표](https://www.latticesemi.com/api/document/download?id=50461#page=51)에서 VCCAUX는 2.375–2.625 V, VCCAUXA는 2.374–2.625 V다. 두 분기 모두 더 엄격한 2.375 V를 하한으로 적용했다.

85°C, 외층 28 µm, 내층 24.9 µm, 홀 벽동 16 µm, 시트 도전율 계수 0.95로 각 층의 패드·트랙·존을 합치고 드릴과 비아를 반영했다. 단자는 등전위로 축약했다. 전원 메시 최대 면적 0.04 / 0.01 mm², GND 0.08 / 0.02 mm² 및 외곽 단순화 2 / 1 µm를 비교했다. 견적판 최대 전달저항 원소 차이는 GND 0.615, RAW 0.263, AUX 0.257, SerDes 0.281 mΩ다. 두 계산의 일치만으로 제조 오차가 제한되지는 않는다.

- 양극은 L3.2에서 FB1·2로 80 / 40 mA와 분압기당 0.22 mA를 동시에 공급한다. R11.1을 기준으로 비드까지의 공통 강하를 구하고, 각 분기의 볼별 부하 분포 극단에서 탭 전압과 탭 바깥 손실을 구한다. 두 포트 사이 동박 저항은 Tii + Tjj − 2Tij이다.
- 접지는 J1 GND 접점을 공통 전위로 둔다. U1 GND 85개에 520 mA가 임의로 나뉘는 경우를 계산한다. 접지 처리한 미사용 수신 입력 Y7·Y8을 전류 귀환 볼로 세지 않는다. U3–5의 입력·출력 차와 분압 전류를 반영하고 보조 부하는 U20.12로 모았다. EP 또는 커넥터 접지 접촉 편차, 패키지 내부 임피던스는 분리하지 못한다.
- U5의 접지 영향은 G(U5.4) + (R11/R12) × [G(U5.4) − G(R12.2)]이다. U20은 G(U20.12)와 R107.2 또는 R113.2에 같은 식을 적용한다. 두 비율에 독립적으로 ±1%를 걸어 접지 오차를 평가했다. Kelvin 선로 전류와 감시기 바이어스 25 nA를 추가했다.
- 복귀 여유는 U5 최저값에서 리플 피크 8 mV, 최고 복귀, 공통 동박, 비드, 탭, 접지, 센스선, 추가 0.5 mV를 뺀 값이다. 0.5 mV는 비교용 예비량이다. 계측 불확도나 전체 공정 허용오차로 간주하지 않는다.

| 미세 메시, 견적판 | AUX / P15 | SerDes / V11 |
|---|---:|---:|
| 비드 전 / 후 탭까지 강하, 비드 제외 | 6.945 / 3.388 mV | 6.984 / 2.915 mV |
| 복귀에 불리한 접지 / 센스선 | 0.584 / 0.025 mV | 1.363 / 0.021 mV |
| DCR 25 / 55 mΩ 가정 시 복귀 여유 | +2.636 / +0.230 mV | +3.294 / +2.087 mV |
| 계산상 복귀 여유가 소진되는 비드 DCR | 57.86 mΩ | 106.89 mΩ |
| 느린 하강 시 최저 동작전압보다 먼저 감지할 여유 | +5.16 mV | +7.80 mV |
| 고전압 코너에서 남는 추가 상승 여유 | 4.45 mV | 4.45 mV |

C24만 옮긴 중간 계산에서도 마지막 세 가지 전압 여유 차이는 0.01 mV 이내다. 이 계산에는 감시기의 전파 지연과 빠른 딥이 포함되지 않는다. 55 mΩ은 고온 민감도 조건이다. [BLM18SG121TN1D](https://www.digikey.com/en/products/detail/murata-electronics/BLM18SG121TN1D/1016155)의 정격과 구분한다.

## 과도응답과 스위칭 노이즈 비교

U5 출력을 이상 전압원으로 두고 공통 동박과 FB1·2 전류 두 개, 커패시터 전압 여덟 개를 동시에 풀었다. 전원 볼 6개를 따로 구동하고 귀환은 85개에 균등 배분한다. 각 분기의 부하가 한 번씩 상승 또는 하강할 때 시작 시간과 구동 볼을 바꿔 최댓값을 합친 결과다. 그래프는 P15와 V11에서 동시에 부하를 해제한 한 사례다. 극단값을 합친 표와 다르다.

| 조건 | AUX / SerDes 상향 피크 | 2.2 MHz V11 임피던스 | V11로의 전압 전달 |
|---|---:|---:|---:|
| 견적판 | 25.63 / 16.33 mV | 150.63 mΩ | −43.82 dB |
| AUX 시험판 | 10.04 / 5.81 mV | 20.58 mΩ | −46.45 dB |
| 이전 C24 재배치만 | 25.59 / 15.73 mV | 20.62 mΩ | −57.30 dB |
| 견적판 FB1만 TDK 비교 | 10.59 / 14.23 mV | 150.63 mΩ | −43.89 dB |
| 견적판 FB1·2 모두 TDK 비교 | 10.17 / 6.74 mV | 150.74 mΩ | −32.94 dB |

동일 조건 비교에 6 µF / 70 nF, ESR 12 / 35 mΩ, 0.5 µs, 80 / 40 mA를 사용했다. AC는 ESL 1.5 / 0.8 nH, 비드 경로당 3 nH를 가정했다. C24 분기에 12 nH를 추가하면 견적판 V11은 311 mΩ, 재배치판에 1 nH를 추가하면 30 mΩ이다. 실제 기생 성분은 미측정이다. [Murata 모델](https://www.murata.com/tool/data/spicedata/netlist-ferritebead)의 1 MHz 성분으로 884 nH와 18 mΩ을 사용했다. [TDK MPZ1608S121ATDH5](https://product.tdk.com/en/search/emc/emc/beads/info?part_no=MPZ1608S121ATDH5)는 [등가회로](https://product.tdk.com/system/files/dam/technicalsupport/tvcl/pdf/beads_automotive_power_mpz1608_ecm.pdf#page=1)의 260 nH와 27 mΩ이다. 2.2 MHz 계산에는 복소 임피던스를 사용했다. AUX 시험판에는 두 분기 모두 이 비드를 적용했다.

저주파 RL 근사와 3 / 9 µF, 비드 450–1200 nH, 15–55 mΩ 조합에서 견적판 AUX의 상향 피크는 최대 45.59 mV다. **견적판의 예비 선별 범위**는 저온·고온을 포함한 U5 직류 최솟값 2.5376 V 이상, 최댓값 2.5702 V 이하다. 55 mΩ 복귀 하한과 위 민감도 상한을 안쪽으로 반올림했다. 명목값 2.57449 V조차 이 보수적 상한보다 높다. 이 범위를 양산 허용규격으로 쓰거나 분압기를 일괄 하향하지 않는다. 실제 U5 제어 루프와 C15, 전류제한, 공진 주파수에서의 비드 특성, 핀 부하가 필요하다.

## 기동 전류 비교와 첫 시험

B1.11 3.35 V ±1%의 하단 3.3165 V, 55 mΩ, AUX 120 mA, 95%까지 1 ms를 비교했다. 각 전압에서 부하와 C(V) × dV/dt를 합하고 입력망을 반복 계산했다. 기존 22 µF의 [Samsung 자료](https://product.samsungsem.com/mlcc/CL10A226MPCNUB.do)는 0.5 Vrms, C23 및 기존 100 nF의 Murata 곡선은 1 Vrms, 새 C24는 0.5 Vrms다. 두 TDK 100 nF는 명목값이다. 25°C의 서로 다른 시험 조건을 결합한 민감도 비교다.

| 조합 | 명목 용량 / R7 요구량 | 바이어스 보정 / R7 요구량 | 보정 시 500 mA에 이르는 AUX 부하 |
|---|---:|---:|---:|
| 견적판 소량 실장 | 64.6 µF / 597.7 mA | 39.48 µF / 524.2 mA | 99.3 mA |
| 현행 AUX 시험판 | 52.6 µF / 559.0 mA | 29.35 µF / 492.4 mA | 126.5 mA |
| 이전 C24만 재배치 | 76.6 µF / 633.1 mA | 39.68 µF / 524.7 mA | 약 98.9 mA |
| C24 위치 변경과 소량 부품을 결합한 계산만 | 76.6 µF / 633.2 mA | 39.68 µF / 524.7 mA | 98.8 mA |

견적판 소량 실장에서 C17·18의 22 µF 두 개를 10 µF로 바꾸면 계산상 493.8 mA, 접점당 75 mΩ이면 495.8 mA다. 비드 전단 14.21 µF 중 70.4% 이상을 유지해야 [TPS62825A의 유효 출력 용량 10 µF](https://www.ti.com/lit/ds/symlink/tps62825a.pdf#page=14)를 확보한다. 견적판은 기존 C17·18을 유지한다. 시험판은 두 개를 변경해 비드 앞 용량을 별도로 검증한다.

1. B1에서 R7과 TP10, IO, CORE, TP1을 동시 기록한다. 전류 제한 진입, 재시도, 비단조 상승, 500 mA 초과 시 시험을 중단한다. [기동 시험과 데이터 형식](a3-ntc-inrush.md)을 따른다. X61 접속은 별도 검증 후 진행한다.
2. 차동 프로브나 짧은 접지 경로를 사용한다. C76과 C24 또는 C82·83 양단을 TP10과 동시 기록한다. 부하 인가와 해제를 모두 본다. AUX 시험판의 V10은 C24.1, 기존 판은 C82.1이다. V11은 R112의 Kelvin 쪽에서 저주파를 보조 확인한다. 긴 SENSE 선에서 고주파를 판정하지 않는다.
3. 측정 불확도를 포함해 동작 중 각 분기 2.375–2.625 V 범위, 감시기 안정 복귀와 리셋 재진입 여부를 확인한다. 코어 1.155 V 상한과 PERST#·DONE 타이밍도 별도 확인한다. 고온에서 탈락하면 R173을 먼저 올리지 말고 부하·방열과 레일을 재평가한다.

## 검증 범위와 재현

시험판 ZIP은 기본 실장 한 종류다. 기존 견적판과 합치지 않는다. KiCad 9에서 18장 ERC, 전체 트랙 DRC, 미연결, 회로도 일치 위반은 모두 0건이다. 429개 넷에서 R180·181·182의 여섯 핀만 추가되었고 기존 부품 12개의 값 또는 풋프린트가 변경되었다. Gerbonara로 8층·PTH·NPTH와 물리 IPC-D-356을 대조해 접점 1,990개, 도체망 422개, 단선·단락·고립 동박 0건을 확인했다. KiCad의 비아 마스크 필드는 기판 설정에서 재구성했고 NT1 등 넷 타이는 물리 시험망으로 병합했다.

80 µm 스텐실 가정에서 개구 면적비 0.66 미달과 비충전 보어가 페이스트·마스크에 함께 노출된 곳은 0개다. 최소 개구 사이 간격은 위 0.13, 아래 0.14 mm다. R1·R2·C166은 계속 DNP다. 제조 검토 시 Assembly/Stencil-Review와 CAM의 원본 페이스트를 구분한다. BOM·CPL과 STEP은 289개다. 기존 286개 중 C24·C82·C83·FB1·FB2 이외 281개의 경계 상자는 같다. FB1과 FB2는 FB3의 동일 외형 1608 모델을 공유한다. R180·181·182의 최근접 모델 간격은 각각 0.60, 0.57, 1.349 mm다. 변경품 주변의 명목 모델 간 최소 평면 간격은 0.45 mm다. 기본 3D 모델의 크기는 공차 상한을 반영하지 않는다. 실제 X61 하면 간격과 조립 수율, 업체 공구 보정과 0201 실장비는 미확정이다.

기존 판과 시험판의 U1 381개 패드 중심과 면적을 F.Cu·F.Mask·F.Paste 각각에서 확인했다. Edge.Cuts는 좌표와 명령이 동일하다. 0.05 mm 윤곽선의 중심선 치수는 30.00 × 50.95 mm다. Gerber 작업 파일의 30.05 × 51.00 mm는 선폭을 포함한다. STEP 기재 0.9488 mm에 외층 동박 양면 각 0.035 mm를 더한 설계 두께는 1.0188 mm다. 실크는 마스크 개구를 차감해 출력했다.

시험판 비아 656개와 도금 홀 및 비도금 홀 합계 662개를 다시 대조했다. 패드와 직접 겹치는 172곳, 마스크 개구에 가까운 18곳에 충전·캡을 적용한다. 공구 지름 +32 µm 가정에서 인접 타 넷 동박까지의 최소 간격은 228.0 µm다. 최소 링 96.5 µm에서 반경 손실 20 µm를 빼면 76.5 µm로 [PCBWay 고급 공정](https://www.pcbway.com/advanced-pcb-capabilities.html) 비교 기준 3 mil까지 0.3 µm만 남는다. 시험판 ZIP의 Checks/AUX-trial-via-process.csv와 AUX-trial-mask.csv에 전 위치를 수록했다.

저장소 루트에서 KiCad Python에 scripts, build/routing-deps, build/fabrication-deps를 추가한다. OpenCASCADE 검사는 별도 Python 3.12와 build/ocpdeps를 사용한다. 아래 명령의 python은 이 환경의 KiCad Python이다.

```text
python scripts/extract_a3_ntc_aux.py build/ntc-aux2 all
python scripts/stage_a3_ntc_c24.py build/ntc-aux2/local --cli kicad-cli
python scripts/check_a3_ntc_aux_pdn.py
python scripts/stage_a3_ntc_aux_trim.py build/ntc-aux3/local --cli kicad-cli
python scripts/check_a3_ntc_aux_trim.py build/ntc-aux3/local
python scripts/package_a3_ntc_c24.py build/ntc-aux3 --cli kicad-cli --step-python python3.12
python scripts/build_review.py --refresh-index
```

[견적판 동박 행렬](../data/a3-ntc-aux-ports.json) · [바이어스 샘플](../data/a3-ntc-aux-bias.json) · [견적판과 중간 단계 계산](../data/a3-ntc-aux-pdn.json). [현행 시험판 계산](../data/a3-ntc-aux-trim.json)과 대조할 시험판 행렬은 ZIP의 Checks/trial-mesh.json에 있다. 원본 Murata 모델이 있으면 계산 명령의 --murata 인수로 BLM18 ZIP 경로를 지정해 두 주파수 성분을 재확인할 수 있다.
