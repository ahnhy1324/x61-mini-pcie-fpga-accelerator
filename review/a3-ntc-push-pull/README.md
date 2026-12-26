# X61 A3 NTC 파일 선택

**현행 설계는 [A3-NTC-FIRST-ARTICLE-RFQ.zip](A3-NTC-FIRST-ARTICLE-RFQ.zip) 하나다.** 8층 견적 및 공정 검토용이다. 압축을 푼 뒤 KiCad 9에서 `Hardware/Card/x61_accel.kicad_pro`를 연다. 시제품 발주 전 일반 비아의 링, 실적층과 공구 보정, X61 간섭을 확인한다.

[통합 검토](../index.html#a3-ntc-window) · [층별 잔여 링과 위치 검색](A3-NTC-vias.html) · [현행 18장 회로도](A3-NTC-schematics.pdf) · [공정별 검사 수치](../../docs/manufacturing/a3-ntc-ring-margin.md)

| 용도 | 파일과 사용 범위 |
|---|---|
| 기본 조립과 소량 조립 | [초도 견적 ZIP](A3-NTC-FIRST-ARTICLE-RFQ.zip)의 `Hardware/Card/`와 `Small-Lot/Hardware/Card/`가 같은 기판의 실장 옵션이다. `CAM/`의 동박·드릴·충전표·검사 파일을 한 세트로 사용한다. |
| 같은 패널 단면 검사 | [C2 쿠폰](A3-NTC-C2-via-coupon.zip)은 견적 ZIP 안의 쿠폰과 같다. U11.44 및 U1.M13의 제한층을 복제한다. |
| 온도 기준 비교 | [R173 교체](A3-NTC-R173-71K5-REWORK.zip)는 실측한 열 여유가 있을 때만 적용한다. 기판은 같다. |
| PCIe 열거 타이밍 시험 | [330 pF](A3-NTC-330PF-TIMING-TRIAL.zip)는 같은 동박에서 기동 지연을 비교하는 별도 실장 시험이다. |
| FTDI 필터 시험 | [C172·C173 옵션](A3-NTC-FTDI-BYPASS-ENGINEERING.zip)은 비아 1개와 추가 패드가 있는 별도 시험 PCB다. 해당 ZIP의 출력만 사용한다. |

## 이전 시험 자료

`THERMAL-SCHEMATIC-TRIAL`, `U45-PLACEMENT-TRIAL`, `CIRCUIT-LAYOUT-TRIAL`, `LOCAL-DFM-ENGINEERING`은 설계 변경 경위와 재현을 위해 보존한 기록이다. 현행 견적판의 부품·홀 위치·충전표와 다를 수 있다. 제작 입력에서는 제외한다. 변경 전후 비교 그림도 해당 단계의 기록이다. 현행 제조 형상은 [17개 레이어](layers/)와 [상면](A3-NTC-top-CAD-CAM.png)·[하면](A3-NTC-bottom-CAD-CAM.png)에서 확인한다.
