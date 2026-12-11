# B1.10 일반 PCIe 슬롯의 12 V 저전압 감지

B1.10은 B1.9 4층 캐리어에서 JC1의 12 V 국부 저전압 경로를 개선한다. B1.9에서 접점이 0.5 V/µs로 떨어질 때 11.04 V부터 PERST#까지 최악 모델은 899.7 ns였다. B1.10은 U7 감지 스위치 뒤의 12 V 채널을 전용 3.0 V 기준과 저바이어스 비교기로 읽는다. [B1.10 벡터 회로도 10쪽](../../review/b1-12v-monitor/B1.10-schematic.pdf#page=10) · [ERC·넷리스트](../../review/b1-12v-monitor/) · [B1.9 기준 회로](b1-source-power-good.md#12-v-감지-저항-변경-검토) · [CEM 전원 차단과 문턱 창](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=27)

| 부품 | 역할 |
| --- | --- |
| R39·R40·R60 | 1.50 kΩ 및 499 Ω + 68 Ω으로 감지 비율을 설정한다. R39/R40은 초기 공차 ±0.01%, 최대 ±5 ppm/°C를 적용하고 R60은 ±0.1%, ±25 ppm/°C다. |
| U20·C26 | ADR4530BRZ가 3.0 V를 만들고 C26 1 µF가 기준 출력을 안정화한다. 입력 전원은 Pi FFC의 5 V다. |
| R61·R62 | R61 390 Ω이 Pi 전원 상실 시 C26이 U18 입력으로 방전되는 전류를 제한한다. R62 150 kΩ은 R61 개방 시 비교기 측 기준 입력을 내린다. |
| U18 | TLV3232DGKR의 1번 채널은 12 V 접점의 분압과 전용 기준을 비교한다. 2번 채널은 전용 기준이 R63/R64로 만든 Pi 입력 5 V의 절반을 넘는지 확인한다. |
| C27 | U18 전원 바이패스. 하면의 Murata GRM155R71C104JA88D, 100 nF·16 V·X7R·0402다. |
| U19 | 두 비교기 출력이 모두 HIGH일 때 U11에 12 V 정상 신호를 보낸다. U11과 U17에서 다른 레일 및 기존 JG1과 결합하고, U12가 복귀를 지연한다. |
| U13 | 10 kΩ 풀업 RESET#과 고속 전원 허가를 결합한다. TI SN74LVC1G57DBVR의 3번 핀을 HIGH로 묶어 2입력 슈미트 AND로 구성했다. |

