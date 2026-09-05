# A3 로컬 라우터의 간격 규칙과 왕복 검증

이 기록은 최종 배치 전의 라우터 입출력 검증이다. 가속카드 전체의 배선 완료나 제작 승인을 뜻하지 않는다. 실제 PCB와 다른 후보 파일에서 시험했고, 최종 배치에는 새 DSN과 KiCad DRC가 필요하다.

## 드릴과 구리 사이 간격

`scripts/route_card_a3.py`의 `precise_dsn_wiring()`은 기존 배선 좌표를 보존하고 `dsn_via_clearance_rules()`로 비아 간격을 추가한다. KiCad의 최소 hole-to-copper 0.25mm는 기본 DSN clearance 0.125mm만으로 전달되지 않는다. 외경 0.4mm / 드릴 0.2mm 비아에서는 외곽 구리 사이에 `0.25 − (0.4 − 0.2)/2 = 0.15mm`가 필요하므로 라우터의 0.1µm 격자 여유를 포함해 151µm를 사용한다.

Freerouting 2.4.1이 실제로 읽는 `wire_via`, `smd_via`, `pin_via`, `via_via`, `area_via` 형식을 사용한다. 전역 규칙, 각 net class 내부, 서로 다른 모든 두 클래스 조합에 적용한다. A3의 5개 클래스에는 클래스 쌍 10개를 따로 생성한다. 긴 클래스 목록 하나에 의존하지 않는다. 지원 형식과 클래스 처리 순서는 공식 [Structure.java](https://github.com/freerouting/freerouting/blob/v2.4.1/src/main/java/app/freerouting/io/specctra/parser/Structure.java), [Network.java](https://github.com/freerouting/freerouting/blob/v2.4.1/src/main/java/app/freerouting/io/specctra/parser/Network.java), [NetClass.java](https://github.com/freerouting/freerouting/blob/v2.4.1/src/main/java/app/freerouting/io/specctra/parser/NetClass.java)에서 확인했다.

POWER 클래스의 0.5mm 트랙 끝 원호는 0.4mm 비아 외곽보다 50µm 더 넓다. 이 끝부분과 이웃 드릴까지 고려한 보수적인 간격은 다음과 같다. 기존의 더 큰 clearance가 있으면 그 값도 계산에 반영한다.

| 대상 | 비아 외곽 구리 기준 최소 간격 |
|---|---:|
| 일반 클래스의 비아 관련 쌍 | 151µm |
| POWER가 포함된 via–wire/SMD/pin/area | 176µm |
| POWER와 일반 클래스의 via–via | 201µm |
| POWER 내부의 via–via | 226µm |

이 규칙은 드릴을 DSN의 독립 형상으로 추가하는 방식이 아니다. 검토한 0.4/0.2mm 비아의 구리 형상과 트랙 폭으로 드릴 여유를 확보한다. 비아 크기가 달라지면 재계산해야 한다. 국소 KiCad DRU 예외까지 모두 변환하는 기능은 없으며 최종 DRC를 대신하지 않는다.

## 고정 배선의 분기점

`split_card_junctions.split_junctions(board)`는 PCIe/USB/전원/보조 배선 이후, 잠금·저장·DSN 내보내기 전에 실행한다. 같은 net과 같은 구리층의 트랙 끝점, 해당 층을 통과하는 비아 중심, 해당 층의 패드 중심, 정수 nm로 표현 가능한 트랙 교차점이 선분 내부에 있으면 그 점에서 선분을 나눈다. 다른 net이나 연결되지 않은 다른 층의 배선은 나누지 않는다.

기존 선분의 양 끝점, 선폭, net, 구리층, 잠금과 속성은 보존한다. 추가 점은 기존 중심선에 정확히 놓이며 새 선분들은 원래 선분을 연속적으로 분할한다. 원래 패드와 비아를 이동시키거나 구리를 반올림하지 않는다. 비정수 nm에 위치하는 X 교차점은 기존 구리를 유지하고 유리수 좌표를 리포트에 남긴다. 현재 A3의 직선 배선에 한정하며 arc가 발견되면 수정을 시작하기 전에 명시적으로 거부한다.

KiCad의 `RecalculateRatsnest()`는 고립된 서로 다른 net의 short 예제에서 net을 전파할 수 있어 이 분할 함수 안에서는 호출하지 않는다. 연결 수와 DRC는 기존의 후속 검증 단계가 담당한다.

T/X/공선 중첩/비아/패드 중심/다른 층/다른 net/비정수 교차의 8개 작은 입력을 검사했고 재실행 때 추가 분할이 없음을 확인했다. 이전 카드 후보에서는 513개 트랙 중 1개를 나눠 514개가 됐으며 비아 251개와 모든 패드는 정확히 동일했다. 정수 nm로 표현할 수 없는 GND 교차 4개는 유지했다. 별도의 Shapely 구리 합집합 비교에서 34개 net·층 조합의 최대 차이는 부동소수 계산 오차 수준인 약 `3.6×10⁻¹⁵mm²`였다. 결과와 입력은 로컬 `build/card-routing/junction-audit/`에 있다. 현재 최종 배치의 전체 배선 결과를 뜻하지 않는다.

## 작은 입력으로 확인한 결과

공식 Freerouting 2.4.1 JAR로 로컬 테스트를 실행했다. 실제 카드의 장시간 라우팅은 실행하지 않았다. 작은 입력의 배선을 고정하고 1회 검사하여 다음을 확인했다.

- 구리 간격 140µm의 wire/SMD/through-pin/via 사례는 기존 규칙에서 위반 0, 새 규칙에서 예상한 위반을 검출했다. 동일 클래스 및 서로 다른 클래스 각각을 확인했다.
- 세 클래스 중 두 번째와 세 번째 클래스 사이도 위반을 검출했다.
- POWER와 관련된 165µm SMD–via 간격은 거부하고, 180µm는 통과했다.
- C135의 실제 패드 다각형과 트랙/비아를 축소한 입력은 기존 규칙에서도 트랙 간격 위반을 검출했다. 패드 형상 자체가 빠진 것이 아니다. 비아/연결 트랙을 패드에서 40µm 더 멀리 옮긴 예제는 새 규칙에서 위반 0이었다.

총 23개 양성/음성 기대값 검사가 통과했다. 별도 area 사례 4개는 해당 입력의 conduction area가 장애물로 계산되지 않아 간격 보장의 증거로 사용하지 않았다. 구리 영역과 비아의 최종 간격은 KiCad zone 재채움과 DRC에서 확인한다. 입력, SES, 로그, SHA-256 및 결과는 로컬 `build/routing-tools/via-rule-fixtures/`에 있다. 이 경로는 재생성 가능한 작업 산출물로 Git에서 제외된다.

이전 카드 입력에 규칙을 적용한 비교에서는 고정 배선 764개 전체의 DSN 배선 문장이 순서와 무관하게 동일했고, 클래스 쌍 10개와 비아 관련 규칙 80개만 추가됐다. 실제 CAD 파일은 바꾸지 않았다.

## C135의 구체적인 원인

이전 후보에서 C135 pad 2(GND)의 중심은 `(126.77, 114.5)mm`, 크기는 `0.56 × 0.62mm`, 모서리 반경은 0.14mm였다. USB_MAIN_3V3 비아 중심 `(126.6123, 113.8528)mm`에 폭 0.5mm 트랙이 연결됐다. 패드와 비아 구리 사이에는 약 137.5µm가 있었지만 트랙 끝 원호는 그보다 50µm 더 넓어 약 87.5µm만 남았다. KiCad는 요구값 125µm 위반을 보고했다. DSN 패드 다각형은 패드를 약 0.5µm 바깥으로 근사하여 누락된 형상이 아니었다.

기본 비아 간격 151µm만으로는 이 트랙 끝부분의 간격을 보장할 수 없다. POWER의 176µm 이상 여유는 이 입력 위치를 허용하지 않도록 하는 예방 규칙이다. 라우터가 모든 경로에서 위반 없이 끝난다는 보장은 하지 않는다.

## GND plane 연결 후처리

In1.Cu / In4.Cu는 기준 GND 층으로 유지한다. 공식 2.4.1의 [RouterSettings.java](https://github.com/freerouting/freerouting/blob/v2.4.1/src/main/java/app/freerouting/settings/RouterSettings.java)는 signal이 아닌 층을 자동 배선 대상에서 제외한다. fanout을 끈 작은 입력에서는 GND SMD 두 개가 plane에 자동 연결되지 않았다. 이미 배치된 GND 비아까지의 연결은 별도로 가능하므로 모든 GND 연결이 불가능하다는 의미는 아니다.

최종 단계에서 남은 GND 단자를 확인하고, 필요한 비아와 짧은 연결을 추가한 뒤 zone을 다시 채워 미접속 및 DRC를 확인한다. GND 층을 일반 신호 배선에 개방해 이 문제를 해결하지 않는다.
