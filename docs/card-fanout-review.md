# A3 로컬 fanout 검토 기록

2026-09-05의 **고정 배치 후보 검토**다. 최종 배치·전체 배선의 완료 판정이 아니다. 원본과 PCIe/USB 고정 배선을 보존한 별도 후보에서 연결 가능성을 확인했으며, 이후 커패시터 재배치와 전원 스위칭 노드 변경은 새 입력으로 재검사한다.

## 수정한 범위

`scripts/route_card_support.py`는 U1의 패드 탈출 배선에만 0.125mm 폭을 사용하고 패드–비아 경로를 3.2mm 이하로 제한한다. 기존 동일 net 비아, 한 번 꺾인 경로, BGA 패드 사이 통로, 제한된 offset의 filled/capped via-in-pad 순으로 탐색한다. 뒤에 생성된 비아를 이용할 수 있도록 실패한 U1 패드를 재시도한다. 다른 부품의 GND 폭은 기존 0.15mm, 공급선 탈출 폭은 0.18mm다.

U1의 0.8mm pitch와 지름 0.4mm land 사이에는 0.4mm가 남는다. 후보 탐색의 copper clearance 0.128mm를 양쪽에 적용하면 들어갈 수 있는 폭은 0.144mm다. 기존 0.15/0.18mm 탈출선이 일부 내부 패드를 통과하지 못한 원인이었다. 0.125mm 배선도 제조 공차와 전압강하 검토를 생략하는 근거가 되지 않는다.

`classify_failed()`는 패드에서 native same-net track graph를 따라 비아까지 도달하는지를 검사한다. 한 패드의 경로가 이웃 패드를 함께 연결했을 때 이를 실패로 중복 보고하지 않는다. 이 분류는 연결 관찰이며 plane의 전압강하나 고주파 귀환 품질을 보증하지 않는다.

## 보존 검사와 후보 결과

입력 `build/card-routing/prerouted.kicad_pcb` SHA-256은 `3a080a29229cf91a9c715fdbf86f268bed43222578a52b4835a7225dea2e40e6`이다. 아래 수치는 이 과거 입력에 대한 기록이다. 원래 604개 track과 241개 via의 net·레이어·폭·drill·좌표 전체를 정확히 보존하고 전체 pad 좌표와 net도 비교했다.

| 별도 후보 | Track / via | 미연결 | 검사 결과 |
|---|---:|---:|---|
| 입력 | 604 / 241 | 394 | all-severity DRC 0 |
| `build/card-fanout/u1-repair.kicad_pcb` | 645 / 244 | 364 | 기존에 고립된 U1 30개 모두 연결, all-severity DRC 0 |
| `build/card-fanout/ground-repair.kicad_pcb` | 649 / 246 | 361 | USB 관련 접지 3개 추가, all-severity DRC 0, Kelvin 4/4 통과 |
| `build/card-fanout/local-supplies.kicad_pcb` | 702 / 301 | 346 | 아래 12개 공급망에 69개 local 연결 추가, 미해결 패드 20개. Copper/clearance 오류 0, **via_dangling 경고 48개**, Kelvin 4/4 통과 |

마지막 후보는 전용 plane이 없는 공급망의 비아 사이 배선을 아직 하지 않았으므로 한 레이어에만 연결된 비아 경고가 남는다. 이를 DRC 0 또는 전원 배선 완료로 표기하지 않는다. 최종 일반 배선 뒤 경고와 미연결이 없어지는지 다시 검사한다. 전체 기록은 `build/card-fanout/audit-summary.json`, 후보별 JSON 및 native DRC JSON에 있다.

## USB 접지

| 패드 | B.Cu 경로 길이 | GND via 중심 | 제조 조건 |
|---|---:|---|---|
| D4.3 | 0.385mm | (114.25, 78.55) | 두 D4 GND land와 annulus가 겹치는 filled/copper-capped under-package via |
| D4.8 | 0.385mm | 같은 via | 같은 조건 |
| C108.2 | 1.6768mm | (113.8, 79.61) | 0.4/0.2mm 일반 off-pad via |

D4 중앙 비아의 drill edge와 두 GND land 사이 명목 간격은 각각 약 10µm에 불과하다. 따라서 일반 개방 비아로 제작하지 않고 fill/cap 대상으로 기록한다. 외부 net copper까지의 실제 hole clearance는 약 0.2669mm로 0.25mm 규칙을 만족한다. C108의 패드 중심 아래에는 다른 내부 구리가 있어서 가까운 빈 위치로 귀환시켰다. 독립적인 copper graph와 filled-plane 검사에서도 세 경로가 GND plane에 닿는 비아까지 연결됨을 확인했다(`build/card-environment-ground-repair.json`). 전기적 연결만으로 ESD 내성 시험이나 귀환 인덕턴스 규격 통과를 주장하지 않는다.