U18의 2번 채널은 전용 기준의 전압 존재를 확인한다. Pi 전원이 4.75–5.25 V일 때, 부품·온도 공차를 포함한 감시 문턱은 2.294–2.713 V다. 기준이 그 이상으로 남은 상태에서 허용 오차를 벗어나는 경우에는 고장 주입으로 응답을 확인한다. Pi 전원이 함께 하강할 때는 U18 감시 문턱도 내려가므로 A11은 기존 리셋 경로를 포함해 별도 시험한다. 기존 U8의 12 V 출력은 NC로 두고 해당 채널의 양입력을 GND와 공용 기준에 연결했다. 3.3 V·AUX 비교기는 공용 2.5 V를 사용한다. U7의 전원 차단 상태에서 12 V 감지측 최대 모델은 **3.562 V**이고, U7이 보증하는 무전원 격리 한도는 **3.6 V**다. 정상 상한 12.96 V에서 R39의 모델 손실은 **59.1 mW**다. [ADI ADR4530 Table 3·9·11](https://www.analog.com/media/en/technical-documentation/data-sheets/ADR4520_4525_4530_4533_4540_4550.pdf#page=5) · [TI TLV3232 전기 특성](https://www.ti.com/lit/ds/symlink/tlv3232.pdf#page=6) · [TI TMUX1511 무전원 격리](https://www.ti.com/lit/ds/symlink/tmux1511.pdf#page=22)

## 계산과 남은 확인

| 항목 | 최악 공차 모델 |
| --- | ---: |
| 12 V 하강 문턱 | 10.886–11.015 V |
| 12 V 복귀 문턱 | 10.892–11.021 V |
| 11.04 V와 하강 문턱 사이 최소 여유 | 25.4 mV |
| 0.5 V/µs, 입력 오버드라이브 5 mV | 457.2 ns |
| 0.5 V/µs, 입력 오버드라이브 10 mV | 493.7 ns |
| 0.1 V/µs, 입력 오버드라이브 10 mV | 2.019 µs |
| 300 µF의 0.50 A 자연 방전, 입력 오버드라이브 10 mV | 114.526 µs |

입력 30 pF, 비교기부터 A11까지 100 ns, 기준 오차 ±2.3 mV와 비교기·감지 귀환 오차 ±7.5 mV를 가정했다. 비교기 데이터시트의 10 mV 응답값은 5 V 전원, 2.5 V 공통모드, 15 pF 출력 부하와 25°C에서 전형값이다. 100 ns와 PCB 귀환 오차는 실측할 배정값이다. 500 ns 한도와 493.7 ns 모델의 차이는 6.3 ns다. 더 느린 하강에는 공급원 선행 경보 JG1을 적용한다. R61의 무전원 입력 전류 상한은 기준의 전체 전압을 저항에 적용해 **7.94 mA**로 계산했다. Pi 전원 하강 중 순간 역급전과 12 V가 살아 있는 경우의 A11 동작은 따로 확인한다. [CEM Table 2](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=36) · [계산 스크립트](../../scripts/b1_12v_monitor_timing.py) · [공차와 계산 결과](../data/b1-12v-monitor-timing.json)

0.5 V/µs와 10 mV 조건에서 입력 모델에 걸리는 시간은 393.7 ns이므로 **U18의 비교기 응답부터 A11이 0.8 V를 통과하기까지 106.3 ns**가 한도다. U18.1부터 U19→U11→U17→U13을 따라 낮아지면 U14가 A11을 싱크하고 U15는 R36 뒤에서 구동을 해제한다. U14의 5 V 전파 최대 4 ns와 U15의 3.3 V 비활성 최대 5.5 ns(85°C 이하)는 각 제조사 시험 부하에서의 수치다. 보드에서 두 출력의 천이, R36 및 접점·DUT·프로브 부하가 합쳐진 결과는 A11 파형에서 확인한다. [TI U14 §5.7·시험 부하](https://www.ti.com/lit/ds/symlink/sn74lvc1g07.pdf#page=6) · [TI U15 §5.7](https://www.ti.com/lit/ds/symlink/sn74lvc1g126.pdf#page=6)

**초도 계측용 엔지니어링 검토판.** 시험은 P2의 TP13/TP14, Pi 5 V, R63/R64 접점, 전용 기준, U18 출력과 A11을 같은 트리거로 기록한다. 정상 입력 하한과 전원 리플, 기준 개방·차단, JG1 HIGH를 유지한 국부 하강, Pi 5 V만 상실하는 경우를 각각 검증한다. 공급원 예고와 전원·REFCLK 복귀 판정은 기존 P2 절차를 적용한다. [P2 계측 절차](b1-cem-power-probe-p2.md)

## Pi 5 FFC 전원과 부분 전원 시험

Mini의 JH1은 5 V를 DET_WAKE 분압에 사용한다. CEM의 JH2는 DET_WAKE와 함께 비교기·기준전압·리셋 논리에 5 V를 공급한다. DUT 전력은 Mini의 JP1과 CEM의 JP2에서 공급한다. Pi 측과 캐리어 측의 FFC 전원 접점은 각각 500 mA 정격이다. 5.25 V에서 연속 전류의 설계 배정값은 **Mini 1.48 mA, CEM 53.07 mA**다. CEM은 접점 하나에 전류가 집중되는 가정에서도 연속 전류 정격에 여유가 있다. CEM 5 V에 직접 연결된 커패시터의 명목 합계는 C29를 포함해 **6.81 µF**다. 0→5.25 V가 0.1 ms에 선형으로 오르면 이 커패시터만 약 **358 mA**를 받는다. 실제 기동 전류는 Pi의 상승률, 케이블, 커패시터와 기준전압 부하를 포함해 측정한다. [Pi 5 FFC 핀별 정격](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf#page=6) · [Hirose FH12](https://www.hirose.com/en/product/p/CL0586-0531-4-55) · [전류와 용량 계산](../data/b1-12v-monitor-timing.json)

U21 TPS3840PL43DBVR는 JH2의 5 V를 감시해 U7의 사용 중인 세 채널을 함께 제어한다. 하강 **4.236–4.365 V**, 상승 **4.411–4.590 V**로 계산했다. 상승 문턱 최대와 정상 입력 하한 4.75 V의 차이는 약 **161 mV**다. R65 22 kΩ은 U21 출력이 구동되지 않을 때 SEL을 풀다운한다. C29는 1 µF X7R이며 MR과 CT는 의도적으로 개방한다. CT 개방 시 냉간 시작 지연은 사양상 최대 350 µs다. U12의 PERST# 해제 타이머는 U7을 통해 검출하는 소켓 레일이 유효해진 뒤 진행한다. [회로도 10쪽](../../review/b1-12v-monitor/B1.10-schematic.pdf#page=10) · [TI TPS3840 전기 특성 및 시험 조건](https://www.ti.com/lit/ds/symlink/tps3840.pdf#page=6)

U21의 하강 응답 최대 30 µs는 TI의 과구동·램프·부하 조건에 적용한다. U7의 SEL 전환 최대 55 ns도 별도의 사양 시험점에 적용한다. 실제 캐리어의 차단 시간은 U7 D측 100 kΩ 풀다운의 방전, 기준전압 하강, FFC 급차단 시 동작을 포함해 계측한다. 0 V에서의 정상상태 역전류도 확인한다. [TI TMUX1511 동작 및 타이밍 조건](https://www.ti.com/lit/ds/symlink/tmux1511.pdf#page=7)

U7 감지 스위치가 열리기 전에 Pi 5 V가 급락할 때 DUT의 3.3 V나 AUX가 남아 있으면 U8·U9 입력 클램프로 전류가 흐를 수 있다. R37/R41을 **499 Ω**, R38/R42를 **2.87 kΩ**으로 바꿨다. 네 저항은 0603, ±0.1%, ±25 ppm/°C다. 3.597 V 접점과 저항 최솟값에서 클램프를 0 V, 스위치 저항을 0 Ω으로 둔 감지 입력의 상한은 **40.74 → 7.24 mA**다. U7이 꺼진 상태에서 이 두 분압점의 최대는 3.068 V다. 정상 최댓값에서 분압기 한 쌍의 손실도 22.1 mW에서 3.86 mW로 줄었다. [8쪽 회로도](../../review/b1-12v-monitor/B1.10-schematic.pdf#page=8) · [U7 전원 차단 조건](https://www.ti.com/lit/ds/symlink/tmux1511.pdf#page=4) · [U8 핀 전류 한계](https://www.analog.com/media/en/technical-documentation/data-sheets/1715fa.pdf#page=2) · [U9 입력 클램프](https://www.ti.com/lit/ds/symlink/tlv3602.pdf#page=5)

| 접점 | 하강 문턱 범위 | 0.5 V/µs · 30 pF · 50 mV의 A11 지연 모델 |
| --- | ---: | ---: |
| 주 3.3 V | 2.905–2.989 V | 425.7 ns |
| 3.3 Vaux 사용 시 | 2.910–2.985 V | 416.4 ns |

표는 **Pi 5 V가 정상일 때** 접점 3.003 V를 지난 뒤의 지연이며 비교기부터 A11까지 100 ns를 배정했다. 0.1 V/µs에서는 두 경로 모두 모델이 500 ns를 넘는다. Pi 전원 상실 시험에서는 C15·C26의 저장 전하와 DUT 측 클램프 전류가 동시에 PI5V_C를 일시적으로 떠받칠 수 있다. 각 감지 입력 전류의 한도와 PI5V_C에서 실제로 빠져나가는 역방향 전류를 각각 확인한다. [CEM TFAIL](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=36) · [감지 문턱·저항 공차·램프 계산](../data/b1-12v-monitor-timing.json)

1. 알려진 DUT를 꽂기 전에 P2에서 JP2와 Pi 5 V를 각각 인가하고, AUX 단독 조건도 반복한다. R4.1에서 PI5V_C, R2.1에서 PI5V_M을 읽는다. 외부 전원을 분리한 Pi 단독 조건에서는 JP1/JP2의 소켓 측 전압을 확인한다.
2. CEM의 12 V·3.3 V·선택형 AUX와 JG1을 유지하고 JH2의 5 V만 제어한다. 느린 하강·상승, Pi 전원 강제 단절, 저임피던스 방전을 각각 재현한다. JH2 전류는 Pi→보드를 양으로 정의하고 5 V 두 접점의 합을 양방향으로 기록한다. PI5V_C, R65.1, U7 감지 출력, A11의 시점을 비교하고 JG1 동시 하강과 AUX 단독 잔류도 반복한다. 5 V 복구 후에는 REFCLK 안정과 리셋 해제 순서를 확인한다. 부팅 전후에는 JH2의 전류 피크와 5 V 최저점을 기록한다.
3. Pi를 종료한 뒤에도 대기 상태에 따라 FFC 5 V가 남는다. 카드나 FFC를 옮기기 전에 Pi의 USB-C 전원 및 외부 DUT 전원을 차단하고 해당 레일이 내려간 것을 측정한다. [Pi 5 전원 상태](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf#page=5) · [초도 연결과 계측 절차](../a3-b1-bring-up.md)

## PCB와 제조 파일 검증

Mini 3.3 V 전용과 CEM 3.3 Vaux 감시 조립을 각각 검토할 수 있다. 전원·리셋 핀, 실장 좌표 및 상면 스텐실 변경을 확인하고 기준 카드로 시험한다. [소켓별 조립과 초도 시험](b1-10-populations.md) · [두 조립 옵션 ZIP](../../review/b1-12v-monitor/B1.10-POPULATION-OPTIONS.zip)

U12는 REFCLK를 감시하지 않는다. CEM은 소켓 전원 유효 후 100 ms, REFCLK 안정 후 100 µs를 각각 확인한다. Mini는 전원 유효 후 1 ms와 REFCLK 안정 후 100 µs를 확인한다. Mini의 R28은 4.87 kΩ, R30은 18.0 kΩ으로 바꿨다. U6의 두 감지 문턱 상한은 각각 2.963 V와 1.412 V로, 정상 소켓 전압 하한보다 낮다. 저속 전원 상승과 빠른 리셋에는 별도 파형 판정을 적용한다. [PERST# 해제와 파형 판정](b1-perst-release.md#mini-소켓의-정상-전압-범위와-리셋-시험)

4층 150 × 108 mm 캐리어의 외층만 수동 배선했다. B1.9 대비 신규 또는 수정 트랙 164개의 수평·수직·45° 방향을 확인했다. PCIe·REFCLK·USB의 트랙 및 비아 192개는 위치와 폭이 일치한다. CEM 송신쌍에 인접한 이전 TP5 비아의 안티패드가 사라지면서 경로 주변 0.5 mm 범위에서 In1과 In2의 접지가 각각 0.328 mm² 복원됐다. 이 범위에서 접지 면적 손실은 0 mm²다. B1.9와 기판 외곽도 일치한다.

U21·C29·R65를 U7 아래의 하면에 배치하고 0.20 mm 균일 폭으로 배선했다. U21.2–C29.1의 중심선은 3.378 mm다. U21·C29·R65에서 내층 접지면 관통 비아까지의 하면 배선은 각각 0.750·1.304·0.850 mm다. [U21 하면 Gerber·드릴 확대](../../review/b1-12v-monitor/B1.10-CAM-U21.png)

Mini와 CEM의 전체 조립 STEP을 갱신했다. 명목 모델에서 U21·C29·R65의 베이스 상단 간격은 각각 8.471·9.221·9.571 mm다. 실제 부품 높이와 체결 공차는 초도 조립에서 확인한다. [조립 STEP과 기구 검증](../../review/index.html#b1-12v-monitor)

U5·U6는 전원 정상 신호를 푸시풀로 구동한다. DVCC와 VCC는 각 상면 패드 사이의 **폭 0.20 mm, 길이 0.50 mm** 직선으로 연결했다. R22·R27을 22 kΩ 풀다운으로 바꾸고 각 접지 분기는 **폭 0.20 mm, 길이 1.175 mm** 직선으로 다시 배선했다. 두 접지 비아는 각 풀다운 옆으로 옮겼다. 0.60 mm 랜드와 0.30 mm 홀을 사용한다. [감시기 동작과 확인 파형](b1-perst-release.md#회로와-변경) · [회로도 6–7쪽](../../review/b1-12v-monitor/B1.10-schematic.pdf#page=6) · [상면 거버 확대](../../review/b1-12v-monitor/B1.10-CAM-supervisors.png)

C27을 상면에서 U18 바로 옆 하면으로 옮겼다. C27.1에서 U18.8까지의 전원 동박 중심선은 **10.557 → 1.746 mm**이며 새 경로는 폭 0.23 mm다. C27.2와 U18.4는 각각 **0.940 mm와 0.998 mm**의 개별 트랙으로 In2 접지에 연결된 비아에 닿는다. 초도 시험에서 U18의 5 V와 출력 천이를 함께 기록해 실제 링잉과 오동작을 확인한다. [이면 CAM 확대](../../review/b1-12v-monitor/B1.10-CAM-B.png) · [TI TLV3232 §7.3–7.4](https://www.ti.com/lit/ds/symlink/tlv3232.pdf#page=20) · [Murata C27 사양](https://pim.murata.com/asset/pim4/ceramicCapacitorSMD/GRM155R71C104JA88-01A-EN_PDF_CERAMICCAPACITORSMD)

TP5는 일반 PCIe 소켓 JC1 옆 상면으로 옮겼다. 중복을 제외한 이전 분기 중심선 **58.09 mm**와 관통 비아 두 개를 제거하고 폭 0.20 mm의 **2.49 mm** 분기를 배선했다. 기존 A11 인입은 원래 비아 접점까지 보존했다. 넷리스트와 PCB는 JC1.A11, U14.4, R36.2, R21.1, TP5.1을 같은 `C_PERST_N`에 연결한다. TP5에는 Ø1.50 mm 동박·마스크 개구가 있고 페이스트 개구가 없다. 보드에서 직접 계측할 때 TP5.1 신호와 C22.2 접지 사이 중심 거리는 4.47 mm다. 삽입 카드의 접점 타이밍 판정에는 P2의 TP7을 사용한다. 분기 단축으로 줄어드는 실제 부하와 파형은 초도 계측에서 확인한다. [TP5·C22 거버 확대](../../review/b1-12v-monitor/B1.10-CAM-PERST.png) · [회로도 8쪽](../../review/b1-12v-monitor/B1.10-schematic.pdf#page=8)

| 확인 항목 | 결과 |
| --- | --- |
| KiCad 9.0.7 ERC / DRC / 미연결 / 회로도 대조 | 0 / 0 / 0 / 0 |
| 독립 CAM 재확인 | Gerber 11개. R28/R30 네 패드와 U21·C29·R65의 아홉 패드를 포함한 72개 패드의 동박·마스크·페이스트, TP5 개구·페이스트 없음·분기 폭과 C22.2 개구 확인 |
| Excellon과 CAD 비교 | PTH 516개와 NPTH 10개 전체에서 위치·직경 일치 |
| 베어보드 전기검사용 IPC-D-356 | `CAM/B1.10.ipc`의 986개 검사 레코드와 191개 넷 그룹을 PCB와 대조. 비아 339개의 양면 텐팅을 PCB와 마스크 거버에서 확인하고 모두 `S3`으로 기록 |
| BOM과 CPL | 장당 123개, 주문 품번 65종. 상면 SMT 105개, 하면 SMT 13개, 상면 관통홀 5개 |
| Open CASCADE STEP | 유효 솔리드 130개, 전체 외곽은 B1.9와 동일 |

조립 STEP에서 123개 구성품과 기판 외곽을 확인했다. U13은 KiCad의 SOT-23-6 외형을 사용한다. 실제 DBV0006A 패키지 높이 최대는 1.45 mm다. U13.5에서 바이패스 C20.1까지의 상면 동박은 폭 0.18 mm, 길이 3.08 mm다. [TI DBV 기구 및 랜드 도면](https://www.ti.com/lit/ds/symlink/sn74lvc1g57.pdf#page=33) · [U13 배선 확대](../../review/b1-12v-monitor/B1.10-CAM-U13.png)

중첩 이미지는 Gerber 동박·마스크·실크·외곽에 PTH/NPTH를 올려 확인한 결과다. 하면은 보드 뒤에서 보는 방향이다. CAM 파서의 Excellon **G90 헤더 위치** 알림은 모든 홀 위치와 직경을 CAD와 직접 대조했다. 양면 조립 기준의 수량별 예산을 갱신했다. [검토 화면](../../review/index.html#b1-12v-monitor) · [Gerber·Drill·BOM·CPL·STEP ZIP](../../review/b1-12v-monitor/B1.10-CEM-ENGINEERING.zip) · [비교 데이터](../data/b1-12v-monitor-checks.json)

KiCad 9.0.7의 IPC-D-356 내보내기는 비아 솔더마스크 필드를 초기화하지 않는다. 현재 ZIP에는 양면 마스크 거버와 KiCad의 텐팅 설정을 대조해 보정한 IPC-D-356을 넣었다. 다시 내보낼 때도 같은 보정과 전수 검사를 적용한다. [KiCad 9.0.7 내보내기 코드](https://github.com/KiCad/kicad-source-mirror/blob/9.0.7/pcbnew/exporters/export_d356.cpp#L163-L207) · [검사 스크립트](../../scripts/check_b1_12v_monitor.py)

## FFC에서 소켓까지의 고속 경로

KiCad 프로젝트에서 PCIe·REFCLK·전원 넷 클래스 정의를 복구했다. 앞서 사용한 `*_CLK_[PN]` 패턴은 실제 KiCad에서 클럭 넷에 적용되지 않아 P와 N을 직접 지정했다. 전원 클래스는 실제 공급 레일에 적용하고, 기존 0.20 mm 이격으로 DRC를 다시 확인했다. B1.10의 일곱 차동쌍을 두 커넥터 접점부터 새 거버까지 대조했다. 각 극성이 분기 없이 이어지며, 아래 길이는 캐리어의 동박 중심선이다. [양면 Gerber 경로 지도](../../review/b1-12v-monitor/B1.10-channel-map.png) · [경로와 핀별 검증](../data/b1-12v-monitor-checks.json)

| 경로 | TX 길이 | RX 길이 | REFCLK 길이 | USB 길이 |
| --- | ---: | ---: | ---: | ---: |
| JH1 → JM1 Mini | 46.636 mm | 47.584 mm | 40.636 mm | 31.381 mm, JU1 → JM1 |
| JH2 → JC1 CEM | 73.189 mm | 49.379 mm | 42.933 mm | — |

동일 쌍의 CAD 중심선 길이 차이는 모두 0.000002 mm 미만이다. 모든 외층 신호 비아에는 두 접지층과 동박으로 연결된 접지 비아가 2.128 mm 이내에 있다. 각 FFC 커넥터의 신호 사이 GND 접점 네 개는 1.100–1.318 mm 동박으로 접지 비아에 닿는다. 신호 비아 중심 반경 0.8 mm 및 커넥터 랜드 중심 반경 1.6 mm 밖에서 인접 기준면이 끊기는 신호 중심선은 확인되지 않았다. Mini 상면과 CEM 하면의 REFCLK 개구 네 개도 현행 Gerber와 대조했다.

Pi 5 FFC는 길이 50 mm 이하, 16핀·0.50 mm 피치, 반대면 접점, 연속 접지 위 차동 90 Ω ±10% 조건을 적용한다. 캐리어의 배선 길이와 기준면 검사는 커넥터 배럴·FFC 전환·REFCLK 프로브 부하를 포함한 채널 계측과 함께 사용한다. 초도품은 알려진 x1 DUT로 Gen1 링크를 확인하고, 별도로 Gen2 협상과 반복 열거를 기록한다. [Pi 5 FFC 사양](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf#page=8) · [초도 카드 시험 순서](../a3-b1-bring-up.md)

Mini 조립도는 A3 NTC 초도품의 실장품 286개로 갱신했다. 두 제작 ZIP의 PCB와 회로도를 직접 열어 래인·REFCLK 극성과 전원·리셋 핀을 대조했다. A3는 3.3 V만 소비하며, B1.10을 기본 조립한 상태에서는 Mini의 리셋 해제를 위해 1.5 V도 공급한다. [A3 NTC 장착 STEP과 치수](../bench-mechanical-design.md#b110-전체-조립) · [넷리스트 및 PCB 대조 결과](../data/a3-ntc-b1-10-interface.json)

## 조달과 양면 조립 견적

R40의 562 Ω ±0.01% 소량 공급을 확인하지 못해 R40/R60을 **499 Ω ±0.01% + 68 Ω ±0.1%**로 변경했다. 두 저항은 같은 0603 랜드를 쓰며 분압 하단 저항은 합계 567 Ω이다. 499 Ω과 68 Ω 모두 공개 컷테이프 재고를 확인했다. 562 Ω ±0.05%·±25 ppm/°C를 기존 4.75 Ω과 조합하면 계산상 복귀 문턱이 11.04 V를 넘고, 0.5 V/µs의 지연도 518.7 ns다. [R40 DigiKey](https://www.digikey.com/en/products/detail/stackpole-electronics-inc/RNCF0603TKY499R/4072346) · [R60 DigiKey](https://www.digikey.com/en/products/detail/yageo/RT0603BRD0768RL/1072623)

JLCPCB Standard PCBA 공개 요율과 이전 동일 치수 4층 기판 가격으로 합산했다. SMT 436접점, 수작업 177접점, QFN X-ray 장당 2개, 지그 2개를 적용했다. 피더 60종을 공용으로 쓸지, 양면에서 52+11회로 계산할지에 따라 표의 실장비가 달라진다. R22·R27은 22 kΩ 0603으로 산정했다. 공통 부품은 B1.9에 적용한 물량과 가격이 기준이다. ADR4530BRZ와 TLV3232DGKR는 기존 관측 가격, C27, U13과 U21은 공개 소량 단가를 적용했다. 조립사 사급 접수와 실제 납기는 확인이 필요하다. 배송·세금·호스트·하네스·기구 제작비는 별도다. [JLCPCB 요율](https://jlcpcb.com/help/article/pcb-assembly-price) · [U13 Mouser](https://www.mouser.com/en/ProductDetail/Texas-Instruments/SN74LVC1G57DBVR?qs=nqigI8dpoHKYyy2rD03TwQ%3D%3D) · [계산 원자료](../data/b1-12v-monitor-budget.json)

| 수량 | 기판비 이력 | 실장비 모델 | 부품비 | 합계 |
| --- | ---: | ---: | ---: | ---: |
| 5장 | $87.18 | $214.19–218.78 | $430.75–448.09 | **$732.12–754.05** |
| 10장 | $98.98 | $232.19–236.78 | $733.47–775.18 | **$1,064.64–1,110.94** |
| 20장 | $122.48 | $284.60–289.19 | $1,436.77–1,521.32 | **$1,843.85–1,932.99** |
