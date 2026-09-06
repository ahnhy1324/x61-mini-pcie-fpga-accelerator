# C26/C27 0402 Murata 실효 용량 검토

2026-09-06 검토한 **GRM155R60J106ME05D**는 10µF ±20%, 6.3V, X5R, 0402이며 몸체 최대 높이 0.7mm다. C26은 **RX_1V1**, C27은 **TX_1V1**의 비드 뒤 bulk capacitor다. AUX_2V5/SERDES_2V5 bulk는 C23/C24이며, 기존 커패시터 문서의 “AUX에는 C26–C27” 설명은 현재 실제 회로와 맞지 않는다. 이번 작업은 부품 연구이며 배치·BOM·회로는 변경하지 않았다. [Murata 제품 정보](https://www.murata.com/en-global/products/productdetail?partno=GRM155R60J106ME05%23)

제조사의 공용 **SimSurfing**이 반환한 정확한 품번의 DC·온도·AC 동시 모델을 읽었다. API 호출에 카드 파일·넷리스트·사용자 정보는 전송하지 않았다. [수치·출처·원응답 SHA](data/card-c26-c27-murata.json), [공식 SimSurfing](https://ds.murata.com/simsurfing/mlcc.html?lcid=en-us)

| 25°C의 측정 AC 진폭 | 1.1V DC의 전형 용량 | 1.155V DC의 전형 용량 |
|---|---:|---:|
| 0.5Vrms | 7.951µF | 7.784µF |
| 0.2Vrms | 7.259µF | 7.122µF |
| 0.01Vrms | 6.592µF | 6.490µF |

1.155V는 FPGA rail의 최대 허용 전압까지 비교하기 위한 조건이다. 낮은 AC 진폭에서 용량이 더 작으므로, 0.5Vrms 곡선만으로 실제 작은 리플의 용량을 평가하지 않는다. 표는 곡선의 선형 보간이며 끝자리까지 로트 정밀도를 의미하지 않는다. SimSurfing은 품번별 측정 조건을 제공한다. [Murata 측정 조건 설명서](https://ds.murata.com/simsurfing_data/pdf/en-us/mlcc/sim_mlcc_measuringcond_e.pdf)

온도 곡선에 DC1.155V를 직접 넣은 결과, AC0.2/0.01Vrms에서 부품 온도 **0–85°C**의 최저 전형값은 **6.053µF**(85°C, AC0.2Vrms)다. 부품 정격 전체 **−55–85°C**에서는 **4.945µF**(−55°C, AC0.01Vrms)다. 온도곡선에서 AC0.5Vrms는 지원되지 않는다고 응답했으며, 해당 오류는 원응답에 보존했다. 지원하지 않는 조건을 유효 계산값으로 포함하지 않았다.

기존 프로젝트 방식과 비교할 수 있도록, 합성 전형값에서 nominal의 5 percentage points인 0.5µF를 차감하고 초기 공차 20%와 aging 설계 여유 5%를 적용했다.

`Cscreen = (Ccombined_typ,min − 0.5µF) × 0.80 × 0.95`

| 범위 | Cscreen / 개 |
|---|---:|
| 부품 온도 0–85°C, DC1.155V | **4.220µF** |
| 부품 온도 −55–85°C, DC1.155V | **3.378µF** |

이 계산은 제조사 보증 하한이 아니다. 이미 DC·온도·AC를 함께 적용한 곡선이므로 온도 0.85나 추가 AC 비율을 다시 곱하지 않았다. 공차와 모델 차이의 독립성, AC10mVrms보다 작은 리플, 전형 모델의 로트 편차는 보증하지 않는다. 5% aging 역시 정확한 이 품번의 장기 보증률이 아니다. Murata는 X5R 용량의 시간 감소 및 가열에 의한 회복을 설명하지만, 그 일반 설명에서 이 부품의 수명별 5% 보증을 도출하지 않았다. [Murata aging 설명](https://www.murata.com/support/faqs/capacitor/ceramiccapacitor/char/0013)

Lattice Hardware Checklist Rev2.1 Table3.1은 RX/TX 각각 **120Ω ferrite + 10µF + 핀별 100nF**를 권고한다. §3.5는 X5R/X7R과 ±20% 이하 공차를 권고하고, 전압 정격을 rail 최대의 1.8배 이상으로 고르도록 한다. 6.3V는 `1.155×1.8=2.079V`를 넘는다. 다만 Table3.2의 10µF 권장 크기는 0603, 차선은 0805여서 **0402 사용은 명시적인 크기 선택 예외**다. 작은 몸체의 낮은 인덕턴스·근접 배치 이점과 낮아진 실효 용량을 함께 검토해야 한다. [Lattice 공식 체크리스트, §3.1·§3.5](https://www.latticesemi.com/view_document?document_id=50482)

이 품번은 nominal10µF·전압·유전체 조건에 맞지만, **실효10µF 하한이나 rail 리플 통과를 입증하지 않는다.** Lattice의 nominal 권고를 제조사가 보증한 실효10µF 규정으로 바꾸어 읽지도 않는다. 종전 C26/C27은 정확한 MPN이 없는 0603 10µF여서 실효 용량이 몇 µF였는지 비교할 기준도 없다. 숫자에 맞추어 임의의 새 합격 기준을 만들지 않았다.

배치 담당자는 핀별 100nF와 비드 뒤 bulk의 근접 배치·귀환 경로를 유지하고, 필터 평가에서는 이 모델의 실효 C·ESR/ESL·비드 복소 임피던스·배선 인덕턴스를 사용한다. 기존 CORE buck의 직접 출력 C12/C13/C14 최소10µF 검증을 이 비드 뒤 C26/C27로 대체하지 않는다. 최종 리플·기동·부하 과도응답 검증은 실제 동작 조건의 측정으로 구분한다.
