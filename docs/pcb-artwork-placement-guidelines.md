# PCB 아트웍·부품 배치 검토 기준

적용 대상은 X61 가속카드와 PCIe 시험 벤치다. 부품별 데이터시트, 커넥터 도면과 제조사가 승인한 적층·공정 조건을 우선한다. 보드의 DRC, 제조사 공정 확인, 실물 검증은 각각 별도로 기록한다.

현재 X61 카드 검토본은 **8층, 트랙 5,953개, 비아 651개**다. DRC 오류·경고, 미연결과 회로도 대조 오류는 각각 0건이다. 동일 PCB에서 Gerber 동박 8개 층, 드릴·슬롯 657개, 3D 이미지와 STEP을 내보내 검토했다. [현재 검토 화면](../review/index.html#current-a3) · [현행 전원 복귀 계산](data/a3-routed-input.json) · [선폭·각도 전수 검사](a3-track-angle-review.md)

| 항목 | 배치·아트웍 기준 | 프로젝트 검토 및 개선 |
| --- | --- | --- |
| 기구와 커넥터 | 커넥터, 고정 홀, 카드 엣지 및 삽입 방향을 먼저 확정한다. 실장 높이, 케이블과 플러그 공간, 프로브 접근을 조립 형상에서 확인한다. | 가속카드는 X61 WWAN 실물 삽입과 높이 확인이 남아 있다. USB-C 바로 안쪽 표기를 **USB OFFBOARD**로 바꿨다. 카드가 X61 또는 벤치 슬롯에서 분리된 상태에서 USB-C를 사용한다. 벤치 전원 단자 표기와 조립 상태는 [B1 시각 검토](bench-visual-review-20260906.md)를 참조한다. |
| 스위칭 전원과 열 | 입력 세라믹–VIN–PGND 루프를 먼저 배치하고, SW 구리 면적은 필요한 범위로 제한한다. FB/Kelvin은 SW와 인덕터에서 떨어뜨린다. 노출 패드와 발열 확산 동박은 부품 권장 패턴으로 검토한다. | 배선 공간을 확보하려고 전원선을 일괄 축소하지 않는다. 변경된 GND 귀환과 공급 경로는 마지막 동박 버전에서 다시 계산한다. 기존 [열 계산](thermal-environment-design.md)은 실물 온도 검증과 구분한다. |
| FPGA·감시기 | 커패시터는 담당 전원 핀에 가깝게 배치하고 전원과 접지 비아를 함께 보며 루프를 줄인다. 감시기 CT·분압 부품은 핀 가까이에 두고 검출점을 부하 쪽에서 취한다. | [감시기 배치 기록](card-local-placement.md)의 패드 간 거리는 초기 배치 근거다. 최종 이동 후보는 실제 동박 연결, 접지 비아, 부하 쪽 감지점과 비교한다. |
| PCIe·USB | 차동쌍 폭·간격은 채널별 목표와 제조 적층에서 결정한다. 연속 기준면 위에 두고, 층 전환에는 인접 귀환 경로를 마련한다. 비아나 슬롯의 공극을 가로지르는 구간은 따로 검토한다. | 가속카드는 In1/In6 접지면을 유지한다. 벤치의 CEM 스루홀 공극은 [B1 환경 검토](bench-environment-review.md)에 별도 기록돼 있다. 공정 임피던스와 실물 채널은 추가 확인 대상이다. |
| 일반 배선 | 수평·수직·45° 중심선과 일정 폭을 사용한다. 꺾임은 앞뒤 트랙을 포함해 확인한다. 전원선의 폭과 주변 이격을 확인하고 패드·비아·포어 연결을 대조한다. | 현행 PCB에서 비정형 직선 1,170개가 남아 있다. 좌표 기준 감사의 `--baseline` 비교로 새 비정형 직선 유입을 검사한다. [층별 잔여 위치](../review/a3-direct-monitor/a3-inner-feed-shape-remaining.png) |
| 실크·마스크·조립 | 핀 1, 극성, 커넥터 용도, LED와 시험점을 조립 후 읽을 수 있게 배치한다. 실제 글리프와 마스크 개구부를 겹쳐 보고, 패드 내 비아의 충진·평탄화·캡 도금과 접점 공정은 제조사와 확인한다. | USB 표기 우측 이동 후 확대 도면에서 주변 부품 경계와 글자를 확인했다. 기존 VBUS 실크와 시험점은 [배선 검토](../review/routing.html)에 있다. [카드 제작 조건](card-fabrication-requirements.md)에 접점 도금과 공정 요구사항을 기록한다. |

참고한 제조사 자료는 [Lattice ECP5 Hardware Checklist §15](https://www.latticesemi.com/api/document/download?id=50482#page=28), [TI AN-1149 스위칭 전원 배치](https://www.ti.com/lit/an/snva021c/snva021c.pdf), [Analog Devices MT-101 디커플링](https://www.analog.com/media/en/training-seminars/tutorials/MT-101.pdf), [Analog Devices 혼합 신호 PCB 배치](https://www.analog.com/en/resources/analog-dialogue/articles/what-are-the-basic-guidelines-for-layout-design-of-mixed-signal-pcbs.html)다.
## 현행 선폭 재검사

전원 경로의 짧은 폭 축소가 주변 이격으로 설명되는지 먼저 확인했다. 앞선 수정에서 A3 19곳과 B1 24곳을 넓혔다. 이번에 A3 6곳을 추가 적용했고 B1의 추가 후보는 실제 이격을 확인해 제외했다. 고속 쌍의 폭은 기준면과 임피던스 조건을 함께 관리한다. [선폭 기준과 검증 결과](pcb-trace-width-review.md) · [동박 확대 전후](../review/routing.html#final-width)

## 배치 승인 순서

1. **기구부터 고정한다.** Mini PCIe 접점·키·고정홀과 벤치 CEM·FFC 방향을 확정한다. 커넥터 도면과 STEP에서 삽입 방향, 플러그 손잡이, 케이블 굽힘, 부품 높이 및 프로브 공간을 확인한다. X61 WWAN의 공간과 USB-C를 사용하는 카드 분리 상태는 실물로 확인한다.
2. **고속·보호 부품을 배치한다.** PCIe 송신 커플링 커패시터는 해당 송신측 회로도와 맞추고 P/N 양쪽의 패드 진입과 층 전환을 대칭으로 한다. USB-C 쪽 TVS를 포트 경로에 먼저 배치하고 접지까지의 귀환을 짧게 한다. 기준면 절개 및 커넥터 공극, 비아 안티패드, 전환점의 GND 비아를 실제 동박 위에서 검토한다. 폭과 간격은 제조 적층과 임피던스 계산에 묶어 관리한다. [TI SNLA426 §17–19](https://www.ti.com/lit/an/snla426/snla426.pdf), [JLCPCB 임피던스 계산 안내](https://jlcpcb.com/help/article/user-guide-to-the-jlcpcb-impedance-calculator)
3. **전원과 열을 배치한다.** 스위칭 입력 루프와 SW–인덕터를 먼저 그리고, FPGA 디커플링은 해당 전원·GND 핀과 비아를 한 묶음으로 배치한다. FB와 Kelvin은 감지점에서 분기하고 SW·인덕터·클럭과 장거리 병행을 피한다. 좁아지는 전원 구간은 길이, 동박 두께, 비아 경로, 부하 전류를 포함해 전압 강하를 확인한다. [카드 전원 배치](card-power-layout.md), [열 검토](thermal-environment-design.md)
4. **조립과 디버깅을 확인한다.** 실크와 마스크 개구부를 겹쳐 핀 1·극성·LED/시험점 식별을 확인하고, 실장 후 팁이 접촉할 GND 기준점과 접근 방향을 확인한다. 실크·마스크·드릴·외곽은 동일한 PCB 버전의 Gerber를 다시 불러와 비교한다. [카드 제작 조건](card-fabrication-requirements.md), [벤치 조립 검토](bench-visual-review-20260906.md)

## 이번 아트웍 변경과 판정

- X61 A3에서 SPI_IO0, USB_CC2, USB_EEDO, USB_JTAG_SELECT, IO_OK의 0.10 mm 분기 7개(합계 4.753 mm)를 삭제했다. 각 구간은 같은 넷의 보존 트랙 하나에만 접촉했고, 패드·비아·저장된 동박면 접촉은 없었다. KiCad 연결 그래프로 해당 5개 넷의 패드 연결 그룹이 전후 동일함을 확인했다. [전후 확대 아트웍](../review/assets/routing/manual/signal-stub-review.png), [제거 및 연결 근거](data/card-manual-review/artwork-stub-evidence.json)
- A3는 8층, 트랙 5,696개, 비아 665개다. KiCad DRC의 규칙 오류는 0건, 미연결은 7건이다. 트랙 끝 경고 30건 중 7건은 바로 앞 트랙으로 이어졌고 비아 끝 경고는 27건이다. 패드 넷 매핑 1,273개와 GND 접점 340개의 두 주 기준면 연결을 검사했다.
- PCIe 시험 벤치 B1은 KiCad 전체 DRC·미연결·회로도 대조가 각각 0건이다. 슬롯 스루홀 기준면 공극과 FFC·조립 높이는 기존 검토 기록에 따른다. [벤치 환경 검토](bench-environment-review.md)
- 카드의 미연결 해소, 최종 Gerber 재검사와 실물 기구·임피던스·온도·EMI 검증이 남아 있다. PCB를 제작에 넘길 때 이 항목의 결과를 동일한 보드 버전으로 기록한다.

## AUX_GROUP_OK 연결 당시 원본 재검사

위 아트웍 변경의 7건은 해당 변경 시점의 미연결 수다. 당시 원본은 AUX_GROUP_OK를 연결한 뒤 미연결 6건이며, KiCad 전체 DRC 규칙 오류 0건으로 확인했다. 같은 해시의 PCB를 회로도와 짝지어 검사한 결과 회로도–PCB 불일치 0건이다.

당시 8층 PCB의 Gerber 재가져오기에서 동박 층 순서, 외곽 치수와 드릴·슬롯 673개를 확인했다. 같은 PCB에서 조립 STEP과 3D 이미지 3장을 생성했다.

- [회로도 대조와 DRC](../build/card-current-parity/parity-drc.json)
- [Gerber·드릴 보고서](../build/card-current-fabrication-preflight/data/fabrication.json)
- [조립 STEP](../build/card-current-assembly-preflight/3d/card-assembly.step)

## 배치·동박 판정표

| 검토 구간 | 보드에서 확인할 증거 | 승인 조건 |
| --- | --- | --- |
| FPGA 및 전원 커패시터 | 전원 핀에서 커패시터를 거쳐 GND로 돌아오는 경로와 두 비아를 같은 확대도에 표시 | 데이터시트 권장 용량 및 배치 충족. 부품 이동 시 반대면 부품 높이, 납땜과 비아 공정을 함께 확인 |
| 벅 전원과 감시기 | 입력 커패시터–VIN/PGND, SW–인덕터, 부하 쪽 Kelvin 감지점을 각각 표시 | 입력 루프와 SW 면적을 줄이고 FB/감지선과 결합을 피함. 좁은 전원 구간은 부하 전류에서 전압 강하와 온도 상승 확인 |
| PCIe TX/RX·REFCLK와 USB D± | P/N 길이차와 층 전환 수, 비아의 귀환 경로, 기준면 공극을 레이어별 기록 | 제조사가 승인한 폭·간격과 적층으로 원하는 차동 임피던스를 충족. 폭 전환과 길이 보상 구간은 실제 동박으로 확인 |
| 저속 제어선 | 일정 폭, 직선·45도 형상, 불필요한 분기와 비아의 실제 접촉 | 변경 전후 모든 패드 연결 그룹을 대조하고 최종 미연결 0건. 의도된 NC는 회로도와 일치 |
| 디버깅과 조립 | USB OFFBOARD, PWR/PG/DONE, 시험점과 GND 기준 패드를 조립 상면에서 확인 | USB 연결 상태는 카드 분리 상태. 조립품에서 프로브 접근과 플러그 위치 확인. 마스크가 글리프를 침범하지 않음 |
| 열 및 EMI | X61 장착과 벤치 상태를 각각 기준으로 부하·통풍 조건을 기록 | 부품 온도 한계 및 요구 마진을 충족하고 PCIe/USB 활성 상태와 스위칭 부하에서 노이즈 점검 |

TI의 고속 레이아웃 지침 §2.4 및 §3을 기준면·비아·차동쌍 검토에 적용한다. 채널별 폭·간격의 수치 기준은 각 부품과 인터페이스 요구사항 및 제조 적층에서 가져온다. [TI SPRAAR7J](https://www.ti.com/lit/an/spraar7j/spraar7j.pdf)

## 실물 확인 전 남은 항목

- U4의 INPUT_OK를 In4·In5에서, U3의 CORE_EN을 In6에서 연결했다. 최신 검토본 미연결은 0건이다. [CORE_EN 및 기준면 검토](card-core-en-routing.md)
- 조립 상면 이미지에서 USB OFFBOARD, PWR/PG/DONE 및 시험점 실크의 가독성을 확인했다. X61 장착 높이와 프로브 접근은 실물 확인 항목이다. [조립 상면](../review/assets/3d/card-top.png)
- 온라인 검토 페이지의 층별 아트웍과 전후 이미지는 [배선 검토 페이지](../review/routing.html)에서 함께 볼 수 있다.


## USB-JTAG 제어선 정리

- `USB_JTAG_SELECT`의 In2.Cu에서 (113.625, 111.475)–(114.350, 111.475) mm에 있던 0.625 mm와 0.100 mm의 일직선상 트랙을 직선 하나로 합쳤다. 선폭은 0.125 mm, 총 길이는 0.725 mm다. 트랙 하나와 내부 분할점 하나를 줄였다. 변경 위치를 [전후 도식](../review/assets/routing/manual/jtag-segment-comparison.svg)과 [8개 층별 아트웍](../review/routing.html)에서 확인할 수 있다.
- 수정 후 기준 PCB는 8층, 트랙 5,738개, 비아 667개다. 모든 번호가 있는 패드의 연결 그룹이 변경 전과 일치한다. DRC 규칙 오류 0건, 회로도–PCB 불일치 0건, 미연결 6건이다. 앞 절의 Gerber·STEP은 이 정리 전판에서 생성한 산출물이다. [연결·전원·고속 신호 검사](data/card-manual-review/audit.json)
- 벅 입력 루프는 입력 커패시터의 VIN 및 PGND 양쪽을 따라 확인한다. SW 구리 면적과 FB 배선의 이격은 전원 셀별로 검사한다. 방열 패드의 솔더 개구율과 비아 공정은 해당 부품과 제조사의 조립 조건을 적용한다. [Analog Devices AN-136](https://www.analog.com/en/resources/app-notes/an-136.html)
- USB의 보호 소자 주변은 포트에서 보호 패드를 거쳐 수신기로 가는 경로와 GND 귀환을 함께 검사한다. 보호 소자나 커플링 패드의 국소 기준면 공극은 해당 소자 권장 패턴과 임피던스 검토를 거쳐 적용한다. [TI SLLA414A](https://www.ti.com/lit/an/slla414a/slla414a.pdf)

## CORE_GROUP_OK 검토본 반영

현재 검토 PCB는 8층, 트랙 5,848개, 비아 670개다. 회로도 대조와 DRC 규칙 오류는 각각 0건이고 미연결 5건, 경고 57건이다. [KiCad 검사](data/card-manual-review/candidate-drc.json) · [층별 아트웍](../review/routing.html)

## 제작성을 고려한 재검토

현재 8층 PCB에서 작은 드릴을 쓰는 비아 중 47개를 0.40/0.20 mm로 확대했다. 새 드릴이 실장 랜드에 걸리는 위치와 홀 간격에 여유가 부족한 위치는 기존 지름을 유지했다. 모든 번호 있는 패드의 연결 그룹이 전후 동일하며 전원·GND·고속 신호의 기존 연결을 확인했다. 현재 비아 670개 중 535개가 0.40/0.20 mm이고 135개가 0.35/0.15 mm다. [실장 랜드와 겹치는 비아 목록](data/card-manual-review/via-process-inventory.json)

R118 풀업과 TP37 시험점을 신호 연결 가까이 옮겨 동쪽 내층 가지를 줄이는 배치도 검토했다. U22 북쪽은 PCIe TX와 실장 경계를 침범했고, 남쪽에는 REFCLK·USB 제어선 및 비아가 있다. U20 쪽은 FPGA 외곽과 USB 제어 비아 및 다른 테스트 패드가 경로를 제한한다. 후면에서 R118을 U22 전원 근처로 이동한 안은 국부 배치 및 마스크 검사를 통과했으나, TP37과 U22에 이어지는 신호 경로를 함께 검증하면 미연결이 한 건 늘어난다. 이 배치 이동은 검토본에 반영하지 않았다. [U22 인근 배치 비교](../build/card-placement-r118-u22-local-v4/placement.json) · [해당 후보 DRC](../build/card-placement-r118-u22-local-v4/candidate-drc.json)

현재 원본의 8개 동박층을 Gerber로 재가져와 층 순서를 확인했다. 외곽 범위는 CAD와 0.01 mm 이내에서 일치하며 드릴 및 슬롯 676개가 대조된다. 같은 원본에서 3D 상·하·사시도와 STEP도 생성했다. 회로도 불일치 0건, DRC 규칙 오류 0건, 미연결 5건으로 검토용 상태다. 제조사 확인에는 도금·베벨·충전 및 캡 도금, 실제 적층과 임피던스 공차가 남아 있고, 기구·열·EMI는 실물 검증이 남아 있다. [층별 아트웍과 3D](../review/routing.html#manufacturability)

입력 전원 모델을 동일 PCB로 다시 계산했다. 문서의 85°C 및 부하 가정에서 입력 복귀 여유는 11.215 mV, AUX 최소 입력 여유는 10.400 mV다. EMI 형상 검사에서는 U32 VOS와 스위칭 경로 간 이격 0.275 mm과 KELVIN_SERDES_1V1의 기준 동박 공극 0.393 mm를 확인했다. 온도, 과도응답, EMI 실측은 별도로 필요하다. [입력 모델](../build/card-via-process-selective-v3/input-power.json) · [EMI 형상 검사](../build/card-via-process-selective-v3/emi.json)

### U32 USB 벅의 출력 감지선

U32 VOS에서 C138 출력 랜드까지의 전압 감지선 길이를 **7.410 → 7.017 mm**로 줄였다. 핀 주변을 벗어난 위치의 SW–감지선 구리 이격은 측정 구간에서 **0.375 → 0.425 mm**다. 패키지 핀 인출부를 포함한 전체 최솟값은 **0.275 mm**다. C138 랜드 밖에서 부하 배선이 감지선에 분기하지 않는 것을 실제 동박으로 확인했다. 이 변경은 실물에서의 노이즈 저감이나 과도응답 개선을 아직 입증하지 않는다. [감지선·Kelvin 검사](data/card-manual-review/vos-review-geometry.json) · [형상 보고서](../build/card-usb-buck-vos-escape/emi.json)

### 동쪽 시험점 배선 정리

CORE_GROUP_OK의 TP37–R118 앞·뒤 연결을 남기고, 다른 패드 없이 끝나는 In3·In4 트랙 29개(19.112 mm)와 관통 비아 1개를 제거했다. 모든 번호가 있는 패드의 연결 그룹을 변경 전후 대조했다. 검토본은 8층, 트랙 5,821개, 비아 669개, 미연결 5건이다. 회로도 대조 및 DRC 규칙 오류는 0건이다. 이 PCB의 Gerber는 동박 8개 층과 드릴·슬롯 675개를 재가져와 검사했다. [배선 검사](data/card-manual-review/audit.json) · [최신 아트웍과 3D](../review/routing.html#manufacturability)

### R121 배치 수정과 동쪽 연결

AUX_EN 풀다운 R121을 후면 (105.10, 115.00)에서 (119.00, 117.00) mm로 옮겼다. 기존 U22 후면 신호와 인접 접지를 이용해 연결하고 서쪽으로 돌아가던 풀다운 가지를 제거했다. 그 공간을 이용해 CORE_GROUP_OK의 TP37·R118 그룹과 U21·U22 그룹을 연결했다. 동쪽 INPUT_OK와 서쪽 USB_JTAG_OE_N의 국부 배선도 조정했고, 카드 외곽 곡선의 0.50 mm 이격을 전체 DRC로 확인했다. AUX_EN 네 패드의 연결과 기존 전원·접지·고속 배선 검사를 통과했다. 검토본 미연결은 4건이며 나머지 CORE_GROUP_OK는 U20 쪽 그룹이다. [변경·연결 검사](data/card-manual-review/audit.json) · [최신 Gerber·STEP](../review/routing.html#manufacturability)

### 신호선 끝가지와 재채움 확인

9개 신호선 끝가지(8.422 mm)를 제거하고 기존 트랙·비아·패드 좌표와 형상을 전수 대조했다. 9개 구간마다 남는 같은 넷 접점이 하나이고 패드와 저장 동박면 접촉이 없음을 확인했다. 트랙 끝 경고는 34→30건, 비아 끝 경고는 23→26건이다. 폐기한 초기 후보는 원본 프로젝트 설정 없이 재채움하면서 IO_1V8의 28개 패드가 공급원에서 분리됐다. 그 단계에서 원본 프로젝트 설정으로 재채움한 후보는 IO_1V8의 88개 패드, 21개 DC 전원, GND 340개 패드와 기존 전체 패드 연결을 보존했다. 동일 해시 기준 동박 8층, 드릴·슬롯 675개, 조립 STEP과 3D 상·하·사시도를 갱신했다. [전후 확대](../review/routing.html#signal-stubs) · [접촉 및 검사 기록](data/card-manual-review/signal-cleanup-20261205.json)

### INPUT_OK와 접지 기준면

U42 출력에 연결된 기존 비아와 R116 쪽 기존 비아 사이에 0.125 mm 연결을 시험했다. In1과 In6 모두 규칙 오류 0건, 미연결 3건이었고 연결된 기존 패드의 분리는 없었다. 재채움 후 실제 동박과 인접층 신호를 겹쳐 보니 In1에서는 RX·TX 1.1 V와 SERDES 2.5 V Kelvin 감지선의 기준면이, In6에서는 JTAG TDI·TDO·TMS 기준면이 국부적으로 끊겼다. 두 경로 모두 원본 반영 대상에서 제외했다. [접지면 확대와 겹침 길이](../review/routing.html#open-nets)

### 현재 보드의 민감 신호 검토

현재 저장 동박을 기준으로 KELVIN_SERDES_1V1의 F.Cu 경로에서 In1 기준면 공극을 네 위치에서 확인했다. 자체 비아 인출을 제외한 구간의 합계는 0.3929 mm다. 위치를 표시해 두었으며 잡음 크기나 규격 통과 여부는 이 길이만으로 판단하지 않는다. U32의 SW와 VOS 사이 최소 동박 간격은 핀 인출에서 0.275 mm다. [현재 보드 환경 검사](data/card-manual-review/environment-20261205.json)

### 코어 전원선 폭 보강

CORE_1V1이 공통 전류를 운반하는 In5의 3.477 mm와 In2의 2.675 mm 기존 구간에서, 여유를 확인한 중심부 길이 2.757 mm와 2.310 mm를 각각 0.90 mm 및 1.00 mm로 넓혔다. 국소 측정 최소 동박 이격은 In5의 FT_TDI 쪽 0.154 mm와 In2의 GND 쪽 0.251 mm다. In1·In6 실제 GND 동박 면적 차이는 0 mm²다. 비아 추가는 없으며 새 KiCad 원본의 미연결은 4건이다. 동일 최대 부하 조건의 공급 쪽 강하는 10.476→7.259 mV로 줄었다. 접지 전위차와 부품·실물 검증이 남으므로 0.174 mV는 접지 반영 전 정적 계산으로 기록한다. [전원선 확대와 계산](../review/routing.html#core-feed)

### In2 전원 배선 형상 정리

CORE_1V1의 기존 배선 16개 구간을 45도 전환을 쓰는 7개 구간으로 다시 그렸다. 공간이 확보된 2.66 mm 직선은 0.40 mm에서 0.80 mm로 넓혔다. 변경부 최소 동박 이격은 0.155 mm로 AUX_2V5 구리 옆이다. 보드의 모든 층에서 실제 GND 동박이 같고, 기존 패드 연결이 유지됐다. CORE 공급 강하는 이번 검토에서 10.476→7.259→6.856 mV로 낮아졌다. [전후 아트웍](../review/routing.html#core-short-feed) · [전원 복귀 계산](card-rail-drop-budget.md#실장-랜드-드릴-제거-후-전원-재계산)

### In5 북쪽 공통 공급 구간

In5 CORE 공급로의 짧은 꺾임과 폭 전환 15개 구간을 5개로 줄였다. 2.380 mm 직선 폭을 0.90 mm에서 1.46 mm로 키우고 주변 관통 비아와의 실제 이격을 확인했다. 최소 동박 이격은 0.156 mm다. GND 동박과 기존 패드 연결을 보존했다. 감시점 공급 강하는 6.123 mV이며, 직전 후보 대비 RX/TX 비드 입력까지의 공통 공급 강하가 각각 0.733 mV 감소했다. [In5 전후 아트웍](../review/routing.html#core-north-feed)


### 실장 랜드를 뚫던 비아 정리

이전 아트웍에는 실제 층간 연결에 쓰이지 않는 관통 드릴이 U1.Y2, U2.5, U8.3, U14.1 및 R14.2의 솔더 랜드에 남아 있었다. 저장 동박으로 접촉하는 층·트랙·랜드를 확인해 제거했다. SPI_IO2의 별도 끝 비아 한 개와 2.952 mm 가지도 제거했다. SMT 랜드와 드릴이 겹치는 비아는 176→171개다. 회로도 대조 및 규칙 오류는 0건이고 미연결 4건과 끝가지 경고 50건이 남았다. [전후 확대와 접촉 기록](../review/routing.html#unused-drills)

### U42 주변 배치와 INPUT_OK

U42를 FPGA 중심 바로 아래에 둔 상태로 후면 랜드, 부품 외곽, 기존 관통홀, 기준면을 함께 검토했다. 주변 부품을 그대로 둔 배치 시험에서 이동 폭은 최대 0.12 mm였다. C45·C47·C49·C62·C65의 랜드와 부품 외곽을 가상으로 비운 시험에서는 약 1.3–1.45 mm 떨어진 곳에 180° 회전 후보가 생겼다. 이 경우 실제 커패시터의 새 위치와 전원·접지 루프를 먼저 잡아야 하며, 현재 관통 비아 조사는 기존 INPUT_OK 그룹 사이를 연결하는 위치를 확인하지 못했다. [배치 확대와 간격 조건](../review/routing.html#u42-placement)


### CORE_GROUP_OK 서쪽 배선

U20 출력 그룹을 전면·In4의 0.125 mm 배선과 기존 남쪽 비아로 연결했다. 서쪽 전환에는 0.35/0.15 mm 관통 비아 한 개를 썼다. 초기 배선 시 IO 전원 부하 7패드가 In4 공급면에서 떨어졌다. C5 근처 두 기존 전원 비아를 0.40 mm 전면 배선 1.623 mm로 이어 88개 IO 전원 패드가 모두 공급원에 닿도록 했다. In1·In6은 각각 연속이며 비아 여유로 감소한 접지 동박은 각각 약 0.369 mm²다. 동일 PCB에서 회로도 대조·DRC 오류 0건과 미연결 3건을 확인했다. [전후 동박과 최신 전원 검증](../review/routing.html#core-group-west)


### In2·In5 전원선 폭 보강

최소 동박 모델에서 전압 강하가 집중된 CORE와 IO의 기존 공급 통로를 넓혔다. 실제 접지 동박과 보호 신호 경로를 대조했다. 조정 구간별 폭과 Gerber 출력이 동일 PCB 해시에 연결돼 있다. [아트웍 비교](../review/routing.html#west-power-width)


### 전원선 폭과 전환부

두 IO 구간은 기존 선폭의 빈 공간을 개별 확대하기보다 경로를 통째로 검토했다. In2의 LED 비아 옆 1.74 mm는 0.35 mm 일정 폭이며 최소 동박·홀 간격은 0.150/0.250 mm다. 동쪽 비아 사이 1.913 mm는 0.33 mm 일정 폭이고 각 간격은 0.173/0.273 mm다. 기존 돌출부를 제거하면서 최악 IO 복귀 여유가 약 0.248 mV 줄었다. 필수 이격이 우선인 좁은 목은 짧게 통과하고, 넓은 공급 경로는 안정적으로 확보할 수 있는 곳에서 연장한다. 다음 전원선 변경은 폭·길이·실제 최소 이격과 PCB 재채움 후 전압 강하를 함께 기록한다. [수정 전후 확대](../review/routing.html#input-thermal-width)