## 공급망 분리

기존 9개 `POWER` net 외에 다음 12개는 실제 공급선이다. `LOCAL_SUPPLY` 폭과 IC/BGA의 짧은 탈출 구간을 분리해서 관리한다. Helper는 다음 net의 pad-to-via 연결을 추가하지만 별도 plane은 만들지 않는다.

- FPGA analog: `AUX_2V5`, `SERDES_1V1`, `RX_1V1`, `TX_1V1`, `SERDES_2V5`
- USB: `USB_AUX3V3`, `USB_BRIDGE_5V`, `USB_FT3V3`, `USB_VPHY3V3`, `USB_VPLL3V3`, `USB_FT_VCCA1V8`, `USB_FT_CORE1V8`

`SENSE_*`, `USB_VBUS_DET`, PERST/JTAG의 1.8V logic net은 공급선 목록에 넣지 않는다. 일반 디지털 신호에 0.125mm를 적용해도 공급선까지 같은 폭으로 장거리 배선하는 근거가 되지 않는다. Freerouting의 전역 neck fallback 또한 길이·전류 검사 없이 공급선 폭을 줄이는 용도로 사용하지 않는다.

## 전원 경로의 남은 문제

계산 입력은 구리 저항률 20°C에서 1.724×10⁻⁸Ωm, 온도계수 0.00393/K, 도체 온도 85°C다. 이 입력은 설계 계산 가정이며 공급업체의 완성 구리 두께 보증을 대체하지 않는다. 0.125×0.035mm 구리의 저항은 약 4.947mΩ/mm다. 추가 screening은 폭 5% 감소·구리 30µm를 적용했다. **Ball별 균등 전류 분배를 가정하지 않고** 해당 branch에 CORE 전체 0.9A가 흐른다고 계산했다.

| CORE ball | 후보 neck 길이 | 명목 저항 | 0.9A 전압강하 | 두께·폭 screening 전압강하 |
|---|---:|---:|---:|---:|
| M13 | 1.3657mm | 6.756mΩ | 6.081mV | 7.467mV |
| N8 | 1.6120mm | 7.975mΩ | 7.177mV | 8.814mV |
| N9 | 1.9745mm | 9.768mΩ | 8.791mV | 10.797mV |
| N10 | 1.5711mm | 7.773mΩ | 6.995mV | 8.591mV |

[전원 설계](card-power-design.md)의 CORE DC 최소 1.117806V에서 ripple peak 4mV와 supervisor 최대 rising threshold 1.109264V를 빼면 배선 전 여유는 **4.542mV**다. 위 네 경로는 neck만으로 이 여유를 초과하므로 통과 판정을 내릴 수 없다. 0.8mm neck도 명목 3.562mV, screening 4.374mV이므로 via·plane·GND 전압강하를 포함하면 여유가 충분하다고 단정할 수 없다. 가능한 직접 VIP와 전체 경로의 저항을 다시 평가한다.

IO 최장 보강 경로 P9는 1.6647mm다. 전체 IO 0.1A가 그 branch를 통과하면 명목 약 0.824mV이며, 이 역시 배선 전 rising 여유 약 1.460mV에서 via와 귀환 경로를 추가로 빼야 한다. GND의 최대 약 2.966mm, 0.125mm lead도 DC 연결 확보와 RF 저임피던스 보장은 별개다.

### 최소 배치 변경 후보

- N8/N9의 직접 VIP를 동시에 막는 것은 B면 C74.1(IO_1V8, pad (113.55,102.30), 부품 중심 (113.55,102.78), −90°)이다. 해당 ball 주변의 비아 공간을 먼저 예약한 뒤 decap 배치를 다시 계산한다. 현재 모든 이웃 courtyard를 고정한 ±3mm/0.1mm 격자 탐색에서는 C74 하나만 옮길 합법 위치를 찾지 못했으므로 확인되지 않은 좌표를 제시하지 않는다.
- N10 직접 비아는 C45.2와 C80.2의 GND land 및 해당 귀환 배선이 막는다.
- M13은 C66 및 그 GND 배선이 막는다. C66의 `(117.62,102.15,270°,B)`는 현재 이웃 courtyard와 0.04mm 간격을 유지하고 담당 M15 ball–signal terminal 거리 약 1.087mm인 재배치 제안이다. 실제 이동은 하지 않았으며 실크·새 배선·최종 DRC 검증이 필요하다.

