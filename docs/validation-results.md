# 검증 결과

## P2E E.1e와 M1.2

[8층 아트웍 변경과 선폭 가장자리 검사](emi-noise-layout.md) · [수정 전후 거버](../review/a3-ntc-push-pull/A3-P2E-planes.svg) · [재기동·열 시험 지침](manufacturing/a3-p2e-cycle.md)

회로 구성과 실장은 E.1을 유지했다. 배선 4,479개, 비아 645개다. 18장 ERC, 일반 및 확장 DRC, 미연결, 회로도 불일치가 각각 0건이다. 넷 438개와 물리 도체 431개를 2,020곳에서 대조해 단락과 단선이 없었다. U1 볼 381개와 PTH 649개, NPTH 2개를 확인했다. 기준면 77개 구간을 드릴 가공 후 거버와 대조했다. 6개 구간은 제외 영역 밖에 중심선이 없고 나머지 71개에서 중심선 공백은 0 mm다. 선폭을 반영한 공백도 27개에서 0개로 줄었다. 인접층 내부 64개 구간에서 중심선 최소 여유 61 µm와 가장자리 최소 여유 9.5 µm를 구분했다. 25 µm 이내에 경계에 닿을 수 있는 가장자리는 9곳이다. 접점 경계 5곳, 비인접 투영 2곳과 비아 인출부는 별도 검토한다.

