# X61 CN10 수동 계측 카드 M1.2

M1.2는 X61 WWAN 슬롯에 꽂아 전원 접점과 리셋을 **무부하 상태에서** 확인하는 Full-Mini PCB다. A3의 J1은 3.3 V 접점 다섯 개를 내부에서 연결한다. M1은 접점마다 계측 패드를 따로 두어 X61의 보드 옵션을 확인할 수 있다. M1에는 실장 부품, 외부 전원 입력, 개별 접점 사이의 전원 연결이 없다. [KiCad 프로젝트](../../hardware/x61_cn10_probe/cn10_probe_card.kicad_pro) · [벡터 회로도](../../review/x61-cn10-m1/M1-schematic.pdf) · [제조·드릴·STEP·검증 ZIP](../../review/x61-cn10-m1/X61-CN10-M1-ENGINEERING.zip)

![M1 상면 3D](../../review/x61-cn10-m1/M1-top.png)

**E.1 기동 확인**  48번 1.5 V를 TP14에서 측정한다. E.1과 D.2의 J1 차이는 48번 한 곳이다. 가속카드 장착 후에는 ZIP의 P2E-start.md, Checks/P2E-start.csv와 measure_p2e_start.py를 사용한다. [E.1 장착·기동 절차](a3-p2e-start.md)

**대조 카드 P2D D.2**  ZIP의 P2D-CN10.md는 가속카드 장착 단계의 절차다. Checks/Contacts.csv는 M1.2 무부하 기록, P2D-events.csv와 P2D-trace.csv는 D.2 부하 기록이다. U7.5는 D.2의 리셋 출력이다. 전원은 U7.1과 U7.2 사이에서 읽는다.

## 핀과 계측 대상

PCB의 `Pnn`은 X61 소켓 CN10의 핀 번호다. GND 패드 네 곳은 모두 GND 넷으로 연결된다.

| M1 패드 | CN10 핀 | 실크 | X61 공개 도면의 연결 |
| --- | --- | --- | --- |
| TP1 | 2 | P02 3V3 | Q75 뒤의 VCC3WAN |
| TP2 | 7 | P07 CLKREQ# | R855를 거친 CLKREQ_ROBSON. 고임피던스 계측 |
| TP3 | 6 | P06 1V5 | VCC1R5B 비교용. M1.2에서 28·48번과 분리 |
| TP4 | 22 | P22 PERST# | -PLTRST_NEAR |
| TP5 | 24 | P24 3V3 | Q75 뒤의 VCC3WAN |
| TP6 | 39 | P39 | Akita 옵션 VCC3WAN |
| TP7 | 41 | P41 | Akita 옵션 VCC3WAN |
| TP8 | 52 | P52 3V3 | Q75 뒤의 VCC3WAN |
| TP9, TP10, TP11, TP16 | 4·9·15·18·21·26·27·29·34·35·40·50 | GND | Akita 옵션에 의존하지 않는 GND 접점 |
| TP12 | 37 | P37 | Akita 옵션 GND |
| TP13 | 43 | P43 | Akita 옵션 GND |
| TP14 | 48 | P48 1V5 | E.1의 D6.2가 실제로 쓰는 VCC1R5B 접점 |
| TP15 | 28 | P28 1V5 | VCC1R5B 독립 비교용 |

M1.2는 P37·P39·P41·P43을 왼쪽부터 3.20 mm 간격으로 분리했다. P37과 P43은 계측 카드의 GND에 연결되지 않는다. TP2·TP4·TP8의 왼쪽 2.54 mm 지점에는 각각 TP9·TP10·TP11이 있다. TP14 오른쪽 2.54 mm의 TP11은 TP8과 공유하는 GND다. TP15 왼쪽 2.54 mm는 TP16 GND다. [52핀 대조 및 실측 기록표](../../review/x61-cn10-m1/Contacts.csv)에 FRU와 측정 근거를 남긴다.

