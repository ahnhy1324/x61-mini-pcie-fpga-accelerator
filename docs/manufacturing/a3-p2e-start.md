# E.1 전원 투입과 절전 복귀 검사

**실측 전, 제작 및 장착 보류.** 이 절차는 P2E E.1 전용이다. 3.3 V만 사용하는 D.2, 수동 계측 카드 M1.2, 구형 U7 회로의 자료를 대입하지 않는다. M1.2의 TP 번호는 가속카드와 다르다. USB-C는 어느 슬롯에도 꽂지 않은 상태에서만 사용한다.

[상면 계측 위치도](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-P2E-probes.svg) · [소켓 여유 도면](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2E-fit.svg) · [M1.2 핀 표](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/x61-cn10-m1/Contacts.csv) · [E.1 전원·방열 검토](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2e.md)

## 단계별 측정

1. 메인보드 FRU, BIOS, AC·배터리 상태, 냉각 조건과 측정기 설정을 기록한다. 무전원에서 M1.2만 넣는다. 37·43 접지 및 39·41 전원 옵션을 먼저 식별한다. 6번 TP3, 28번 TP15, **48번 TP14**는 서로 독립이다. TP14 오른쪽 TP11은 GND, 그 오른쪽 TP8은 52번 3.3 V다. 6·28번의 측정값으로 48번의 전압이나 기동 시점을 추정하지 않는다. TP14가 정상 기동·절전·복귀에서 보이는 변화를 기록한다. 무부하인 M1.2는 클럭을 요청하지 않는다.
2. 무전원에서 M1.2를 뺀다. 별도의 정상 PCIe 장치로 슬롯의 실제 열거부터 확인한다. M1.2가 들어가도 USB-C 셸, 나사 머리, 소켓 입구와 FPGA 상부의 공간은 E.1 실장 기준으로 별도 검사한다. [301곳 실측표](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2e-clearance.csv)를 사용한다.
3. E.1은 전류를 제한한 벤치에서 먼저 시험한다. 3.3 V만 있을 때 꺼짐, 1.5 V 상승과 하강, 역순, 짧은 재인가, 열 차단과 복귀를 기록한다. [B1.14-ME](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/b1-14-me.md)의 지그 R30은 19.1 kΩ, R32는 미실장이다. 3.3 V 전용 M은 사용하지 않는다. 정상 열거 시험에서는 지그 TP11 하한 1.480 V와 카드 J1.48 유효 범위를 함께 확인한다. 1.425 V에서는 지그가 리셋을 유지할 수 있어 FFC 분리 후 허가 회로만 검사한다. 지그 R7의 3.3 V 실측 전류와 오차의 합이 500 mA에 도달하면 중지한다. 소켓의 1.5 V를 제어하고 두 전류를 따로 읽는다. 미확인 호스트 한도를 벤치 설정이나 규격 표로 대체하지 않는다. 복귀 전에 PERST#가 걸리지 않거나 링크 정리보다 1.5 V가 먼저 꺼지면 기동 결과와 무관하게 사용을 보류한다.
4. 실제 장착 시험은 기구·전기 조건이 확인된 뒤 진행한다. E.1 단독 장착 상태의 전압·전류·로직을 공통 시간축으로 측정한다. 같은 부팅에서 따지 못한 시각을 합치지 않는다. 측정선과 절연은 무전원에서 준비한다. DFN·USON의 실장 밑면 패드에는 프로브를 댈 수 없다. 저부하 계측선 또는 검증된 계측 픽스처를 사용하고 조립 후 접근이 안 되면 미확인으로 남긴다. 감지 분압점 U7.4에 일반 프로브를 달지 않는다.

| 측정 신호 | E.1 기준점 | 판정 구간 |
|---|---|---|
| 슬롯 3.3 V, 1.5 V | C134.1−.2, J1.48과 연결된 D6.2 | 유효 후 3.003~3.597 V, 1.425~1.575 V |
| 허가 입력, 출력 | R185.1−.2가 D6.3과 GND, U2.1이 U48.4와 같은 넷 | 각각 유효해진 뒤 505 mV, 1.223 V를 오차 포함 초과하고 유지 |
| CLKREQ# | Q1.3과 J1.7 | LOW 유지 구간의 상한 0.4 V. 출력 규격의 4 mA 조건은 별도 확인 |
| 호스트 PERST# | **R5.1**과 J1.22 | 안정 LOW −0.5~0.8 V, HIGH 2.0~3.6 V |
| 로컬 IO, FPGA PERST# | U7.1−.2, **U7.5** → U1.R1 | IO 1.80~1.89 V는 기존 리셋 분압 계산 범위. U7.2·R4.2는 GND |
| 구성과 클럭 | TP1 PROGRAM_N, TP2 INIT_N, TP3 DONE, REFCLK | 순차 상승과 유지, 실제 REFCLK 안정 시점. 클럭 요청만으로 대체 불가 |

[Mini Card Rev 1.2 §3.2.4와 표 3-2](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=43)를 적용했다. 동적 클럭 관리가 꺼진 동안과 PERST#가 활성인 동안에는 클럭을 요청한다. Q1 게이트는 3.3 V에 유지했다. 1.5 V로 옮기면 절전 중 리셋이 걸려 있는데도 요청이 사라질 수 있다. 3.3 V 소실 시 J1.7의 비의도적 접지 여부, 유지 시 호스트 클럭 소비전력과 절전 진입은 실측한다. 동적 관리 지원 여부와 ASPM, 열거 성공은 별도다.

