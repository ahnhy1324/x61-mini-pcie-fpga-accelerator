# B1.5 PCIe 인터페이스 벤치

B1.5는 Raspberry Pi 5와 별도의 전류 제한형 DC 전원으로 Mini PCIe 카드 또는 일반 PCIe 카드를 시험하는 4층 캐리어다. 일반 PCIe 소켓은 물리 x16, 전기 x1이다. B1.5에서는 일반 PCIe 카드의 3.3 Vaux를 PERST# 조건에 넣을 수 있다. Mini 카드 구성은 B1.4와 같다. [KiCad 프로젝트](../../hardware/b1-aux-monitor/pcie_interface_bench.kicad_pro) · [회로도와 제조 검토](../../review/index.html#b1-aux-monitor) · [KiCad·Gerber·Drill·BOM·CPL·STEP ZIP](../../review/b1-aux-monitor/B1.5-AUX-ENGINEERING.zip)

## 조립과 전원

| 일반 PCIe 카드 | R33 | R34 | R35 | JP2.4 |
| --- | --- | --- | --- | --- |
| AUX 없이 동작하는 카드 | DNP | 10 kΩ | 10 kΩ | 카드 요구사항에 따라 개방 또는 별도 AUX 공급 |
| AUX가 필요한 카드 | 47.5 kΩ 수동 실장 | 10 kΩ | 제거 | 별도의 3.3 Vaux 공급 |

