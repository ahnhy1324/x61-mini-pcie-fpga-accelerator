# C42/C59 교환 및 C64 회전안 독립 감사

대상 `cap-swap-candidate.kicad_pcb` SHA `cc2fa51815b448a5d5b805e3ad20b951ed5655551f92bca820fa62ba28f69185`를 03 기준 `a7954e39…`와 비교했다. 라이브 CAD/원본 후보는 수정하지 않았다. 재현 코드·상세결과는 `independent-audit.py/.json`, 실제 filled island는 `independent-audit-islands.json`, 새 공식 CLI 검사는 `independent-audit-drc.json`이다.

**공급 쪽 목적은 달성했지만 C42.2와 C59.2의 접지 연결은 이 후보에 없다.** 두 위치는 원래 미배선 GND 지점이며 별도 GND delta가 연결해야 한다. 따라서 세 커패시터의 전체 bypass loop가 모두 완성됐다고 표시하면 안 된다.

| 검사 | 결과 |
|---|---|
| 실제 PCB/netlist parity | 307 footprint / 1,273 pad, 오류0 |
| 구리 보존 | 보고서의 CORE/AUX Kelvin 각1트랙, C42 IO 1트랙, C64 CORE 1트랙만 제거. 그 외 원본 구리 UUID/기하 불변 |
| footprint | C42/C59/C64 명시 좌표·회전만 변경, 나머지304개 전체 토큰 불변. 세 부품의 net/value/footprint/높이 불변 |
| 8 Kelvin | 두 단자·전체 구리 native 연결 및 분기 구조 유지 |
| 감시·전원 경로 | 16 local SENSE/CT, U8 CT, 4 output Kelvin 및 4 기존 CORE 직결 via 유지 |
| CORE supply | L8/C59.1/C64.1 모두 실제1개 filled island와 L2.2 공급점에 연결. 해당 source 그룹37pads |
| IO supply | L6/L7/C42.1 모두 실제1개 filled island와 L1.2 공급점에 연결. 해당 source 그룹75pads |
| native DRC | 오류0/sliver0, via_dangling64개, global미연결346개 |

C42 신호 pad→담당 H7 ball은 약2.408 mm, C59→L8은1.4009 mm, C64→M8은.96 mm이다. 기존5 mm 배치 한도 안이며 이 숫자는 loop inductance나 과도응답 합격을 뜻하지 않는다. C64.2는새 GND 가지를 통해 실제 비아에 도달한다. 미연결 지점은 **C42.2 `(111.04,100.4)` 및 C59.2 `(113.16,99.25)` mm**다.

모든 PCIe/USB clock/DPDM centerline의 실제 GND reference void 기하가 전후 같다. 기존 `FPGA_TX_P` `(109.8,106.8)` 근처0.0156854 mm void가 launch 허용영역 밖으로 검출되는 HS audit 실패도 그대로다. 추가 악화는 없지만 전체 HS pass라고 보고하지 않았다.

## 100 µm Kelvin neck의 DC 영향

기존 프로젝트와 같은 `ρ20=1.724e-8 Ωm`, `α=.00393/K`, 85°C, 두께35 µm로 `R=ρL/(wt)`를 계산했다. 전류는 실제 분압기의 명목 저항과 1.1/2.5 V 명목 전압을 쓴다. 제조 편차·입력 누설·유도 노이즈·GND 전위차의 합격 보증이 아닌 DC screening이다.

| Kelvin net | 100 µm 구간 길이 | 해당 구간 R @85°C | 명목 divider 전류 | 구간 DC 강하 | 동일 길이125 µm 대비 증가 |
|---|---:|---:|---:|---:|---:|
| CORE | 1.510392 mm | 9.340 mΩ | 41.199 µA (16.7k+10k) | .3848 µV | .0770 µV |
| AUX | 2.310266 mm | 14.287 mΩ | 41.322 µA (50.5k+10k) | .5904 µV | .1181 µV |

이 경로는 전원 부하 전류를 공급하는 가지가 아니라 divider까지의 감시선이다. 전체 CORE .9 A를 이 neck에 흘려 전원 강하를 계산하면 회로 역할을 잘못 해석하게 된다. 파형 위상 정합이 목적이 아니며 고임피던스 입력의 노이즈 유입과 실제 GND 기준 오차는 별도 검사 대상이다. 기존 ripple/GND-offset/복귀 예산은 변경하지 않았다.
