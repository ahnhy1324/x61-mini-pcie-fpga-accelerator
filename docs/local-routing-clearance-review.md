# Freerouting 간격 변환 검토 — 2026-09-06

**정정: 기존 V2 변환은 KiCad와 간격 규칙이 동등하지 않은 근사다.** 이후 실제 KiCad 9.0 경계 시험에서 다른 net의 via↔via에도 홀↔구리 250µm가 적용됨을 확인했다. V2의 125µm 구리 간격은 이 조건을 빠뜨린다. V2라는 기존 실행 모드·파일명·영수증은 재현 이력으로 그대로 보존하며, 이름을 정확성 보증으로 해석하지 않는다. 아래 실제 규칙 표와 [44개 native 시험 기록](data/card-native-via-clearance-proof.json)이 이전의 동등성 주장을 대체한다. 기존 V2에서 받아들인 출력도 별도 native 오류0·421개 pad partition 검사를 거쳤으며 실제 pad 연결 개선은 없었다. 새 V2 출력 역시 원본 기반 native 검사에서 실패하면 채택하지 않는다.

실제 KiCad DRC 오류가 없는 `20099122…ae5d47` 원본을 라우팅하기 **전** 공식 Freerouting 2.4.1은 2,786개 간격 보고를 만들었다. 따라서 라우팅 로그의 간격 보고를 모두 새 배선 결함으로 간주할 수 없다. 원본 pad polygon·둥근 trace 끝·실제 via 직경과 DSN 해석을 비교했다. 기존 API1 실행·영수증·공식 JAR은 보존했다.

예전 일괄 hole 간격과 net class 폭으로 DSN via 간격에 151–226µm를 넣었던 변환은 일부 경우 과도했다. 하지만 그 수정에서 다른 net의 via↔via 홀↔구리 조건까지 생략한 것은 잘못이었다. 현재 native 규칙은 via↔track에만 별도 구리130µm/홀↔구리210µm를 적용한다. 두 via 크기0.4/0.2 및0.35/0.15mm는 모두100µm annulus이며, 실제 최소 조건은 다음과 같다. **PCB 제조 규칙은 변경하지 않았다.**

| 쌍 | Native 조건에서 환산한 최소 구리 간격 |
| --- | ---: |
| 다른 net의 via↔track | max(130, 210−100) = 130 µm |
| 다른 net의 via↔pad/구리 영역 | max(125, 250−100) = 150 µm |
| 다른 net의 via↔via | max(125, 250−100, 250−100−100) = **150 µm** |
| 같은 net의 기존 via↔via | 홀 사이 250−100−100 = 50 µm |