전원을 모두 끈 뒤 R35를 먼저 제거하고 R33을 실장한다. R33과 R35를 동시에 실장하면 주 3.3 V가 AUX 저전압 검출에 영향을 준다. R33은 기본 BOM·CPL·스텐실에서 빠지며 수동 실장표에 들어 있다. Mini A3처럼 3.3 V만 쓰는 카드는 전원을 분리하고 R30을 제거한 후 R32에 10 kΩ을 실장한다. [Mini 카드 구성과 초기 계측](b1-mini-monitor.md#mini-소켓-조립과-운용)

JP2의 1–4번은 GND, 3.3 V, 12 V, 3.3 Vaux 순서다. AUX는 R11 션트 후단에서 C7.1, U2 및 JC1.B10으로 이어지며 U5의 V4에서 같은 레일을 감시한다. U5의 V1은 3.3 V를 읽고, V2와 V3는 12 V 분압점에 연결한다. U5 출력과 Pi의 RST_B, PWR_EN을 U4에서 결합해 JC1 PERST#를 제어한다. [7장 벡터 회로도 중 CEM 감시 시트](../../review/b1-aux-monitor/B1.5-schematic.pdf#page=6) · [CEM 4.0 §2.3](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=28)

AUX 실장 시 문턱은 0.500 × (1 + 47.5/10) = 2.875 V다. 비교기 오차, 감시 입력 누설 ±15 nA, 저항 허용오차와 65 K 온도 변화 및 조립 오차를 반영한 범위는 **2.845–2.905 V**다. CEM Figure 10의 AUX 저전압 검출 구간 2.50–3.00 V 안에 든다. 기본 실장의 V4 분압은 주 3.3 V 기준 0.992–1.008 V를 넘으면 유효하므로 주전원의 별도 V1 감시를 그대로 사용한다. U5의 리셋 해제 지연은 마지막 필수 전압이 정상으로 돌아온 뒤 160–240 ms다. [CEM Figure 10](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=27) · [LTC2962 전기 특성](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc2962-2963-2964.pdf#page=3) · [검증 수치](../data/b1-aux-monitor.json)

## 초도 시험

1. DUT 없이 Pi와 벤치의 GND를 연결하고, 외부 전류 제한 PSU로 벤치 전원을 먼저 안정화한다. 기본 실장에서 AUX를 개방하고 Pi RST_B·PWR_EN이 유효할 때 TP5에서 PERST#가 해제되는지 확인한다.
2. AUX 실장 구성에서 3.3 V 및 12 V를 정상으로 유지한다. JP2.4가 0 V일 때 TP5가 LOW인지 확인한다. AUX를 복구하면서 TP17과 TP5, 가능하면 P1 지그의 JC1.B10 전압을 같은 시간축에서 읽어 문턱과 160–240 ms 해제 시간을 기록한다.
3. 3.3 V·12 V·AUX 각 레일을 한 번에 하나씩 내려 리셋을 확인한다. AUX만 있는 상태에서 슬롯 3.3 V 역급전 여부, AUX를 공급하는 저임피던스 PSU가 꺼졌을 때의 방전 시간, Pi가 미기동 상태일 때 TP5도 확인한다. 정상 DUT는 Gen1 x1에서 시작하고 REFCLK 안정부터 PERST# 해제까지 100 µs 이상 확보되는지 실측한다.
4. CEM의 전원 이상→PERST# 응답 상한은 500 ns이고 U5의 데이터시트 하강 지연 상한은 10% 오버드라이브에서 40 µs다. 이 캐리어의 범위는 수동 전원 인가·저전압 복귀 및 열거 시험이다. 500 ns 적합성 시험에는 별도 고속 리셋 회로와 실측이 필요하다. 핫플러그, D3cold 자동 복귀와 실제 Pi 열거도 아직 검증하지 않았다. [CEM Table 2](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=36) · [P1 접점 전원 지그](b1-cem-power-probe.md) · [A3·B1 초기 검증](../a3-b1-bring-up.md)

## 제조 파일 검증

- KiCad 9.0.7 ERC·DRC·미연결·회로도 대조에서 각각 0건이다. 넷리스트 148개를 B1.4와 비교해 3.3 V, AUX, 12 V 감시점, GND와 새 AUX 분압점만 바뀐 것을 확인했다.
- 새 배선 24개 선분은 상·하면에서 0.18 mm 고정 폭과 0°·45°·90°를 사용한다. 고속 도체 14개의 좌표·폭과 두 내부 GND 기준면의 고속 경로 주변 0.5 mm가 B1.4와 일치한다. 전체 외곽은 동일하며 기존 판 대비 0.30 mm 도금 비아 8개를 추가하고 1개를 제거했다.
- Gerber 11장과 PTH 355개·NPTH 10개를 독립 재임포트했다. U5 랜드 17개와 R33–R35 랜드, R33의 마스크 개구 및 기본 페이스트 생략, IPC-D-356 비아 레코드를 확인했다. 기본 BOM은 60개, SMT 좌표는 56개, 관통홀 좌표는 4개다.
- 기본 및 AUX 실장 구성의 STEP이 OpenCascade 형상 검사를 통과했다. R34와 H6의 Ø6 mm 체결 외형 사이 명목 간격은 2.03 mm다. 기존 부품과의 최소 명목 간격은 기본 실장 1.35 mm, AUX 실장 1.75 mm다. 기판과 체결부 공차는 초도 실물에서 대조한다. [STEP 간격](../data/b1-aux-mechanical.json) · [Gerber·Drill 확대](../../review/b1-aux-monitor/B1.5-CEM-GERBER.png)

## 제작비 계획

JLCPCB Standard PCBA의 B1.4 예산에 기존 품번 10 kΩ 저항 2개와 납땜 4점만 더했다. 단품 $0.10 및 접합점 $0.016을 적용하면 장당 약 $0.27이다. 기본 실장 계획은 **5장 $382–394, 10장 $572–596, 20장 $943–991**이다. R33은 약 $0.10/개와 수동 실장비를 별도로 잡는다. 운임·세금·Pi·PSU·기구물은 별도이며 조립사 견적은 아직 받지 않았다. [B1.4 견적 기준](b1-mini-monitor.md#제작-예산) · [JLCPCB 조립 요율](https://jlcpcb.com/help/article/pcb-assembly-price) · [기본 저항 JLCPCB C95204](https://jlcpcb.com/partdetail/YAGEO-RT0603BRD0710KL/C95204) · [수동 실장 저항 단가](https://www.digikey.com/en/products/detail/yageo/RT0603BRE0747K5L/1073053)
