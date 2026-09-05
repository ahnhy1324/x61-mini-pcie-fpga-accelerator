# 회로도 재검토와 수정

2026-09-05. 이전 회로도는 부품 핀마다 이름표를 붙이는 방식에 치우쳐 전원·신호 흐름을 검토하기 어려웠다. ERC가 통과했어도 회로 표현과 전기적 설계가 충분하다고 볼 수 없었다. 이번에는 주요 회로를 다시 그리고 전원 순서, REFCLK 실장 기본값과 벤치의 DET_WAKE 검출 회로를 수정했다.

검토용 출력은 [가속카드 A2 회로도 PDF](schematics/x61-accelerator-A2-review.pdf)와 [벤치 B0.1 회로도 PDF](schematics/pcie-interface-bench-B0.1-review.pdf)다. 편집 정본은 각 `hardware` 디렉터리의 KiCad 프로젝트다. 이 PDF는 검토용이며 제조 승인 자료가 아니다.

## 회로를 읽는 방식 수정

- 첫 시트에서 Mini PCIe 커넥터부터 FPGA까지 TX/RX·REFCLK를 연속 배선으로 그리고 AC 커패시터와 기본 DNP 종단 저항을 같은 경로에 표시했다. PERST 레벨 변환도 실제 연결선으로 표현했다.
- 가속카드 전원 시트에서 입력 보호, 세 buck의 입력·인덕터·출력 커패시터·feedback 경로와 기동 순서를 wire로 따라갈 수 있게 했다.
- 구성 시트에서 JTAG→FPGA와 FPGA→플래시의 실제 연결을 연속 배선으로 그렸다. 구성 strap, pull-up과 측정 패드의 이름을 함께 표시했다.
- LED 시트에서 감시 입력→Schmitt 버퍼→open-drain 드라이버→LED 전류 경로를 연결해 PWR/PG/DONE의 의미를 구분했다.
- 벤치에서 각 FFC→DUT의 TX/RX·REFCLK·제어 신호를 읽을 수 있게 그렸다. 전원·검출 회로도 연결선으로 표현하고 미사용 커넥터 핀은 별도 시트로 분리했다.

시트 간 연결과 공통 전원에는 net label을 유지한다. NC도 삭제하지 않았다. 핀 그룹을 나누거나 심볼을 재배치할 때 핀 번호와 실제 연결 집합이 바뀌지 않았는지 넷리스트로 대조했다.

## 전기적으로 바꾼 내용

| 항목 | 이전 문제 | 현재 연결 |
|---|---|---|
| A2 전원 기동 | IO PG가 core와 aux를 함께 enable해 core/VCCA가 먼저 기동하는 순서를 보장하지 못함 | `IO_1V8 → PG_IO → CORE_1V1 → PG_CORE → RAW_2V5 → PG_AUX → U8 → PROGRAM_N` |
| A2 PG 노드 | core/aux PG를 한 노드로 묶어 단계별 enable에 사용할 수 없었음 | U3 PG_CORE와 U5 PG_AUX 분리; R34=100kΩ로 PG_CORE를 IO_1V8에 pull-up |
| A2 REFCLK | 호스트 출력 종단을 고려하지 않고 카드의 49.9Ω shunt를 기본 실장으로 둠 | R1/R2 기본 DNP; C3/C4 100nF AC coupling 유지, EXTREF 내부 bias 활성화·내부 종단 Hi-Z 필요 |
| B0 DET_WAKE | 외부 DUT rail의 2.2kΩ pull-up이라 호스트 검출이 DUT 전원에 의존함 | FFC host 5V에서 R2/R4=3.6kΩ, GND로 R14/R15=6.8kΩ인 1% 분압기 |

