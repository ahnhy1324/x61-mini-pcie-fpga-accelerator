# PCB 아트웍·부품 배치 검토 기준

적용 대상은 X61 가속카드와 PCIe 시험 벤치다. 부품별 데이터시트, 커넥터 도면과 제조사가 승인한 적층·공정 조건을 우선한다. 보드의 DRC, 제조사 공정 확인, 실물 검증은 각각 별도로 기록한다.

| 항목 | 배치·아트웍 기준 | 프로젝트 검토 및 개선 |
| --- | --- | --- |
| 기구와 커넥터 | 커넥터, 고정 홀, 카드 엣지 및 삽입 방향을 먼저 확정한다. 실장 높이, 케이블과 플러그 공간, 프로브 접근을 조립 형상에서 확인한다. | 가속카드는 X61 WWAN 실물 삽입과 높이 확인이 남아 있다. USB-C 바로 안쪽 표기를 **USB OFFBOARD**로 바꿨다. 카드가 X61 또는 벤치 슬롯에서 분리된 상태에서 USB-C를 사용한다. 벤치 전원 단자 표기와 조립 상태는 [B1 시각 검토](bench-visual-review-20260906.md)를 참조한다. |
| 스위칭 전원과 열 | 입력 세라믹–VIN–PGND 루프를 먼저 배치하고, SW 구리 면적은 필요한 범위로 제한한다. FB/Kelvin은 SW와 인덕터에서 떨어뜨린다. 노출 패드와 발열 확산 동박은 부품 권장 패턴으로 검토한다. | 배선 공간을 확보하려고 전원선을 일괄 축소하지 않는다. 변경된 GND 귀환과 공급 경로는 마지막 동박 버전에서 다시 계산한다. 기존 [열 계산](thermal-environment-design.md)은 실물 온도 검증과 구분한다. |
| FPGA·감시기 | 커패시터는 담당 전원 핀에 가깝게 배치하고 전원과 접지 비아를 함께 보며 루프를 줄인다. 감시기 CT·분압 부품은 핀 가까이에 두고 검출점을 부하 쪽에서 취한다. | [감시기 배치 기록](card-local-placement.md)의 패드 간 거리는 초기 배치 근거다. 최종 이동 후보는 실제 동박 연결, 접지 비아, 부하 쪽 감지점과 비교한다. |
| PCIe·USB | 차동쌍 폭·간격은 채널별 목표와 제조 적층에서 결정한다. 연속 기준면 위에 두고, 층 전환에는 인접 귀환 경로를 마련한다. 비아나 슬롯의 공극을 가로지르는 구간은 따로 검토한다. | 가속카드는 In1/In6 접지면을 유지한다. 벤치의 CEM 스루홀 공극은 [B1 환경 검토](bench-environment-review.md)에 별도 기록돼 있다. 공정 임피던스와 실물 채널은 추가 확인 대상이다. |
| 일반 배선 | 일정 폭과 단순한 각도를 우선한다. 패드 진입부만 여유에 맞게 국부 조정한다. 불필요한 가지는 제거 전 패드·비아·동박면 접촉과 연결을 확인한다. | 현재 가속카드에 트랙 끝 경고 30건, 비아 끝 경고 27건이 남아 있다. 경고 수만 보고 삭제하지 않고 각 가지의 접촉과 용도를 분류한다. |
| 실크·마스크·조립 | 핀 1, 극성, 커넥터 용도, LED와 시험점을 조립 후 읽을 수 있게 배치한다. 실제 글리프와 마스크 개구부를 겹쳐 보고, 패드 내 비아의 충진·평탄화·캡 도금과 접점 공정은 제조사와 확인한다. | USB 표기 우측 이동 후 확대 도면에서 주변 부품 경계와 글자를 확인했다. 기존 VBUS 실크와 시험점은 [배선 검토](../review/routing.html)에 있다. [카드 제작 조건](card-fabrication-requirements.md)에 접점 도금과 공정 요구사항을 기록한다. |

참고한 제조사 자료는 [Lattice ECP5 Hardware Checklist §15](https://www.latticesemi.com/api/document/download?id=50482#page=28), [TI AN-1149 스위칭 전원 배치](https://www.ti.com/lit/an/snva021c/snva021c.pdf), [Analog Devices MT-101 디커플링](https://www.analog.com/media/en/training-seminars/tutorials/MT-101.pdf), [Analog Devices 혼합 신호 PCB 배치](https://www.analog.com/en/resources/analog-dialogue/articles/what-are-the-basic-guidelines-for-layout-design-of-mixed-signal-pcbs.html)다.
