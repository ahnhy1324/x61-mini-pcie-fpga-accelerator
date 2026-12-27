# A3 전원 MLCC 선정과 실효 용량 검토

**R4.10-P2C**에서는 [C7·C11·C16·C24](manufacturing/a3-reset-p2.md#p2b-조립-변경과-부품-선택)를 모두 GRM188Z71A106KA73D로 바꿨다. 입력 3개는 C167 560 pF와 함께 조립한다. C24의 직류 바이어스와 감도 계산은 2.625 V에서 5.147 µF다. U5의 10 µF 이상 실효 용량은 C17과 C18만 합산해 검증한다.

[C172](manufacturing/a3-reset-p2.md#p2c-기동-지연과-측정점)는 U47 지연용 220 pF C0G ±2%다. P2C의 U4 출력은 C8·C9 각 10 µF, 같은 넷 전체 합계 38.6 µF다. [P2 실장표와 측정 조건](manufacturing/a3-reset-p2.md#u4-출력단-c8c9-선정)을 적용한다. 아래의 C8·C9 각 22 µF는 이전 설계에만 해당한다.

**NTC 초도판**의 레일별 실장 수와 기동 전류는 [당시 BOM·넷리스트 검토](manufacturing/a3-ntc-inrush.md)에서 확인한다. 아래 부품 곡선은 해당 품번에 적용한다. 이전 설계의 커패시터 합계는 별도로 구분한다.

검토일: 2026-09-05. 대상은 `hardware/x61_accel/bom-a2.csv`라는 이름으로 유지되는 **A3** BOM의 전원 커패시터다. 기존의 명목값만 있는 MLCC를 아래 품번으로 구체화하고, USB buck에 입력 두 개와 출력 한 개를 병렬 추가한다. 구현은 [card_capacitor_design.py](../scripts/card_capacitor_design.py)의 `add_to_design()`이다. 회로도·PCB·BOM의 최종 반영 여부와 배치/배선 상태는 [검토 안내](review-guide.md)의 최신 보고서로 확인한다.

**비교 기준을 정한 12개 커패시터군은 실효 용량 screening을 통과한다. FT232H 두 항목은 실효 최소 규정을 확보하지 못해 합격 판정을 하지 않는다. 제조사 전형 곡선을 이용한 설계 추정이며, 양산 로트의 최소 용량이나 ±4/8mV 리플의 실측 보증은 아니다.** X5R 부품 표면 온도는 자가 발열을 포함해 85°C 이하여야 한다. 이전 전원 계산의 주변 온도 0–85°C를 이 부품의 허용 주변 온도로 그대로 해석하면 안 된다.

## 부품과 배치 변경

| Ref | 검토 전 명목값 | 채택값 / 정확한 MPN | 크기 / 몸체 최대 높이 | 변경 |
|---|---|---|---|---|
| C7, C11, C16 | 4.7µF 10V X7R | 22µF 10V ±20% X5R / **Samsung CL10A226MPCNUBE** | 0603 / **0.95mm** | 각 buck 입력, 기존 풋프린트 유지 |
| C8, C9 | 2×10µF 10V X7R | 각 22µF / **CL10A226MPCNUBE** | 0603 / 0.95mm | IO 출력 44µF nominal |
| C12, C13 | 각 10µF 10V X7R | 각 22µF / **CL10A226MPCNUBE** | 0603 / 0.95mm | CORE bulk |
| C14 | 10µF 10V X7R | 1µF 16V ±10% X7R / **TDK C1608X7R1C105K080AC** | 0603 / 0.90mm | CORE local 합계 45µF nominal |
| C17, C18 | 2×10µF 10V X7R | 각 22µF / **CL10A226MPCNUBE** | 0603 / 0.95mm | AUX 출력 44µF nominal |
| C90 | 1µF 16V X7R | 2.2µF 10V ±10% X7R / **TDK C1608X7R1A225K080AC** | 0603 / 0.90mm | USB raw VBUS / U13 입력 여유 확보 |
| C91 | 2.2µF 10V X7R | 동일 명목값 / **C1608X7R1A225K080AC** | 0603 / 0.90mm | U13 3.3V LDO 출력 |
| C94 | 4.7µF 16V X7R | 4.7µF 16V ±10% X5R / **Samsung CL21A475KOCLRNC** | 0805 / 0.95mm | U40 후단 bridge 5V |
| C96 | 4.7µF 10V X7R | 4.7µF 10V ±10% X5R / **Samsung CL10A475KP8NNNC** | 0603 / 0.90mm | FT232H 내부 3.3V LDO, nominal 유지 |
| C132, **C137, C139** | C132=10µF 16V X7R | 각 22µF 16V ±20% X5R / **Samsung CL21A226MOCLRNC** | 0805 / 0.95mm | U32 입력 **3개**, 두 개 추가 |
| C133, **C138** | C133=22µF 10V X7R | 각 22µF 16V ±20% X5R / **CL21A226MOCLRNC** | 0805 / 0.95mm | U32 출력 **2개**, 한 개 추가 |
| C134, C135 | 각 100nF 10V X7R | 각 2.2µF 10V ±10% X7R / **TDK C1608X7R1A225K080AC** | **0603** / 0.90mm | U33 VIN1/VIN2 입력, 0402→0603 변경 |

기존 풋프린트 중 C134/C135 두 자리를 0603으로 확대하며, 추가분은 0805 세 자리다. 나머지 선정 자리의 크기는 유지한다. 모든 선정품은 몸체 최대 높이 0.95mm 이하여서 하부 1.35mm 제한에 대해 0.40mm 이상을 남긴다. 이 여유에는 납땜 높이, PCB 평탄도 및 인접 부품 공차를 포함해 확인해야 한다. 키캐드의 범용 3D 몸체 높이가 이 최대 공차를 증명하지는 않는다.

Samsung 품번은 검토 시점 공식 페이지의 Mass Production 제품이다. 0603 22µF 품번은 T-HMC 구조이며 L/W 최대 공차는 ±0.25mm다. 표준 0603 land 크기만 보고 바꾸는 일반 대체품으로 취급하지 않는다. 해당 가족 specsheet의 C 포장 코드와 선택한 E 코드의 차이는 포장이며, 전기 특성 곡선은 `CL10A226MPCNUB` 가족에 대응한다. 몸체 크기·포장 코드는 [Samsung 0603 22µF](https://product.samsungsem.com/mlcc/CL10A226MPCNUB.do), [Samsung 0805 22µF](https://product.samsungsem.com/mlcc/CL21A226MOCLRN.do), [0805 4.7µF](https://product.samsungsem.com/mlcc/CL21A475KOCLRN.do), [0603 4.7µF](https://product.samsungsem.com/mlcc/CL10A475KP8NNN.do), [TDK 1µF](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C1608X7R1C105K080AC), [TDK 2.2µF](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C1608X7R1A225K080AC)를 기준으로 한다.

Samsung 두 22µF 모델의 Derating A도 확인했다. 공식 specsheet에 포함된 Product Manual §3-1의 85°C 예시는 최대 온도에서 정격의 70% 이하를 요구한다. 본 설계의 10V 부품은 3.6V 이하, 16V 부품은 5.5V 이하이므로 각각 36%, 34.4%다. 이는 전압/수명 운용 조건이고, 아래 용량의 DC bias 감소율과 별개의 검사다.

## 계산 방법과 근거 데이터

원자료는 [수치 데이터 JSON](data/card-capacitor-characteristics.json)에 출처, 조건, DC bias·온도·AC 진폭 곡선, 산출값과 함께 저장했다. [check_card_capacitors.py](../scripts/check_card_capacitors.py)를 일반 Python으로 실행하면 12개 기준과 미규정 두 항목을 다시 계산한다. 이 중 U33 두 입력의 1µF 기준은 제조사의 일반 권장 명목값을 바탕으로 정한 프로젝트 screening 목표다. Samsung은 공식 Component Library가 제공하는 그래프 수치 데이터를 사용했다. TDK 두 소용량 부품은 공식 characterization PDF의 벡터 곡선과 축을 읽었다. 모델의 유효 숫자를 그대로 제조 공차로 해석하지 않는다.

![제조사 전형 DC bias 곡선과 screening 결과](previews/card-capacitor-selection.png)

각 부품에 적용한 식은 다음과 같다. 병렬 커패시터는 계산한 용량을 더한다.

`Cscreen = Cnom × (1 − tolerance) × max(0, kDC_typ − 0.05) × 0.85 × 0.95 × kAC`

- `kDC_typ`: 해당 DC 전압에서 제조사 전형 곡선의 잔존 비율. CORE는 1.155V, IO는 1.89V, AUX는 2.625V로 FPGA 최대 전압까지 검사한다. buck 입력은 3.6V, USB 5V는 5.5V, USB 3.3V는 3.4V를 사용한다.
- `0.05`: 곡선 판독/모델 차이에 대해 **5 percentage points**를 추가로 차감하는 프로젝트 여유다. 제조사가 정한 lot 공차가 아니다.
- `0.85`: X5R/X7R의 온도 변화 −15%를 적용한 screening. 무바이어스 온도 규격을 유바이어스 상태의 완전한 보증식으로 확장할 수는 없다. 함께 확보한 반정격 전압의 온도 곡선도 검토했으나, 모든 전압·온도 조합의 보증 데이터는 없다.
- `0.95`: 추가 aging 여유 5%. 수명 연한을 보증하는 aging rate 자료를 확보한 것이 아니다.
- `kAC`: Samsung 22µF 0603은 0.80, 22µF 0805는 0.75, 4.7µF 0805는 0.80, 4.7µF 0603은 0.65. 전형 AC 곡선의 저진폭 용량 감소를 반영했다. TDK에는 AC 진폭 곡선을 확보하지 못해 0.80을 **미검증 설계 여유**로 사용했다.

Samsung DC bias 측정은 부품별로 120Hz/0.5Vrms 또는 1kHz/1Vrms 조건이다. 실제 buck 리플은 이보다 훨씬 작으므로 DC bias 곡선만 읽으면 낙관적일 수 있다. AC 곡선도 10mVrms 또는 100mVrms까지의 전형값이어서 그보다 작은 신호와 DC/온도 동시 조건은 실측 대상이다. 위 곱셈은 조건들이 독립이라는 보증이 없으므로 설계 비교용 계산으로 한정한다.

| 로컬 커패시터군 | 평가 DC | nominal 합계 | DC bias만 적용한 typical | 전체 screening | 비교 기준 |
|---|---:|---:|---:|---:|---|
| C7 / C11 / C16, 각각 | 3.6V | 22µF | 9.12µF | **4.15µF** | TPS62825A 입력 최소 3µF |
| IO C8+C9 | 1.89V | 44µF | 30.68µF | **14.72µF** | 출력 최소 10µF |
| CORE C12+C13+C14 | 1.155V | 45µF | 39.27µF | **19.19µF** | 출력 최소 10µF |
| AUX C17+C18 | 2.625V | 44µF | 24.59µF | **11.57µF** | 출력 최소 10µF |
| C90 raw USB / LDO 입력 | 5.5V | 2.2µF | 1.61µF | **0.87µF** | U13 입력 권장 실효 0.47µF |
| C91 USB_AUX3V3 | 3.4V | 2.2µF | 1.93µF | **1.06µF** | U13 출력 최소 실효 0.47µF |
| C94 bridge 5V | 5.5V | 4.7µF | 2.41µF | **1.26µF** | FT 입력 근접 bypass, 별도 load-step 확인 |
| C96 FT 3.3V | 3.4V | 4.7µF | 2.03µF | **0.85µF** | FTDI가 명시한 실효 최소 규정 미확보 |
| U32 입력 C132+C137+C139 | 5.5V | 66µF | 22.85µF | **9.47µF** | 프로젝트 기준 8µF, TI 최소 규정 아님 |
| U32 출력 C133+C138 | 3.4V | 44µF | 23.92µF | **10.52µF** | TI LC표 10µF 셀의 −20% 경계 8µF |
| U33 VIN1 C134 / VIN2 C135, 각각 | 3.6V | 2.2µF | 1.90µF | **1.04µF** | 프로젝트 1µF screening 목표; TI 일반 권장 명목값을 바탕으로 함 |

## 전원 IC 안정성과 45µF CORE 출력

[TPS62825A Rev. I](https://www.ti.com/lit/ds/symlink/tps62825a.pdf) §8.2.2.5는 입력 최소 **실효 3µF**, 출력 최소 **실효 10µF**를 요구한다. 표 8-3은 0.47µH와 10/22/47µF 조합을 제시하며 L의 +20/−30%, C의 +20/−35% 변동을 예상한다. 45µF nominal은 47µF 근처이고 무바이어스 용량 공차 상한 `2×22×1.2 + 1×1.1 = 53.9µF`는 `47×1.2 = 56.4µF`보다 작다. 하지만 위 screening 19.19µF는 47µF 셀의 하한 30.55µF보다 작아, 그 셀 하나만으로 전 온도 안정성을 보증할 수 없다. 19.19µF는 22µF 셀의 14.3–26.4µF 범위에 들어간다는 설계 근거만 남긴다.

비드 뒤 C23–C27 및 FPGA 분산 decoupling도 각 레일에 연결된다. C26/C27은 실제로 RX_1V1/TX_1V1의 필터 커패시터이며, 이후 **GRM155R60J106ME05D0402**로 변경한 [별도 검토](card-c26-c27-murata.md)를 따른다. 안정성 계산에서 이들을 무조건 제외하거나 고주파 리플에 모두 직접 병렬인 것처럼 더하지 않는다. ferrite의 복소 임피던스, PCB 인덕턴스와 ESR/ESL을 포함한 과도응답 검증이 필요하다. C6/C10은1.2nF/10kΩ를 유지하고, C15는 [새 AUX 분압](card-aux-voltage-margin.md)에 맞춰3.3nF C0G2%/3.92kΩ를 사용한다.

[TPS62160/62162 Rev. E](https://www.ti.com/lit/ds/symlink/tps62160.pdf) 표 2는 2.2µH와 10/22/47/100/200µF 조합을 제시하며 ±20%를 가정한다. §9.2.2.5의 기본 출력은 22µF, 입력은 10µF nominal이다. 입력에 대해 별도의 엄격한 실효 10µF 최소를 명시한 것으로 해석하지 않는다. 이번 입력 screening 8µF는 nominal 10µF에 20% 여유를 대응시킨 프로젝트 기준이다. 출력 10.52µF는 10µF 셀 범위이고, nominal 44µF의 공차 상한 52.8µF는 47µF 셀 상한 56.4µF 이하다. 연결된 U33/FPGA 전원의 부하 과도응답까지 보증하는 수치는 아니다.

[TPS7A20 Rev. H](https://www.ti.com/lit/ds/symlink/tps7a20.pdf) 권장 동작 조건 및 §7.1.2의 출력 최소 실효 용량은 0.47µF다. C91은 이를 충분히 넘는다. [FT232H](https://ftdichip.com/wp-content/uploads/2020/08/DS_FT232H.pdf)의 전원 회로는 4.7µF nominal을 사용하지만 C96에 허용되는 실효 용량/ESR의 전체 안정성 범위를 확인하지 못했다. C96의 0.85µF screening을 FTDI의 합격 기준으로 표현하지 않으며, 내부 LDO 출력의 기동·USB 동작·온도 시험을 남긴다.

입력 MLCC는 이전 [TPS2116 Rev. A](https://www.ti.com/lit/ds/symlink/tps2116.pdf) §9의 입력1µF 참고 조건으로 선정했다. 이후 U33은 동일DRL8핀의TPS2117로 바뀌었고, C134/C135의nominal2.2µF와3.6V screening1.039µF는 유지한다. 입력 실효1µF는 프로젝트 목표이며 제조사 보증 최소나 조립 검증 결과로 바꾸지 않는다. [TPS2117 §7.4.2·§8.3](https://www.ti.com/lit/ds/symlink/tps2117.pdf)의 soft-start/공급 응답 조건과 함께 실제 기동 dip·배선 인덕턴스를 시험한다. USB측 C135는 U32/U31 뒤에 있어 직접 attach capacitance에 더하지 않는다. C136/C19로 무중단 전환이나 빠른 붕괴 hold-up을 보장하지 않으며, [현행 단일전원 기동 범위](card-input-operating-envelope.md)를 따른다.

## 리플 목표와 USB 기동 검사

목표는 CORE **±4mV**, IO/AUX **±8mV**다. TPS62825A의 스위칭 주파수 2.2MHz는 typical이며 보증 최소 주파수가 아니다. 예비 CCM 계산은 `ΔIL = Vout×(1−Vout/Vin)/(L×f)`와 `ΔVpp ≈ ΔIL/(8×f×Ceff) + ΔIL×ESReq`를 사용한다. L=0.47µH의 −30% 값 0.329µH, Vin=3.6V, 초기 검토의 출력 nominal 1.1322/1.848/2.568V, 위 screening C, f=2.2MHz를 넣으면 용량 성분은 CORE 약 **3.18mVpp**, IO **4.80mVpp**, AUX **5.00mVpp**다. 이 값은 초기 CCM 참고치이며, 현재 AUX2.574490V/C15 변경의 완료된 실측 결과가 아니다. 여기에 ESR·ESL·배선 및 과도응답이 더해진다. 이 식은 루프 동작/최소 주파수/실장 기생 성분을 보증하지 않으므로 목표 통과 판정에는 쓰지 않는다.

C90 증가 후 직접 부착되는 VBUS capacitance는 C90 2.2µF+C131 0.1µF=**2.3µF nominal**, 두 부품 ±10%를 가정하면 2.53µF다. C131의 실제 승인 품번/공차는 전체 BOM 검토에서 확인한다. C94는 U40 뒤, C132/C137/C139는 CC 허가와 USB 설정 후 켜지는 U31 뒤에 있다. 이들을 직접 attach capacitance와 합산하는 대신 U40 slew와 U31 current limit이 만드는 실제 VBUS 기동 전류를 검증한다. 입력 66µF, 출력 44µF의 nominal 상한에서도 U32 기동이 반복되거나 USB 전원이 떨어지지 않아야 한다. C96 및 나머지 FT rail bypass도 U40 전류 파형에 포함한다.

검증 종료 조건은 실제 MPN/실장 높이 확인, 사용 온도와 바이어스에서의 실효 C 측정, CORE/IO/AUX 리플과 부하 과도응답, U32/FT LDO의 기동 및 USB suspend/재접속 시험이다. FPGA 소프트웨어를 추가하지 않고 전자부하·계측기로 수행할 수 있다. AUX 용량과 CORE 전압의 작은 여유를 먼저 확인한다. 주변 온도 85°C 또는 제조 완료라고 표시하기 전에는 부품 표면 온도·총 C·리플 검증을 마쳐야 한다.

## 비교에서 제외한 대안

TDK `C1608X5R1A106K080AC` 같은 0603 10µF는 [공식 곡선](https://product.tdk.cn/system/files/dam/doc/product/capacitor/ceramic/mlcc/charasheet/c1608x5r1a106k080ac.pdf)에서 2–3V의 bias 감소가 크다. 정격을 10V에서 16/25V로 높이는 것만으로 retention이 좋아진다고 가정하지 않았다. 높이 1.25±0.20mm인 0805는 최대 1.45mm여서 뒷면에 쓸 수 없다. 검토한 저높이 TDK 0805 일부는 공식 페이지에서 NRND여서 최종 Samsung 양산품으로 바꿨다.

TI의 원 추천 출력품 `Murata GRM188Z71A106MA73D`는 10µF 10V X7R(MURATA), 0603, 최대 1.0mm인 유효한 대안이다. 다만 [Murata 제품 규격서](https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM188Z71A106MA73-01A.pdf)의 50% 정격 전압을 인가한 온도 변화 규정은 **실온 DC bias 감소까지 ±15% 안이라는 뜻이 아니다**. 이 검토에서 그 품번의 실제 DC bias 곡선을 확보하지 못했으므로, 해당 대안이 실패한다고 단정하거나 곡선 없이 자동 승인하지 않았다.