공개 Wistron 06216-1의 CN10에는 **39/41 전원과 37/43 접지**가 Akita 옵션으로 표시된다. M1.2에서 미사용 접점 28개를 각각 NC 처리했다. [ICH8M 23장](https://www.informaticanapoli.it/download/SCHEMIELETTRICI/IBM-LENOVO/IBM_X61.pdf#page=23)의 PCIe 포트 1이 CN10으로, 포트 2가 CN9로 이어진다. 이 경로의 실장과 BIOS 활성화는 개별 기기에서 확인해야 한다. 11/13의 REFCLK와 23/25·31/33의 PCIe 데이터에는 프로브 배선을 달지 않았다. VCC3WAN 스위치와 클럭의 무부하 동작은 FRU, BIOS와 전원 상태에 따라 실제로 확인한다. [CN10 및 실장 옵션 42장](https://www.informaticanapoli.it/download/SCHEMIELETTRICI/IBM-LENOVO/IBM_X61.pdf#page=42) · [Q75 전원 스위치 73장](https://www.informaticanapoli.it/download/SCHEMIELETTRICI/IBM-LENOVO/IBM_X61.pdf#page=73)

## X61 시험 순서

1. AC와 배터리를 분리한다. X61 모델·FRU, CN10과 주변 부품 실제 위치를 확인한다. 첫 사용 전 M1을 기기 밖에서 검사해 측정 패드 12개의 접점 연속성, 측정 넷 상호 간 및 GND와의 절연, GND 패드의 연속성을 확인한다.
2. M1을 무전원으로 삽입·체결한다. 잔류 전압이 없을 때 P37·P43과 GND, P39·P41과 P02 사이를 각각 측정한다. 전원을 인가하기 전에 저항 측정을 끝낸다. GND에 기준을 잡고 고임피던스 DMM으로 P02/P24/P52, P39/P41, P06/P28/P48을 각각 읽는다. 부팅 중에는 3.3 V 세 접점, 옵션 네 접점, 1.5 V 세 접점, PERST#와 CLKREQ#의 시작값과 상태 변화를 기록한다. 옵션 핀이 무전압일 때는 완전 무전원 상태에서 회로와 저항을 대조해 개방 여부를 판단한다. 0 V만으로 접지나 미연결을 판정할 수 없다. A3에서 37·43은 GND, 39·41은 SLOT_3V3에 묶인다. 같은 넷이거나 실제 미연결이라는 근거가 없으면 A3를 꽂지 않는다. 전압 주입과 접점 간 점퍼는 금지한다.
3. WWAN REFCLK는 메인보드 **TP85(+)·TP87(−)**에 저부하 차동 프로브를 사용한다. 위치는 실물 FRU와 보드 도면을 대조한다. **TP115는 -PLTRST_FAR**에 연결된다. CN10에 도달한 PERST#는 M1 TP4에서 읽는다. TP126은 상류 VCC3M 측정점이며 Q75 뒤 슬롯 전압은 M1의 P02/P24/P52에서 읽는다. [메인보드 테스트포인트 78장](https://www.informaticanapoli.it/download/SCHEMIELETTRICI/IBM-LENOVO/IBM_X61.pdf#page=78) · [CN10 회로 42장](https://www.informaticanapoli.it/download/SCHEMIELETTRICI/IBM-LENOVO/IBM_X61.pdf#page=42)
4. M1을 제거한 뒤 알려진 정상 PCIe 엔드포인트로 POST와 `lspci`를 기록한다. E.1과 D.2 실장 후에는 X61의 TP85/TP87과 카드의 **R5.1(호스트 PERST#), U7.5(FPGA PERST#)** 또는 계측용 통과 픽스처를 사용한다. 부하 전압과 리셋·클럭은 같은 부팅에서 기록한다. M1 결과로 슬롯의 전류 능력이나 Gen1 링크를 판정하지 않는다. [A3·B1 기동 절차](../a3-b1-bring-up.md#4-pcie-시간과-x61-교차-확인) · [60 Ω 초도판 접점별 부하 계산](../host-validation.md#60-ω-초도판-33-v-공급-여유)

오실로스코프 채널이 충분하면 TP126의 상류 VCC3M과 TP1·TP5·TP8 중 한 곳의 Q75 후단 전압을 TP4와 함께 기록한다. 이 조합은 상류 공급, 슬롯 스위치, PERST#의 시간차를 구분한다. A3 장착 시험에서는 슬롯 후단을 카드 C134.1–.2에서 다시 측정한다. [X61의 Q75와 ICH8 리셋 경로](../power-startup-timing.md#330-pf-시험-조립과-x61-슬롯-타이밍)

## A3 장착 기준면 확인

M1의 접점 끝단·키·홈과 두 체결홀로 X61 소켓과 스탠드오프의 기준면을 잡고, A3 실장 부품의 간격은 [E.1 검사 STEP](../../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2E-clearance.step)과 [양면 도면](../../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2E-fit.svg)에서 대조한다. M1의 뒤쪽 외곽은 부품 없는 기준 PCB 형상이다. 이전 D.2의 USB-C 절개와 셸 공간은 [D.2 장착도 및 실측 기록표](a3-p2d-cn10.md)에서 확인한다.

## 제작과 초도품 확인

- **30.00 × 50.95 mm, FR-4 2층, 외층 동박 35 µm 목표, 패드 간 명목 두께 1.00 mm.** 완성 접점 두께는 도금 포함 0.90–1.10 mm를 요구한다. 상단 체결홀 2곳은 Ø2.60 mm NPTH다. 신호와 GND 비아는 Ø0.30 mm PTH 17개이며 양면 마스크를 덮고 하부 GND 영역을 둔다.
- 접점 52개에 선택 전해 경질 Au **≥30 µin**, Ni **≥120 µin**을 요청한다. 계측 패드는 ENIG다. 삽입 기준선은 KiCad Y=120.95 mm, 키의 양쪽 벽은 X=110.40/111.90 mm다. 접점 뱅크마다 양면 **45° ±7°**, 삽입 방향 길이 **0.15 ±0.05 mm**, 완성 접점 이격 **≤0.25 mm**를 요청한다. 공정 순서와 1.50 mm 키 처리 방법을 협의하고, 초도품에서 두 뱅크의 두께·접점 이격·모따기를 검사한다. [A3와 공통인 삽입부 가공 도면](../../review/assets/manufacturing/a3-tps3898-contact-bevel.svg) · [Mini Card Rev 1.2 §2.2.3](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=17)
- PCBWay Advanced는 비교견적 후보다. 공개 수치로는 이 키 위치와 완성 접점 공차를 한 번에 보증하기 어려워, 광학 검사와 모따기 공정이 가능한 조건의 **별도 2층 견적**이 필요하다. 보드는 무실장이며 BOM/CPL의 데이터 행과 페이스트 개구는 0개다. [PCBWay 제조 규격](https://www.pcbway.com/advanced-pcb-capabilities.html)

## 출력 검증

KiCad 9.0.7 ERC·DRC·미연결·회로도 대조 0건이다. 원본과 XML 넷리스트에서 GND 12개 접점, 독립 계측 접점 12개, NC 28개를 확인했다. Gerbonara에서 양면 동박·마스크 좌표, 트랙 50개, 외곽, Ø0.30 mm PTH 17개와 Ø2.60 mm NPTH 2개를 대조했다. 거버의 넷 이름을 사용하지 않고 동박에서 드릴을 뺀 뒤 도금홀을 통해 양면을 연결했다. 접점과 계측 패드 68곳이 공통 GND 1개, 독립 측정선 12개, NC 28개로 나뉜다. 방향은 0°·45°·90°, 선폭은 0.25 mm다. A3와 J1의 52개 접점 좌표·크기·면이 같다. Open CASCADE로 STEP을 다시 열어 30.00 × 50.95 mm 외형, 0.93 mm FR-4 몸체, 드릴 19개의 위치를 확인했다. PCB 명목 두께 1.00 mm는 이 몸체와 양면 35 µm 동박을 포함한다. 실물 장착, 완성 접점 두께와 모따기는 초도품에서 확인한다. [상면 거버](../../review/x61-cn10-m1/M1-top-gerber.png) · [하면 거버](../../review/x61-cn10-m1/M1-bottom-gerber.png) · [검증 데이터](../../review/x61-cn10-m1/validation.json)
