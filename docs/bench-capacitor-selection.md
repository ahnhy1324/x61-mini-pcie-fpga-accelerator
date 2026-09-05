# B1 C1–C5 커패시터 선정

2026-09-05. **C1–C5를 TDK `C2012X7R1H105K125AB`로 확정하고 원본 PCB·회로도·BOM에 반영했다.** 1µF 명목 용량과 기존 0805 풋프린트는 유지하고 정격 표기를 25V에서 50V로 바꿨다. 배치·패드·paste·배선·via·GND plane·stackup·외곽·실크·3D binding은 변경하지 않았다.

현재 PCB SHA256은 `c052e161d1450efefd093163056535b0d9e39da75821e7f3c348db3ba2a30252`다. [선정·기하·DC-bias 계산 JSON](bench-capacitor-selection.json), [변경 전후 증명](bench-capacitor-metadata-change.json), [실제 BOM](../hardware/pcie_interface_bench/bom.csv)을 함께 확인한다. 원본의 제조사·MPN·최대 높이 필드를 읽어 선정값과 일치함을 검사했다.

## 부품과 사용 레일

TDK 제품 페이지에서 **Production** 상태를 확인했다. 정격은 1µF±10%, 50VDC, X7R±15%, −55…125°C다. 본체는 2.00±0.20 × 1.25±0.20 × 1.25±0.20mm이므로 최대 높이는 **1.45mm**다. 더 얇은 대안의 NRND 상태와 구별해 이 품번을 선택했다. [TDK 정확 품번 사양](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C2012X7R1H105K125AB).

| Ref | 연결 레일 | 외부 공급 가정 | PCB 중심 X/Y mm | 값·품번 |
|---|---|---|---|---|
| C1 | M_3V3 | JP에서 3.35V±1% | 119 / 87 | 1µF 50V X7R, C2012X7R1H105K125AB |
| C2 | M_1V5 | JP에서 1.50V±1% | 135 / 87 | 동일 |
| C3 | C_3V3 | JP에서 3.35V±1% | 151 / 87 | 동일 |
| C4 | C_12V | JP에서 12.0V±1% | 167 / 87 | 동일 |
| C5 | C_AUX | JP에서 3.35V±1% | 183 / 87 | 동일 |

모두 F면 90°다. 위 전압은 [벤치 환경 검토](bench-environment-review.md)의 외부 정전압 공급 조건이며, 최대 전압 계산에서는 부하에 따른 전압 강하를 유리하게 빼지 않았다. MLCC의 50V 정격은 DUT에 더 높은 전압을 인가할 수 있다는 뜻이 아니다. PSU의 overshoot·케이블·접점·부하 과도는 별도로 측정해야 한다.

## DC 바이어스와 실효 용량

