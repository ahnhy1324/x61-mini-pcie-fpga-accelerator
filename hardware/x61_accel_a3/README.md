# X61 Mini PCIe FPGA 가속카드 A3

[U2 저상형 시험판의 회로·제조·기구 검증](../../docs/a3-u2-low-profile.md) · [같은 PCB의 제조 검토 ZIP](../../review/a3-direct-monitor/A3-U2-LOW-PROFILE-ENGINEERING.zip)

KiCad 9.0.7에서 `x61_accel.kicad_pro`를 엽니다. 이 프로젝트는 8층 PCB와 17장 회로도, 로컬 심볼·풋프린트 라이브러리를 포함합니다. 모델은 저장소의 `review/3d/vendor` 및 KiCad 기본 3D 라이브러리를 사용합니다.

[배선 각도 검토](../../docs/a3-track-angle-review.md) · [P0–P2 검토 결과](../../docs/a3-review-findings.md) · [회로·CAM·BOM/CPL·STEP ZIP](../../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip) · [PCB 해시와 검증 원자료](../../docs/data/a3-routed-review.json) · [가공 사양과 견적 자료](../../review/a3-routed-cam-rfq.zip)

이 판본에서 ERC, DRC, 미연결 및 회로도–PCB 불일치는 0건입니다. 외부 USB-C 연결은 X61에서 카드를 분리한 상태의 프로그래밍·전원 시험에 사용합니다. 실물 장착, 부하 스텝, 온도, PCIe 링크 타이밍 및 제조사 CAM 승인은 확인이 남아 있습니다.
