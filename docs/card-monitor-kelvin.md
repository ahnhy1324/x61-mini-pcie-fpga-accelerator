# A3 부하 지점 전압 감지

일반 전원 net에 Rtop을 연결하면 autorouter가 감시기를 임의의 공급 비아나 plane에 붙일 수 있다. 이를 막기 위해 전원과 감지선을 별도 net으로 나누고 **지정 부하 land에서만 구리 net-tie로 연결**한다. KiCad는 net-tie의 각 net을 별도 pad에 배정하고, 지정 pad group의 의도적인 구리 접속만 허용한다. 따라서 다른 곳에서 전원에 붙는 감지선은 정상 연결이 아니라 DRC 대상이 된다. [KiCad 9 공식 net-tie 설명](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#creating-net-ties).

## 현행 저상형 A3의 감지점

현행 PCB에서는 구리 넷타이 **7개**와 CORE 전용 분기 **1개**를 쓴다. NT8은 C11에서 TP7 근처의 상면 보호 입력 분기로 옮겨졌고, CORE는 C71.1 쪽의 관통 비아를 통해 R102.1에 이어진다. U20과 U43의 현재 핀 연결, 문턱, 보드 좌표는 현행 검토 문서에 기록했다. [현행 감지점과 저전압 문턱](a3-power-monitor-review.md) · [현행 PCB 연결 검증](data/a3-low-profile-power-probes.json)

## 초기판의 8개 연결점

| Tie | 전원 rail | 실제 pickup | 감시 입력 |
|---|---|---|---|
| NT1 | IO_1V8 | U1.P9 | KELVIN_IO_1V8 → R100.1 → SENSE_IO_1V8 → U20.10 |
| NT2 | CORE_1V1 | U1.N9 | KELVIN_CORE_1V1 → R102.1 → SENSE_CORE_1V1 → U20.9 |
| NT3 | SERDES_1V1 | U1.U6 | KELVIN_SERDES_1V1 → R104.1 → SENSE_SERDES_1V1 → U20.8 |
| NT4 | AUX_2V5 | U1.P15 | KELVIN_AUX_2V5 → R106.1 → SENSE_AUX_2V5 → U20.7 |
| NT5 | RX_1V1 | U1.T8 | KELVIN_RX_1V1 → R108.1 → SENSE_RX_1V1 → U21.10 |
| NT6 | TX_1V1 | U1.T10 | KELVIN_TX_1V1 → R110.1 → SENSE_TX_1V1 → U21.9 |
| NT7 | SERDES_2V5 | U1.V11 | KELVIN_SERDES_2V5 → R112.1 → SENSE_SERDES_2V5 → U21.8 |
| NT8 | VIN_PROTECTED | CORE buck 입력 커패시터 C11.1 | KELVIN_VIN_PROTECTED → R114.1 → SENSE_VIN_PROTECTED → U21.7 |

NT1/NT2는 기존에 긴 탈출 경로가 관찰된 부하 지점을 선택했다. analog rail은 bead 뒤의 실제 FPGA pad를 선택했다. NT8은 FPGA 자체의 공급 ball이 아니라 부하가 큰 CORE buck의 입력 지점을 감시한다. 이 선택이 다른 모든 동일 rail ball의 최저 전압 지점임을 보장하지는 않는다. 최종 공급 배선의 IR 분포는 별도로 확인한다.

## 물리 구조와 검증

`scripts/route_card_monitor_sense.py`의 footprint는 **pad 지름 0.15mm, pitch 0.5mm, 연결 구리 폭 0.125mm**다. 일반 KiCad `NetTie-2_SMD_Pad0.5mm`의 연결 방식에서 크기를 줄인 전용 패턴이며, stock footprint 그대로가 아니다. Pad 1은 선택한 부하 land 안에 있고 pad 2는 해당 land 밖의 감지선 출발점이다. F.Cu만 사용하고 mask/paste opening, 실장 부품, 3D body, 실장 높이를 추가하지 않는다. BOM과 position 파일에서 제외한다.

기존 source의 별도 후보에서 NT 8개 추가와 Rtop.1 net 8개 변경만 적용했다. 기존 부품은 이동하지 않았다. **NT 배치 → 기존 PCIe → USB → 고정 전원 배선** 순서의 `build/card-monitor-sense/ordered-candidate.kicad_pcb`는 native all-severity DRC 0이다. 이는 감지선의 장거리 배선까지 끝난 결과가 아니다. 최종 배치와 전체 배선에서는 다시 검사한다.

NT1~4는 KiCad 135°, NT5~7은 45° 방향을 검증했다. NT8은 C11.1의 오른쪽 land 경계에서 0.08mm 안쪽을 anchor로 하고 315°로 나간다. 검증 당시 anchor는 (116.495,80.225), pad 2는 (116.848553,80.578553)이다. C11 아래쪽 launch는 실제 SW_U3 배선과 충돌했으므로 사용하지 않는다.

## 생성·배선·검사 연결

- `add_to_design(c)`: 기존 Rtop.1 8개 leaf만 KELVIN net으로 바꾸고 `power_kelvin` 회로 페이지와 NT1~8을 추가한다. 기존 Rtop.2, Rbottom, SENSE, FPGA 전원 net은 유지한다.
- `prepare(board)`: 최종 부품 배치가 끝난 in-memory PCB의 NT를 지정 부하 land에 놓는다. 일반 부품 packer는 이 구리 패턴을 별도로 취급한다. 기존 Rtop/NT net이 회로와 일치하지 않으면 중단한다.
- `plan(board)`: 실제 pad와 net을 읽어 geometry 후보를 반환하며 PCB를 저장하지 않는다.
- `audit(board)`: 각 KELVIN net에 NT.pad2와 Rtop.pad1 **두 pad만** 있는지, NT.pad1이 지정 부하 land와 접촉하는지, KELVIN plane이 없는지 검사한다. 실제 배선 연속성·bridge geometry·외부 short는 native DRC와 전체 schematic/PCB parity를 함께 확인한다.

읽기 전용 계획 생성 예:

```powershell
& 'C:/Program Files/KiCad/9.0/bin/python.exe' scripts/route_card_monitor_sense.py --input hardware/x61_accel/x61_accel.kicad_pcb --output build/card-monitor-sense/plan.json
```

KELVIN net은 공급선 폭 자동 분류에서 제외하고 가는 독립 감지선으로 다룬다. 감지선에 FPGA 부하를 연결하지 않는다. 공급 fanout은 NT.pad1을 불필요하게 추가 fanout하지 않도록 제외하거나 기존 부하 연결을 재사용해야 한다. Native net-tie copper polygon도 실제 장애물에 포함해야 하므로 pad만 보는 자체 배선 검사로 최종 안전을 판정하지 않는다.

## 작은 전압 여유와 GND 한계

CORE의 worst rising 여유 약 4.542mV는 전원 interconnect와 GND 오차를 빼기 전 값이다. Kelvin 배선은 감시 위치가 상류로 바뀌는 문제를 해결하며, 실제 CORE 공급 배선의 전압강하를 보상하는 회로는 아니다. Rtop/Rbottom 전류만 흐르는 감지선의 저항 오차와 0.9A 부하 공급선의 저항 오차를 구분한다. 긴 CORE 탈출 배선의 문제와 개선 후보는 [fanout 검토](card-fanout-review.md)에 있다.

TPS386000의 SENSE는 자체 GND를 기준으로 하는 단일 종단 입력이다. 현재 Rbottom과 U20/U21 GND는 공통 board GND에 연결되므로 **FPGA GND와 감시기 GND 사이 전위차**가 감지 오차에 포함된다. 이 설계는 원격 GND를 따로 되돌리는 차동 감지가 아니다. 최종 GND plane과 via의 저항·전류 분포로 허용 오차를 확인해야 하며, 한 rail의 한 지점 감지만으로 모든 FPGA ball을 보증하지 않는다. [TPS386000 공식 제품·데이터시트](https://www.ti.com/product/TPS386000), [TI 평가보드와 layout 지침](https://www.ti.com/lit/ug/slvu341/slvu341.pdf).

후보 보고서와 검사는 `build/card-monitor-sense/`에 저장한다. 이 문서의 DRC 0은 명시된 후보에 한하며 최종 제조 release 판정이 아니다.

## SENSE와 CT의 로컬 배선

`scripts/route_card_local_sense.py`는 분압기 8개와 감시기의 SENSE 입력, CT 커패시터 8개만 배선한다. KELVIN 입력, 전원, GND, reset 출력은 이 helper가 배선하지 않는다. Rtop.2–Rbottom.1 사이 0.98mm를 연결하고 그 중간 접점으로 IC 입력을 가져온다. 분압기에서 가장 바깥에 있는 채널부터 예약하여 안쪽 채널의 경로에 막히지 않게 한다.

307-footprint source SHA-256 `8ec413adcd1a2238f2f830ecb2f4c0da6b9566ba4e9c3749aed8a7811e181d04`의 별도 후보에서 PCIe·USB·고정 전원 배선 뒤에 적용했다. **16개 net, 60개 segment, B.Cu 폭 0.125mm, via 0개**이며 native all-severity DRC 0이다. SENSE net 총길이는 분압기 접속을 포함해 최대 약 4.678mm이고 CT는 최대 약 2.451mm다. 이 길이는 제조사 지정 상한이 아니라 실제 후보의 기하 측정값이다.

`audit(board, report)`는 실제 native 연결 그래프에서 각 SENSE net의 세 pad와 각 CT net의 두 pad가 모두 이어지는지 검사한다. 또 다른 부하 pad가 추가되지 않았는지, B.Cu 밖의 배선이나 via가 없는지 확인한다. 현재 후보는 16개 모두 통과했다. SWIG의 `str(item.m_Uuid)`는 UUID가 아니라 재사용 가능한 proxy 주소이므로 그래프의 식별자로 사용하지 않으며, `item.m_Uuid.AsString()`을 사용한다.

통합 순서는 고정 HS/USB/전원 → `local_sense.prepare(board)` → 일반 공급·GND fanout → 나머지 배선이 적절하다. Local helper는 정확한 copper/hole 간격을 다시 검사하며, 일반 fanout을 먼저 넣어 로컬 통로가 막히면 실패를 보고한다. 최종 배선 이후에도 `audit()`와 native DRC를 다시 실행한다. 후보와 실제 경로는 `build/card-monitor-sense/local-candidate.kicad_pcb`, `local-report.json`, `local-candidate-drc.json`에 있다.