정확 품번의 공식 특성표를 열어 그래프를 시각 확인하고, PDF의 DC-bias vector polyline을 추출했다. 이 특성표 날짜는 **2016-01-03**이다. 현재 제품 사양은 2026-09-05에 확인했지만, 특성표를 최신 생산 lot의 보증 자료로 표시하지 않는다. 제조사도 characteristic graph를 참고 자료로 분류한다. [TDK 특성표 원본](https://product.tdk.cn/system/files/dam/doc/product/capacitor/ceramic/mlcc/charasheet/c2012x7r1h105k125ab.pdf).

그래프 좌표·축 범위·보간 결과·원본 SHA256은 JSON에 저장했다. 다음 값은 그래프 판독으로 얻은 **참고 계산**이다. 소수점 표시는 재현 목적이며 측정 정확도를 뜻하지 않는다.

| 적용 | 최고 공급 전압에서 곡선상 잔존 비율 | 스크리닝 전압·보수적 bias 계수 | 공차·온도까지 곱한 스크리닝 용량 |
|---|---:|---|---:|
| C1/C3/C5 | 3.3835V에서 약98% | 4V, 0.97 | 0.74205µF |
| C2 | 1.515V에서 약99.6% | 2V, 0.99 | 0.75735µF |
| **C4** | **12.12V에서 약82%** | **15V, 0.70** | **0.53550µF** |

계산식은 `1µF × bias 계수 × 0.90(−10% 공차) × 0.85(X7R −15%)`다. 15V는 C4 선정의 여유를 보는 비교점이며 실제 12V 레일의 허용 전압이 아니다. 15V 곡선 자체는 약75% 잔존하므로 70%를 사용했고, 다른 두 비교점도 그래프보다 작은 계수를 사용했다.

**이 곱셈 결과는 보증 최소 용량이 아니다.** DC와 온도 특성이 독립적으로 곱해진다는 보증, 동시 DC+온도 조건의 생산 편차, aging, AC 진폭, 장착 스트레스를 모두 포함하는 하한은 확보하지 않았다. 특성표의 온도·DC 결합 참고 곡선 역시 전체 동작 조건에 대한 보증을 제공하지 않는다. 따라서 JSON의 `guaranteed_minimum_capacitance_uF`는 `null`로 남겼다.

C1–C5는 외부 정전압 레일의 1µF bypass이며 벤치에 buck/LDO 제어기는 없다. 기존 설계의 요구는 **명목 1µF**이고, 제어기 안정성에 필요한 “실효 최소1µF”라는 요구는 존재하지 않는다. 이 선정은 기존 용량을 유지하면서 C4의 실제 bias 감소를 드러낸 것이다. DUT bulk, 긴 PSU 케이블의 과도, 허용 ripple을 이 다섯 부품만으로 충족한다고 주장하지 않는다. 필요 bulk는 실제 PSU/DUT 과도·inrush·방전 시험으로 정한다.

## 기존 land와 조립 높이

실제 KiCad 풋프린트는 `Capacitor_SMD:C_0805_2012Metric`이며 pad 중심 간격1.90mm, pad 크기1.00×1.45mm, 내부 간격0.90mm다. TDK의 reflow 권장치는 내부 간격0.90–1.20mm, pad 길이0.70–0.90mm, 폭0.90–1.20mm다. 따라서 기존 land는 권장 최대보다 **길이0.10mm·폭0.25mm가 크며, 제조사 권장 land와 정확히 일치하지 않는다.**

본체·단자 치수는 현재 패드와 맞물리고 최대 본체2.20×1.45mm는 기존 courtyard 안에 들어간다. 다만 이 기하 확인만으로 납땜 공정을 승인하지 않는다. 기존 구리·paste를 보존하므로 조립 시 stencil 두께/솔더량, fillet, tombstone, 보드 굽힘·열사이클에 대한 확인을 조건으로 남긴다. 제조사는 과도한 솔더가 칩에 전달하는 응력을 늘릴 수 있음을 설명한다. [TDK 납품 사양 GC11010029, 2026-08, PDF17–19쪽](https://product.tdk.cn/system/files/dam/doc/product/capacitor/ceramic/mlcc/specification/mlccspec_commercial_general_midvoltage_en.pdf).

최대 높이1.45mm는 **벤치 carrier F면 부품**에 적용된다. Mini Card B면1.35mm 제한을 이 carrier에 적용하지 않는다. 장착 Mini Card의 X영역은67–97mm이고, 가장 가까운 C1의 최대 본체 왼쪽은118.275mm로 **수평21.275mm** 떨어진다. 다섯 부품 모두 카드 밑에 들어가지 않는다. [M1 기구](bench-mechanical-design.md)는 상부 덮개가 없는 검토안이며 개별 DUT를 포함한 전체 공차·충돌 검사는 별도다. 일반 0805 stock STEP은 이 정확 MPN의 최대 높이 공차 모델이 아니므로 수치 검토에는 `HeightMax_mm=1.45`를 사용한다. CEM DUT의 개별 돌출물·케이블은 장착 시 확인한다.

X7R의125°C 정격은 벤치·Pi5·DUT를125°C에서 운전할 수 있다는 뜻이 아니다. 부품 온도는 주변 온도와 자체 발열을 포함하며, 보드 운영 조건은 [벤치 환경 검토](bench-environment-review.md)가 제한한다. 높은 주파수 ripple이 있는 실제 조합은 MLCC 자체 발열도 측정한다.

## 적용과 확인

[메타데이터 도구](../scripts/bench_capacitor_metadata.py)는 기본 실행 시 `build/bench-capacitor-metadata`에 검토용 원본을 복사한다. 실제 적용에는 `--apply --expected-pcb-sha256 <현재 SHA>`를 요구한다. 각 C1–C5의 허용 필드만 바꾼 뒤 **모든 비메타데이터 CAD token의 동일성**을 확인한다. 이 검사는 패드·net·track·via·zone fill·배치·실크·외곽·모델을 모두 포함한다. 미래 bootstrap 및 B1 회로도 generator의 저장 과정에도 같은 제한된 hook을 넣었다.

원본 적용 후53부품·327pad·2019track·107via를 유지했다. KiCad9.0.7에서 새 PCB SHA 기준 **ERC0 / 모든 심각도 DRC0 / 미연결0 / 회로도 대조0**을 확인했다. stamp는 변경된 회로도·PCB·BOM·connectivity의 네 항목만 갱신했다. 기존 routing의 길이·IR·plane mesh 수치는 비메타데이터 token 동일 증명으로 승계했으며 재계산한 것으로 표시하지 않았다. [배선 보고서 `metadata_revision`](../hardware/pcie_interface_bench/routing-report.json)에 전후 SHA·기존 보고서 SHA·새 native 검사를 기록했다.

읽기 전용 재확인은 KiCad Python으로 `scripts/check_bench_capacitors.py`를 실행한다. geometry와 native MPN 일치 여부, 참고 bias 계산을 JSON으로 다시 기록한다. CAM·3D·기구 산출물은 최종 PCB SHA에 맞춰 별도로 다시 생성해야 한다.
