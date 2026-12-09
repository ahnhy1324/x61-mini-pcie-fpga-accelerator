# 8층 작업 PCB 중간 출력 검토 — 2026-09-06

입력은 `hardware/x61_accel/x61_accel-working.kicad_pcb`, SHA256 `d0ee6a10364a78efabfe4ae6499b40fda4840509fe712aecbd992e490a732772`이다. 실제 미연결 28개인 중간 배선이다. 최종 배선 완료 뒤 요구된 전체층 직접 검토를 완료했다는 기록이 아니다.

| 항목 | 이번 입력의 결과 |
|---|---|
| 실제 PCB | 8층, 307 footprint, 5,112 track, 651 via |
| Native DRC | 오류 0, 경고 96: track 끝 46, 단층 접속 또는 미접속 via 49, copper sliver 1 |
| 실제 미연결 | 28개, DRC 표시 상한과 별도의 KiCad 연결 그래프 집계 |
| 거버 층 대조 | 원본의 F/In1/In2/In3/In4/In5/In6/B 8개 동박층이 X2 층 번호와 일치 |
| 드릴 재입력 | 원본/Excellon 657개 전부 일대일 대응, 장공 4개 포함, 0.002 mm 비교 허용값 |
| 외곽 | 원본과 재입력 거버의 범위 대조 통과 |
| 3D | 앞면·뒷면·사선 3개 출력 및 STEP 생성. 적용 대상 모델 누락 0, stock library binding 불일치 0 |
| 회로도 대조 | 작업 파일명에 대응하는 별도 회로도가 없어 이 CAM 실행에서는 미실행. 최종 PCB와 정본 회로도에서 별도 수행 필요 |

주 담당자는 새 3D 앞면·뒷면·사선 이미지를 직접 확인했다. 외부 시험용 USB-C, PWR/PG/DONE LED, 양쪽 시험점과 AOK/FLT/UFL 배치, 변경한 저항의 위치가 표시된다. 이 외형 검토는 제조 공차를 포함한 기구 간섭 판정이나 전기 동작 시험이 아니다.

원본 파일을 수정하지 않는 세 개의 내보내기 도구로 출력했다. 구리 층·드릴의 대응 검사는 전체 구리 형상의 전기적 등가성 증명이 아니므로, 배선 0개 미연결 달성 후 모든 native 동박층과 재입력 Gerber의 구리·마스크·페이스트·실크·드릴을 직접 확인하는 단계가 남아 있다. 같은 최종 파일의 전원면 및 입력 전원 분석도 필요하다.

[통합 검토 화면](../review/index.html), [8층 EMI·열 검토](../review/environment.html), [부품·핀·네트 보기](../review/assembly.html), [출력 파일별 SHA와 검토 범위](data/card-working-export-review.json)를 함께 제공한다. 이 문서는 중간 판본의 출력 기록이다. 통합 화면은 현행 A3 PCB의 CAM과 3D를 사용한다. 화면에 최종 제작 승인이나 실물 합격을 표시하지 않는다.

이 작업본의 파일명에 `-working-`이 있는 거버·드릴·렌더는 `docs/archive/a3-working-20260906/`에 보관한다. 최신 제조 출력은 [현행 A3 CAM 패키지](../review/a3-routed-cam-rfq.zip)를 사용한다.
