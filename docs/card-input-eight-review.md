# 8층 입력 전원과 R115 채택 검토

입력은 검토 시점의 작업 PCB, SHA256 `e8879f1432ccfe3d1548984ff3c5256b2407369df15fc93dd2da14009daaad86`이다. 같은 바이트를 `hardware/x61_accel/x61_accel-input-e887.kicad_pcb`에 보존했으며 `build/card-input-eight-e887/input.kicad_pcb`에도 동결했다. 현재 `x61_accel-working.kicad_pcb`는 이후 배선이 진행된 다른 파일이므로 이 계산을 그대로 최종 검증으로 사용하지 않는다. 이 분석에서 부품·구리·CAD를 변경하지 않았고 전체 전원면 FEM이나 동적 기동 검증은 수행하지 않았다.

**R114 YAGEO 57.6kΩ를 유지하고, R115를 Stackpole RNCF0402TKY10K0로 채택했다.** 명목10kΩ, 0402, 최대높이0.35mm, 초기0.01%/5ppm/K이며 회로 명목값과 부하는 바뀌지 않는다. 실제 canonical 소스·회로도·BOM은 별도 동기화했다. 아래 e887 PCB는 그 직전 metadata를 보존한 읽기 전용 기하이며, 최종 PCB metadata/구리 검증은 별도다. R114 교체나 전류 할당 축소는 아래 입력 DC 조건을 만족하는 데 필요하지 않았다.

## 실제 8층 입력망

85°C, 내부구리24.9µm/외부28µm, 비아벽16µm, 폭×0.95의 기존 제조 스크린을 사용했다. 실제8층 z, 층간 공유 barrel의 직렬구간, 같은 축선 구리 중복 제거 및 5개 슬롯접점 각각50mΩ를 한 번씩 포함한다. 접점 전류 균등분배를 가정하지 않는다. SLOT9/9, SELECTED9/9, VIN30/30 패드가 실제 소스와 연결된다.

SOURCE에서 pad/annulus의 지름길을 제외한 축선 모델은 SLOT31.990184mΩ(접점 포함)+SELECTED22.486201mΩ다. 실제 폭 접촉을 이상적 spreading으로 연결한 SOURCE 합계37.885997mΩ보다 보수적인 **54.476386mΩ**를 채택해 비교했다. VIN은 저장 구리의 실제 양의 폭 접촉이 필요하다. 순수 축선 모델은 U3/U5/C11 등을 놓치므로 이를 실제 단선으로 보고하지 않았다. 따라서 아래는 **보수 SOURCE + 폭 접촉을 유지한 VIN 모델**이며, pad spreading까지 포함한 엄밀한 전체 저항 상한/FEM으로 표현하지 않는다. [망·KCL·branch 수와 SHA](data/card-input-eight-review.json), [축선 모델 한계](data/card-input-eight-review.json)

