# 카드 열·환경 조건과 하드웨어 과열 억제

선정 FPGA **LFE5UM-25F-8BG381C의 권장 접합 온도는 0–85°C**다. 절대 최대 125°C를 연속 동작 한계로 사용할 수 없다. 이 프로젝트의 검증 목표는 오차·과도 상승까지 포함한 **접합 온도 상한 추정값 75°C 이하**다. 기존 전원 계산의 ‘저항 주위 0–85°C’는 저항 오차 계산 조건이다. 카드가 85°C 공기 속에서 연산할 수 있다는 뜻이 아니다. ECP5의 DTR은 절대 온도로 교정된 측정기가 아니며, FPGA 구성에 의존하므로 이번 PCB의 독립 보호로 사용하지 않는다. [Lattice FPGA-DS-02012-3.4, 디지털 온도 읽기 및 표 3.1–3.2](https://www.latticesemi.com/view_document?document_id=50461)

아래는 설계 한도와 앞으로 조립품에 적용할 시험 절차다. 실제 열 시험, X61 내부 공기 온도 측정, 센서와 접합 온도의 상관 검증을 수행한 결과가 아니다. 계산은 `python scripts/calculate_card_thermal.py --output docs/thermal-environment-calculation.json`으로 재생성한다. [계산 JSON](thermal-environment-calculation.json), [전원 설계](card-power-design.md)

현재 계산 rev.4는 채택5저항(R12 Panasonic3.92k, AUX/SERDES2.5 감시10k/1.98k)을 포함한 canonical 전압 상한을 사용한다. 계산 JSON은 입력 source 모듈의 SHA를 기록한다. 열저항 표는 PCB 구리나6/8층 열장해석을 사용하지 않는 역산이며, 8층 GND In1/In6의 실제 방열 성능을 보증하지 않는다.

## 발열 예산

슬롯 장착과 외부 USB 시험을 구분한다. USB-C는 카드를 노트북에서 분리한 외부 시험용이다. 슬롯 운전에서는 USB 브리지가 꺼져 있고, 외부 USB 운전에서는 브리지와 U32의 손실이 추가된다.

| 항목 | 초기 연속 전류 프로파일 | 열 계산에 할당한 값 |
|---|---:|---:|
| FPGA CORE 및 1.1V 비드 출력 합계 | 1.1322V × 0.30A | 0.33966W |
| FPGA IO | 1.848V × 0.10A | 0.18480W |
| FPGA AUX 및 2.5V 비드 출력 합계 | 2.574490V × 0.12A | 0.30894W |
| U3 CORE 변환 손실 참고 | 효율80% 가정 + 8mA typical 입력 예산 | 0.11132W |
| U4 IO 변환 손실 | 같은 계산 | 0.07260W |
| U5 AUX 변환 손실 | 같은 계산 | 0.10363W |
| 전체 PWM·LED·감시·논리 overhead | 현행 전원 경계에서 별도 배정 | **0.15000W** |

FPGA rail의 명목 합계는 **0.833399W**, DC 상한을 적용하면 **0.844033W**다. 이를 전부 FPGA의 열로 잡는다. 임의 FPGA 구성의 실제 소비를 예측한 것은 아니다. regulator 손실3행은 기존80%식의 국소 참고이고, 아래 전체 전력은 `rail전력/효율 + overhead150mW`로 계산한다. 그3행의8mA분을 다시150mW에 더하지 않는다. 입력UV 모순을 해결하며 CORE기본 범위를0.90→0.30A로 변경했다. [현행 입력/부하 조건](card-input-operating-envelope.md), [실제8층 e887 입력검토](card-input-eight-review.md)

TPS62825A의 강제 PWM 무부하 전류 8mA는 typical이다. 효율 곡선에 포함될 수 있는 손실을 추가 예산으로 한 번 더 잡았다. 80%는 제조사가 보증한 최소 효율이 아니다. [TI TPS6282x Rev I, §6.5 및 효율 곡선](https://www.ti.com/lit/gpn/tps62825)

| rail 변환 효율 가정 | main 입력 전력, upstream 스위치·구리 손실 전 | 입력 3.0V에서 전류 | 기존 0.70A 운전 할당 여유 |
|---|---:|---:|---:|
| 80% | 1.19175W | 0.39725A | 0.90825W |
| 75% | 1.26120W | 0.42040A | 0.83880W |
| 70% | 1.34057W | 0.44686A | 0.75943W |

이 표의 고정 3.0V 나눗셈은 입력 UV 검증을 대신하지 않는다. 실제 8층 e887의 입력망과 현재 출력 DC 상한을 적용하면 입력은0.450415A다. 이는 [입력만의 DC snapshot](card-input-eight-review.md)이며 PCB 온도나 최종 배선의 전원면을 검증한 값이 아니다. 이전 6층 망의0.450900A는 역사적 비교로 보관한다. 실제 효율·전류·온도·리플을 측정하기 전 합격 처리하지 않는다. 정격2A buck 세 개를 동시에 사용하는 모드는 이 예산에 없다.

외부 USB 시험에서 U32의 출력 운전 할당은 3.3V × 0.70A다. 효율 80%를 가정한 추가 손실은 **0.5775W**다. 높은 출력 3.465V와 효율 75%의 민감도 조건에서는 **0.8085W**다. U32의 권장 Tj 상한은 125°C이며 DSG 패키지의 θJA 61.8K/W도 특정 시험 보드 값이다. [TPS6216x Rev E, §7.3–7.4](https://www.ti.com/lit/gpn/tps62160)

FT232H 표 5.2의 VREGIN 전류는 5V에서 **54mA typical**이고 최대값이 없다. 표 제목이 `except PHY`이며 표 5.4에는 PHY 30mA typical/60mA maximum을 별도로 기재한다. 5V×54mA=0.27W는 그 행의 참고값으로만 보존한다. 전체 bridge/control 100mA는 현재 운전 할당으로, 보증 최대 소비전류가 아니다. 합산 해석에 따른 누락을 피하기 위해 54mA typical+60mA PHY maximum=114mA의 보수적 민감도 조건도 남긴다. 이 역시 정확한 전체 IC 최대값은 아니다. [FT232H v2.2 §5.2 표 5.2·5.4](https://ftdichip.com/wp-content/uploads/2024/09/DS_FT232H.pdf), [검토에 사용한 제조사 PDF 보관본](../build/sources/usb/ft232h.pdf)

USB 전체 입력의 높은 전압 민감도 합계는 main 3.465×0.70/0.75 + bridge 5.5×0.10 = **3.784W**다. 위 114mA 조건은 **3.861W**다. 이 총량에 다시 FPGA와 buck 손실을 더하지 않는다. 이 수치는 USB 허용 전류나 전체 발열의 인증값이 아니며, USB 기본 전류·구성 전후·절전 조건 검사는 별도다. 과열 억제로 FPGA rail이 꺼져도 USB 브리지는 계속 켜질 수 있으므로 브리지 단독 발열도 시험한다.

## 허용 열저항과 장착 환경

정상 상태에서 `Rθeffective ≤ (Tj_limit − Ta_local) / 0.844033W`가 필요하다. 아래 값은 실제 열저항의 예측이 아니라 **실제 조립품이 만족해야 하는 상한**이다. `Ta_local`은 책상 위 실내 온도가 아니라 카드 인근 공기 온도다. 주변 buck·노트북의 상호 가열 효과도 실제 측정에 포함한다.

| 카드 인근 공기 | Tj 85°C 한계의 Rθeffective 상한 | Tj 75°C 검증 목표의 Rθeffective 상한 |
|---|---:|---:|
| 35°C | 59.239K/W | 47.391K/W |
| 50°C | 41.468K/W | 29.620K/W |
| 60°C | 29.620K/W | 17.772K/W |
| 70°C | 17.772K/W | 5.924K/W |

Lattice의 정확한 LFE5UM-25F/caBGA 17×17mm/381 행에는 θJA 21.5K/W(0lfm), 15.8(200lfm), 13.9(500lfm), θJB 11.7, θJC 6.8이 제시된다. 제조사도 PCB·공기 흐름·주변 부품·응용 조건에 따라 달라진다고 명시한다. **30×50.95×1mm 카드와 닫힌 X61 내부에 이 JEDEC 값을 그대로 대입하지 않는다.** θJC는 모든 전력이 패키지 상면으로 나간다는 경계 조건에 관계되므로 `Tcase + 전체 전력×θJC`만으로 실제 접합 온도를 측정했다고 할 수도 없다. [Lattice FPGA-TN-02044-6.0, §1 및 표 4.14](https://www.latticesemi.com/view_document?document_id=210), [TI SPRA953D, θJA·θJC·ψJT 구분](https://www.ti.com/lit/an/spra953c/spra953c.pdf)

최종 부하·커버·냉각 구성을 정하기 전에는 35°C도 승인된 카드 최대 주위 온도로 표시하지 않는다. 50°C에서의 연산 지속 여부는 실측으로 정한다. 센서 trip 부근인 60°C와 그보다 높은 70°C 조건은 **차단 및 뜨거운 상태에서의 기동 억제 시험**이며, 그 온도에서 연속 연산을 요구하는 시험이 아니다. 방열판/TIM 추가는 높이·전기 절연·BGA 기계 하중과 닫힌 커버 간섭을 검토한 뒤 적용하며, 이번 계산은 방열판 장착을 가정하지 않는다.

## 최소 하드웨어 과열 억제

`scripts/card_thermal_design.py`의 회로 변경을 A3 생성기에 채택했다. U42 **TMP302ADRLR**, C151 100nF 및 U8 reset 지연용 C152 130pF의 **총 세 부품**을 추가하고, 기존 C147을 12nF C0G 1%, R116을 91k 1%로 바꾼다. 최종 CAD의 연결·배선 및 ERC/DRC 검증은 별도로 확인한다. U42를 FPGA 인접 PCB에 열적으로 결합하고 C151은 VS5/GND2에 가깝게 둔다. 배치 seed를 열적으로 검증된 위치로 취급하지 않는다. FPGA 근처의 연속 GND plane을 센서 때문에 절개하지 않는다.

| U42 핀 | 이름 | 연결 |
|---|---|---|
| 1 | TRIPSET0 | GND |
| 2 | GND | GND |
| 3 | OUT | INPUT_OK, U21.RESET4와 open-drain wired-AND |
| 4 | HYSTSET | VIN_PROTECTED |
| 5 | VS | VIN_PROTECTED — 실제 전원 핀 |
| 6 | TRIPSET1 | VIN_PROTECTED |

이 조합은 명목 **60°C trip / 10°C hysteresis / 50°C 해제**다. VS 권장 범위는 1.4–3.6V, trip 오차는 최대 ±2°C다. hysteresis 10°C는 typical값이며 보증 최소·최대가 없다. pull-up은 최대 100kΩ 이하 조건을 지켜 R116을 100k 1%에서 **91k 1%**로 바꾸고 온도 포함 최대 저항을 제한한다. DRL0006A 높이는 최대 0.6mm이고 helper는 제조사 권장 land를 사용한다. [TMP302 Rev E, 핀 표·§6.5·표 1–2·§8.2.2·DRL 도면](https://www.ti.com/lit/gpn/tmp302)

5°C보다 큰 10°C 창을 선택한 이유는 냉각 직후 잦은 전원 순환을 줄이기 위해서다. 별도 래치는 추가하지 않는다. **냉각 후 자동 재기동**하므로 호스트에서는 예고 없는 PCIe link 소실·재등장이 생길 수 있다. 연산 결과 보존이나 Linux의 자동 복구를 이 회로가 보장하지 않는다. INPUT_OK가 낮다는 것만으로 저전압과 과열을 구분할 수 없으며, TP35 및 VIN_PROTECTED와 국부 온도를 함께 관찰한다.

60°C trip의 오차 상한 62°C를 적용하면 `FPGA 접합−센서 온도 차 + 동적 overshoot + 측정/모델 불확도 ≤ 13°C`여야 75°C 목표를 지킬 수 있다. 예를 들어 불확도에 3°C를 배정하면 나머지는 10°C다. **이 온도 차를 고정값으로 가정하지 않는다.** U42 단독으로 FPGA의 접합 온도를 보증하는 보호는 아니며, 입력 전원 억제만으로 모든 rail의 방전 순서도 보장되지 않는다. buck 자체의 높은 온도 차단은 FPGA의 85°C 한계를 대신하지 못한다.

## 기동 지연과 동적 한계

TMP302 §8.2.3은 출력 유효 시간 35ms를 typical로, §9는 VS≥1.4V 뒤 35ms 내 기능 문장으로 설명한다. 전기 특성표에 보증 최대 연속 응답 지연이나 0.2Hz/4Hz 갱신율은 없다. 35ms를 과열 검출 최대 지연으로 바꾸어 사용하지 않는다. 공기·액체 열 step 응답 그림 또한 이 PCB의 열전달 지연을 보증하지 않는다. [TMP302 Rev E §6.6, §8.2.3, §9](https://www.ti.com/lit/gpn/tmp302)

뜨거운 상태의 초기 출력을 그대로 허용하지 않도록 기존 U21 입력 감시 CT4의 C147을 **12nF C0G 1%, KEMET C0603C123F3GACTU(0603,25V,max0.87mm)**로 변경한다. C0G ±30ppm/K, 25°C로부터 60K 차이를 포함한 식은 `t=C×VTH/ICT`이며 **38.337–67.116ms, 명목 49.52ms**다. TMP302의 35ms 기동 설계 기준에 계산상 최소 3.337ms 여유를 남긴다. CT 전류의 시험점은 VCT=0.5V이므로 PCB 누설·기생과 실제 충전 동작은 실측한다. [KEMET exact specsheet](https://search.kemet.com/download/specsheet/C0603C123F3GACTU), [TPS386000 §6.5 및 Reset Delay Time](https://www.ti.com/lit/ds/symlink/tps386000.pdf)

U8.CT4의 개방 설정 대신 **C152 Murata GRT1555C1H131FA02D, 130pF C0G 1%, 0402,50V,max0.55mm**를 GND로 연결한다. helper가 실제 NC 마커를 제거하고 `CT_U8_RESET` 배선을 만든다. TPS3808의 전기 특성표가 130pF에서 0.75/1.25/1.75ms를 제시하므로, 단순히 임의의 짧은 지연을 가정하지 않았다. [Murata exact reference sheet](https://pim.murata.com/asset/pim4/ceramicCapacitorSMD/GRT1555C1H131FA02-01A-EN_PDF_CERAMICCAPACITORSMD), [TPS3808 §6.6·§7.3.2](https://www.ti.com/lit/gpn/tps3808)

| 기동 구간 | 명목 | 계산 상한 또는 부품 최대 |
|---|---:|---:|
| 입력 정상 확인 C147 | 49.520ms | 67.116ms |
| IO·CORE·AUX 정상 확인 3단계 | 12.380ms | 17.443ms |
| U8 reset 해제, 130pF 시험점 | 1.250ms | 1.750ms |
| 위 지연만의 합 | **63.150ms** | **86.309ms** |

U8의 외부 CT 총량에 140pF 한도와 지연 1.9ms의 engineering 할당을 사용하면 소계는 **86.459ms**다. 이는 TI가 보증한 140pF 지연 상한이 아니다. 커패시터의 공차·온도 계수 뒤 기생 용량 여유는 약 8.46pF이며, 실제 rail ramp와 전파 합 3.5ms 이내라는 추가 측정 목표를 만족해야 전원/reset 부분의 90ms 목표를 확인할 수 있다.

입력 전압 상승, 세 rail 실제 ramp, 신호 전파와 FPGA 구성·PCIe 초기화 시간은 위 소계로 확정되지 않는다. Mini Card Rev1.2 표 3-2의 전원 유효 후 PERST# 해제 최소값은 **1ms**이며, 별도 CEM 기능 참조도 있으므로 X61이 100ms를 기다린다고 단정하지 않는다. ECP5 내부 초기화의 최대 **33ms**는 일부 외부 지연과 겹칠 수 있고, 실제 bitstream 전송·SERDES 초기화는 미확정이다. **전체 cold boot의 규격 준수는 아직 검증하지 않았다.** 비교안과 시점 관계는 [전원 기동 시간 검토](power-startup-timing.md)에 기록했다.

**온도만 낮아져 U42가 해제될 때는 U21의 입력 CT가 다시 시작되지 않는다.** 그때는 뒤의 rail 정상 확인 순서를 거친다. 뜨거운 상태 전원 투입과 온도 차단 후 복귀를 서로 다른 시험으로 확인한다.

2026-09-05 공개 구매 페이지에서 TMP302ADRLR 직접 재고 13개, MOQ1, 5개 $2.15를 확인했다. 채택한 12nF C147 페이지는 직접 재고 5,026개, MOQ1, 1개 $2.13를 표시했다. C152는 정확한 품번의 소량 cut-tape 판매 목록을 확인했으나 이 문서에서 현재 수량·가격을 확정하지 않는다. marketplace 재고와 합치지 않았으며 주문하지 않았다. [TMP302 DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/TMP302ADRLR/2232594), [C147 DigiKey](https://www.digikey.com/en/products/detail/kemet/C0603C123F3GACTU/8572414), [C152 DigiKey](https://www.digikey.com/en/products/detail/murata-electronics/GRT1555C1H131FA02D/16033897)

## 조립품 시험과 합격 조건

1. **열 계측을 먼저 교정한다.** U1 패키지 상면 중앙, BGA 바로 아래 PCB, U42 몸체/인접 PCB, U3–5/L1–3/입출력 MLCC, U32/L4, U11/Y1 및 U2/U31/U33을 관찰한다. IR은 방사율을 확인한 지점과 접촉 열전대로 상관을 맞춘다. 닫힌 X61에서는 가는 열전대로 계측하고 커버·팬 조건을 유지한다. 열린 커버의 IR 사진은 hotspot 탐색용이다.
2. **기준과 모드를 분리한다.** 전류 제한 전원으로 25°C 초기 확인 후 카드 인근 35/50°C에서 슬롯 운전과 외부 USB 운전을 각각 시험한다. FPGA 미구성·허용 부하 단계·최대 승인 프로파일·USB bridge 단독 상태를 기록한다. 특정 FPGA 소프트웨어를 여기서 작성하지 않으며, 실제 사용하는 구성과 전류 프로파일을 시험 기록에 식별한다.
3. **평형과 순간 조건을 함께 측정한다.** 온도 변화가 10분 동안 0.2°C/min 미만인 상태까지, 각 조건 최소 30분 관찰한다. 이는 프로젝트 시험 기준이다. 입력/rail 전압·전류·리플·INPUT_OK·ALL_RAILS_OK와 온도 시간을 함께 기록한다. 열 step에서 단순 1Hz 온도 로그로 peak가 빠지지 않도록 계측 응답과 샘플율을 먼저 확인한다.
4. **차단을 먼저 입증한다.** 60/70°C에서는 FPGA 열을 올려 파괴 한계에 접근시키는 대신 외부 환경 가열로 기동 억제와 낮은 전력에서의 차단을 확인한다. 정상 기동·뜨거운 상태 기동·온도 복귀를 각각 반복하고 IO/CORE/AUX enable, 실제 rail, PROGRAM_N 및 호스트 link 상태를 캡처한다. 냉각 복귀의 반복 순환 여부도 기록한다.
5. **접합 온도 추정 상한 75°C 이하, 부품별 온도 범위, 전원 한도를 모두 만족해야 통과다.** U1 상면 IR만으로 접합 온도를 알 수 없다. 제조사 모델 또는 교정한 열 모델과 측정 불확도를 확보하지 못하면 열 합격을 보류한다. 85°C는 사용 가능한 여유가 아니라 넘지 않아야 할 FPGA 동작 한계다. sensor-to-junction+overshoot+불확도 13°C 예산, 실제 input-delay mask 및 0.70A/리플 한도가 깨지면 부하·냉각·센서 배치를 수정하고 해당 조건을 재시험한다.

## 습도·주변 조건

실내 비결로 환경을 초기 사용 범위로 정한다. 프로젝트 시험 목표는 **10–85%RH, 가장 차가운 PCB 지점이 이슬점보다 5°C 이상 높은 상태**다. 부품이나 완성품의 환경 인증을 뜻하지 않는다. 차가운 장소에서 옮긴 보드는 온도 평형 후 전원을 넣고, 고임피던스 감시 분압 주변 flux 잔류·오염을 제거한다. MSL은 납땜 전 보관/리플로 관리 등급이므로 운전 습도 보증으로 바꾸지 않는다.

선정 X5R bulk MLCC의 몸체 상한 85°C와 USB crystal의 선정 주파수 안정도 범위 −20…70°C도 별도로 지킨다. USB 브리지의 ambient 등급 −40…85°C만 보고 옆 crystal을 85°C로 올리지 않는다. [선정 MLCC 온도 근거](card-capacitor-selection.md), [USB 클럭 선정 근거](usb-c-hardware-design.md)

밀폐 커버의 열 축적, 노트북 CPU/팬 상태, USB 케이블·벤치 고정물의 공기 흐름 차이가 남아 있다. PCB CAD의 DRC 통과나 구리 면적만으로 이 조건을 확인할 수 없다. EMI 및 전원 노이즈 조정으로 부품·동작 주파수·열 경로가 바뀌면 이 문서의 전력과 온도 조건도 함께 갱신한다.
