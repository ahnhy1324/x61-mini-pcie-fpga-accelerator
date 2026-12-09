# A3 온도 센서 전용 전원 검토

현행 A3에서 U42 TMP303C는 보호 입력에 직결된다. 센서의 권장 전원 상한 3.600 V와 Mini Card 3.3 V 입력 상한 3.597 V의 차이는 3 mV다. 이 차이는 커넥터 기준이며, 기동·부하 해제 과도와 계측 불확도를 포함한 센서 전원 여유는 아직 실측하지 않았다. [현행 전원 검토](a3-power-monitor-review.md) · [Mini Card Table 3-7](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=52) · [TMP303 §7.3](https://www.ti.com/lit/ds/symlink/tmp303.pdf#page=4)

[Sheet 16 확대 PDF](../review/a3-direct-monitor/A3-thermal-rail-trial.pdf) · [KiCad 회로도·넷리스트·ERC 시험본 ZIP](../review/a3-direct-monitor/A3-thermal-rail-schematic-trial.zip)

## 회로와 계산

| 확인 항목 | 시험본과 판정 근거 |
|---|---|
| 센서 전원 | U45 TPS74618PQWDRVRQ1 고정 1.8 V로 U42의 VS와 두 HYSTSET 입력, C151, R167을 공급한다. 데이터시트 시험 조건의 출력 공차 ±1.5%를 적용하면 1.773–1.827 V로, U42 상한과 1.773 V의 정적 여유가 생긴다. U45 전원 입력은 1.5–6.0 V, 출력 정확도 시험의 입력 하한은 2.3 V다. |
| U42에서 U44까지 | U42 정상 LOW 최대 0.3654 V, 차단 HIGH 최소 1.4184 V다. U44 상승 문턱 범위는 0.495–0.505 V이고 히스테리시스는 대표값 5 mV다. 정상 LOW는 최저 상승 문턱보다 129.6 mV 낮고, 차단 HIGH는 최고 상승 문턱보다 913.4 mV 높다. 문턱 복귀와 노이즈는 실물에서 따로 검사한다. |
| 센서 전원 저하 | U45.5는 U20.16 및 U44.4와 같은 `INPUT_OK`의 오픈드레인 출력이다. U45 출력 하강 문턱 계산 범위는 1.525–1.699 V이고, 상승 문턱 범위는 1.578–1.754 V다. 유효 U45 입력에서 PG의 LOW 최대 0.300 V와 U4 EN의 LOW 최대 허용치 0.400 V 사이에 100 mV가 남는다. R116의 91 kΩ 풀업은 3.597 V에서 공차 1%를 포함해 약 40 µA를 공급한다. |
| 센서 출력 단선 | R167이 안정된 `THERMAL_1V8`에서 U44 입력을 올려 `INPUT_OK`를 차단한다. R167 전압원을 센서 레일로 옮겨 센서가 꺼졌을 때 비조정 입력으로부터 U42 OUT에 전류를 넣는 경로를 없앴다. U45 입력이 유효한 상태의 출력 저하는 PG가 차단한다. |
| 급격한 입력 하강 | D6의 애노드는 `THERMAL_1V8`, 캐소드는 `VIN_PROTECTED`다. U45 출력 커패시터의 저장 전하가 패스 소자로 역류할 때 우회 경로를 제공한다. PMEG2010AEB의 25°C 순방향 최대 전압은 10 mA에서 190 mV, 100 mA에서 290 mV다. 입력 하드 쇼트와 저온 과도의 순방향 전압은 이 두 점만으로 보장할 수 없다. |
| 바이패스·기동 | C170/C171은 각 4.7 µF X7R를 가정했다. C151 100 nF는 U42 바로 옆에 둔다. C170/C171의 입력 3.597 V·출력 1.8 V에서의 유효 용량, 온도·공차·노화를 부품 곡선으로 확인한다. U42 최초 변환 20–35 ms는 VS 1.4 V 교차부터 센다. U45 EN 시험의 650 µs 기동 상한을 보호 입력 램프에 그대로 적용하지 않는다. |

[TPS746-Q1 §5.3–5.6, §7.1.5·7.1.7](https://www.ti.com/lit/ds/symlink/tps746-q1.pdf) · [TMP303 §7.5·8.3.2](https://www.ti.com/lit/ds/symlink/tmp303.pdf#page=5) · [TPS3898 §7.5](https://www.ti.com/lit/ds/symlink/tps3898.pdf#page=6) · [TPS62825A EN 사양](https://www.ti.com/lit/ds/symlink/tps62825.pdf) · [Nexperia D6 특성](https://assets.nexperia.com/documents/data-sheet/PMEG2010AEB.pdf#page=3) · [Murata C170/C171 특성](https://ds.murata.com/simsurfing/mlcc.html?partnumbers=%5B%22GRM188Z71A475KE15%22%5D)

## KiCad 확인과 PCB 적용 조건

- KiCad 9.0.7의 전체 17장 ERC에서 **위반 0건**. XML을 현행과 핀 단위로 대조했다. 기존 핀의 변경은 U42.1/.5/.6, C151.1, R167.1의 5개이며, 추가 부품 4개의 13개 핀을 확인했다. `THERMAL_FAULT_H`는 U42.3·U44.3·R167.2를 연결한다. `INPUT_OK`는 U20.16·U44.4·U45.5에서 U4.1 및 TP35에 공통으로 이어진다.
- U45 랜드는 TI DRV0006C 도면의 0.65 mm 피치, 0.50 × 0.30 mm 단자, 0.90 × 1.60 mm EP를 적용했다. 스텐실은 EP 면적의 약 68%로 두 창을 사용했다. 3D 외형은 KiCad WSON 2 × 2 mm 모델이며 부품의 도면상 최대 높이는 0.80 mm다. [TI DRV0006C 패키지와 랜드](https://www.ti.com/lit/ds/symlink/tps746-q1.pdf)
- 현행 8층의 두 실제 배치 시험에서 회로도와 PCB 핀의 패리티는 **0건**이었다. FPGA 오른쪽 하면에서는 U43의 CT·기준전압과 JTAG 배선이, USB-C 오른쪽 하면에서는 쉴드 PTH와 신호 비아가 후보 부품과 겹쳤다. 후보 탐색에서 레귤레이터 단독 배치 공간은 있었으나 기존 부품·동박을 유지하면 0603 바이패스 두 개와 D6를 U45 바로 옆에 같이 둘 수 없었다. 두 배치 모두 제작 출력으로 사용하기 전에 주변 저속 회로를 옮겨 다시 배치·배선하고 DRC 및 귀환 경로를 검사해야 한다.
- 현행 A3 제조 검토 ZIP과 전체 회로도 PDF는 검증된 기존 8층 PCB를 가리킨다. 별도 시험본 ZIP에는 시트, 내장 심볼, 랜드, 회로 넷리스트와 ERC를 넣었다. 시험본 PDF는 Sheet 16만 담았다.

## 실물 검증 기준

VIN 최대 입력부터 전원 차단까지 U45 IN·OUT, C151 양단, R167.2, TP35, U4 EN을 공통 시간축에 기록한다. 정상 기동, 50–60°C에서 재인가, 62°C 초과 고온 재인가, U42 OUT 단선, 센서 전원 단락, 저온 입력 급강하를 재현한다. 전원 허가가 먼저 튀는지 확인하고 U45의 `VOUT − VIN` 피크를 0.3 V 절대 최대 조건과 비교한다. U45 입력이 약 0.8 V 아래로 떨어지면 PG의 유지 전압이 보장되지 않으므로 공통 VIN 하강에서는 U20의 차단과 U4 전원·EN을 함께 관찰한다. U45 자체가 열려 입력이 공급되지 않는 고장은 PG만으로 보장할 수 없으므로 별도 고장 주입 항목으로 남긴다. 이 검토는 U42 전원과 입력 허가에 한정되며 카드 전체의 OVLO와 온도 임계값은 각각 별도 항목이다. [현행 A3/B1 실측 절차](a3-b1-bring-up.md) · [온도 문턱과 X61 검증 근거](thermal-environment-design.md)

## LP5912-Q1 회로와 8층 배치 검토

이후에는 역류 차단이 내장된 TI LP5912Q1.8DRVRQ1을 U45 후보로 검토했다. D6 없이 U45와 0402 바이패스 두 개로 구성한다. 이 배치 시험에서 USB-C 실드 슬롯과 커패시터 랜드가 겹쳐 제작 대상에서 제외했다. [Sheet 16 PDF](../review/a3-direct-monitor/A3-LP5912-sheet16.pdf) · [KiCad·STEP·검사 자료 ZIP](../review/a3-direct-monitor/A3-LP5912-rejected-placement.zip) · [하면 3D](../review/a3-direct-monitor/a3-lp5912-placement.png) · [Gerber·드릴 대조](../review/a3-direct-monitor/a3-lp5912-cam.png)

### 전기 검증

| 항목 | LP5912 시험안 |
|---|---|
| 센서 레일 | 고정 1.8 V 출력이다. ±3% 시험 조건에서 계산한 1.746–1.854 V와 U42 권장 상한 3.600 V 사이에 최소 1.746 V의 정적 여유가 있다. U44 입력으로 들어가는 U42 LOW 최대는 0.371 V, HIGH 최소는 1.397 V로 계산된다. U44 상승 문턱 0.495–0.505 V 주변의 기동 및 노이즈 동작은 측정한다. |
| PG와 고장 검출 | U45.3은 U20.16·U44.4와 함께 INPUT_OK를 당기는 오픈드레인이다. 출력 기준 PG 문턱 대표값은 상승 94%, 하강 90%이며 상승 지연 대표값은 140 µs다. 1 mA 시험 조건에서 PG LOW 최대 0.100 V와 U4 EN의 LOW 한계 0.400 V 사이에 0.300 V가 있다. VIN 1.6 V 미만에서는 PG 상태가 정의되지 않으므로 U20과 U4 EN의 공통 입력 하강을 함께 본다. |
| 바이패스 | C170/C171은 Murata GRM155R61A106ME21D, 10 µF, 10 V, X5R다. 제조사 대표 곡선에서 C170은 입력 3.597 V 기준 약 3.4 µF, C171은 1.8 V 기준 약 6 µF다. 작은 AC 진폭에서의 ESR·용량, 온도·공차·노화, C151까지 포함한 기동 시 총 출력 용량을 확인해야 한다. TI 권장 적용 범위는 출력 1–10 µF와 ESR 5–500 mΩ이다. |
| 온도와 시간 | TMP303C는 센서 위치에서 60°C 차단·50°C 복귀로 설정되어 있다. 이 값은 FPGA의 접합온도 정격과 별개다. U42의 20–35 ms 최초 변환은 센서 전원이 1.4 V를 지난 뒤 시작한다. R167은 U42 출력 단선 시 차단 쪽으로 당긴다. 85°C 등 다른 임계값을 결정하려면 X61 슬롯에 장착한 상태에서 센서·FPGA·인접 섀시 온도를 함께 측정한다. |

[LP5912-Q1 §7.5–7.6, §8.3.5, §9.2](https://www.ti.com/lit/ds/symlink/lp5912-q1.pdf?ts=1778588246164#page=5) · [Murata C170/C171의 DC 바이어스 특성](https://xonstorage.z8.web.core.windows.net/pdf/murata_grm155r61a106me21d_apr22_xonlink.pdf#page=1) · [TMP303 §7.5·8.3.2](https://www.ti.com/lit/ds/symlink/tmp303.pdf#page=10)

### 배치 중단 근거

- KiCad 9.0.7에서 전체 17장 ERC와 회로도–PCB 대조는 각각 0건이다. 넷리스트에서 기존 핀 5개가 THERMAL_1V8로 바뀌고 새 부품 3개의 핀 11개가 추가됐다. BOM에서 U45와 C170/C171의 실장 품번을 확인했다.
- 기존 8개 동박층에서 배선했다. 추가 선분은 수평·수직·45°이며, PCIe·REFCLK·USB 차동 구간의 트랙과 비아 187개는 현행과 동일했다. PCIe의 저장 동박 기준 귀환 경로도 대조했다. KiCad DRC에서 미연결 경고 7건과 미연결 쌍 8개가 남는다. 해당 넷은 USB_PWREN_N, USB_FT3V3, INPUT_OK, VIN_PROTECTED, THERMAL_1V8다.
- 15개 Gerber에서 8개 Cu 레이어, U1의 381개 상면 구리 랜드와 마스크 개구, 신규 부품의 하면 구리·마스크·페이스트 좌표를 확인했다. 드릴 기록은 PTH 656개와 NPTH 2개이며 J3의 도금 슬롯 4개를 포함한 658개가 KiCad와 일치했다.
- 독립 Gerber·드릴 겹침 검사에서 J3 슬롯 중심 X 120.40 mm, Y 72.62 mm에 C170.2와 C171.2의 실제 구리가 각각 약 0.010 mm²와 0.124 mm² 들어갔다. 두 랜드와 슬롯은 같은 GND라 기본 전기 간격 검사에 표시되지 않았다. KiCad 9의 물리 드릴 간격 검사도 원형 홀이 대상이다. 슬롯 형상 검사에서 현행 A3는 SMT 랜드 0.15 mm 미만 0건, 이 배치안은 2건이다. 0.15 mm는 배치 검토 기준이며 최종 가공·마스크 여유는 선정 공정으로 확인한다. [KiCad 9 제약 조건](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#custom-design-rules)
- Hirose 공식 J3 STEP으로 부품 모델을 대조했다. J3와 C170·C171 몸체 사이의 가장 가까운 모델 간격은 각각 0.813 mm·0.758 mm였으나 실제 납땜 랜드는 슬롯과 겹쳤다. 몸체 간섭 검사와 Gerber–드릴 검사를 모두 사용해야 하는 사례다.

후속 배치에서는 두 커패시터의 페이스트와 랜드를 슬롯 밖으로 옮긴 다음 센서 전원과 PG를 잇는다. 출력 커패시터를 U42 쪽으로 배치하는 경우 TI의 원격 커패시터 귀환 경로 조건을 적용한다. 현행 제조 검토 ZIP에 들어 있는 A3는 위 검토안과 별개의 8층 기준 보드다.
