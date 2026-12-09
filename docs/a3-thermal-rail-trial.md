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
