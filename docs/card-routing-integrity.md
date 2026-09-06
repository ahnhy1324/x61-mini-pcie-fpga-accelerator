# 배선 저장·적층·공급원 검증

KiCad의 DRC 오류 수만으로 배선 의도를 확인하지 않는다. 이 프로젝트에서는 배선마다 net, 층, 폭, 좌표, 비아 크기와 드릴을 기록하고, 통합 시 원본에서 명시적으로 제거한 구리와 추가한 구리의 목록을 저장된 PCB 전체와 대조한다.

## 저장 중 net 변경 검출

중간 후보에서 zone fill 과정 뒤 신규 CORE 구리 한 조각이 SPI_IO2 net으로 저장된 사례가 발견됐다. 해당 후보는 채택하지 않았다. 다시 fill하여 DRC 오류가 사라지는 것만으로 원래 연결 의도가 복원됐다고 판단하지 않는다.

scripts/route_card_a3.py의 fill_zones_guarded()는 fill 전 모든 track/via/pad/zone의 net 할당과 구리·패드 기하를 보관한다. save(), prepare(), highspeed apply/standalone 및 support standalone에서 이 검사를 사용한다. fill 뒤 net이 달라지면 메모리의 원래 net을 복원하고 파일 저장을 거부한다. count()도 native connectivity 계산이 net을 바꾸면 복원하고 거부한다. 배선 통합 도구는 충돌할 수 있는 저속 신호를 fill 전에 실제 기하로 식별하며, 필요한 구리만 정확한 제거 목록에 기록한다.

build/card-audit-stack-regression/save-guard/regression.json은 실제 6층/8층 입력의 fill·저장·재로딩 불변 검증과, fill 직후 net 변경을 주입했을 때 저장을 거부하는 회귀 검증이다. 이 주입 시험은 오류 검출 동작을 확인한다. 과거 KiCad 메모리 캐시 상태를 그대로 재현했다는 의미는 아니다.

## 공급원은 부품 출력에서 선택

CORE는 L2.2, IO는 L1.2, RAW는 L3.2, USB 주전원은 L4.2에서 시작한다. USB FT3V3는 U11.39의 출력이며 VCCIO 입력 핀을 공급원으로 취급하지 않는다. 비드 출력 네트는 해당 비드 출력 패드에서 각각 검사하고, 비드나 레귤레이터를 서로 다른 net 사이의 직접 구리 연결로 취급하지 않는다.

pcb_supply_connectivity.py는 실제 pad/track/via와 저장된 filled polygon이 접촉하는 그래프를 만든다. 가장 큰 plane 영역을 공급원으로 가정하지 않는다. 작은 plane 영역과 배선을 거쳐 큰 영역에 도달하는 경로도 실제 공급원 component에 속하면 연결로 분류한다. audit_card_routing_candidate.py는 이 검사와 별도로, 배선·패드·비아만으로 가장 큰 영역에 직접 닿는지 진단 값을 남긴다. 두 결과는 의미가 다르다.

위 검사는 전기적 연결에 대한 것이다. 최종 전압 강하 계산에는 실제 경로 길이와 폭, 공유 비아, 공정 최소 동박·도금, 부하 분배와 접지 손실을 별도로 사용한다.

전압 여유의 기준은 단순 인덕터 출구가 아니라 실제 feedback이 감지하는 조절점이다. CORE/IO는 C12/C8, RAW는 C17, USB 주전원은 C133의 해당 출력 land를 기준으로 전압을 보정한다. 인덕터 출구부터의 순수 도체 손실과 이 조절점부터 감시점까지의 보장 전압 손실을 혼용하지 않는다.

## 6층 이력과 8층 후보

과거 A0/A2/A3 6층 생성기는 이력 재현용으로 유지한다. 8층 전환은 다음과 같이 명시적인 새 후보 파일로만 실행한다.

    & 'C:/Program Files/KiCad/9.0/bin/python.exe' scripts/convert_card_stack.py --input <6층-원본.kicad_pcb> --output <새-후보.kicad_pcb>

변환기는 6층 원본을 확인한 뒤 In2→In3, In3→In4, In4→In6으로 기존 내부 구리를 옮기고 In2/In5를 추가한다. 모든 패드의 위치·net·UUID와 기존 구리의 net·폭·XY를 보존한다. 이미 8층인 파일을 다시 변환하거나 같은 출력 파일을 덮어쓰지 않는다. [8층 요청 적층](card-eight-layer-stack.md)의 두께·공장 승인 전 범위가 적용된다.