기존 V2는 동일 net의 **기존 via 객체에만** 전용 clearance class로50µm를 적용하고, 다른 net 및 새 공용 via에는125µm를 적용했다. 이125µm는 동일 net에는 보수적이지만 다른 net에는 부족하다. 전기적 net→net class 매핑을 보존했다는 사실만으로 물리 규칙이 동등해지지는 않는다. 두 via padstack의 `(attach on)`과 `structure` 안의 `(control (via_at_smd on))`은 filled/capped VIP 접촉 표현이며, 구멍 간격 면제는 아니다. 공식 [Structure parser](https://github.com/freerouting/freerouting/blob/v2.4.1/src/main/java/app/freerouting/io/specctra/parser/Structure.java), [Wiring parser](https://github.com/freerouting/freerouting/blob/v2.4.1/src/main/java/app/freerouting/io/specctra/parser/Wiring.java), [Via의 장애물 판정](https://github.com/freerouting/freerouting/blob/v2.4.1/src/main/java/app/freerouting/board/model/items/Via.java)은 parser 동작의 근거이며 native 간격의 대체 검증이 아니다.

## 실제 KiCad 경계 시험으로 확인한 정정

원본 `build/card-completion-eight-cleaned-addonly/trial-008.kicad_pcb`의 SHA는 `fb1035dc0896dbd848b27280e30fb9a51a2c000c1dcd3466466285eab5427824`다. 시험판은 이 원본의8층 stack과 `.kicad_pro`·`.kicad_dru` 바이트를 유지하고, 별도 build 사본에 독립적인 via/pad 쌍만 배치했다. 규칙은 구리.125/홀↔구리.25/홀↔홀.25mm, via↔track만.13/.21mm다.

예를 들어 다른 net의0.35/0.15mm via 두 개를 중심거리.479mm에 놓으면 구리 간격.129mm는 만족하지만 **native hole_clearance 오류: 요구.250mm/실제.229mm**가 발생한다. 실제 중심거리 하한은 .500mm이며 혼합0.35↔0.4는.525mm,0.4↔0.4는.550mm다. 양방향 홀↔상대 구리와 홀↔홀을 모두 평가했다. 수정 모델은 각 경계의 ±4µm, 같은 net via, PTH·NPTH 원형 구멍, 회전 슬롯, SMD pad, trace를 포함한 **44개 긍정/부정 사례 모두 native 판정과 일치**한다. NPTH 슬롯은 밀링된 기판 가장자리로 처리돼 기존.5mm edge clearance도 적용된다. [KiCad 9 규칙 정의](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#custom_design_rules)

새 `build/card-completion-general-final/eight_native_via_search.py`는 이 조건을 읽기 전용 중심점 장애물로 만든다. 기존 factory의 foreign-via 여유를 약30µm 줄이지 않으며, 원형 via에서는 보수 여유5µm를1µm로 줄이는 정도다. 실제 슬롯 형상을 사용하고 PTH/NPTH 규칙도 유지한다. 기존 runtime·active script는 수정하지 않았다. 새 factory를 선택해도 최종 저장·재로딩 후 native DRC와 모든 연결·전원·quiet 검사가 필수다.

다음은 `build/fr-native-equivalent-v2/`에 보존한 **이전 FR 측 검증 이력**이다. 실제 native 동등성의 증명이 아니다.

- `spacing-proof.json`: FR 측10개 간격·접촉 시험. 다른 net의 구리 간격140µm via 쌍을 통과시킨 결과는 현재 native150µm 조건과 불일치한다. 같은 net 홀 간격270/240µm의 통과/거부, via↔trace140/120µm 및 pad/VIP 접촉 시험은 그때의 FR 동작 기록으로 남긴다.
- `routing-proof.json`: 실제 공식 router 1-pass 시험에서 활성 net wire 1개/제외 net wire 0개. V2 schema 3 영수증과 이전 V1 모듈 cache 공존을 확인했고, 잘못된 mode·실패 실행·변조된 변환 코드 해시 영수증 3개를 거부했다.
- `initial.json`: 기존 `20099122…`의 보고가 2,786→430개로 감소. 모든 7,280 FR item의 위치·형상·net과 전기적 class 매핑을 보존했다.
- `api2-initial.json`, `api2-native-comparison.json`: 최신 GND 확폭·부품 메타데이터 원본 `7bd777c2f0b43ce42d140fae1cc87d7e8df49d8f5be3dfff832ca91c956dc51e`의 503개 잔여 보고를 따로 확인했다. 이 가운데 442개는 실제 둥근 구리보다 큰 FR 도형/반올림 근사, 49개는 경계·keepout 의미, 9개는 동일 net pad 접촉, 3개는 여전히 더 보수적인 간격이었다. 원본 UUID 매칭 누락 0, 비교한 실제 구리의 native 간격 미달 0이다. 비교의 0.2 µm 수치 허용은 DSN 반올림 진단용이며 제조 공차가 아니다.

FR의 [Polyline offset 형상](https://github.com/freerouting/freerouting/blob/v2.4.1/src/main/java/app/freerouting/geometry/planar/Polyline.java)은 bounding octagon을 사용한다. 남은 보고를 없애려고 native 구리 간격을 줄이지 않았다. 보드 외곽은 FR 20 µm stroke, native는 중심선인 차이가 있고, keepout 역시 추가 간격 적용 의미가 다르다. 이 항목은 현재 변환에서 보수적으로 유지한다. DSN 전원 영역도 실제 재충전된 plane island를 대신하지 않으므로 KiCad 원본 기반 전원 연결/IR/GND·HS 기준면 검사가 여전히 필요하다.

새 실행 모드는 `official_2_4_1_native_clearance_v2`, 영수증은 **schema 3**이다. `prepare_translation.py`는 원 DSN·변환 DSN 해시를 기록하며, `run_headless_api.py`와 별도 validator는 변환 코드/보고서/원 DSN까지 실행 중 불변으로 묶는다. HeadlessBoardManager의 비동기 통계와 search tree 변경이 충돌하지 않도록 공식 `RoutingBoard.deepCopy()`를 변경 대상으로 사용한다. 네트워크 차단 방식과 공식 JAR 해시는 [기존 API 모드 설명](local-routing-api-mode.md)과 같다.

실제 API2 입력 DSN SHA는 `716bf72b1cbff2d50a1f0f88e732f9f4819237c500541a1a315e2a01d2625325`다. 68개 일반 net, 1,305개 변경 가능 일반 track, 기존 via 645개를 포함한 고정 구리 4,260개를 가진 첫 비교 실행과, 명시적으로 허가된 비접촉 일반 via 106개만 이동 가능한 별도 실행을 구분한다. 이 문서는 라우팅·제조 완료를 주장하지 않는다. 실제 SES는 net별 권한, pad partition/source 연결, native DRC, 전원/GND/HS/quiet 및 IR 검사를 통과한 경우에만 채택한다.