A2의 R1/R2는 회로도·PCB의 DNP 속성과 BOM의 실장 상태를 맞췄다. footprint를 남기는 것은 선택 가능한 종단 위치를 확보하기 위해서다. source-terminated PCIe 호스트가 기준이며, 별도 수신단 종단을 요구하는 소스를 연결할 때만 저항 실장과 신호 진폭을 다시 검토한다. [PCI-SIG 설계 지침 slide 17, TI 보관본](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/639/7851.PCIe_5F00_designGuides.pdf), [TI PCIe clock 지침 §4.1](https://www.ti.com/lit/an/snaa386/snaa386.pdf).

EXTREF의 bias/종단 조건은 하드웨어 인터페이스 요구사항이며 FPGA 설정 코드는 이번에 작성하지 않았다. 데이터 lane의 RX 종단과 REFCLK 종단은 다른 설정이다. [ECP5 SERDES 지침](https://www.latticesemi.com/view_document?document_id=50463), [ECP5 전기 연결 권고](https://www.latticesemi.com/view_document?document_id=20815).

전원 수정은 core에서 파생되는 VCCA가 auxiliary에서 파생되는 VCCAUXA보다 먼저 기동하도록 하는 방향이다. 실제 rail은 ferrite와 커패시터를 거치므로 enable 연결만으로 FPGA 볼에서의 모든 기동·종료 조건이 검증된 것은 아니다. [ECP5 데이터시트 §3.5, p52](https://www.latticesemi.com/view_document?document_id=50461).

벤치의 FFC 1/2번은 이제 NC가 아니며 해당 DET_WAKE 분압기의 위쪽만 공급한다. 5.0V 기준 무부하 nominal 검출 전압은 약 3.27V, 분압기의 출력 저항은 약 2.35kΩ다. 규격은 상시 3.3V에서의 2.2kΩ pull-up도 허용하므로 저항값 2.2kΩ 자체가 오류였던 것은 아니다. 이번 수정은 검출을 외부 DUT rail에 의존시키던 전원 조건을 없애기 위한 것이다. host 5V를 Mini 3.3V·1.5V 또는 CEM 3.3V·12V·3.3Vaux에 연결하지 않았다. DUT 동작 전원은 여전히 전류 제한형 외부 PSU에서 공급한다. 두 FFC의 고속 경로도 서로 분리된 상태다. [Raspberry Pi PCIe 커넥터 규격 §2.1.2, p6](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf).

## PG와 brownout의 남은 한계

**현재 PG 사슬은 완전한 FPGA brownout 보호가 아니다.** TPS62822의 falling PG 검출 범위는 목표 전압의 90–94%다. 예를 들어 nominal 1.101V core에서는 약 0.991–1.035V가 되어 ECP5 권장 동작 하한 1.045V보다 낮다. rail이 이미 동작 범위를 벗어나도 PG가 high로 남을 수 있다. [TPS62822 Rev C §6.5 전기 특성](https://www.ti.com/lit/ds/symlink/tps62822.pdf), [ECP5 데이터시트 Table 3.2](https://www.latticesemi.com/view_document?document_id=50461).

따라서 PG LED의 점등은 rail 정밀 검증이나 FPGA 연산 정상의 증거가 아니다. TP4는 PG_IO, TP5와 PG LED는 마지막 PG_AUX를 관찰한다. 중간 PG_CORE는 U3 PG·R34·U5 EN 노드에서 확인한다. 모든 rail의 정밀 저전압 검출, shutdown 방전 순서, 입력 제한 시 동작, ferrite 뒤 전압과 reset 유지 시간은 추가 검토·실측해야 한다.

## 현재 검증 결과

| 검사 | 가속카드 A2 | 벤치 B0.1 |
|---|---|---|
| 회로도 / 부품 / numbered pad | 9장 / 153개 / 772개 | 5장 / 53개 / 327개 |
| ERC 오류 / 경고 | 0 / 0 | 0 / 0 |
| 현재 배치·copper DRC 위반 / 회로도 parity | 0 / 0 | 0 / 0 |
| 미배선 연결 | **456건** | **124건** |
| 배선 | track 9선분, via 3개 | track 0개 |

KiCad가 내보낸 넷리스트와 PCB 패드를 대조했다. 벤치는 수정 후 38개 실제 연결 그룹을 기존 B0 넷리스트와 대조해 DET_WAKE의 명시적 수정 외 연결이 유지되는지 별도 비교했다. 두 호스트 경로의 TX/RX·clock 쌍에는 긴 TP 분기가 없고 각 고속 net은 해당 FFC와 소켓의 두 접점만 갖는다. 이 검사는 실제 링크·전력·SI/PI·제조 동작을 입증하지 않는다.

FPGA 소프트웨어는 이번에 수정·실행하지 않았다. 카드 자체 USB-C 전원·프로그래밍 포트는 [추가 검토안](debug-and-usbc.md) 단계이며 상세 CAD에 아직 구현하지 않았다. 전체 PCB 배선과 실물 검증이 남아 있다.

![A2 전원 회로도 검토](previews/a2-power-schematic.png)

![B0.1 Mini PCIe 경로 회로도 검토](previews/interface-bench-mini-schematic.png)
