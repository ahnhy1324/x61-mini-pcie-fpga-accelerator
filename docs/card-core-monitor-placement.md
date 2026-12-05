# A3 8층 저전압 감시 회로 배치 검토

120 Ω 필터와 C161을 담은 A3에서 U3 목표 전압을 1.123494 V로 조정하고, 네 개의 1.1 V 레일을 위한 증폭형 감시 회로를 합쳤다. 이 판본은 **배선 중인 KiCad 검토판**이다. 회로도 17장 ERC는 0건이고, PCB에는 **미연결 19건, 풋프린트 미배치 15건, 말단 트랙·비아 경고 8건**이 남았다. [KiCad·양면 3D·거버 발췌·검사 ZIP](../review/a3-monitor-placement/A3-monitor-placement-review.zip) · [핀·좌표·해시 증빙](data/card-core-monitor-placement.json)

| 부품 | 면과 중심 좌표 | 배치와 검증 |
| --- | --- | --- |
| U43 · OPA2387DSGR | 하면 106.15, 100.55 mm | CORE와 SERDES 감시. SERDES 켈빈 입력을 기존 비아에 연결했다. |
| U44 · OPA2387DSGR | 하면 122.70, 101.55 mm | RX와 TX 감시. 두 켈빈 입력을 기존 비아에 연결했다. |
| U45 · REF35120YBHR | 상면 125.20, 101.40 mm | 0.4 mm 피치 DSBGA. A1은 1.2 V 기준 출력, A2/B2는 전원, B1은 GND다. |
| U46 · TPS3808G01DRVR | 상면 118.00, 88.50 mm | WSON의 6번은 오픈 드레인 INPUT_OK, 2번은 SENSE, 3번은 CT다. 7번 노출 패드는 GND다. C157의 CT 경로와 5번–7번 사이 접지를 연결했다. |