상세 장애물은 `build/card-fanout/core-blockers.json`, 재배치 탐색은 `build/card-fanout/cap-proposals.json`에 기록했다. 이 후보 보고서는 제조 release 문서가 아니다.

## 후속 고정 배치의 정확 via 검사

`scripts/route_card_u1_escape.py`는 별도 입력 후보에 U1 탈출선만 추가한다. 다른 footprint/pad, 기존 구리, PCIe/USB, net-tie와 Kelvin 연결은 이동하거나 삭제하지 않는다. 새 via의 copper와 drill을 따로 검사한다. 예를 들어 서로 다른 net의 0.4/0.2mm via 사이에는 hole-to-copper 0.25mm 조건으로 최소 중심 거리 0.55mm가 필요하며 이 helper는 0.555mm를 적용한다. Track-to-hole 용도로 이미 팽창한 장애물을 새 via 검사에 다시 사용하는 이중 팽창은 피한다.

분압·CT와 접지 junction 수정까지 포함된 입력 SHA `25da465e06367348a1f3dfb424dd1acbc71f9a46e3c693a10015145a836c36f1`의 별도 후보에서 아래 결과를 얻었다. 원본 구리와 전체 pad는 정확히 보존했다.

| U1 ball | Rail | 추가 경로 | 85°C 명목 neck 저항에 전체 rail 전류를 적용한 강하 |
|---|---|---:|---:|
| K6 | GND | 0.2500mm, 새 via | GND 전체 전류 분포 별도 |
| H13 | CORE_1V1 | 0.3905mm, 새 via | 0.9A에서 1.739mV |
| J13 | CORE_1V1 | 0.4610mm, 새 via | 0.9A에서 2.052mV |
| L6 | IO_1V8 | 0.6519mm, 새 via | 0.1A에서 0.323mV |
| L7 | IO_1V8 | 0.9925mm, 공유 via까지 다중 bend | 0.1A에서 0.491mV |
| M6 | IO_1V8 | L6의 새 via annulus가 기존 M6 land에도 접촉 | 추가 track 없음; pad/via 저항 별도 |
| T7 | TX_1V1 | 4.5191mm, 공유 via까지 우회 | 0.06A에서 1.341mV |

새 via 4개 모두 SMT land와 annulus가 겹쳐 filled/copper-capped 대상으로 기록했다. T7은 원래 3.2mm local 한도를 넘는 **별도 우회 후보**다. 위 강하는 0.125×0.035mm 구리의 neck만 계산한 값이며 barrel/plane/GND/접점과 공차·과도응답을 포함하지 않는다. 특히 CORE의 남은 전체 전압 여유 확인을 대체하지 않는다.

이 후보의 실제 native graph에서 대상 11개 중 7개가 동일 net via에 도달한다. H7(IO), P6(AUX), T8(RX), T10(TX)는 해결되지 않았다. 직접 via를 막는 B면 부품은 각각 C41.2, C55.1/2, C68.2, C69.2다. 기존 구리를 고정한 2mm 새 via 후보와 6.4mm까지의 다중 bend 탐색에서는 합법 경로를 찾지 못했다. 탐색 실패를 기하학적 불가능성의 증명으로 해석하지 않는다. 공급 fanout 순서 또는 필요한 비아 공간의 선예약을 별도로 검토한다.

`build/card-u1-escape/candidate-current.kicad_pcb`의 native 결과는 **copper/clearance 오류 0, via_dangling 경고 42개, 미연결 343개**다. 전원 Kelvin 4개, load pickup 8개, SENSE/CT 16개 검사도 통과했다. 경고·미연결이 남아 있으므로 전체 DRC 0이나 배선 완료로 표기하지 않는다.

Native graph 구현은 UUID에 `m_Uuid.AsString()`을 사용한다. 또 `GetConnectedTracks()`는 실제 via도 Python `PCB_TRACK` wrapper로 반환하므로 `Type()==pcbnew.PCB_VIA_T`로 판별하고 필요하면 `Cast_to_PCB_VIA()`로 변환한다. Python `isinstance(..., PCB_VIA)`만 쓰면 연결을 잘못 누락할 수 있다.
