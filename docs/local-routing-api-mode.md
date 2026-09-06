# 일반신호 재배선용 로컬 API 실행 모드

2026-09-06에 추가한 로컬 실험 모드 `official_2_4_1_jpype_ignore_v1`은 **공식 Freerouting 2.4.1 JAR을 수정하지 않고** Python/JPype에서 headless API를 호출한다. 기존 canonical CLI wrapper와 add-only SES importer는 이 모드로 바꾸지 않았다. 최종 PCB 제조 승인을 뜻하지 않는다.

공식 headless CLI의 `--router.ignore_net_classes`는 파싱돼도 board class 제외 flag로 적용되지 않았다. 이를 2-net/1-pass 시험에서 재현했다. 실제 적용 코드는 [v2.4.1 GuiManager의 GUI 경로](https://github.com/freerouting/freerouting/blob/v2.4.1/src/main/java/app/freerouting/gui/board/GuiManager.java#L455)에 있었다. 새 worker는 공식 HeadlessBoardManager로 DSN과 설정을 읽은 뒤, 같은 class flag만 설정하고 공식 RoutingPipeline을 실행한다.

`build/fr-ignore-class-diagnosis/`의 2-net API 시험에서는 활성 net에 wire 1개가 생성되고 제외 net에는 0개가 생성됐다. net→class 매핑은 flag 적용 전후 동일했다. `api-ignored-05.ses`와 `api-receipt-proof.json`이 그 증거다. 공식 CLI 재현과 API 보정 시험은 실제 카드 배선 성과와 구분한다.

| 고정 실행 요소 | SHA256 |
| --- | --- |
| 공식 2.4.1 JAR | `251101c3eeac22d7e7dfcf6796603279e5d1000283eb82d8f093780f7afc6aa9` |
| `run_headless_api.py` | `c869ab3d12385c5390030a751458f2291658f29789c81a9c9fe3e1c565649e8d` |
| `headless_api_worker.py` | `e849807b5787e09cba86aff698a25078769d693c5c94a38df626567cab12b193` |
| `validate_headless_api_receipt.py` | `5aecf38973a2bd2ef6c201678c9540447c16e0e614a3302bde2c496175484c59` |

[JPype](https://jpype.readthedocs.io/en/latest/install.html) 1.7.1의 CPython 3.11 Windows wheel은 공식 PyPI 해시 `3af59fdbf1798158b01f1a68b7b19ff805a2d18175542434d6aa89e45d5e53b5`와 대조한 뒤 build 하위에만 설치했다. JVM은 기존 로컬 JRE 25를 사용한다. 새 전역 JDK·PATH 설정은 없다.

실행은 GUI·서버·Freerouting application main을 시작하지 않는다. JVM HTTP/HTTPS/SOCKS proxy와 자식 프로세스 환경은 전달 기능이 없는 loopback rejector를 가리키며, telemetry/contact는 비활성화한다. 이는 OS 네트워크 샌드박스라는 주장은 아니다.

별도 **schema 2** 영수증은 source PCB, DSN, SES, manifest, 공식 JAR, Python/JVM, wrapper/worker, JPype dependency tree, 실제 invocation과 job config 해시를 기록·검증한다. 실행 중 코드·입력 변경, timeout, worker 실패는 성공 영수증으로 처리하지 않는다. 정상 pass 제한 종료는 전체 airwire 완료와 다르다.

새 rework importer인 `build/card-completion-general-final/import_eight_general_rework.py`는 `--allow-headless-api-v1`을 명시해야 이 영수증을 받는다. 기본 경로와 canonical importer는 거부한다. 진단용 2-net 영수증을 실제 PCB source로 재사용하는 검사도 거부됐다. 가져온 결과는 원본 fixed Cu·모든 기존 via·307 footprint/1273 numbered pad의 보존, 금지 net/층 새 구리 제외, Fill 의도 보존, native DRC 및 421-net/21 DC/HS/USB/quiet 검사를 다시 통과해야 한다.

첫 실제 카드 작업 `build/card-completion-eight-general-rework-api1/`의 사전 검사에서는 **활성 net 68 / 제외 net 353**, 실제 초기 배선 대기열은 허용 net 36개에 걸친 89개 item이었다. 활성 층은 F/In2/In5/B다. Source SHA는 `20099122f919fab7884cb2d334bb0d1fdd29be737e6ee46f07c948ad70ae5d47`, DSN SHA는 `4ee403770c21ce6f93c89e035ef23ab670bb32558e3434b57809259c31f292cc`이다. 이 문서의 사전 검사 수치는 라우팅·SES import 완료를 주장하지 않는다. 결과와 채택 여부는 해당 작업의 최종 영수증·감사 보고서로 확인한다.