[표 3-7](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=52)과 [표 3-9](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=55)는 DC 신호 및 동작 전류 비교 기준이다. [U48 상승 문턱](https://www.ti.com/lit/ds/symlink/tps3895.pdf#page=6)과 [U2 기동 한계](https://www.ti.com/lit/ds/symlink/tps25947.pdf#page=9)는 최대치를 쓴다. [D6](https://assets.nexperia.com/documents/data-sheet/BAV70M.pdf#page=4)의 25°C, 1 mA 시험으로 저온·수 µA에서의 전압 강하가 보장되지 않는다. 1.425 V에서 경로 손실 30 mV와 문턱 505 mV를 제외한 890 mV가 가정상 한계다. 저온 기동 시 **R185 양단의 직접 측정값**을 사용한다. 주변과 TH1 온도, 부하, 보드 번호, 방열 조건은 원본 계측 기록에 함께 보존한다.

## 기록 파일과 해석

E.1 또는 M1.2 ZIP의 `Checks`를 풀고 `P2E-start.csv`에 한 동작당 한 행을 쓴다. `python measure_p2e_start.py P2E-start.csv`로 판정한다. 빈 양식에는 측정값이 없다.

- revision은 `P2E-E.1`, cycle은 전원 투입 `cold` 또는 1.5 V가 꺼졌다 돌아오는 `resume`이다. FRU와 source_capture에 실물 식별자와 원본 파형의 위치를 쓴다. 3V3_csv·1V5_csv에는 같은 폴더의 서로 다른 파일명을 쓴다. P2E-3V3.csv와 P2E-1V5.csv 양식은 각 전원의 카드 방향 전류다. 헤더 `t_ns,slot_mA`로 0부터 100000 ns의 약수인 5000 ns 이하 정수 간격, 두 파일 동일 샘플 수, 1초 이상을 확보한다.
- USB_removed, PERST_held, CLKREQ_continuous, no_gate_dropout, single_boot에 각각 USB 분리, 기동 중 리셋 유지, 요청 연속성, 허가 유지, 단일 기동 여부를 yes/no/unknown으로 쓴다. 원본 파형을 직접 확인한다. USB 분리 미확인은 시험 무효다. 나머지 no는 중지, unknown은 재검토다.
- 각 전원에 근거 있는 실제 정지 전류와 측정 오차를 쓴다. 샘플 상한이 정지값에 도달하거나 역전류가 오차를 넘으면 중지한다. 선형 보간 이동평균의 최댓값에 오차를 더한다. 100 µs / 1 s 기준은 3.3 V에서 2750 / 1100 mA, 1.5 V에서 500 / 375 mA다. 저전류 감지선은 계측기 영점과 삽입 전압 강하도 확인한다. D3cold 안정 구간은 E.1 ZIP의 별도 P2E-sleep.csv와 measure_p2e.py를 사용한다.
- 전압은 V, 시각은 ms, 공통 상한 오차는 mV와 µs다. 두 에지 차이에는 에지 오차를 두 번 적용한다. 이미 3.3 V와 요청이 유지되던 복귀라면 충분한 사전 기록에서 유지가 확인되는 첫 시각을 쓴다. 전압 극값은 각 유효 구간에서 구한다. 전이 중 이상 펄스와 과도전압은 원본에서 따로 검사한다.
- 두 전원이 모두 유효한 시각 이후 CLKREQ# 활성까지 최대 100 µs, 호스트 리셋 해제까지 최소 1 ms, REFCLK 안정부터 두 리셋 중 이른 해제까지 최소 100 µs로 검사한다. 두 해제 모두 DONE보다 늦어야 한다. 프로젝트의 100 ms 미만 구성 목표는 전원 투입 시 3.3 V, 복귀 시 1.5 V 유효부터 비교한다. 호스트가 그만큼 기다린다는 보장은 없다.
- 종료 코드 0은 입력 기록 범위 충족, 1은 미확인·기록 부족·목표 재검토, 2는 한계 이탈 또는 입력 오류다. 코드 0도 제작 승인이나 열거 통과를 뜻하지 않는다. 실측이 없는 상태에서 단위시험 합성 데이터를 결과로 사용하지 않는다.

## 실제 지연 구간 분리

보고서의 interval_ms는 감지, 전원 허가, PROGRAM_N, INIT_N, DONE, 가장 이른 리셋 해제 사이의 시간 범위를 보여 준다. target_room_min_ms가 0 이하이면 프로젝트 목표를 재검토한다. 두 리셋 중 하나라도 DONE보다 늦다는 것을 확인할 수 없으면 중지한다.

E.1f 실물의 세부 마커까지 동기화해 얻은 경우에만 P2E-stages.csv를 사용한다. 기본 양식의 열에 profile, C147 잔류 전압과 16개 에지 시각을 추가했다. `python measure_p2e_start.py P2E-stages.csv`로 검사한다. [지연별 계측 위치와 주의사항](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2e-timers.md)을 참조한다. 이 양식을 M1.2 자체 측정에 사용하지 않는다.