E.1d 대비 비아 랜드 441개를 키웠다. 그중 107개는 중심도 옮겼다. 16개 넷의 선분 49개를 조정했고 고속 신호 선분 169개와 비아 19개는 유지했다. 8층의 비아 랜드 5,160개를 드릴과 대조했다. 지름 +50 µm, 추가 반경 손실 20 µm 가정에서 잔여 링이 3 mil 미만인 비아는 441개에서 0개로 줄었다. 25 µm 손실에서는 전부 미달한다. 207,690쌍 중 가장 좁은 공구 간격은 상대 위치 오차 반영 전 282.136 µm다. [보정값별 가공 여유](../review/environment.html#via-audit)에서 제조 조건의 영향을 비교한다.

E.1 회로의 테스트 CSV는 E.1 표기를 유지한다. B1.14-ME에서 3.3 V를 유지한 채 1.5 V만 중단한 기록을 구분한다. 기본 온도 조정용 R173 단독 교체와 TP7 잔류 전압 검토용 R173·R174 동시 교체는 서로 다른 실험이다. 합성 파형만 검증했다. X61 장착과 제작은 보류한다.

[E.1 검사 자료](manufacturing/a3-p2e.md)와 [실기동 계측법](manufacturing/a3-p2e-start.md)을 함께 본다. M1.2의 TP14와 TP15는 각각 J1.48과 J1.28에 독립적으로 연결된다. E.1 장착 검사에서 KiCad·BOM·CPL과 STEP의 300개 부품을 대조했다. J3 양면을 나눈 301개 검사 형상을 다시 읽었다. 48번의 저온 기동과 절전 복귀, 실제 장착 간격은 미확인이다.

## P2D-X5R 실장 시험

[부품 위치와 기동 비교](../review/index.html#p2d-x5r) · [검사표와 근거](manufacturing/a3-p2d-x5r.md) · [전원 해석](data/a3-p2d-x5r.json)

P2C·P2D의 C24 회로도에 중복된 기존 높이 0.65 mm 속성을 삭제하고 기본 1.00 mm, X5R 시험 0.95 mm를 확인했다. P2D 기본·X5R은 435개 넷과 실장 위치 296개, CAM 17개 가공 명령이 일치한다. 변경 패드 20개에서 동박·마스크·페이스트가 일치한다. ERC와 추가 DRC는 각 0건이다. B1.14-M에서 순차 충전 상한은 486.48 mA, U5와 U46 중첩은 오차 전 642.84 mA로 추정한다. 160 KiB 부팅 예시는 U46 지연을 5% 늘리면 100 ms를 초과한다. 실측 전 제작 보류다.

## B1.14-M 조립안과 R4.10-P2D

[현재 검증 및 시험표](manufacturing/b1-14-monitor.md) · [측정점과 접점 수 비교](../review/index.html#b1-14) · [검증 기록](data/b1-14-monitor.json)

B1.14 실크를 유지하고 R28·R29만 변경했다. 지그 ERC·DRC·미연결·회로도 불일치 0건, 11개 거버와 PTH·NPTH 형상 동일, IPC 접점 1,015개 단선·단락 0건이다. 양쪽 접지 동박을 해석한 전원 5핀·접지 14핀의 U33 계산 여유는 +49.89 mV다. 접점 불량, 전원 충전 중첩, Pi 열거 시각, 열·신호 무결성은 실측 전이다. 이 조합에는 B1.14-M ZIP의 냉기동·재기동·열 시험 자료를 쓴다.

## B1.14 기판 기준과 R4.10-P2D

[통합 화면](../review/index.html#b1-14) · [제조 출력 대조·전류와 접점 검토](manufacturing/b1-14-mini-por.md) · [STEP과 두께별 안착](bench-mechanical-design.md) · [전체 데이터](data/b1-14-mini-por.json)

B1.14는 4층 지그다. ERC·DRC·미연결·회로도 불일치 0건이며 5개 추가 검사도 통과했다. 11개 거버와 분리 드릴을 확인했다. 실장 133개와 197개 넷은 B1.13과 같다. 거버에서 재구성한 1,015개 IPC 접점에 단선과 단락은 없었다. 5개 전원 경로 모두 구리 저항이 줄었다. 순차 충전의 계산 예는 486.5 mA지만 U5·U46 동시 충전은 581.9 mA다. B1.14로 실제 파형을 측정하기 전에는 발주하지 않는다.

카드 R4.10-P2D는 8층, 435개 넷, 실장 296개다. [전원 중단 시험과 R173 변경](manufacturing/a3-reset-p2d.md)의 원래 기록은 B1.13 기준이다. B1.14 조합은 지그 ZIP에 포함한 전용 판정기를 사용한다.

## R4.10-P2C 시험판

[설계와 측정 지점](manufacturing/a3-reset-p2.md) · [검사 결과가 들어 있는 ZIP](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2.zip)

[P2B 거버 변경과 기동 전류](../review/index.html#p2-filter)에서 동박·마스크·페이스트·실크 개구와 652개 드릴을 확인할 수 있다. P2B에서 [P2C 기동 지연과 TP39](../review/index.html#p2-gate)를 반영하면서 C172 한 행의 품번과 용량을 바꿨다. 295개 실장 위치와 방향은 같다. TP39는 실장 제외 목록에 추가됐다. 초기 C24 패턴 변경 전 P2 대비 누적 BOM 10행과 CPL 16행이 바뀌었다. 기판 외형과 내층 6장의 동박 형상은 같다. 4,511개 트랙을 거버와 대조했다. C161.1이 기존 비아와 겹쳐 충전 도금 대상은 186곳이다. 기동 전류와 구성 시간은 계산값이다. 지그에서 부하 과도와 실효 용량, X61에서 실제 PERST#와 전압 복귀를 확인해야 한다.

기본 DRC·미연결·회로도 대조 및 18장 ERC 각 0건이다. J1의 양면 배치 영역과 J3의 실드 탭 속성을 바로잡고 검사 5개를 켰다. `Checks/extra-drc.json`의 경고는 0건이다. [나사와 프로브 여유](manufacturing/a3-reset-p2.md#체결부와-외부-시험점)는 네 가지 충돌을 넣은 별도 사본과 거버에서도 확인했다. P2는 아래 기준판 3종과 별도로 검사했다. U1의 381개 볼, CAM 428개 도체와 2,006개 검사점, STEP 실장품 295개를 대조했다. 온도 시험용 R173의 두 값에서 거버와 드릴 17개는 가공 명령이 같다. U7.2는 접지로 바뀌었으므로 B1.12에서 TP2와 R5.1을 측정한다.

[P2 장착 검사](a3-x61-fit.md)에서 오른쪽 체결 영역과 겹친 실크를 수정했다. 295개 실장품과 양면 296개 검사 위치를 대조했다. 감지망 3.561 mm와 입력 19.874 mm를 확인했다. 8층 거버로 계산한 입력 동박 용량은 공칭 25 µm 격자에서 3.037 pF다. `Checks/cap.json`은 두 망의 5개 조건을 비교한다. 7 pF 규격은 실장 카드에서 확인한다. `Checks/local.json`에 R138의 온도계수를 반영한 전원 해석을 기록했다.

## R4.10의 X61 전원과 PERST#

[접지와 전원 접점의 전류 분배](x61-slot-margin.md)를 13가지 연결 및 공급 조건, 6개 부하 구간에서 계산했다. 3.003 V 이상 전원 3접점과 접지 12접점에서 U46 단독 충전 시 U7은 3.00230 V다. U20의 복귀 여유는 +82.55 mV지만 호스트 HIGH 2.000 V는 U7까지의 전압 차이를 보상하지 못한다. 실제 기동과 절전 계측을 보류 사유로 유지한다. [조건별 계산값](data/a3-r410-slot.json) · [파형 검사](../scripts/check_x61_slot_capture.py)

## 추가 DRC

세 ZIP을 각각 풀어 KiCad 9.0.7에서 ERC, 모든 트랙 오류, 회로도 대조를 실행했다. 원본 설정에서는 세 보드 모두 오류, 경고, 미연결, 회로도 불일치가 각각 0건이다. 무시된 항목 다섯 가지를 임시 사본에서만 경고로 올려 검사했다. 부품 외곽선 누락, 외곽선 내부의 도금홀과 비도금홀, 부품 실장 유형, 풋프린트 필터다. DRC 개별 제외는 세 프로젝트 모두 0건이다.

| 보드 | 추가 경고 | 판정 |
|---|---:|---|
| A3 R4.10 | 2 | J1 카드 접점의 부품 외곽선 없음. J3 표면실장과 관통형 실드 혼용 |
| B1.12 | 0 | 추가 이상 없음 |
| M1.2 | 1 | J1 카드 접점의 부품 외곽선 없음 |

A3의 J3는 BOM과 CPL에 한 번씩 있다. 상면 18개 패드를 스텐실과 대조했다. 실드 도금 장공 4개는 양면 동박과 마스크에 있고 페이스트 및 스텐실에는 없다. **실드 탭 네 곳에 별도 납땜과 검사 공정을 지정한다.** J1은 52개의 카드 접점이며 A3의 실장 목록에서 제외했다. [삽입부 공차와 하우징 검사](a3-x61-fit.md)도 함께 본다.

KiCad Python에 Gerbonara와 Shapely를 준비하고 `python scripts/check_a3_b1_m1_drc.py --cli kicad-cli`를 실행한다. [재검사 수치](data/a3-b1-m1-supplementary-drc.json) · [검사 코드](../scripts/check_a3_b1_m1_drc.py)

## A3 NTC-RAMP R4.10과 B1.12

[네 부품 교체 시험](manufacturing/a3-ntc-r4.md#b112에서-네-부품을-교체하는-시험)은 **보류**다. C144·C147·C173·C24를 바꾼 임시 KiCad 사본에서 ERC·DRC·미연결·회로도 대조가 각 0건이다. 기본품과 434넷·294개 위치 및 방향·Gerber와 드릴 17개 가공 명령이 일치한다. 전원 5,760가지 조합을 계산했다. C24 후보의 2.378 µF 추정, JP1 3.3165 V에서 오차 포함 503.89 mA, 62 MHz의 설정 여유 −5.84 ns가 각각 기준에 미달한다. [전송량과 전류 비교](../review/index.html#r49-four) · [교체 위치](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-four.svg)

U43 공칭 대기 표시가 이전 470 pF에 고정되어 있던 오류를 바로잡았다. 현재 C144 220 pF에서는 2.651 ms다. 기존 지연 상한 계산은 실장값을 읽고 있어 바뀌지 않았다.

[카드 검증 자료](manufacturing/a3-ntc-r4.md) · [전압·전류·시간 비교](../review/index.html#ntc-r4) · [장착 검사](a3-x61-fit.md)

- [R4.10 리셋 입력](manufacturing/a3-ntc-r4.md#j122-리셋과-입력-한계)은 U7.5와 C5.1을 SLOT_3V3로 옮겼다. R4.9와 434개 넷을 대조하고 U7·C5·R4·R5의 11개 패드를 동박·마스크·페이스트·스텐실에서 확인했다. 입력 28.77 → 19.15 mm, 출력 32.68 → 13.29 mm다. 도금홀 6개 삭제, 2개 추가다. R5.2는 기존 접지 비아 위에 있으므로 U7.4와 함께 Type VII 가공 목록에 들어간다. [거버 비교](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-perst.svg)와 ZIP의 `Checks/R4-perst.json`을 참조한다.
- R4.8의 R3을 Q1으로 교체하고 GND 비아 1개를 추가했다. [상면 거버와 검증](manufacturing/a3-ntc-r4.md#j17-클럭-요청과-전원-차단)에서 핀 연결을 확인한다. R4.6 대비 기존 실장품 중 R22·R120·R171·R25와 R4·R5·U7의 CPL이 바뀌었다. 도금홀 8개 삭제, 5개 추가로 나머지 649개 홀과 슬롯이 일치했다. [전후 거버](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-edge.svg) · [비교 수치](data/a3-ntc-r4-edge.json)
- [R4.7과 R4.10의 양면 거버 비교](../review/index.html#r48-io1)에서 U6·R23·R171·R25의 패드 14개를 동박·마스크·페이스트·스텐실과 대조했다. U6.2와 R171.2가 공유하는 공칭 0.15 mm 비아는 8층에서 지름 0.39 mm다. 홀 가장자리에서 패드 가장자리까지 공칭 거리는 U6.2 0.075 mm, R171.2 0.195 mm다. U6.2의 마스크 개구 폭은 0.300 mm로 지름 0.390 mm 비아 동박의 양쪽 45 µm는 마스크 아래에 있다. R171.2 쪽은 개구 안에 들어온다. 실제 충전과 캡 평탄도는 확인 전이다.
- `Checks/RAMP-vias.csv`에서 두 이동 비아의 공구 지름을 32 µm 늘리면 이종 넷까지 남는 거리는 IO1 254.5 µm, IO2 244.0 µm다. 최소 동박 폭은 양쪽 모두 반경 손실 20 µm를 더 빼면 84 µm다. 이는 비아 링에 대한 계산이다. U6.2의 0.075 mm는 공칭 홀에서 납땜 개구 끝까지 거리다. 두 값을 구분해 제작사와 캡 도금, 홀 충전 및 마스크 정합을 확인한다.

- 8층, 회로도 18장, 434개 넷, 294개 실장이다. ERC·DRC·미연결·회로 불일치 각 0건이다. Gerber X2와 PTH·NPTH에서 IPC 접점 2,005개와 도체 427개를 복원했다. 단선·단락·미검사 섬 각 0건이다. R173만 바꿔도 가공 명령과 실장 위치는 같다.
- 2.5 V AUX 복귀 여유 3.54 mV, 100 ns 부하 제거 상한 여유 3.01 mV는 모델 결과다. 저항 50%, 리플 피크 10 mV에서 960개 조합 중 C23 3 µF 조건에 −0.96 mV가 있어 실효용량과 파형을 확인해야 한다. 고속선의 기준면 공백은 인출부를 제외하고 0 mm다. 접지 동박 투영 공백은 KELVIN 7개 조합에 남았다. SENSE_SERDES_2V5는 55.64 → 3.51 mm, 복귀 여유는 5.75 → 6.92 mV, 하강 검출 여유는 5.57 → 5.20 mV다.
- U5 PG는 R14.2와 U47.3에, U47.4는 U46.10에만 이어진다. C172 100 pF의 지연은 공칭 440 µs다. 모델에서 U5 잔여 충전과 C15 영향까지 뺀 시간은 146.93 µs다. CT 배선의 In6 중심선 기준면 공백은 0 mm다. U47의 동박·마스크·페이스트·조립 스텐실 각 6개를 대조했다. 빠른 재기동과 열 차단 시 잔류 전압은 실측 전이다.
- Mini 3.3 V 지그와 접점 52개를 대조했다. 빠른 기동 487.5 mA, 코어 310 mA에서 492.9 mA다. 두 충전이 겹치면 코어 300 mA에서도 586.5 mA다. X61 장착과 양산 승인은 보류한다.
- [커패시터 113개](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-lands.svg)의 동박 패드 226개, 마스크 226개, 조립 스텐실 개구 224개를 대조했다. R4.1 대비 커패시터 106개의 패드 크기가 달라졌다. R4.2 대비 R4·R5·R22·R23·R25·R26·R120·R171을 옮겼다. PTH 20곳을 삭제하고 9곳을 추가했다. 충전·평탄화·도금 대상 188곳에는 R23.1·R25.2·U6.2/R171.2·U22.7이 포함된다. 모든 실장품의 BOM 품번을 회로도 및 PCB와 맞췄다.
- C144만 470 pF로 되돌린 비교 조립도 434개 넷, 294개 실장 위치, 17개 가공 파일의 명령이 같다. 코어 310 mA 조건의 전류와 시작 지연 두 배 조건의 시간 모두에 여유가 있는 조합은 6개 중 없었다. 기본값은 C144 220 pF와 C173 10 nF다. [기동 비교](../review/index.html#r4-rt)

- [B1.12의 지연 기동 시험](../review/index.html#r47-reset)은 지그·카드 넷리스트에서 리셋과 CLKREQ# 9개 넷을 대조한다. 전원 상승 4종과 Pi 대기 3종을 계산했다. 동시 기동, 19.4 MHz, 비압축 56개 EBR 조건에서 Pi 대기 100 / 150 / 200 ms의 전송 후 해제 여유는 −53.958 / −19.950 / +30.050 ms다.
- [프레임별 계산과 계측 입력](../review/index.html#r47-transfer)은 7,562프레임과 EBR 56개를 개별 초기화한 712,082 B 소계를 적용한다. 19.4 MHz에서 기본 조립은 추가 1 ms를 남기면 169,273 B까지 전송할 수 있다. 이 조건에서 EBR 56개를 각각 초기화한 압축 하한은 228,114 B로 한도를 넘는다. ZIP의 R4-transfer.csv는 부팅 파형과 실제 읽기 구간을 연결한다.
- [C144·C173 동시 교체](../review/index.html#r46-trial) 조립도 ERC·DRC·미연결·회로 대조 0건이고 넷, 실장 좌표와 가공 명령이 같다. 기본 지그 전압 하한에서는 501.47 mA로 시험 한도를 넘는다. JP1을 3.37 V ±0.25%로 유지하는 경우 최대 494.10 mA로 계산된다. 별도 저속 기동 예는 100.563 ms이며 62 MHz의 40% 창은 5.84 ns 부족하다. 전체 기동 판정에는 LinkUp까지의 파형이 필요하다.
- [C167 비교](../review/index.html#r43-vin)에서 680 pF / **820 pF 기본** / 1 nF는 같은 기판을 사용한다. 초기 전류 계산은 552.5 / 455.6 / 384.2 mA, U2 저속 조건을 포함한 기동은 105.42 / 105.899 / 106.61 ms다. 지그와 U33의 선행 충전까지 합친 기본값은 491.3 mA다. 12 V 충전 전류 비율을 적용한 계산이며 3.3 V 계측은 남아 있다.
- [SPI 단축과 읽기 예산](../review/index.html#r43-spi)에서 7개 넷의 길이는 195.32 → 60.72 mm, 비아는 23 → 14개다. In2의 USB 전원 통과 폭은 양쪽 모두 298 µm다. 62 MHz의 40% 창에서는 설정 시간 5.84 ns가 부족하고 한 주기 창에서는 2.23 ns가 남는다. 실제 읽기 에지와 리셋 해제 시각은 측정 전이다.
- 이전 R4.6의 설계 생성 절차를 별도 작업 폴더에서 반복했다. 434개 넷의 핀과 부품 334개의 값·풋프린트·품번, 294개 실장 레코드, 거버 15개와 드릴 2개가 일치했다. KiCad가 다시 부여한 아퍼처 번호와 출력 순서는 달라 극성 구간별 도형을 대조했다. [볼 단위 공급원 검사](a3-fpga-ball-review.md)도 R4.10에서 다시 수행했다.

## 이전 NTC-RAMP-R2 순차 충전 시험판

[여덟 조립 조합](data/a3-ntc-b1-11-pairs.json)에서 각 ZIP의 회로도로 넷리스트를 다시 만들고 PCB·실장표를 대조했다. R2의 J1 52개 접점과 지그의 소켓·전원 패드 258개를 1.5 nF 및 10 nF 두 경우 모두 확인했다. 지그의 물리적인 링크 시험은 남아 있다.

기존 8층에서 U46, R183, C172를 추가하고 R180을 316 kΩ으로 조정했다. 18장 ERC·전체 배선 DRC·미연결·회로도 대조는 모두 0건이다. ZIP에서 다시 꺼낸 KiCad 원본으로 거버와 드릴 17개를 재출력해 제조 명령이 같음을 확인했다. 독립 CAM 검사에서 431개 논리 넷, 넷타이 적용 후 424개 도체, IPC 2,007개 검사점을 확인했다. 단선·쇼트·검사점 없는 도체는 0개다. BOM·CPL·STEP은 292개다. 기존 RAMP와 비교해 C24와 C147 두 품번만 바뀌었다. 도형의 그리기·지우기 순서를 유지한 채 각 극성 구간 안에서 대조한 15개 거버 도형 45,093개와 드릴 두 개의 가공 명령은 같다. ZIP의 `Checks/R2-change.json`과 `Rework/R2-locations.svg`에 결과와 실물 하면 방향을 표시했다.

B1.11 접점당 75 mΩ에서 순차 충전 443.7 mA, 빠른 조건 488.7 mA, 초기화 포함 시간 예 91.50~94.11 ms다. 빠른 조건에서 효율 70%이면 521.3 mA이며 75%에서도 충전이 겹치면 581.3 mA다. 지그 C12 10 nF에서 느린 입력을 가정하면 PERST# 해제 후 20 ms보다 최대 4.45 ms 늦다. 전압 복귀 여유가 최소 2.20 mV이며, 실측 전 발주를 보류한다. [거버·양면 3D·기동 시간 비교](../review/index.html#ntc-ramp) · [검증 조건과 한계](manufacturing/a3-ntc-ramp.md)

## NTC-AUX-EVAL 동시 충전 비교판

18장 ERC, DRC, 미연결, 회로도 비교, 독립 Gerber 검사에서 오류 0건이다. 429개 논리 넷에 보정 저항 3개의 6핀만 추가했다. IPC-D-356 접점 1,990개, 도체망 422개, PTH 660개, NPTH 2개를 확인했다. BOM·CPL·STEP은 289개다. 576개 표본에서 최소 상한 여유 3.383 mV, 65 mΩ에서 최소 복귀 여유 3.492 mV다. 시험판 입력 동박과 R12 공차를 반영했다. CT1·3·4를 330 pF로 맞춰 초기화 33 ms를 포함한 예는 94.79 ms다. B1 55 mΩ에서 기동 요구량은 바이어스 보정 시 492.2 mA, 명목 558.5 mA다. TPS22998은 계산용 후보로만 검토했다. 2.5 V 상한과 기동 전류는 실측 전이며 이 시험판은 발주 대상에서 제외한다. [전후 비교](../review/index.html#ntc-aux) · [상세 계산](manufacturing/a3-ntc-aux-pdn.md)

비아 수정 2판의 5,248개 거버 랜드를 층별로 대조했다. 홀 지름과 고속 신호 경로를 유지했다. 공구 지름 +40 µm와 반경 손실 20 µm를 가정할 때 3 mil 미달은 264 → 0개다. +50 µm에서는 437개가 미달한다. PCIe·REFCLK 18구간에서 단자 인출부 밖의 접지면 공백은 0 mm다. [거버 전후 비교](../review/index.html#aux-vias) · [배선과 공정 검사](data/a3-ntc-aux-vias.json)

## 이전 A3 NTC 초도 견적판

기본·소량 1 nF와 330 pF 시험 조립의 18장 ERC, 전체 트랙 DRC, 미연결, 회로도–PCB 비교를 다시 실행해 각각 0건을 확인했다. B1.11과 카드 넷리스트에서 95개의 충전용 커패시터를 대조했다. B1의 F.Cu와 F.Mask에서 R7 감지선과 TP8·9 개구를 확인했다. 첫 시험 0.50 A 기준에 대해 소량판 AUX 말기 요구량은 부하 가정에 따라 457–598 mA다. 측정 도구에는 합성 파형만 입력했다. [R173 열 여유 계산](../review/index.html#a3-r173)은 임계값·누락값을 포함한 10가지 입력으로 RFQ 열 판정 도구와 결과를 대조했다. [216개 기동 조건](../review/index.html#ntc-inrush) · [배선·용량·시간 계산](data/a3-ntc-inrush.json) · [판정 도구 테스트](../scripts/test_a3_ntc_inrush.py)

U33.5 MODE와 U2.1 EN/UVLO에 부하를 준 계산을 각각 U33.3 VIN1과 U2.5 IN으로 정정했다. 기본·소량 실장안 각각 18장 ERC, DRC, 미연결, 회로도 대조 0건과 429개 넷을 다시 확인했다. [슬롯·선택 전원과 B1.11 재계산](a3-ntc-slot-input.md) · [60개 조건과 두 해상도](data/a3-ntc-slot-input.json)

초도판의 [제조 파일 도체 복원](manufacturing/a3-ntc-outer-width.md#제조-파일에서-다시-계산한-연결)에서 422개 도체와 IPC-D-356의 1,985개 전기 접점을 대조했다. 단선·합선과 미등록 도체는 각각 0건이다. USB_TDO_1V8 단선과 U16 TCK 세 경로 합선을 메모리에 만들어 검출도 확인했다. [세 제조 출력 비교](data/a3-ntc-cam-connectivity.json)

8층·18장 프로젝트의 ERC·DRC·미연결·회로도 대조가 모두 0건이다. CAM 독립 재임포트에서 15개 Gerber와 PTH 661개·NPTH 2개를 대조했다. 신호 비아 92곳의 홀을 Ø0.15 mm로 조정했다. Type VII 대상은 패드와 겹치는 172곳과 마스크 근접 18곳을 합한 190곳이며, IPC-D-356 물리 전기검사는 켈빈 타이 일곱 곳을 적용해 422개 그룹·1987개 레코드를 갖는다. 조립 BOM·CPL과 전체 STEP의 실장 참조 286개가 일치한다. [공정 검토와 파일 안내](a3-ntc-push-pull.md#베어보드-전기검사와-조립-검토)

[외부 USB 주전원과 SerDes 동박](manufacturing/a3-ntc-usb-feed.md)을 수정한 뒤 85°C, 0.8 A에서 L4에서 U33까지의 전압 강하 계산값이 81.445 → 51.769 mV로 줄었다. 내층 공구 간격은 +32 µm에서 657곳 모두 9 mil 이상이지만 +40 µm에서는 37곳이 미달한다.

[서측 전원 수정](manufacturing/a3-ntc-west.md)으로 내층 전원 배선 141개를 42개 선분과 7개 동박 영역으로 정리했다. KELVIN_AUX_2V5 중심선의 접지 공백은 [후속 내층 수정](manufacturing/a3-ntc-inner-width.md)까지 반영해 2.046 → 1.937 → 1.720 mm로 줄었으며 [비아 보강 후](manufacturing/a3-ntc-ring-margin.md) 1.574 mm로 줄었다. 61개 비교 창에서 비아·카드 접속부를 제외한 중심선 공백이 늘어난 경로는 없었다. [트랙 5,460개 전수 대조](data/a3-ntc-overlap.json)에서 같은 넷의 직선 중심선 중복과 길이 0인 트랙을 모두 해소했다. 45.1°를 넘는 두 선분 접합은 0곳이고, 현행 [4,854개 선분 검사](data/a3-ntc-usb-feed.json)에서 45° 예외는 0개다. [PCIe와 귀환 경로](manufacturing/a3-ntc-returns.md)에서 데이터와 클럭 5쌍을 검사하고 In1 접지 구역을 같은 층에서 5개에서 1개로 연결했다. [U2 출력과 벅 입력의 구리면](manufacturing/a3-ntc-vin.md)에서 VIN_PROTECTED의 각도 예외 34개를 해소했다. [외층 재배선](manufacturing/a3-ntc-outer-width.md) 후 8층의 최소 선폭은 모두 0.1016 mm다. [각도와 위치](a3-track-angle-review.md) · [Gerber와 드릴 레이어](../review/index.html#ntc-cam)

## 비교용 A3 SPI 초도판

2차 개선에서 비아 174개의 층별 랜드를 확대하고 8개 동박 Gerber에서 층마다 650개 비아를 대조했다. 425개 넷, 실장 275개, 드릴·슬롯 656개, 5,453개 트랙·호를 확인했다. ERC·전체 DRC·회로도 대조·미연결은 각각 0건이다. Ø0.182/0.232 mm 공구 및 반경 손실 20 µm 모델에서 3 mil 미만 비아는 472 → 407개이며 Type VII는 95 → 87개다. [공정 여유와 출력 검증](manufacturing/a3-spi-via-rings.md) · [SPI 비교판 견적 ZIP](../review/a3-spi-bias/A3-SPI-FIRST-ARTICLE-RFQ.zip)

## X61 CN10 수동 계측 카드 M1.2

ERC, DRC, 회로도 대조, 미연결은 각각 0건이다. A3와 같은 접점 52개를 사용하며 독립 계측 접점 12개, GND 12개, 개별 NC 28개를 넷리스트에서 검증했다. 거버 9개와 Excellon 2개를 다시 읽어 양면 동박과 마스크, 0.25 mm 트랙 50개, 외곽, Ø0.30 mm PTH 17개와 Ø2.60 mm NPTH 2개를 대조했다. 도금홀로 두 면을 연결한 동박 형상에서 단자 68곳이 41개 그룹으로 분리됨을 독립 검증했다. [52핀 대조표](../review/x61-cn10-m1/Contacts.csv) · 무부하 실물 계측과 초도품 검사는 남아 있다. [계측 절차와 결과](manufacturing/x61-cn10-probe.md) · [KiCad·CAM·STEP ZIP](../review/x61-cn10-m1/X61-CN10-M1-ENGINEERING.zip)

## 이전 저상형 A3 273개 실장판 · TMP303C + TPS3898A

60 Ω 초도판의 R17·R19를 470 Ω으로 수정했다. 17장 ERC, PCB DRC, 회로도 대조 및 미연결은 각각 0건이다. 425개 넷과 273개 실장 위치를 확인했고, 독립 파서에서 Gerber 15개와 PTH·NPTH 형상 656개를 대조했다. 기본과 소량 옵션 및 두 리워크 검토 ZIP의 넷리스트에서 같은 LOW 스트랩을 확인했다. Mini Card의 빠른 리셋 해제 조건에는 기동 시간이 부족하며 X61에서 실제 시점을 계측해야 한다. [3쪽 벡터 회로도](../review/a3-direct-monitor/A3-60R-schematic.pdf#page=3) · [기동 시간](power-startup-timing.md#60-ω-초도판의-fpga-구성과-호스트-시간) · [초도 제작 검토 ZIP](../review/a3-60r-first-article-rfq.zip)

U1.J2·M2·M10의 접지 Type VII 비아 3곳에서 내층 랜드 8개를 Ø0.436 mm로 늘렸다. 인접 `DONE_BUF`의 Ø0.20 mm PTH 한 곳을 0.015 mm 옮겼다. 독립 CAM에서 보강한 플래시와 드릴·슬롯 656개를 대조했고, IPC-D-356의 해당 시험 좌표와 425개 넷이 원본과 일치한다. ERC·DRC·회로도 대조·미연결은 각각 0건이다. PCIe·REFCLK·USB의 기준면 검사 창 24곳에서 변화가 없었고, 실장품 273개의 BOM·좌표·STEP을 대조했다. +40 µm 공구·20 µm 반경 손실 기준으로 연결 동박의 3 mil 링 미달은 84 → 82곳이다. [변경 위치와 공차](data/a3-tps3898-done-via-lands.json) · [현행 초도 제조 검토 ZIP](../review/a3-60r-first-article-rfq.zip)

전환 중에도 총 300 mA와 TX 합계 60 mA를 지키는 두 램프를 계산하고 대표 파형을 직접 재생했다. 6개 구성에서 기본 120 Ω의 한계는 RX 감시 −4.22 mV, SERDES 상한 −4.98 mV다. FB3–FB5 60 Ω과 FB4·FB5 60 Ω에 C25 유효 24 µF를 가정한 구성은 계산 범위에서 양의 여유를 얻었다. 실제 소스 응답과 EMI·PCIe 시험으로 확인한다. [검토 화면과 원시 파형](../review/environment.html#a3-pdn-staggered)

TX T7·T10의 동시 부하 전달행렬을 실제 PCB에서 두 메시로 추출했다. 6개 실장 구성과 소스 5/35/45 mΩ, 각각 64개 비드 조합을 검증했다. 45 mΩ 기본판의 T10 감시 여유는 동기 램프 +7.62 mV, 분기별 최악 시점 상계 −7.86 mV다. T7의 1.045 V 하한 여유는 보수 상계에서 +11.32 mV다. 이 비교판의 회로·PCB와 제조 자료는 기존 시험 ZIP에서 열 수 있다. [두 볼 계산·그래프](a3-current-pdn.md#t7t10-분산-부하와-감시-판정) · [환경 검토](../review/environment.html#a3-tx-shared)

In5.Cu의 CORE 1.1 V 인입을 구리 포어로 바꾼 뒤 17장 ERC와 PCB DRC·회로도 대조·미연결을 재실행했다. 각각 0건이다. Gerber 15개와 PTH·NPTH 두 파일을 다시 읽었으며 변경 형상은 In5.Cu에 있다. 홀·슬롯 656개와 기준면 검사 창 60개, IPC-D-356 레코드 1,950개, FPGA 381볼, BOM/CPL 및 조립 STEP을 대조했다. [변경 전후 확대](../review/a3-direct-monitor/a3-core-in5-comparison.png) · [좌표와 검사 결과](data/a3-core-in5-review.json)

In1 및 In6에서 Type VII 비아 65곳의 랜드 104개를 보강했다. 독립 거버에서 변경 직경을 확인했고 나머지 13개 거버 층과 홀·슬롯 656개는 형상이 일치한다. 60개 검사 구간의 동박 면적 비율은 일치하고 새 중심선 공백은 없다. In1·In6의 양의 GND 영역은 각각 하나다. `HOST_TX_N`의 보조 GND 비아와 기준면의 겹침은 각 층에서 0.090612 → 0.110498 mm²로 늘었다. 전후 PCIe 길이·쌍 내 편차, FPGA 381개 볼 넷과 부품 실장 정보를 대조했다. [보강 위치](../review/assets/manufacturing/a3-tps3898-reference-ring-map.svg) · [검증 수치](data/a3-tps3898-type-vii-layer-rings.json)

In2–In5에서 Type VII 82곳의 동박 랜드 221개를 보강했다. 4개 내층 거버의 ViaPad 직경을 대조했고 양면 동박, In1·In6 기준면, 마스크·페이스트·실크·외곽 및 홀·슬롯 656개는 이전 형상과 일치한다. 보정 공구 +40 µm와 반경 손실 20 µm를 적용한 연결 동박 모델의 미달 비아는 101 → 93곳이다. 기준면 60개 구간, PCIe 배선 길이·쌍간 편차, U1 381개 볼의 연결 및 ERC·DRC·미연결·회로도 대조를 확인했다. [층별 보강 지도](../review/assets/manufacturing/a3-tps3898-inner-ring-map.svg) · [층별 제조 검토](manufacturing/a3-tps3898-rfq.md#층별-환형-링)

U1의 솔더마스크 정합을 확인할 C1 패널 쿠폰을 추가했다. 제품 회로도와 PCB는 유지했다. 쿠폰 DRC와 미연결은 0건이다. 독립 Gerber·Excellon 검사에서 Ø0.300 mm 개구 32개, Type VII 드릴 16개, 내층 플래시 96개와 에지 센서 8개를 확인했다. 합성 X·Y 오프셋으로 계측식과 부호를 검산했다. 실제 패널 쿠폰 및 A3의 광학 검사값은 초도품에서 기록한다. [C1 측정 절차](manufacturing/a3-c1-mask-coupon.md) · [C1 거버·드릴·KiCad ZIP](../review/a3-c1-mask-coupon.zip)

Type VII 16개 비아의 내층 플래시 80개를 보강했다. 6개 내층 Gerber에서 직경을 대조했고 656개 홀·슬롯, 두 외층 동박 및 7개 동박 외 Gerber의 형상은 이전과 일치한다. 외층 완성 홀과 내층 보정 공구를 각각 적용한 모델에서 Type VII 미달은 플래시 기준 117 → 111곳, 연결 동박 기준 117 → 101곳이다. 모든 층을 보정 공구로 비교한 판정은 117곳이다. 60개 기준면 검사 구간의 중심선과 동박 면적 비율은 비교 오차 0.000001 이내다. [층별 제조 검토](manufacturing/a3-tps3898-rfq.md#층별-환형-링)

Type VII 비아 30곳의 동박 랜드를 보강했다. Ø0.190/0.240 mm 공구 및 반경 손실 20 µm 모델에서 3 mil 환형 링 미달은 **147 → 117곳**이다. 8개 동박 Gerber와 IPC-D-356에서 새 랜드 직경을 대조했다. 656개 홀·슬롯, U1 솔더마스크·페이스트, 양면 실크와 외곽의 형상이 일치한다. 기준면 60개 구간의 중심선 공백은 같고, 검사 창 동박 비율의 최대 차이는 0.0000001이다. ERC·DRC·미연결·회로도–PCB 대조는 각각 0건이다. [보강 위치와 공구별 전후 비교](../review/assets/manufacturing/a3-tps3898-type-vii-rings.svg) · [검증 수치](data/a3-tps3898-type-vii-rings.json)

보정 공구 간격이 부족한 저상형 A3 비아 12곳을 옮겼다. Ø0.190/0.240 mm 공구를 대입한 Excellon 검사에서 최소 홀 간격은 **0.260 → 0.294655 mm**, 11 mil 미만은 **10 → 0쌍**이다. Type VII 168곳 중 이동한 4곳은 연결되는 실장 랜드를 양면에서 대조했다. 변경 트랙은 기존 선폭을 사용하며 새 비정각 선분과 두 트랙 접점의 45.1° 초과 굽힘은 0건이다. 전체 ERC·DRC·미연결·회로도 대조도 0건이다. [변경 좌표와 검사 결과](data/a3-tps3898-hole-spacing.json) · [제작 공정 조건](manufacturing/a3-tps3898-rfq.md#pcbway-상세-공정과-보정-공구-대조)

기준면 60개 구간에서 검사 중심선 공백은 이전과 같다. USB 크리스털 출력선 `USB_XO`의 하면 검사 창은 접지 동박 비율이 96.32%에서 96.09%로 변했고, 중심선 공백은 0 mm다. U11 노출 패드에 겹치는 접지 비아는 6개다. IPC-D-356은 기존에 대조한 비아 마스크 상태 필드를 유지하고 Excellon과 같은 12개 이동 좌표를 반영했다. [드릴 전후 확대](../review/assets/manufacturing/a3-tps3898-hole-spacing.svg) · [환경 검토](../review/environment.html)

U1의 Ø0.40 mm 동박과 381개 볼 중심을 유지하고 마스크·페이스트 개구를 Ø0.30 mm로 수정했다. 독립 Gerber 재읽기에서 개구가 변경된 위치는 U1의 마스크 및 페이스트 각 381개다. Type VII 환형 동박 21곳을 추가 보강하고 같은 설계의 양면 배치·드릴·고속 기준면을 검증했다. [볼 랜드 설계와 스텐실](a3-fpga-ball-review.md#pcb-납땜-랜드) · [제조 검토 ZIP](../review/a3-tps3898-cam-assembly-rfq.zip)

해당 273개 실장판의 설계 ZIP과 견적 ZIP에는 같은 Gerber 15개와 Excellon 2개가 들어 있다. Gerbonara는 두 Excellon 파일에서 절대좌표 명령 `G90`의 헤더 위치를 경고했다. 독립 파서로 PTH 654개·NPTH 2개를 읽어 KiCad 원본의 위치, 크기, 슬롯 형상과 대조해 656개가 모두 일치했다. [CAD·CAM 검토 페이지](../review/index.html#current-a3)

Ø0.200 mm 비아 51곳에서 동박 랜드를 Ø0.400 → Ø0.430 mm로 확대했다. Gerber 15개, PTH·NPTH와 IPC-D-356을 다시 출력해 8개 동박층의 랜드와 드릴 656개를 대조했다. PCB 기하에 대한 ERC·DRC·회로도 대조·미연결은 각각 0건이다. B1.1의 DUT WAKE#와 Pi 검출선을 따로 검사하도록 기동 감사도 갱신했다. [비아 공정 검토](manufacturing/a3-tps3898-rfq.md#pcbway에-확인할-가공-조건) · [A3·B1 기동 감사](data/a3-low-profile-pcie-startup-audit.json)

Ø0.150 mm 비아의 랜드 10곳을 Ø0.350 → Ø0.380 mm로 확대했다. 내·외층 Gerber 8개에서 변경된 플래시를 확인했고 드릴 홀·슬롯 656개, Type VII 168개, 실장 273개는 동일 좌표로 대조했다. IPC-D-356은 10개 비아의 랜드 직경 변경을 반영한다. PCIe·REFCLK·USB 24개 검사 구간에서 기준면 중심선 공백 증가는 0 mm였다. [수정 위치와 제조 여유](manufacturing/a3-tps3898-rfq.md)

편집 원본의 17장 ERC, PCB DRC, 회로도–PCB 대조·미연결 및 외곽·접점 검사를 다시 실행했다. ERC·DRC·불일치·미연결은 각각 0건이다. XML 넷리스트에서 313개 부품과 425개 넷의 핀 집합이 검토 ZIP과 일치했고, J2–U16–FPGA 분리, R59, USB D−/VBUS 분리, U12 OUT1–U30 경로를 확인했다. 15개 Gerber·홀과 슬롯 656개·Type VII 168곳 및 실장 BOM/CPL/STEP 273개는 같은 8층 PCB 기준이다. [KiCad·검사·CAM ZIP](../review/a3-direct-monitor/A3-TMP303C-TPS3898-ENGINEERING.zip) · [제작·조립 검토](manufacturing/a3-tps3898-rfq.md)

현행 8채널 저전압 문턱과 감지점의 동박 경로를 다시 확인했다. BGA 감지점 6개의 실제 중첩, NT8의 TP7 쪽 분기 및 CORE의 C71.1 분기를 검증했다. A3 30곳과 B1 8곳의 프로브 넷·면·좌표를 대조했다. [전원 감시와 계측](a3-power-monitor-review.md)

U1의 381개 볼과 공급원에서 연결된 전원·접지 136개, 고립 랜드 222개를 현행 저상형 PCB에서 다시 검사했다. 4·7·8·14–17쪽 벡터 도면은 현행 검토 ZIP에 있다. [FPGA 연결과 NC·RESERVED](a3-fpga-ball-review.md)

## U46 센서 쪽 감지 검토본의 재검사

별도 U46 패키지를 푼 뒤 KiCad 9.0.7에서 17장 ERC, DRC, 미연결 및 회로도–PCB 대조를 재실행했다. 각각 0건이다. 공급·감지 트랙 25개 개별 개방, Gerber 15개와 드릴·슬롯 663개, 실제 SMT 랜드에 걸친 홀 167개, 구매 BOM/CPL/STEP의 실장 부품 281개를 확인했다. J3 슬롯과 SMT 랜드의 0.15 mm 미만 간격은 0건이다. 검토한 PCIe·USB·REFCLK 트랙과 비아 187개 및 기준면 검사가 유지됐다. [U46 회로·배선·CAM 검증](a3-thermal-rail-trial.md#센서-쪽-전원-단선-검증) · [검토 ZIP](../review/a3-direct-monitor/A3-thermal-window-routed-review.zip)

U46의 비아 랜드 102곳을 Ø0.030 mm 확대하고 8개 동박층의 Gerber에서 위치와 크기를 확인했다. 홀·슬롯과 동박 외 7개 Gerber 층의 형상은 전후 일치했다. 기존 검토본과 비교한 기준면 검사창 60개의 측정값이 유지됐다. 보정 공구와 20 µm 등록·식각 손실을 가정한 모델에서 3 mil 환형 링 미달은 598→496곳이다. [좌표별 공정 검토](manufacturing/a3-tps3898-rfq.md#u46-검토본의-비아-공정-여유)

## A3 60 Ω 비드 비교 조립본

FB3–FB5를 TDK MPZ1608Y600BTD25로 교체한 조립본에서 17장 ERC, PCB DRC, 미연결과 회로도 대조는 각각 0건이다. 425개 넷, 273개 실장 좌표, 거버 15개, 홀·슬롯 656개와 IPC-D-356 전기 검사 레코드 1,950개를 기본판과 대조했다. 세 비드의 최대 외형 STEP은 라미네이트 하면에서 1.035 mm 돌출한다. 실물의 과도응답, EMI·PCIe와 기구 공차는 초도품에서 확인한다. [KiCad·BOM/CPL·CAM·STEP](../review/a3-direct-monitor/A3-FB3-FB5-60R-REVIEW-ONLY.zip) · [부품과 C25 검토](manufacturing/a3-60ohm-comparison.md)

현행 C25 품번의 전형 곡선을 반영한 17.03 / 19.25 µF에서 세 비드 60 Ω 비교 조립의 최저 U43 감시 여유는 +5.32 / +5.46 mV, 1.155 V 상한 여유는 +4.03 / +4.09 mV다. 기본 120 Ω의 두 여유는 모두 음수다. 18개의 최악 부하 파형을 직접 다시 적분했고 총 300 mA 및 TX 합 60 mA 제한을 확인했다. 비교 조립 패키지에 새 계산을 포함했으며, 425개 넷과 실장 273개, 거버 15개 및 홀·슬롯 656개를 재대조했다. 실물 리플과 링크 확인은 초도품에서 수행한다. [계산 결과](data/a3-c25-load-margins.json) · [비교판 KiCad·CAM ZIP](../review/a3-direct-monitor/A3-FB3-FB5-60R-REVIEW-ONLY.zip)

초도 제작 견적 ZIP은 FB3–FB5를 모두 60 Ω으로 지정했다. XML 넷리스트와 구매 BOM을 대조하고 실장 273개의 좌표·회전을 확인했다. 비교 기준과 15개 거버의 좌표·형상 명령, Excellon의 도구·좌표, IPC-D-356을 대조했다. C1 마스크, C2 비아 단면·홀 간격, C3 키·골드핑거 검사 쿠폰을 같은 파일에 담았다. C2의 드릴 32곳과 8층 랜드 256곳은 Gerber와 Excellon을 다시 읽어 대조했고 DRC·미연결은 각각 0건이다. [초도 제작·조립 견적 ZIP](../review/a3-60r-first-article-rfq.zip) · [업체 전달 명세](manufacturing/a3-tps3898-factory-rfq.md) · [C2 단면 위치](../review/assets/manufacturing/a3-c2-section-map.png)

현행 A3의 USB 벅 U32에서 입력 루프와 접지 인출을 다듬었다. ERC·DRC·회로도 대조·미연결은 각각 0건이다. 독립 CAM 대조에서 B.Cu의 국부 선분만 바뀌었고 높이·실장 위치와 홀·슬롯은 기존과 일치한다. [U32 전후와 측정값](emi-noise-layout.md#현행-u32-입력-루프와-접지-인출) · [검증 JSON](data/a3-u32-input-loop.json)

C3에서 제품의 양면 52개 접점과 개별 마스크 개구, 삽입부 직선과 호를 독립 Gerber 파서로 대조했다. IPC-D-356의 52개 독립 접점은 핀 번호·면·좌표가 KiCad와 일치한다. 쿠폰의 DRC와 미연결은 모두 0건이다. 도금, 모따기, 전기 절연과 소켓 와이프는 같은 패널의 초도품에서 측정한다. [C3 양면과 측정점](../review/index.html#a3-c3-contact-edge) · [검사 명세](manufacturing/a3-c3-edge-coupon.md)

### A3 부하 스텝 보드 L1

ERC, DRC, 회로도 대조, 미연결이 각각 0건이다. 17개 동박 랜드·마스크, 11개 페이스트 개구, Ø0.30 mm 도금홀 5개 및 외곽 8개 구간을 거버·드릴에서 독립 판독했다. 조립 STEP에서 FR-4 본체와 SMT 표준 모델 5개의 위치 및 보드 홀을 대조했다. 현행 A3와 60 Ω 비교판의 부하·전압 계측 패드 9쌍도 대조했다. 실제 펄스의 10–90% 시간과 계측 리드의 영향은 실물에서 확인한다. [L1 검사 결과](../review/a3-pulse-load/validation.json) · [KiCad·CAM·BOM/CPL·STEP ZIP](../review/a3-pulse-load/A3-L1-PULSE-LOAD-ENGINEERING.zip)

## B1.9 독립 호스트 벤치 검증

B1.9의 9장 ERC, 4층 DRC, 미연결 및 회로도 대조는 각각 0건이다. 176개 넷, 독립 CAM의 Gerber 11개·PTH 489개·NPTH 10개, 108개 실장품의 BOM·좌표·STEP을 대조했다. 현행 국부 저전압 모델은 U17에 10 ns를 배정한다. 12 V가 1 V/µs로 내려갈 때 492.8 ns, 0.5 V/µs일 때 899.7 ns로 계산된다. 계산과 CSV 판정 도구를 제조 검토 ZIP에 포함했다. 합성 파형으로 공급원 선행 경보, 첫 레일 이탈, 500 ns 경계 및 리셋 유지시간 판정을 확인했다. 실제 500 ns 및 REFCLK 복귀 시험은 JC1에 P2를 장착해 계측한다. [제조 검토 ZIP](../review/b1-source-power-good/B1.9-CEM-ENGINEERING.zip) · [검증 데이터](data/b1-source-power-good-checks.json) · [B1.9 파형 판정](manufacturing/b1-source-power-good.md#동기-파형-csv-판정)

B1.10 배포 ZIP을 다시 연 결과 10장 ERC·4층 DRC·미연결·회로도 대조가 모두 0건이다. ZIP의 검증 기록은 191개 넷, 변경 구역 CAM 패드 72개, 도금 516개·비도금 10개 홀, 실장 123개와 주문 품번 65종을 포함한다. U18 바이패스 전원 트랙은 1.746 mm다. U5·U6는 폭 0.20 mm의 0.50 mm DVCC 연결로 전원 정상 출력을 푸시풀 구동하며 R22·R27은 22 kΩ 풀다운이다. 499 Ω + 68 Ω을 적용한 12 V 0.5 V/µs, 10 mV 오버드라이브 모델은 493.7 ns다. 실물 파형은 초도 조립품에서 확인한다. [검사와 제조 ZIP](../review/index.html#b1-12v-monitor) · [회로·공차 계산](manufacturing/b1-12v-monitor.md) · [B1.10 Mini·CEM 전체 조립](bench-mechanical-design.md#b110-전체-조립)

P2 계측 카드의 ERC·DRC·미연결·회로도 대조는 각각 0건이다. 독립 CAM에서 Gerber 9개, PTH 17개, 36개 골드핑거와 외곽을 대조하고 STEP의 홀을 확인했다. 무부하 전압 감지는 A2/A4에서 분기하고 REFCLK 두 선은 각각 6.404 mm다. 실물 파형은 초도 조립품에서 수집한다. [P2 검증 결과](../review/b1-cem-power-p2/validation.json) · [계측 절차](manufacturing/b1-cem-power-probe-p2.md)

B1.9 캐리어의 Mini·일반 PCIe 전체 조립 STEP을 확인했다. JG1의 수직 작업 외형과 전선 출구 외형에서 JP2까지의 명목 최단 거리는 각각 2.48 mm, 3.35 mm다. Mini 삽입부와 JM1 STEP의 겹침은 실제 접점 변형과 체결을 확인할 항목으로 기록했다. [B1.9 조립 STEP과 측정값](bench-mechanical-design.md#b19-전체-조립과-jg1-작업-공간)

## B1.8 독립 호스트 벤치 검증

B1.8의 8장 ERC, 4층 DRC, 미연결 및 회로도 대조는 각각 0건이다. 171개 넷과 178개 PCIe·REFCLK 배선 요소, 11개 Gerber, PTH 461개·NPTH 10개, 실장 97개와 조립 STEP을 대조했다. 12 V 하강 1 V/µs에서 모델값은 482.8 ns이며 0.5 V/µs에서는 889.7 ns다. TFAIL은 P1과 소켓 A11에서 실측한다. [제조 검토 ZIP](../review/b1-cem-low-overdrive/B1.8-CEM-ENGINEERING.zip) · [검증 데이터](data/b1-cem-low-overdrive-checks.json) · [실측 절차](manufacturing/b1-cem-low-overdrive.md#타이밍-모델과-실측)

## B1.2 독립 호스트 벤치의 재검사

JC1용 수동 계측 카드 P1은 ERC, DRC, 회로도 대조, 미연결 각 0건이다. 거버에서 접점 36개, 양면 동박과 마스크, 하면 접지 포어, 외곽을 대조했다. Excellon의 도금홀 17개는 PCB와 STEP 모두에서 좌표와 지름이 일치한다. 세 레일 부하, 삽입과 온도는 초도 실물로 확인한다. [P1 검사 결과](../review/b1-cem-power-p1/validation.json) · [P1 제조 검토 ZIP](../review/b1-cem-power-p1/B1-CEM-P1-ENGINEERING.zip)

B1.2의 5장 ERC, DRC, 미연결과 회로도–PCB 대조는 각각 0건이다. 부품 67개와 패드 369개, Kelvin 접속 10개, 두 WAKE# 경로와 두 PERST# 게이트를 대조했다. Gerber 11개, PTH 310개·NPTH 10개 및 리셋용 신규 랜드 24개의 상면 동박·마스크·페이스트를 독립 파서로 대조했다. B1.1 대비 고속 구리 요소 192개와 기판 외곽이 일치한다. 두 소켓은 각각 전기 x1이며 Pi 5와 FFC 한 개로 선택한다. 먼저 검증된 Endpoint로 두 경로를 따로 시험한다. [B1.2 거버·조립 검토 ZIP](../review/b1-cam-assembly-rfq.zip) · [실물 기동 순서](a3-b1-bring-up.md) · [고속 배선과 새 랜드 CAM 대조](data/b1-reset-cam.json)

REFCLK 계측을 위해 기존 트랙에 솔더마스크 개구 네 곳과 실크 두 곳을 추가했다. 다시 내보낸 11개 거버 중 동박 4층, 페이스트 양면 및 외곽의 형상은 이전판과 일치한다. PTH 310개, NPTH 10개와 기존 43개 실장 위치도 일치한다. KiCad ERC·DRC·미연결·회로도 대조는 각각 0건이다. [상·하면 계측 위치](interface-bench.md#refclk-계측) · [마스크 정합 민감도와 CAM 대조](data/b1-refclk-probe.json)

## 메인 브랜치 TPS2553 A3와 B1 검사 이력

이 절의 A3 수치는 TPS2553가 실장된 메인 브랜치 판본에 해당합니다. 이 브랜치의 TPS259470A 저상형 및 TMP303C 시험판 검증은 각 검토 ZIP과 문서에 있습니다. [저상형 A3와 TMP303C 결과](a3-u2-low-profile.md)

KiCad 9.0.7에서 A3 17장과 B1 5장의 ERC, DRC, 회로도–PCB 대조 및 미연결을 다시 검사했습니다. 두 프로젝트 모두 각 항목 0건입니다. A3 현행 Sheet 2와 조립 BOM은 U8을 `TPS3808G18DRVR`로 지정하며, 조립 STEP에서 하면 WSON 몸체 높이는 0.82 mm입니다. Sheet 10과 조립 BOM의 U31은 TPS2553DRVT입니다. U31의 하면 동박 및 마스크 랜드 7곳을 대조했습니다. Sheet 11과 BOM의 U40은 TPS22919DCKR이고 U40·C93 랜드 8곳을 하면 Gerber 구리와 마스크에서 대조했습니다. Sheet 12와 조립 BOM의 U14는 93LC56BT-E/MNY입니다. U14의 동박 및 마스크 랜드 아홉 곳, U1 랜드 381곳, 드릴과 장공 651곳을 각각 대조했습니다. B1은 실제 JC1 164개 핀의 넷을 검토 ZIP과 대조했습니다. X61 장착 공간, PCB 제조 공정, 벤치 채널과 전력은 실물 검증이 남아 있습니다. [현행 A3 원본·검사](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip) · [현행 B1 원본·검사](../review/b1-cam-assembly-rfq.zip) · [검증 재실행](review-guide.md#재생성)

## 2026-12-09 메인 브랜치 자료 대조

| 원본에서 다시 내보낸 항목 | A3 | B1 |
|---|---|---|
| 회로도 PDF 및 XML 넷리스트 | 17장의 렌더, 308개 부품, 420개 넷의 핀 연결 일치 | 5장의 렌더, 53개 부품, 132개 넷의 핀 연결 일치 |
| Gerber X2 및 Excellon | 15개 층 파일, 도금·비도금 2개, 홀·슬롯 651개 | 11개 층 파일, 도금·비도금 2개, 홀·슬롯 292개 |
| 구매 BOM과 실장 좌표 | 269개 참조번호의 위치·면·회전 일치. J1/J2는 기판 동박 접점 | SMT 25개·관통홀 4개의 위치·면·회전 일치 |
| 조립 STEP | 실장 부품 269개가 CPL과 일치 | SMT·관통홀 29개가 CPL과 일치 |

기존 리뷰의 A3 넷리스트는 309개 부품과 422개 넷을 담은 기준판입니다. 이 파일은 과거 전원·필터 검증의 입력으로 쓰이며, 현행 검토 ZIP의 넷리스트는 새 KiCad 내보내기와 부품 값·MPN 및 넷별 핀에서 일치합니다. 현행 Sheet 17에는 구리 넷타이 7개와 CORE_1V1의 직접 감지 분기 한 곳이 있습니다.

거버/드릴 파싱 후 동박·마스크·페이스트·실크·외곽 도형과 홀·슬롯을 검토 ZIP에 대조했습니다. A3 CAM 견적 ZIP의 Type VII 목록은 서로 다른 좌표 166개이며 0.15 mm 39개와 0.20 mm 127개입니다. 전체 Ø0.15 mm 설계 홀은 140개이며 최신 도구 지름별 복제판의 검사를 다시 기록했습니다. [드릴 보정 검토](manufacturing-estimate.md#보정-드릴과-두-랜드-규격의-치수-여유)

KiCad 9.0.7의 IPC-D-356에서 비아의 솔더마스크 필드에 잘못된 값이 출력됐습니다. 각 비아를 PCB의 좌표와 일대일로 대조해 A3 645개와 B1 107개의 해당 필드를 양면 텐팅 설정과 맞췄습니다. 두 파일의 넷·좌표·드릴 및 패드 레코드는 새 KiCad 출력과 일치합니다. A3 조립 STEP에서 실장 부품 269개와 하면 높이를 다시 확인했습니다. 미니 슬롯 장착 높이를 넘는 U2가 하나 남아 있습니다. B1 MINI·CEM 조립에는 50 mm 이하 FFC의 명목 경로가 포함되며 실제 케이블과 DUT 체결은 실물에서 확인합니다. [TPS2553 A3 검토 ZIP](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip) · [B1 검토 화면](../review/index.html#overview) · [U2 시험판과 X61 장착 검토](a3-x61-fit.md#남은-하면-부품)

## 2026-09-05 A2·B0.1 통합 시각·CAM·3D 검토 이력

2026-09-05. [통합 검토 화면](../review/index.html)은 실제 CAD에서 출력한 회로도 14장, 3D 렌더 6개·STEP 2개, Gerber·Excellon 재읽기 결과를 모았습니다. [사용법과 재생성 절차](review-guide.md), [3D 근거](3d-review.md), [아트워크 근거](artwork-review.md)에 검사 범위를 구분했습니다.

| 당시 감사 항목 | 가속카드 A2 | 벤치 B0.1 |
|---|---:|---:|
| 회로도 페이지 | 9 | 5 |
| 부품 / 번호 있는 패드 | 153 / 772 | 53 / 327 |
| ERC 오류·경고 / DRC 위반 / parity | 0 / 0 / 0 | 0 / 0 / 0 |
| 미배선 연결 | **456** | **124** |
| track / via | 9 / 3 | 0 / 0 |
| PCIe·REFCLK track | **0** | **0** |
| Gerber X2 층 파일 | 13 | 11 |
| PTH / NPTH 드릴 | 3 / 2 | 175 / 10 |
| CAM 외곽 경계와 CAD | 0.01mm 이내 일치 | 0.01mm 이내 일치 |
| CAM 드릴 개수와 CAD | 일치 | 일치 |
| 모델 파일 누락 / stock 모델 설정 불일치 | 0 / 0 | 0 / 0 |

가속카드 첫 페이지의 8개 시트 상자에 페이지 번호·기능·포함 회로와 global label 연결 설명을 넣었습니다. 이 표시 변경 전후의 **153개 부품·311개 net·772개 핀 연결이 동일**함을 별도로 확인했고 ERC 오류·경고는 0건이었습니다. PDF 9장과 5장을 렌더한 총 14개 미리보기는 실제 페이지 번호·원본 회로 파일명을 대조했습니다.

3D는 A2 stock 139개·패키지 대응 제3자 모델 1개·비대상 13개, 벤치 stock 27개·제조사 모델 2개(TE JM1, Samtec JC1)·비대상 24개입니다. U1의 3D 파일은 DigiKey/Ultra Librarian의 LFE5U용 동일 BG381 패키지 모델이며 전기 품번 LFE5UM을 대체하지 않습니다. [라이브러리 취득 및 패키지 근거](library-sources.md). JC1의 164개 접점 중심과 PCB 패드의 최대 차이는 0.0054mm, 위치결정 핀은 0.0086mm 이내입니다. 고객 도면과 모델 사이의 일부 외곽 치수 차이는 별도 확인 항목입니다. A2 stock 수에는 DNP R1/R2가 포함되며 조립 렌더·STEP에서는 제외했습니다. 모델별 출처와 적용 범위는 [3D 검토](3d-review.md)에 기록했습니다. PCB와 부품 모델의 장착면·기본 방향·대략적인 위치를 확인했지만 모든 모델 쌍의 정밀 충돌 검사는 수행하지 않았습니다. X61 내부와 Pi 5·FFC·삽입 DUT·지지대·베이스플레이트를 포함한 전체 조립 검증도 남아 있습니다.

Gerber와 Excellon은 Gerbonara로 다시 읽었습니다. 파서 경고는 감사 JSON에 보존했고 외곽·드릴 대조 통과를 전체 aperture·조립·DFM 검증으로 확대하지 않았습니다. 두 보드 모두 **nominal 두께만 있고 제조사 적층 구조와 PCIe 길이·skew·임피던스 배선 제약은 미확정**입니다. Default netclass clearance 0.2mm는 존재합니다. USB-C 상세 회로는 CAD 구현 전이며 PG 사슬의 완전한 brownout 보호도 완료하지 않았습니다.

CAM 파일은 **REVIEW_ONLY / NOT_FOR_FABRICATION**입니다. 이전 형상 검토 이력은 [fabrication.json](../review/data/fabrication.json)과 [models.json](../review/data/models.json)에 있습니다. 통합 화면의 일반 빌드는 원본 및 출력 hash·자산 존재를 검사하며, `--draft`는 이 조건을 완화하는 화면 개발용 옵션입니다. 출력 파일의 존재와 검사 성공은 제작 승인이나 실물 PCIe 동작을 뜻하지 않습니다.

## B0.1 — 인터페이스 벤치

2026-09-05, KiCad 9.0.7. 회로도 5장 / 53부품 / 327패드 대조 통과, ERC 오류·경고 0, 배치 DRC 위반 0, parity 0. **track 0 / 미배선 124건**. 두 슬롯의 독립 host TX/RX·clock, FFC 5V에서만 공급되는 DET_WAKE 3.6kΩ/6.8kΩ 분압기, DUT 전원 분리, presence, 고속 TP 분기 부재를 검사했습니다. B0 전체 핀 그룹과 비교해 DET_WAKE의 명시적 변경 외 연결이 유지되는지도 확인했습니다. Linux 호스트 실제 동작·드라이버·PCIe 링크·전력은 실물 시험 전입니다.

## A2 PCB 하드웨어 이력

2026-09-05, KiCad 9.0.7. 당시 A2 검증 스크립트의 실행 결과입니다.

| 검사 | 결과 |
|---|---|
| 회로도 | 9장 파싱 및 SVG/넷리스트 내보내기 성공 |
| ERC | 오류 0 / 경고 0 |
| PCB 배치·현재 copper DRC | 위반 0 |
| 회로도–PCB parity | 문제 0 |
| 미배선 연결 | **456건 — 배선 미완료** |
| 넷리스트–패드 대조 | 153개 부품, numbered pad 772개 일치 |
| FPGA 핀 검증 | 381볼 집합, 전원/GND/NC 및 핵심 인터페이스 검사 통과 |
| 카드 기구 | 52접점, 앞뒤 offset, 2개 NPTH, 폐곡선/키 검사 통과 |
| 초기 배선 | track 선분 9개, through via 3개, 내부 GND 영역 2개 |
| 실크 | 기능 표기 22개, 부품 번호 94개, 최소 0.8mm/0.1mm, 실크 DRC 0 |
| FPGA 소프트웨어 | 이번 단계에서 수정·실행하지 않음 |

J1은 호스트가 구동하는 방향을 나타내도록 카드용 심볼로 수정했고 소켓용 MP 핀을 제거했습니다. 전원 flag는 외부 슬롯 공급과 실제 buck/필터 출력 노드에만 붙였습니다. ERC/DRC 제외 규칙으로 오류를 숨기지 않았습니다. KiCad가 생성한 개별 NC 네트까지 PCB에 반영했습니다. 실제 동작, 전력, 신호 무결성, 부품 높이 및 제조 공정 검증은 별도입니다.

이번 회로도 재검토에서 A2의 IO→core→aux 기동 사슬과 R34 pull-up을 반영하고 REFCLK R1/R2를 회로도·PCB·BOM의 기본 DNP로 맞췄습니다. 주요 전원·구성·LED 회로와 벤치 고속 경로는 wire를 따라 연결을 읽을 수 있도록 다시 그렸습니다. **ERC 0은 전원 순서, 종단 방식, 기동 조건이 옳다는 증거가 아니므로** 데이터시트 검토를 별도로 수행했습니다. TPS62822 PG만으로 FPGA rail의 전체 brownout 보호를 보장하지 못하는 한계는 [회로도 재검토](schematic-review.md)에 남겼습니다.

![A2 첫 페이지: 실제 PCIe 회로와 2–9페이지 시트 안내](previews/schematic.png)

## A1 — 이전 기록

실행일: 2026-09-05. KiCad 9.0.7, Windows PowerShell.

| 확인 항목 | 결과 |
|---|---|
| GitHub API 계정 조회 | ahnhy1324 성공 |
| 저장소 생성 및 visibility 조회 | ahnhy1324/x61-mini-pcie-fpga-accelerator, PRIVATE |
| 카드 기구 검사 | 52접점, 면별 26개, 피치/offset/홀/키/폐곡선/UUID 검사 통과 |
| 회로도 SVG/넷리스트 | 성공, PCIe/clock/reset/전원 net과 J1 핀 번호 대조 |
| PCB SVG 내보내기 | 성공, 카드 접점/키/홀 형상 육안 확인 |
| FPGA 심볼 | 13개 unit 파싱·SVG 내보내기 성공, SERDES/CONFIG 렌더링 검토 |
| FPGA 볼 매핑 | 제조사 CSV 381개 고유 ball = KiCad footprint 381개 pad |
| ERC | **15 errors**, 0 warnings — 미통과 |
| DRC | 기하 위반 0, **미배선 17건** — 미통과 |
| FPGA backend simulation | **21 passed**, Python zlib 기준 비교 포함 |
| ECP5 backend synthesis | 성공, `check -assert`: 0 problems |
| 실기기 전기/기구/기능 시험 | 실행하지 않음 |

ERC 분류: 단일 핀에서 끝나는 label 8건, 구동되지 않은 input 5건, 구동되지 않은 power input 2건. 현재 J1 인터페이스만 있고 연결 대상과 전원회로가 없어 발생합니다. 위반을 제외 처리하거나 가짜 driver를 추가하지 않았습니다. DRC 미배선 17건은 14개 GND 접점 연결 13개와 5개 전원 접점 연결 4개입니다. FPGA 쪽 연결이 없으므로 이 개수는 최종 전체 미배선 규모를 뜻하지 않습니다.

넷리스트에서 HOST_TX_N/P=31/33, HOST_RX_N/P=23/25, REFCLK_N/P=11/13, PERST_N=22, CLKREQ_N=7을 확인했습니다. SLOT_3V3 5접점과 GND 14접점이 각각 묶여 있습니다. CSV에는 52개 전기 접점 외에 라이브러리의 MP 기계 핀 1행이 있으며 MP는 NC입니다.

J1의 schematic UUID를 PCB footprint에 연결했습니다. FPGA 전기회로, regulator, 배선은 아직 없고 제조 공차/도금/bevel/stackup/host fit은 검토 전입니다. 검증 스크립트 정상 종료는 파일 읽기/보고서 생성/기구 검사 성공이며 ERC/DRC 승인이라는 뜻이 아닙니다.

FPGA 시험은 빈 입력, 표준 문자열, 1~4096 경계 길이, byte-enable 쓰기, 주소 경계, misaligned/unmapped 접근, BUSY 중 쓰기, CLEAR/START 우선순위, reset 중 연산/대기 응답 취소, 응답 backpressure를 포함합니다. ECP5 합성 결과는 DP16KD 4, LUT4 676, TRELLIS_FF 341, CCU2C 39, PFUMX 190, L6MUX21 72입니다. PCIe IP/PHY가 제외된 backend 수치이고 timing/배치배선/bitstream 검증은 아닙니다.

재현: `scripts/validate.ps1`, `scripts/validate_fpga.ps1`. 테스트·합성 환경은 `fpga/requirements.txt`로 고정했습니다. GitHub Actions에는 backend 검증 workflow를 추가했으며 실행 상태는 저장소 Actions에서 확인합니다. 기존 A0 결과는 Git commit `6cf3151`에 보존되어 있습니다.

아래 PCB 이미지는 A1 초안 기록입니다. A2 첫 페이지도 이전 기록입니다. 현행 설계는 이 문서 첫 부분에서 확인합니다.

![A1 keyed card outline with front and back contacts](previews/pcb.png)
