# X61 Mini PCIe FPGA 가속카드 A3

[U2 저상형 시험판의 회로·제조·기구 검증](../../docs/a3-u2-low-profile.md) · [같은 PCB의 제조 검토 ZIP](../../review/a3-direct-monitor/A3-TMP303C-TPS3898-ENGINEERING.zip)

KiCad 9.0.7에서 `x61_accel.kicad_pro`를 엽니다. 이 프로젝트는 TPS259470A 입력 보호, TMP303C와 TPS3898A 열 보호를 사용하는 8층 PCB와 17장 회로도, 로컬 심볼·풋프린트 라이브러리를 포함합니다. 모델은 저장소의 `review/3d/vendor` 및 KiCad 기본 3D 라이브러리를 사용합니다.

[저상형 A3 전체 회로도](../../docs/schematics/x61-accelerator-A3-U2-low-profile.pdf) · [부품·CAM 대응 데이터](../../docs/data/a3-tmp303c-tps3898.json) · [메인 브랜치 A3 제조 및 견적 자료](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/main/docs/a3-x61-fit.md)

이 판본에서 ERC, DRC, 미연결 및 회로도–PCB 불일치는 0건입니다. 외부 USB-C 연결은 X61에서 카드를 분리한 상태의 프로그래밍·전원 시험에 사용합니다. 실물 장착, 부하 스텝, 온도, PCIe 링크 타이밍 및 제조사 CAM 승인은 확인이 남아 있습니다.