U45의 랜드는 Ø0.20 mm NSMD와 0.21 mm 라운드 페이스트로 만들었다. U46의 0.45 × 0.30 mm 단자와 1.10 × 1.60 mm 노출 패드는 TI 랜드 예제를 따랐다. U43의 V−와 노출 패드는 기존 접지 비아를 사용하는 경로를 넣었다. U44의 V−와 노출 패드 연결은 남아 있다. 3D에는 같은 크기의 KiCad 대표 패키지 모델을 적용했다. [REF35 핀과 패키지](https://www.ti.com/lit/ds/symlink/ref35.pdf#page=3) · [REF35 랜드·스텐실 도면](https://www.ti.com/lit/ds/symlink/ref35.pdf#page=32) · [TPS3808 DRV 핀 표](https://www.ti.com/lit/ds/symlink/tps3808.pdf#page=4) · [OPA2387 핀 표](https://www.ti.com/lit/ds/symlink/opa2387.pdf#page=3)

기존 저항 구간의 코트야드·패드·드릴을 함께 검사하니 그대로 배치할 여유가 없었다. 이 시험판에서는 R102–R113의 자리를 비우고 해당 감시 트랙 36개를 분리했다. 나머지 기존 트랙·비아의 위치와 폭은 일치한다. **0.125 mm 일정 폭 선분 22개**를 직접 지정했고 8층과 **653개 드릴·슬롯**을 유지했다. 추가한 하면 켈빈 구간 길이는 SERDES **0.622 mm**, RX **2.497 mm**, TX **1.009 mm**다. CORE 켈빈 감지, 네 채널 출력과 이득 저항, 인접 AUX 분압 두 쌍, U45/U46의 기준전압·접지·전원 연결은 추가 배선이 필요하다. USB 메인 전원 테스트포인트 옆 UB3 실크는 U45 개구와 겹쳐 0.95 mm 아래로 옮겼다.

전면 동박·마스크·페이스트의 신규 배치 개구 **15/15/16개**, 하면 **22/22/24개**를 Gerbonara로 확인했다. 동박은 핀 번호, 중심과 개구 크기를 KiCad와 비교했다. Excellon의 헤더 종료 뒤 G90에 대한 파서 메시지가 있었고, PTH/NPTH의 툴 지름·좌표·슬롯 양 끝은 기준판과 일치했다. ZIP의 BOM 발췌에는 PCB와 XML의 품번·제조사·높이 필드를 대조한 배치 변경 및 R9를 수록했다. C156의 0.55 mm는 배치 검토에 적용한 높이이며, 부품 승인 도면의 최대 높이를 추가로 확인해야 한다. [좌표·넷별 변경과 검사 수치](data/card-core-monitor-placement.json) · [C156 부품 정보](https://jlcpcb.com/partdetail/477550-GRM155R71C474KE01D/C471404)

## 기준전압 저하와 기동

REF35가 정상일 때 앞서 계산한 저전압 감시 방식이 성립한다. 기준전압이 서서히 낮아지면 공차에 따라 TPS3808이 동작하기 직전 CORE의 검출점이 약 **0.960 V**까지 내려갈 수 있다. 기존 17.4 kΩ/10 kΩ 인터록은 기준전압의 기동과 상실을 감시한다. 정밀 전압 이상 검출에는 기준전압 허용창 또는 회로 변경이 필요하다. REF35의 1 µF 기동 시간은 전형값이다. 실제 조립 조건에서 유효 출력 용량 0.1–10 µF와 ESR 400 mΩ 미만을 맞추고, REF35와 감시 회로의 리턴을 완성한 뒤 기동을 측정한다. [회로와 기준전압 오차 계산](card-core-monitor-candidate.md) · [REF35 기동과 안정 용량](https://www.ti.com/lit/ds/symlink/ref35.pdf#page=22) · [TPS3808 문턱 특성](https://www.ti.com/lit/ds/symlink/tps3808.pdf#page=6)

외부 기준전압을 없애는 4채널 LTC2962도 비교했다. 497.5–502.5 mV 문턱과 ±15 nA 입력 전류, 온도·독립 저항 공차·납땜 여유를 적용하면 문턱 폭은 약 **14 mV**다. 6 mV 감지·리턴 예산과 저용량 모델의 TX 최저점 1.06669 V에서 허용되는 문턱 창은 **1.05100–1.06069 V**로 9.69 mV다. 기준판에서 패드·드릴 이격과 외곽을 함께 적용한 0.10 mm 격자 검사에서도 3 × 3 mm QFN의 전·후면 빈 자리를 찾지 못했다. [LTC2962 전기 특성](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc2962-2963-2964.pdf#page=3) · [저용량 과도응답 계산](data/card-serdes-compact-filter.json)

## C161의 T7/T10 주파수 응답

별도로 C161만 바뀐 두 8층 판본에서 TX 레일의 T7·T10을 독립 포트로 해석했다. 두 해석 격자 사이 저항 행렬 최대 차이는 **0.070 mΩ 미만**이다. C161 가지의 커패시터·실장·리턴 인덕턴스 합계를 **0.4–4 nH**로 바꿔 계산했다. 동박 저항은 PCB 추출값이며, 기생 인덕턴스는 민감도 입력이다. [TX 두 볼의 추출 포트](data/card-serdes-tx-ports.json) · [주파수별 수치](data/card-serdes-tx-response.json)

| T7 모델 | C161 배치 전 | C161 0.4–4 nH |
| --- | ---: | ---: |
| 2.2 MHz 구동 임피던스 | 18.22 mΩ | 18.25–18.26 mΩ |
| 10 MHz 구동 임피던스 | 43.15 mΩ | 29.41–57.28 mΩ |
| 40 MHz 구동 임피던스 | 72.73 mΩ | 39.29–67.92 mΩ |

40 MHz에서는 조사한 입력에서 임피던스가 감소했다. 10 MHz 부근은 반공진에 민감해 임피던스가 증가할 수 있다. 기존 수동 전압 과도 표에는 C161이 포함되지 않는다. 실제 보드에서는 C78·C80의 접점과 새 가지를 기준으로 **2.2 MHz 및 8–25 MHz**의 리플·임피던스와 부하 전이 파형을 비교한다. [T7·T10 임피던스 그래프](../review/a3-monitor-placement/tx-bypass-impedance.png)

## 재현

KiCad Python에서 [배치 스크립트](../scripts/stage_card_monitor_placement.py)에 KiCad stock footprint 디렉터리를 `--footprints`로 지정하고 `--output build/a3-monitor/placement`로 실행한다. 스크립트는 저장소의 C161 시험판에서 회로도와 8층 PCB를 생성한다. [임피던스 계산](../scripts/check_card_tx_bypass.py)의 `--ports`에 TX 포트 JSON을 지정하면 주파수별 값을 재생성할 수 있다. `--plot`을 사용할 때는 Matplotlib가 필요하다.