DSN은 실제 Cu 순서와 두 가지 기존 관통 비아(.4/.2, .35/.15 mm)를 구분해 기록한다. 로컬 라우터는 허용 층 boolean의 개수와 실제 DSN 층 수를 대조하며, SES import는 실행 기록·원본 해시·층 순서·원래 구리와 패드 보존을 검사한다. 일반 신호 전용 실행에는 추가할 수 있는 net 목록도 명시한다. 이 검증을 통과해도 미연결, native DRC, 기준면, 전압 강하, CAM 및 직접 시각 검토가 끝나기 전에는 완성 보드가 아니다.

## Freerouting 2.4.1 제외 옵션 진단

8층 FR1 실행에서는 -inc가 headless 작업 설정에 병합되지 않아 보호 네트도 대기열에 나타났다. [해당 버전 CliSettings](https://github.com/freerouting/freerouting/blob/v2.4.1/src/main/java/app/freerouting/settings/sources/CliSettings.java)의 짧은 옵션 매핑은 mp/mt뿐이다. wrapper를 명시적 router.ignore_net_classes 옵션으로 수정한 FR2에서는 설정 적용 로그가 생겼으나, 그 실행에서도 보호 네트 대기열이 관측됐다. 따라서 설정 로그만으로 네트 제외가 실행됐다고 판단하지 않는다. 두 실행 모두 중단했고 SES를 채택하지 않았다. 실행 receipt는 실패 상태로 보존한다.

이후 일반 신호 후보는 명시한 네트만 선택하는 별도 경로 탐색으로 생성한다. 기존 구리의 net·UUID·기하를 보존하고 추가 구리를 별도 기록하며, 최종 배선 검사는 생성 방식과 관계없이 동일하게 적용한다.

## 분리된 신호 그룹과 전원면의 교차 검사

시작점 그룹만 확장하는 탐색은 다른 두 부하 그룹 사이의 합법적인 연결을 놓칠 수 있다. 별도 후보에서는 모든 pad-bearing 그룹을 시작점으로 검사하고, 기존 그룹이 분할되지 않은 채 두 그룹이 합쳐졌는지 확인한다. 최종 연결 완료는 여전히 실제 공급원·신호 시작점에서 전체 패드에 도달하는지로 판정한다.

이 검사 중 추가한 INIT_N 내부 경로가 C85.1/U9.5의 I/O 전원면을 고립시킨 사례를 잡았다. 해당 후보는 native DRC 오류0이었으나 IO 공급원 접속이88→86으로 줄어 채택하지 않았고, 신규 INIT_N 9선분·비아1개를 모두 제거해88패드 연결을 복구했다. 다른 신호의 연결 수나 DRC 오류 수로 전원면 절단을 상쇄하지 않는다.

0.10mm 일반 제어선 간격의 제한된 검토도 별도 build에서 수행했다. 선정 공정의 공개3/3mil 범위 안에서 두 일반 net의 track/track 또는 track/pad 쌍에만 적용하고, 비아·홀·전원·고속·클록 규칙은 유지한 조건이었다. CFG0·USB_TDI_1V8_SRC·USB_VBUS_DET 세 대상에 추가 연결이 없어 **현재 채택본의0.125mm 일반 간격을 변경하지 않았다**. [PCBWay 공개 제작 능력](https://www.pcbway.com/advanced-pcb-capabilities.html)

기존 일반 배선의 국소 변경이 필요한 경우 add-only import와 구분한다. 새 rework 입력은 변경 가능한 일반 track의 UUID·기하 목록을 명시하며, 모든 기존 비아와 전원·고속·quiet 구리는 고정한다. [Freerouting2.4.1의 type normal 해석](https://github.com/freerouting/freerouting/blob/v2.4.1/src/main/java/app/freerouting/io/specctra/parser/Wiring.java)을 확인했으며, 이 경로의 결과에는 정확한 퇴역·대체 목록과 동일 원본 해시의 전원·기준면·CAM 재검사가 필요하다. 입력 생성 자체는 배선 결과의 채택이 아니다.