조건은 공급3.003V−별도 공통GND/ripple/기타40mV, TPS2117 저항의 조립 수용상한50mΩ, TPS2553 DBV 최대135mΩ, 효율최저75%, 기타소비전력150mW이다. 각각 보증값과 프로젝트 수용조건을 구분해야 한다. 0.30A CORE(analog0.19A 포함), IO0.10A, AUX0.12A를 유지했다. INPUT 감시 저항/추가 monitor 전력은150mW 안에 포함해 두 번 더하지 않았다. U2의135mΩ는 DBV −40…125°C 최대값이다. [TI TPS2553 §7.5](https://www.ti.com/lit/gpn/tps2553)

| canonical regulator DC 상한으로 반복 수렴한 항목 | 값 |
|---|---:|
| 입력전류 | 0.450415A |
| U3 / U4 / U5 VIN | 2.831589 / 2.832085 / 2.831183V |
| C11 감시점 | 2.831726V |
| 0.7A 입력할당 잔여 | 0.249585A |
| 반복식 최대 잔차 | <6×10⁻¹⁵V |

각 입력전류는 출력전력이 아니라 `P_i/VIN_i`이며, 공유행렬 `VIN_i=2.963−ΣR_ij I_j`와 동시에 풀었다. [전체 결과](data/card-input-eight-solder-comparison.json)

## 실제 납땜열과 R115 선정

R114는 실제 YAGEO RT0402BRD0757K6L이다. 제조사 RT v17 납땜열 한계는 **±(0.5%+0.05Ω)**이며 500ppm으로 바꾸어 쓰지 않았다. 초기0.1%+65K×25ppm을 더하면 총 상대오차0.007625868이다. [YAGEO RT, p8](https://yageogroup.com/content/datasheet/asset/file/PYU-RT_1-TO-0-01_ROHS_L)

검토 시점 e887의 R115에는 제조사/MPN/높이/데이터시트가 없었다. 현재 BOM은 Stackpole로 지정되어 있다. 아래 “양쪽 YAGEO”는 동일한 납땜열 특성을 가진10kΩ를 구매했을 경우의 민감도이지, 선택돼 있는 품번의 검증이 아니다. Stackpole 후보의 공식 납땜열은±0.05%; 초기0.01%+65K×5ppm과 합치면0.000925이다. 이것은 단일 납땜열 시험의 보수적 누적 스크린이며 수명·습도·변형·재작업의 무조건 보증이 아니다. [Stackpole RNCF, p3](https://stackpole-europe.com/specs/SEI-RNCF.pdf)

TPS386000 VIT396…404mV, 최대 hysteresis10mV, 입력전류±25nA를 포함한다. 실제 KELVIN/SENSE 구리의 source-referred 영향을 따로 계산하고10µV를 추가 차감했다. [TI TPS386000 §6.5](https://www.ti.com/lit/gpn/tps386000), [감시 배선망](data/card-input-eight-review.json)

| 조건 | 최소fall / 최대fall / 최대rise (V) | loaded rise 잔여* | hold 잔여 | 최소fall에서 U5 dropout 잔여* |
|---|---|---:|---:|---:|
| 현재 generic 두 저항 초기+65K만 | 2.663573 / 2.744733 / 2.812636 | 19.080mV | 86.993mV | 17.950mV |
| 양쪽 YAGEO 공식납땜열 가정, 미선정 비교 | 2.640974 / 2.768265 / 2.836750 | **−5.034mV** | 63.461mV | **−4.648mV** |
| R114 유지 + R115 Stackpole 공식납땜열 | 2.656023 / 2.752408 / 2.820501 | **11.215mV** | **79.318mV** | **10.400mV** |

\*10µV 감시 배선 추가차감 포함. 표의 초기+TCR 행은 공식 postassembly 판정이 아니다. 보호/부하 변화 없이 R115 정확선정으로 입력의 이 누락을 닫았다. 아래 물리 모델·공정 경계는 여전히 조립 검증 대상이다.

부품재고는2026-09-06 공개 DigiKey CT695개, MOQ1이다. 기존9개/카드에 R115를 더하면10개/카드로20세트200개가 된다. 100개 구간 USD1.2879/개,20세트 총200개 USD257.58(이 MPN만; 세금·배송 제외)다. 이는 현재 선택된9개와 추가후보1개를 합친 조건부 구매량이며 구매는 하지 않았다. [DigiKey exact part](https://www.digikey.com/en/products/detail/stackpole-electronics-inc/RNCF0402TKY10K0/5432232)

## U5 dropout과 범위 한계

TPS62825A 100% duty 식 `VIN_min=VOUT+IOUT(R_HS+R_L)`을 사용했다. high-side 최대RON은 표에 보증되지 않으므로100mΩ는 수용조건이다. L3는40mΩ에65K 구리온도계수를 적용했다. AUX DC 상한2.611431712V+8mV ripple, 출력0.12066A(두 monitor reserve500µA 및 local feedback160µA 포함)에서 필요한 U5 VIN은 **2.637557016V**다. 정상운전 headroom은193.626mV다. [TI TPS62825A §7.3.3](https://www.ti.com/lit/gpn/tps62825a)

최소fall 보호검토는 실제 VIN 행렬의 C11→U5 차이를 총입력0.7A의 임의 한 부하점 집중으로 상계한3.055870mV와 local GND/기타5mV, 감시wire10µV를 별도로 뺐다. 실제 부하가 한곳에 집중되거나 균등분배된다고 예측한 것이 아니다. 이 결과는 감시 전파지연·급격한 단락·기동 ramp·load transient를 검증하지 않는다. Loaded recovery는 부하가 이미 연결된 DC 회복의 강건성 조건이며, 실제 cold boot에서는 부하/시간 순서가 다르다.

입력 전력 계산에서 CORE/IO는 아직 각 canonical 초기+65K DC 상한이며, 모든 조정저항의 공식 solder를 일괄 검증했다고 할 수 없다. 이를 숨기지 않고 세 출력이 각각 권장 운전상한1.155/1.890/2.625V인 별도 입력전력 비교도 수행했다. 입력0.453609A, C11=2.830795V이며 R115Stackpole 제안의 loaded rise는 감시wire 차감 후 **10.284mV**다. 이는 출력들이 해당 상한을 지킨다는 조건의 입력 수요 상계이고, 출력전압 안전을 대신 검증하지 않는다.

## 재현·최종 재사용

현재 source/SCH/BOM의 실제 R114/R11565K+제조사 solder 식은 [입력 계산기](../scripts/calculate_card_input_eight.py)가 직접 읽는다. KiCad Python으로 다음을 실행하면 실제8층 source/비아/접점망, 감시wire, 부하 수렴과 dropout을 새 JSON으로 만든다. 기본 동작은 PCB metadata가 선택 MPN과 다르면 실패하며, e887 같은 명시적 과거 기하 비교에만 `--allow-metadata-mismatch`를 쓴다. 그 옵션의 사용은 결과에 남는다.

```powershell
& 'C:/Program Files/KiCad/9.0/bin/python.exe' scripts/calculate_card_input_eight.py --source FINAL.kicad_pcb --output build/final-input.json
```

[canonical 결과](data/card-input-eight-review.json)는 e887 실제 기하/새R115선정의 평가다. 비교표의 이전 generic/YAGEO 민감도는 [당시 입력 보고서](data/card-input-eight-solder-comparison.json)에 그대로 보관했다. 실제 전원 모델은 [공유 barrel 계산기](../scripts/pcb_pdn_trace_network.py)를 쓰며, pad spreading까지 포함한 엄밀한 전체 저항 상한을 주장하지 않는다.

062→e887의 SLOT/SELECTED/VIN 세 net 모두 source-connected 실제 양의 Cu union, 모든 pad 위치/형상, barrel 및 stack이 정확히 동일했다. [정확 비교](data/card-input-eight-copper-proof.json) 최종 배선에서는 다시 같은 증명을 해야 재사용할 수 있다. 새 구리·배럴·pad/층·stack/process가 다르면 새 입력망을 계산한다. CORE/IO/GND plane은 이 비전원면 입력망의 동일성으로 재사용하지 않는다.
