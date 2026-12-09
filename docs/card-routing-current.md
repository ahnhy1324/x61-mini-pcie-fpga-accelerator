# 카드 배선 후보 이력 — 2026-09-06

당시 6층 후보의 작업 기록이다. 현행 8층 A3의 회로도·PCB·CAM은 [통합 검토](../review/index.html#current-a3)에서 확인한다.

2026-09-06 고정본은 [x61_accel-routing-review.kicad_pcb](../hardware/x61_accel/x61_accel-routing-review.kicad_pcb), SHA256 `6dc855baea121194b10faa1e2b00f706b05445c8df32ee6d86319b175d541799`다. **1,756 tracks / 375 vias / 미연결 150개로, 1차 전체 배선은 미완료다.** Native DRC는 오류0·via_dangling 21개·track_dangling 11개다.

[당시 구리층과 수정 전후](../review/routing.html), [연결 감사](data/card-routing-current-audit.json), [native DRC](data/card-routing-current-drc.json), [실제 기준면·환경 기하](data/card-routing-current-environment.json)를 같은 SHA로 읽는다. 기본 `x61_accel.kicad_pcb` 및 당시 통합 화면의 3D·CAM은 배치본이었다. 새 후보 파일은 모델의 `${KIPRJMOD}` 상대 경로가 유지되도록 기본 PCB와 같은 폴더에 보관했다. 함께 둔 `.kicad_pro/.kicad_dru`는 후보 PCB의 규칙을 위한 파일이며 별도의 새 회로도를 만들었다는 뜻은 아니다.

## 이번에 연결하고 수정한 부분

- BGA CORE·IO 인출 공간을 확보하도록 C42/C59를 교환하고 C64를 회전했다. C66/C76도 IO/AUX 인출에 맞춰 교환했다. R41은 USB 전원·FB 인출 공간을 위해 이동했다. 원래 1,273개 번호 있는 패드의 net은 모두 같다.
- **GND 340/340개**가 공통 In1/In4 filled plane에 도달한다. 반복 번호를 가진 USB-C 셸 패드4개를 각각 집계하고, 직접 도금홀 접촉 및 pad-to-pad 접속도 확인했다.
- **U1 전원·GND 136개**에서 같은 net 비아까지 연결된다. **CORE 51/51, IO 88/88개 패드**는 regulator의 실제 공급원에서 pad·track·via·filled island를 따라 도달한다. 전원면 면적 순위와 비아 인출 여부만으로 전원 공급을 판정하지 않는다. 로컬 전원 14개 net 중 전체 source 연결이 완료된 것은 6개이며 나머지 8개는 미완료다.
- U42 열 센서 전원 핀에 충전·캡핑이 필요한 비아를 놓고 인접 FPGA GND 인출2개를 우회했다. U42.4/.5/.6·C151.1 전원 및 센서/커패시터의 GND 귀환을 확인했다. U42.3 INPUT_OK 등 일반 신호는 아직 미완료다.
- SLOT 입력 주경로, U33 선택 출력→U2 보호 입력, **U2.6→VIN_PROTECTED 30개 패드**를 연결했다. VIN은 두 내층의 병렬 주간선으로 전압 강하를 줄였다. SELECTED의 LED 저항 R31.1과 시험점 TP33.1은 아직 미연결이다.
- RX Kelvin의 되돌아가는 중복 가지를 없앴고, IO Kelvin 일부는 In3에서 In4 GND를 기준으로 배선했다. 8개 원격 감지 경로,16개 local SENSE/CT, regulator4개 Kelvin, U8 CT 및 기존 USB 구리를 검사했다.

## 직접 확대해 확인한 발견 사항

**커패시터·BGA 인출:** 같은 좌표의 native F/B 출력으로 새 CORE/IO 비아와 C42/C59/C64 연결을 확인했다. [수정 근거와 전후 그림](card-bga-power-rework.md). 이 부분 고정본에서 남아 있던 C42/C59 접지는 최신 통합본에서 연결했다.

**Mini PCIe 수신선의 기준면:** 전원 경로 통합 이후 `HOST_RX_P` F.Cu에0.298529mm, `HOST_RX_N` B.Cu에0.393287mm의 중심선 공백이 생겼다. SLOT 비아를 `(116.1,117.75)`에서 `(116.3,117.75)`로 이동하고 J1.26은 기존 GND 비아 `(117.6,117.6)`에 연결해 두 공백을 없앴다. native F.Cu·In1.Cu 전후 확대를 직접 보았으며, 전체 HS 구리121개는 exact 보존했다. [전후 비교](data/card-rx-reference/comparison.json), [변경 기하](data/card-rx-reference/delta.json), [독립 감사](data/card-rx-reference/audit.json).

**FPGA 송신 시작점의 접지:** 인접 제어 비아들의 개구부가 폐곡선을 만들어 `(109.4,106.4)` 접지 비아와 U1.W4 아래 접지가 고립됐다. JTAG_TDO 비아를 `(109.78,105.99)`→`(109.49,105.73)`으로 옮기고 U1.V4에서 F.Cu .125mm·.411096mm 인출선을 연결했다. 실제 In1 확대 전후에서 접지 복구를 직접 확인했다. 해당 비아의 In1/In4 접촉은 각각0→.084771553mm², `FPGA_TX_P` 중심선 공백은.015685425→0mm다. [전후 그림](data/card-tdo-reference/after-ground.png), [변경 기하](data/card-tdo-reference/delta.json), [독립 감사](data/card-tdo-reference/audit.json).

기준면 공백 검사는 기존 각 신호 비아 반경.55mm와 MiniCard 접점 launch `y≥118.05mm`만 제외한다. 전원 비아 주변을 새로 제외하거나 규칙을 완화하지 않았다. **중심선 공백0은 차동 임피던스·반사·EMI 적합 보장이 아니다.** native 층 그림의 녹색에는 신호 비아 환형 구리도 있으므로 색만으로 GND 연결을 판정하지 않았다.

## 남은 전기·제조 조건

[입력 전압·부하 검토](card-input-margin-20260906.md)는 커밋 `0bf6eee`의 우선 배선본을 고정해 계산한 과거 전기 모델이다. 현재 R114 **60.4kΩ**와 CORE0.90A 가정은 최저 슬롯 전압 조건의 계산에서 C11 2.801533V, 최대 falling 대비 **−56.372mV**이며 입력 **0.726263A**로 0.7A 할당을 넘었다. 57.6/56.2kΩ, 부하 감소, U33 대안은 미적용이다. 접촉 저항·귀환 GND·ripple·공정 최소 동박·효율이 미검증이므로 조건부 부하 예시를 제품 사양으로 쓰지 않는다. 재현 패키지로 주요 계산값이 정확히 일치함을 확인했다. 최신 후보의 추가 구리가 있는 경로에는 과거 모델 값을 그대로 붙이지 않는다.

U32 VOS–SW 구리 간격.275mm는 프로젝트의 검토 트리거다. 제조사 pass/fail 숫자가 아니며 핀 인출의 불가피한 간격과 더 긴 외부 경로를 구별해 본다. 카드 제작 견적은 PCBWay지만 CAD는 기존 JLC 적층 기준이므로 실제 유전체·내층 동박·0.9–1.1mm 완성 두께와 임피던스 계산을 다시 확정해야 한다.

전원·GND·고속 고정 경로 이후 남은 일반 연결을 새 DSN으로 자동배선하며, 이전98f 후보의 SES를 재사용하지 않는다. 자동배선 후 실제 pad/copper 보존, refill, 전체 연결 및 모든 심각도의 DRC를 다시 검사한다. **1차 전체 배선이 끝나면 [직접 검토 절차](routing-review-process.md)에 따라 전체 KiCad 층·재읽은 Gerber·드릴·3D·실크를 확인하고 수정 전후를 추가한다.** 위의 부분 검토가 이를 대신하지 않는다.

## 후속 자동배선 시험의 미채택 사유

새 로컬 Freerouting4회 시험은 약14분45초에 끝났다. [실행·검사 기록](data/card-routing-autopass-20260906.json)의 후보 `cdcca0af…fb7317`은1,765tracks/375vias/미연결151개다. 고정 구리1,735개와 원래 패드는 정확히 보존했고 native DRC는 오류0·경고22개였다.

그러나 추가 구리가 CORE/IO zone을 잘랐다. 단순 최대면적 섬 비교에 이어 **실제 regulator pad→트랙·비아·filled polygon을 합친 그래프**로 확인한 결과, CORE는51개 중9개만 source에 남고42개가 분리됐으며 IO는88개 중78개만 연결되고10개가 분리됐다. 따라서 미연결 수가 줄고 DRC 오류가0이어도 채택하지 않았다. RX_1V1의 In2 배선과 SERDES_2V5의 In2/In3 배선, USB_FT3V3의 In3 배선 중 절단을 만든 **신규 구간 9개만 제거**하고 refill했다. 수정본은 미연결150개, CORE51/51·IO88/88·GND340/340이며 고정 구리1735개와 패드를 보존했다. 제거한 전원 가지 자체의 재배선은 남아 있다. 해당 중간 수정본을 현재 검토 PCB로 채택했다.

CORE In2와 IO In3의 같은 좌표 native 확대 그림을 직접 확인해 절단 구간이 열린 전후를 대조했다. [수정 전후](../review/routing.html#changes), [삭제 좌표와 UUID](data/card-post-router-plane/final-delta.json), [독립 보호 감사](data/card-post-router-plane/final-audit.json). 이 부분 검토를 1차 전체 배선 후의 전수 검토로 기록하지 않는다.

원본 수정본 SHA `1bf67220…b13e13`의 CRLF를 LF로만 변환한 것이 현재 SHA `6dc855baea121194b10faa1e2b00f706b05445c8df32ee6d86319b175d541799`이며 바이트 등가를 확인했다. 기존 Freerouting 실행 영수증과 고정 입력은 변경하지 않았다. 새 [공급원 검사기](../scripts/pcb_supply_connectivity.py)는 정상→절단→복구의 실제 3개 후보에서 CORE/IO **51/88→9/78→51/88**을 재현했다. [회귀 검증 기록](data/card-supply-connectivity-regression.json).

## 남은 RX/TX 전원 배선의 추가 검토

복구본에서 기존 구리2131개를 모두 고정한 채 RX/TX만 연결한 시험도 [미채택 기록](data/card-rx-tx-routing-trial.json)에 남겼다. RX5/5·TX7/7과 DRC 오류0을 달성했지만 CORE가51→19, IO가88→50패드로 분리됐다. 미연결149개인 이 시험본은 현재 검토 PCB에 반영하지 않았다.

RX의 In2 `(125.2779,101.6658)→(125.2779,108.294)` 구간은 폭을0.18mm로 줄여도 CORE를 끊는다. TX는 각 선분을 따로 넣으면 통과하지만 연속 In3 경로가 IO 면을 나눈다. 따라서 짧은 선분별 검사와 미연결 총수만으로 배선을 승인하지 않는다. 다음 변경은 인접 저속 배선·팬아웃을 국소 조정해 층 전환 공간을 확보하는 범위다. 이번 유한 격자 탐색 실패가 가능한 모든 배선의 불가능을 증명하는 것은 아니다.

## 재생성

저장소 루트에서 KiCad Python과 Shapely를 사용해 `scripts/audit_card_routing_candidate.py <PCB> <출력 JSON> <native DRC JSON>`을 실행한다. 기본 대조 대상은 원래 회로도와 연결된 배치 PCB이며 검토 입력은 [card-routing-audit-inputs.json](data/card-routing-audit-inputs.json)이다. PCB 파일을 쓰지 않으며 KiCad 연결 갱신에 따른 net 변경이 있으면 실패한다.

`scripts/build_routing_review.py --export`는 [고정본 기록](data/card-routing-current.json)의 PCB·감사 SHA를 대조한 뒤6개 native 구리층을 내보내고 화면을 만든다. 새 후보로 바꿀 때는 검사와 기록을 먼저 갱신한다. 최종 전체 CAM 검사는 [기존 제조 출력 절차](review-guide.md#재생성)를 따른다.
