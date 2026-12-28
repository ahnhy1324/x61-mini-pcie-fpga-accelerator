# X61 Mini PCIe FPGA Accelerator

ThinkPad X61의 Mini PCI Express 포트를 사용하는 FPGA 연산·데이터 처리 시험카드와 독립 PCIe 인터페이스 벤치 프로젝트입니다. 현재 작업 범위는 PCB 하드웨어이며 FPGA 소프트웨어는 개발·실행하지 않습니다.

[E.1h와 B1.14-ME 수량별 예산](docs/manufacturing/p2e-me-budget.md) · [카드와 지그 수량을 따로 선택](review/manufacturing.html#p2e-budget) · 5장씩 $2,657.13–2,761.00입니다. FPGA 소량 공급과 특수 공정비는 미확정입니다.

[S2 전원과 감시 회로 검토](docs/manufacturing/a3-p2e-resistors.md) · [DigiKey 소량 주문표](docs/manufacturing/p2e-resistors.csv) · 카드 5장분 전원·감시 저항은 $61.77입니다. AUX 상한 여유는 3.764 mV, 감지 지연 3.5 ms에서 DONE은 96.874 ms로 계산했습니다. 지그 전류와 노이즈, 리셋 파형의 실측 전 제작은 보류합니다.

**[P2E E.1h · X61 WWAN 절전 전원과 열 차단점](docs/manufacturing/a3-p2e.md)** · [8층 KiCad·벡터 회로도·거버·BOM·STEP](review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2E.zip) · [전원 배선 확대](review/a3-ntc-push-pull/A3-P2E.svg) · [동작 조건과 양면 3D](review/index.html#p2e)

[D.2와 E.1h 거버 비교](review/a3-ntc-push-pull/A3-P2E-planes.svg) · [접지면과 감지선 확대](review/environment.html#geometry-title) · [배선 변경과 남은 시험](docs/emi-noise-layout.md)

[E.1h 거버 확대 18곳](review/a3-ntc-push-pull/A3-P2E-spacing.svg) · U2 접지 비아를 패드에서 빼고 SerDes 감지선을 옮겼습니다. 23개 넷의 선분 113개를 110개로 정리했습니다. [거버 식각 검사](docs/data/a3-p2e-etch.json)에서 좁은 평행 틈과 작은 폐쇄 공백은 각각 0건입니다. 8층과 홀 지름, 고속 신호의 경로와 비아 중심을 유지했습니다.

R1·R2 미실장 패드의 페이스트 개구 4개를 풋프린트에서 제거했습니다. 양면 거버가 조립용 스텐실과 일치합니다. [스텐실 확대도](review/a3-ntc-push-pull/A3-P2E-stencil.svg), [제조 검토서](docs/manufacturing/a3-p2e-rfq.md)와 [내층 간격표](docs/manufacturing/a3-p2e-inner.csv)를 함께 보세요. E.1g 대비 비아 644개의 최소 랜드를 넓혔고 238곳은 중심도 옮겼습니다. 공구 지름 +50 µm에서 추가 반경 손실 25 µm를 적용한 최소 링은 77.31 µm입니다. 두 홀의 상대 접근 50 µm를 적용한 최소 홀 간격은 280.24 µm입니다. 두 가정은 제조사가 확인해야 합니다. [비아 가공 여유](review/environment.html#via-audit)와 [층간 정렬 영향](review/environment.html#reg-audit)을 확인하세요.

E.1은 슬롯 1.5 V로 주전원을 제어하는 시험판입니다. 슬롯에서는 J1.48 전원이 필요하며 USB-C는 분리 시험에만 사용합니다. **온도 차단점만 바꾸려면 기판을 다시 제작할 필요가 없습니다.** R173은 기본 57.6 kΩ입니다. 조기 차단용 49.9 kΩ과 지연 차단용 71.5 kΩ을 각각 대조했고 거버·드릴 17개가 일치했습니다. 산업용 U1은 조립 전 선택할 수 있습니다. 실측 전이며 제작과 장착은 보류합니다. 아래 D.2는 1.5 V가 필요 없는 비교판입니다.

[E.1h 기동 지연 비교](review/index.html#e-timers) · [C144와 C147 검토](docs/manufacturing/a3-p2e-timers.md) · [하면 교체도](review/a3-ntc-push-pull/A3-P2E-timers.svg)

[E.1 방전과 재기동 검증](docs/manufacturing/a3-p2e-cycle.md) · [시간·전류 비교](review/index.html#e-cycle) · [두 저항 시험 위치도](review/a3-ntc-push-pull/A3-P2E-pair.svg)

온도 조정은 R174가 10 kΩ일 때 R173만 바꿉니다. 잔류 전압을 줄이는 2.87 kΩ / 499 Ω 시험은 두 부품을 함께 바꿔야 합니다. E.1 열 판정에 동박 전압차와 납땜 오차를 추가했습니다.

[E.1 열 보호와 기동 전류](docs/manufacturing/a3-p2e-limits.md) · [접점별 결과](docs/data/a3-p2e-cn10.json)

**[E.1용 B1.14-ME 지그](docs/manufacturing/b1-14-me.md)** · [KiCad·회로도·거버·STEP](review/b1-cem-release-timer/B1.14-ME.zip) · [상면 스텐실 비교](review/b1-cem-release-timer/B1.14-ME.svg)

E.1은 1.5 V도 감시하는 ME 실장을 사용합니다. 지그 R32를 제거하고 R30에 19.1 kΩ을 실장합니다. 3.3 V 전용 M은 D.2 비교용입니다.

**[M1.2 무부하 계측 카드](docs/manufacturing/x61-cn10-probe.md)** · [52핀 대조표](review/x61-cn10-m1/Contacts.csv) · [E.1 기동과 복귀](docs/manufacturing/a3-p2e-start.md) · [계측 위치도](review/a3-ntc-push-pull/A3-P2E-probes.svg) · [양면 간섭 검사](review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2E-fit.svg)

E.1의 전원 허가에 쓰는 48번은 M1.2의 TP14에서 확인합니다. 6번 TP3, 28번 TP15와 분리했습니다. 가속카드 장착 후에는 R5.1에서 호스트 리셋, U7.5에서 FPGA 리셋을 읽습니다. E.1에서 U7.2와 R4.2는 접지입니다.

**[P2D D.2 · CORE 기동 전류와 과도 응답](docs/manufacturing/a3-p2d-core.md)** · [양면 교체 위치](review/a3-ntc-push-pull/A3-P2D-core.svg) · [카드 ZIP과 시험용 BOM](review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D.zip) · [전류와 전압 여유 비교](review/index.html#p2d-core)

기본 BOM과 8층 동박을 유지합니다. C25와 R139를 바꾼 외부 시험안은 카드 ZIP의 `Assembly/CORE`에 있습니다. 접점 하한에서 CORE 충전 전류는 계산상 503.41 → 477.84 mA입니다. 순차 기동 중 최대치는 U46의 518.87 mA로 같습니다. 지그의 500 mA 중지 기준과 X61의 슬롯 판정을 구분했습니다. 실측 전이며 제작과 X61 장착은 보류합니다.

**[P2D D.2 · X61 WWAN 전원과 리셋](docs/manufacturing/a3-p2d-cn10.md)** · [양면 장착도](review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D-fit.svg) · [공간 검사 STEP](review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D-clearance.step) · [M1.2 및 D.2 파형 기록 도구](review/x61-cn10-m1/X61-CN10-M1-ENGINEERING.zip) · [접점 조건별 비교](review/index.html#p2d-cn10)

D.2는 U7의 1번과 2번 사이에서 전원을 측정하고 5번에서 리셋 출력을 읽습니다. X7R 조립의 순차 기동 계산값은 상류 3.30 V에서 최대 477.80 mA, 카드 접점 하한 3.003 V에서 최대 518.87 mA입니다. X61의 실제 공급 능력과 간섭은 실측 전입니다. 제작과 장착은 보류합니다.

**[P2D D.2 · 냉기동 전류와 탈착식 측정 가이드](docs/manufacturing/a3-p2d-charge.md)** · [측정점 확대](review/a3-ntc-push-pull/A3-P2D-charge.svg) · [가이드 STEP·DXF와 파형 판정기](review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D.zip) · [오차 계산 화면](review/index.html#p2d-charge)

기존 8층 카드와 B1.14-M의 고정홀을 씁니다. 카드 ZIP의 `Checks/Charge`에서 Pi FFC와 USB-C를 분리한 첫 시험 절차를 확인합니다. R7 교정 목표에서 순차 기동 전류의 최대 보고값은 490.92 mA로 예상합니다. 오차 포함 500 mA가 되면 중지합니다. 열시험과 X61 장착 시 가이드를 제거합니다. 실측 전이며 제작을 보류합니다.

**[P2D Artwork D.2 · 표시 신호 배선과 전원면](docs/manufacturing/a3-p2d-routing.md)** · [거버 전후 확대](review/a3-ntc-push-pull/A3-P2D-routing.svg) · [카드 KiCad·회로도·거버·BOM](review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D.zip) · [배선 검토 화면](review/index.html#p2d-routing)

8층과 부품 배치를 유지했습니다. PG_BUF는 64.41 → 46.38 mm, DONE_BUF는 60.09 → 50.57 mm로 줄었고 비아 4개를 제거했습니다. 조립 및 제작 검토에는 D.2의 도면·거버·드릴을 함께 사용합니다.

[IO0 배선과 부팅 검토](docs/manufacturing/a3-p2d-spi.md) · [구성 플래시 변경 전후](review/a3-ntc-push-pull/A3-P2D-IO0.svg) · [전송량별 계산](review/index.html#p2d-spi)

8층을 유지하고 구성 플래시 IO0의 비아 사이 배선을 일곱 선분에서 두 선분으로 줄였습니다. USB 전원 경로의 통과 폭은 0.298 mm입니다. 19.4 MHz·160 KiB의 X7R 계산은 99.183 ms이며 비압축 소계는 169.833 ms입니다. 실제 부팅과 X61 장착 검증 전까지 제작을 보류합니다.

[P2D 전원부 X5R 시험안](docs/manufacturing/a3-p2d-x5r.md) · [교체 위치](review/a3-ntc-push-pull/A3-P2D-X5R.svg) · [실장과 기동 계산](docs/data/a3-p2d-x5r.json) · [기본판과 실장안 비교](review/index.html#p2d-x5r)

같은 8층 기판에서 부품 10개만 바꿉니다. X7R 기본 조립은 유지합니다. B1.14-M에서 시험할 X5R은 카드 ZIP의 `Assembly/X5R/` 전용 BOM·CPL과 판정기를 씁니다. 중심값 지시 가정에서 순차 기동 486.48 mA, U5와 U46 중첩 642.84 mA입니다. 온도 차단점 조정은 R173 한 개만 교체하는 별도 시험입니다. 실측 전 제작 보류입니다.

**[B1.14-M 4층 지그와 P2D 통합 검토](review/index.html#b1-14)** · [지그 KiCad·거버·드릴·STEP과 시험표](review/b1-cem-release-timer/B1.14-M.zip) · [전원 배선 전후 비교](review/b1-cem-release-timer/B1.14-copper.svg) · [열 보호와 교체 위치](review/b1-cem-release-timer/B1.14-M-thermal.svg) · [감시 전압 측정점](review/b1-cem-release-timer/B1.14-M-probes.svg) · [검증 결과와 시험 순서](docs/manufacturing/b1-14-monitor.md)

[B1.14 기판](docs/manufacturing/b1-14-mini-por.md)의 R28·R29만 교체해 지그 전원 감지 범위를 조정합니다. P2D와 지그의 접지 경로까지 포함해 전원 5핀·접지 14핀에서 U33 입력의 계산 여유가 36.58 mV에서 49.89 mV로 늘었습니다. 접촉 불량 시 사용을 중지합니다. 충전이 겹치면 581.9 mA로 500 mA를 넘을 수 있어 실측 전까지 제작을 보류합니다.

**[A3 R4.10-P2D · 기동 중 전원 차단 시험판](docs/manufacturing/a3-reset-p2d.md)** · [KiCad·PDF·STEP·CAM 묶음](review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D.zip) · [P2C와 P2D 거버 비교](review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D.svg) · [누설 전류별 방전 계산](review/index.html#p2-restart)

**열 차단점은 기존 NTC 기판의 R173만 교체해 조정할 수 있습니다.** P2D는 U46의 기동 중단에 대비해 C173과 병렬로 R184를 실장한 별도 8층 시험판입니다. P2C는 비교 기준입니다. 실측 전이며 제작은 보류합니다.

**[이전 A3 R4.10-P2C 리셋 시험판](docs/manufacturing/a3-reset-p2.md)** · [설계 ZIP](review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2.zip) · [배선과 양면 3D](review/index.html#reset-p2) · [P2 장착 간격](docs/a3-x61-fit.md) · [열 차단점 계산](review/index.html#a3-r173) · [상면 온도 보호 신호와 하면 R173 위치](review/index.html#p2-thermal)

[고온 차단·복귀 모의](docs/manufacturing/a3-reset-p2.md#동작-중-고온-차단과-복귀-시험) · [신호를 연결할 패드](review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2-thermal.svg) · Pi 케이블을 분리한 B1.13에서 기본 P2C의 동작 중 차단·복귀를 확인하는 7채널 절차입니다. 실제 온도와 X61 재열거는 별도로 검증합니다.

[P2C 출력 커패시터 시험안](docs/manufacturing/a3-p2c-x6s.md) · [상면 교체 위치](review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2-x6s.svg) · [전류·기동 시간 비교](review/index.html#p2-x6s) · 기존 기판에 네 자리만 바꿔 비교합니다. 기본 실장표는 그대로이며 두 안 모두 제작 보류입니다.

[P2C 기동 지연과 TP39](review/index.html#p2-gate) · [상면 측정점 확대](review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2-gate.svg) · [P2B 입력 전류와 C24 패턴 변경](review/index.html#p2-filter) · [변경 전후 거버 확대도](review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2-filter.svg)

[P2C와 B1.13 조립 및 리셋 비교](review/index.html#p2-bench) · [Mini / CEM 기구 설계](docs/bench-mechanical-design.md) · [지그 측정표와 판정 방법](docs/manufacturing/b1-13-mini-por.md) · [B1.13 설계 ZIP](review/b1-cem-release-timer/B1.13-MINI-POR.zip)

**이전 B1.13 지그와 P2C 조합입니다.** U23을 LTC6995-2로 바꾸고 R69를 출력에 연결했습니다. [리셋 경로 확대](review/b1-cem-release-timer/B1.13-Mini-por.png)에서 청록색 배선을 확인합니다. B1.12에 부품만 바꾸면 반복 리셋이 발생할 수 있습니다. 2 mV/ms에서 링크 훈련 20 ms를 뺀 계산 여유는 4.22 ms이며 1 mV/ms에서는 53.44 ms 부족합니다. 실제 Pi 링크와 전원 파형 확인 전까지 제작을 보류합니다.

**이전 P2C에서 변경한 항목입니다.** C172를 220 pF로 바꾸고 U46 ON 신호를 상면 TP39로 연결했습니다. P2B에서는 C172만 교체할 수 있지만 TP39는 없습니다. C24가 0603으로 바뀌었고 C161의 비아까지 186곳을 충전·평탄화·도금합니다. C7·C11·C16 각 10 µF와 C167 560 pF는 한 세트입니다. 이전 22 µF 세 개를 유지하고 C167만 바꾸면 계산상 680.26 mA까지 올라갑니다. 지그 관리 조건의 분리 충전 추정은 R7 측정 오차 포함 487.23 mA입니다. [X61 재기동 계산](review/index.html#p2-slot)에서 저전압·고저항과 세 출력 상한을 가정하면 정지 후 복귀 여유는 +108.60 mV, 분리 충전 중 유지 여유는 +34.85 mV입니다. U5·U46 충전이 겹치면 +1.04 mV로 줄어듭니다.

P2는 리셋 비교기 TLV4041R5DBVR 옆으로 0402 저항 세 개를 옮겼습니다. 감지망은 13.87 mm에서 3.56 mm로 줄었습니다. J1.22 입력 동박은 3.04 pF로 추정합니다. 128개 조합에서 감지점의 LOW 여유는 103.95 mV, HIGH 여유는 86.72 mV입니다. ERC·DRC·미연결·회로도 차이 각 0건입니다. 입력 용량, 전원 전환과 실제 열거는 미확인입니다. P2에는 새 PCB가 필요합니다. **온도 설정만 조정할 때는 R4.10과 P2 각각의 기판에서 R173을 교체할 수 있습니다.** 기본 57.6 kΩ으로 먼저 시험합니다.

[P2 배선 수정 전후 거버](review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2-width.svg) · [전원 경로 저항과 제조 검사](docs/manufacturing/a3-reset-p2.md#전원-배선과-제조-검사) · [검토 화면](review/index.html#p2-width)

[P2 체결부와 USB-C 측정점 변경 전후](review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2-interfaces.svg)에서 TP14의 노출부와 체결 영역 사이 간격을 0.025 mm에서 0.550 mm로 늘렸습니다. [프로브 좌표와 조립 조건](docs/manufacturing/a3-reset-p2.md#체결부와-외부-시험점)을 갱신했습니다. 추가 검사 5가지를 켠 상태에서 DRC 경고도 0건입니다.

P2의 직선 중간 폭 변화는 내층 29곳에서 0곳, 외층 54곳에서 패드·분기 5곳으로 줄었습니다. 최소 연결 폭 0.10 mm를 오류로 설정해 기존 6건을 수정했습니다. 거버와 원본의 트랙 4,511개가 일치합니다. [감시선과 접지 동박](review/index.html#p2-monitors)을 정리해 상면 감시선 아래의 접지 공백 합계를 5.890 mm에서 3.146 mm로 줄였습니다. 네 경로의 공백과 실측 항목은 [전후 도면](review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2-monitors.svg)과 [검사표](docs/manufacturing/a3-reset-p2.md#감시선과-접지-동박)에 정리했습니다. [U4 출력단 C8·C9](docs/manufacturing/a3-reset-p2.md#u4-출력단-c8c9-선정)를 각 10 µF로 바꾸고 패드와 BOM·CPL을 맞췄습니다. 배치와 방향은 유지했습니다. 실제 동작 조건에서 두 부품의 합계가 10 µF 이상인지 확인해야 합니다.

[P2 전원 기동과 구성 시간](review/index.html#p2-startup)에서 전송량과 전원 중첩을 비교합니다. 추가 지연을 가정한 19.4 MHz, 160 KiB 예는 기본 99.183 ms, [하면 C144 한 개를 68 pF로 바꾼 외부 시험](review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2-C144.svg)은 98.673 ms입니다. 실제 데이터량은 미확인입니다. [이전 B1.12 초도 기동 조건과 파형 판독](docs/manufacturing/a3-reset-p2.md#b112-초도-기동-전류)에 따라 지그 JP1 전압과 R7 전류를 확인합니다. **제작 보류 상태이며 P2C의 기본 C144는 100 pF입니다.**

**이전 기준판은 A3 NTC-RAMP R4.10과 B1.12 지그입니다. 두 카드 모두 제작을 보류합니다.** 카드 8층과 지그 4층을 유지했습니다. FPGA 구성용 SPI 배선 길이는 R4.2의 195.32 mm에서 R4.10의 60.72 mm로 줄었습니다. R4.4부터 CS# 풀업 R23은 하면 플래시 옆에 있습니다. R4.10은 U47과 100 pF C172로 U5의 PG 이후 U46을 지연합니다. R4.7에서 확보한 소켓 입구 간격을 유지했습니다. R4.8에서 R171을 U6 반대편에 놓고 R25와 도금홀 두 곳을 옮겨 [IO1 분기 8.43 mm](review/index.html#r48-io1)를 없앴습니다. R4.9에서 [J1.7의 상시 접지를 Q1으로 교체](review/index.html#r49-clkreq)했습니다. 이 배선 변경에는 새 PCB가 필요합니다. [R4.10 양면 장착 도면과 M1.2](review/index.html#cn10-m1)에서 확인할 수 있습니다. C144 220 pF와 C173 10 nF 조합은 효율 70%, 코어 310 mA에서 입력 492.9 mA로 추정됩니다. 두 단계가 겹치면 코어 300 mA에서도 586.5 mA입니다. EBR 56개를 각각 초기화하는 비압축 조건에서 U2 공칭 기울기와 62 MHz·저속 192클럭을 가정한 기동 예시는 94.30~103.82 ms입니다. U2까지 느려지면 105.899 ms입니다. 별도 조건에서 U2의 초기 충전 전류는 455.6 mA, JP1과 U33의 충전을 더하면 491.3 mA로 추정합니다. [C167 세 조합과 초기화 시간 비교](review/index.html#r43-vin)에서 확인할 수 있습니다. 플래시 읽기 여유, 실제 전류, PERST# 해제 시점은 측정 전입니다. 온도 설정은 기존 기판의 R173 한 개로 조정합니다.

**[X61 접점 전원과 리셋](docs/x61-slot-margin.md)** · 카드 3전원·12접지 접점을 이상적으로 3.003 V에 고정한 계산에서 U46 단독 충전 522.2 mA, U5와 중첩 시 626.2 mA입니다. U7의 전원 하한 여유는 약 2 mV이며, PERST#가 정확히 2.000 V이면 HIGH를 보장할 여유가 없습니다. [접점별 전류 비교](review/index.html#x61-slot-power)와 R4.10 ZIP의 `Checks/X61-events.csv`에서 지그와 X61 시험을 구분했습니다. 실제 전원·리셋 및 절전 동작은 미측정입니다.

**R4.10에서 [J1.22 리셋 입력](docs/manufacturing/a3-ntc-r4.md#j122-리셋과-입력-한계)을 수정했습니다.** 3.3 V에서 기존 R5만으로 33 µA가 흐르던 문제와 U7의 LOW 판정을 개선했습니다. [거버 비교](review/a3-ntc-push-pull/A3-NTC-RAMP-R4-perst.svg)에서 R4·R5의 긴 내층 분기를 확인할 수 있습니다. 이 변경은 새 PCB가 필요합니다. 열 차단점만 시험할 때는 [기존 NTC 기판의 R173](review/a3-ntc-push-pull/A3-NTC-RAMP-R4-R173.svg)을 교체합니다.

[지그에서 네 부품을 바꿀 때](review/index.html#r49-four) · [양면 작업 위치](review/a3-ntc-push-pull/A3-NTC-RAMP-R4-four.svg) · [시험 조건](docs/manufacturing/a3-ntc-r4.md#b112에서-네-부품을-교체하는-시험)

기본 BOM은 유지합니다. C144·C147·C173·C24 교체 시 19.4 MHz에서 100 ms 직전까지 계산한 전송량은 169,273 → 236,149 B입니다. C24 후보는 바이어스와 편차를 고려하면 2.378 µF로 3 µF 기준에 미달합니다.

**조립 주의** · USB-C J3의 표면실장 패드 18개와 실드용 도금 장공 4개를 확인했습니다. 실드 탭에는 별도 납땜과 검사가 필요합니다. [P2 실드 탭과 인쇄 검사](docs/manufacturing/a3-reset-p2.md#체결부와-외부-시험점)

[같은 기판의 기동 시험](review/index.html#r46-trial)은 하면 C144와 상면 C173만 교체합니다. 기본 부품은 그대로 발행했습니다. 시험 조합은 기존 지그의 전압 하한에서 501.47 mA로 한도를 넘습니다. JP1을 3.37 V ±0.25%로 관리하는 외부 시험에 한해 계산상 494.10 mA, 별도 저속 조건에서 100.563 ms입니다. 62 MHz의 40% 읽기 창에서는 5.84 ns가 부족합니다. [교체 위치](review/a3-ntc-push-pull/A3-NTC-RAMP-R4-timing.svg)와 ZIP의 `Checks/R4-events.csv`에서 카드 TP2와 지그 TP2를 구분합니다. **기존 99.168 ms 판정은 철회했습니다.** [전송량과 설정 시간 비교](review/index.html#r47-transfer)에서 클럭과 EBR 수를 바꿀 수 있습니다. [프레임 계산과 실측 절차](docs/manufacturing/a3-ntc-r4.md#구성-전송량-산정)에 따라 19.4 MHz에서 기본 조립의 데이터 예산은 169,273 B입니다. 전환 등 1 ms를 추가로 예약한 수치입니다.

[B1.12에서 19.4 MHz 읽기 시험](review/index.html#r47-reset)은 기본 조립과 R69를 유지합니다. Pi 5 외부 리셋 대기 시작과 지그 전원 유효 시점을 맞추고 200 ms를 기다리면, 712,082 B와 예비 1 ms를 포함한 169.950 ms 전송 뒤 계산상 30.050 ms가 남습니다. Pi 대기가 50 ms 먼저 시작하면 19.950 ms 부족합니다. 지그 전용 계산이며 X61의 열거와 구분합니다.

[U5·U46 충전 간격](review/index.html#r46-pg) · [SPI 거버 전후 비교](review/a3-ntc-push-pull/A3-NTC-RAMP-R4-spi.svg) · [전류와 시간 비교 · 양면 3D · 거버](review/index.html#ntc-r4) · [R4.10 KiCad·PDF·STEP·CAM·실장 파일](review/a3-ntc-push-pull/A3-NTC-RAMP-R4.zip) · [R4.1·R4.10 패드 비교](review/a3-ntc-push-pull/A3-NTC-RAMP-R4-lands.svg) · [R4·R4.10 감시선 비교](review/a3-ntc-push-pull/A3-NTC-RAMP-R4-sense.svg) · [R3·R4.10 전원 거버 비교](review/a3-ntc-push-pull/A3-NTC-RAMP-R4-copper.svg) · [R4.10 전원 설계와 검증 절차](docs/manufacturing/a3-ntc-r4.md) · [B1.12 지그](review/b1-cem-release-timer/B1.12-MINI-DELAY.zip)

**이전 R2와 B1.12 지그의 비교입니다.** [통합 검토 화면](review/index.html#b1-delay)에서 회로 위치, 지연과 전류를 확인할 수 있습니다. B1.12는 Mini 전원 정상 신호에만 지연을 추가한 4층 PCB입니다. B1.11과 제조 파일을 섞지 마세요. 70% 효율의 빠른 기동 예는 522.4 mA로 500 mA를 초과해 발주를 보류합니다. [B1.12 KiCad 및 제조 ZIP](review/b1-cem-release-timer/B1.12-MINI-DELAY.zip) · [조립 및 시험 절차](docs/manufacturing/b1-12-mini-delay.md)

**[이전 전원 시험판 NTC-RAMP R2](review/index.html#r2-head)**는 기존 8층 RAMP에서 C24를 15 µF, C147을 1 nF로 바꿨습니다. 두 부품은 [하면 교체도](review/a3-ntc-push-pull/A3-NTC-RAMP-locations.svg)에서 확인할 수 있습니다. B1.11에서 빠른 충전 가정은 488.7 mA이며 효율이 70%로 낮아지면 521.3 mA입니다. 초기화 계산은 91.50~94.11 ms로 줄었지만 느린 입력에서 리셋 해제 후 20 ms를 넘길 수 있어 발주를 보류합니다. 열 차단점은 R173 하나로 조정합니다. [KiCad·거버·드릴·BOM·CPL·STEP과 검증 자료](review/a3-ntc-push-pull/A3-NTC-RAMP-EVAL.zip) · [배선과 기동 시험 기준](docs/manufacturing/a3-ntc-ramp.md) · [거버 확대](review/a3-ntc-push-pull/A3-NTC-RAMP.svg)

**이전 A3 NTC 열 보호 견적판**은 약 60°C 차단과 50°C 복귀를 적용하고 센서 개방·단락을 검출합니다. `R173`을 교체해 차단점을 조정할 수 있습니다. [R173 두 설정의 온도 여유 계산](review/index.html#a3-r173)에서 차단 후 상승까지 비교할 수 있습니다. 기본·소량 실장 모두 내층 비아 랜드와 감지선 간격을 보강한 같은 8층 PCB를 사용합니다. 18장 회로도, 286개 실장품 BOM·CPL·STEP, IPC-D-356, Type VII 190곳의 좌표와 C2 단면 검사 쿠폰을 견적 ZIP에 담았습니다. [NTC KiCad·CAM·조립 견적 ZIP](review/a3-ntc-push-pull/A3-NTC-FIRST-ARTICLE-RFQ.zip) · [신호 홀 92곳과 마스크 검토](docs/manufacturing/a3-ntc-signal-drills.md) · [NTC 회로도와 X61 장착 검토 화면](review/index.html#a3-ntc-window) · [NTC 가공 조건과 5·10·20장 예산](docs/manufacturing/a3-ntc-first-article.md)

**A3 NTC 8층 PCB에서 외부 USB 시험 전원의 강하를 81.4 → 51.8 mV로 줄였습니다.** 85°C, 0.8 A에서 전원측 동박과 비아를 계산한 값입니다. 보정 공구와 내층 동박의 9 mil 미달은 7곳에서 0곳으로 줄었습니다. 공구 지름 +32 µm와 반경 손실 20 µm를 가정하면 비아 657개 모두 3 mil 이상입니다. 최소 여유는 0.3 µm입니다. 실제 공구·정합과 1 mm 적층, 동일 패널 단면을 확인하기 전까지 견적 검토용입니다. [공구별 비아 지도](review/a3-ntc-push-pull/A3-NTC-vias.html) · [견적판 8층 동박과 공정 검토](docs/manufacturing/a3-ntc-usb-feed.md) · [Gerber와 드릴 전후 비교](review/a3-ntc-push-pull/A3-NTC-usb-feed.png)

**X61 슬롯 공급 여유**는 3접점과 상류 3.003 V, 접점당 50 mΩ을 가정할 때 +47.2 mV입니다. 접점당 100 mΩ에 공통 100 mΩ이 더해지면 복귀 여유가 7.4 mV 부족합니다. [X61·B1.11 조건별 전압과 접점 전류](review/index.html#ntc-slot) · [핀 검증과 전압 강하 정정](docs/a3-ntc-slot-input.md)

**[비교 기준인 NTC-AUX 시험판](review/index.html#ntc-aux)**에서 U5·U20 분압, FB1·2, C17·18과 C24 배치를 함께 수정했습니다. [비아 수정 2판](review/index.html#aux-vias)은 8층을 유지하고 비아 264개의 랜드와 BGA 접지를 보강했습니다. 576개 조합의 최소 전압 상한 여유는 3.383 mV입니다. R12 정밀도와 330 pF 지연 부품 세 개를 변경해 초기화 포함 계산 예는 94.79 ms입니다. B1 기동 요구량은 용량 가정에 따라 492.2 mA와 558.5 mA로 갈려 실측 전 제작을 보류합니다. [KiCad·PDF·STEP·CAM ZIP](review/a3-ntc-push-pull/A3-NTC-AUX-ENGINEERING.zip) · [계산과 실측 기준](docs/manufacturing/a3-ntc-aux-pdn.md)

**이전 견적판 첫 전원 투입**에서 B1.11 R7은 총 0.50 A 이내로 제한합니다. 소량판의 정적 요구량은 0.411 A입니다. AUX가 상승할 때 이미 설계 부하가 걸리면 계산상 0.598 A가 필요합니다. 실측 전에는 전류 여유와 PCIe 기동을 확정할 수 없습니다. [기동 단계별 전류 비교](review/index.html#ntc-inrush) · [실측 절차와 판정](docs/manufacturing/a3-ntc-inrush.md)

**이전 NTC 견적판 배선 검토**에서 4,854개 직선의 좌표 오차는 최대 1 nm이며 In1의 접지 다섯 구역을 같은 층에서 연결했습니다. [수정 내역과 제조 보류 조건](docs/manufacturing/a3-ntc-returns.md) · [PCIe와 접지 전후 비교](review/a3-ntc-push-pull/A3-NTC-pcie-returns.png) · [전원과 BGA 전후 비교](review/a3-ntc-push-pull/A3-NTC-returns.png)

[NTC 견적판 아트웍](review/index.html#ntc-cam)에서 15개 Gerber와 두 드릴, U1의 381개 랜드 정합, U16·C144 및 입력 전원 배선 전후와 온도 설정 저항을 확인합니다. [U2부터 벅 입력까지 구리면과 전압 강하](docs/manufacturing/a3-ntc-vin.md) · [입력 전원 전후 Gerber](review/a3-ntc-push-pull/A3-NTC-vin.png) · [외층 재배선과 제작 조건](docs/manufacturing/a3-ntc-outer-width.md) · [외층 전후 Gerber](review/a3-ntc-push-pull/A3-NTC-outer-width.png) · [내층 4 mil 배선과 전압 강하](docs/manufacturing/a3-ntc-inner-width.md) · [수정 전후 Gerber](review/a3-ntc-push-pull/A3-NTC-inner-width.png) · [서측 전원 거버 비교](review/a3-ntc-push-pull/A3-NTC-west.png) · [수정 폭·전압 강하·공정 여유](docs/manufacturing/a3-ntc-west.md) · [상단 전원 수정](docs/pcb-trace-width-review.md) · [각도 검토](docs/a3-track-angle-review.md) · [충전 비아 공차 검토](docs/manufacturing/a3-ntc-local-dfm.md#남은-충전-비아의-위치와-제한층)

**열 차단값 조정**은 기본 초도품과 [330 pF AUX 시험판](docs/manufacturing/a3-ntc-aux-pdn.md#온도-설정-변경에-필요한-작업) 모두 R173 한 개로 시험할 수 있습니다. AUX 시험판의 위치도와 교체 부품표는 해당 ZIP의 Rework 폴더에 있습니다. 먼저 열 여유를 확인한 뒤 57.6 kΩ을 71.5 kΩ으로 교체하면 TH1의 명목 차단점이 59.8°C에서 65.6°C로 바뀝니다. [하면 확대도와 작업표](docs/manufacturing/a3-ntc-r173-rework.md) · [1 nF 초도품 전용 재작업 자료](review/a3-ntc-push-pull/A3-NTC-R173-71K5-REWORK.zip)

**A3 NTC 냉간 부팅 실장 시험**은 같은 기판의 C140·C143·C146을 330 pF로 바꾸는 옵션입니다. 1 nF 초도판을 대조군으로 사용하며 전원 확인 단계가 계산상 7.74 ms 줄어듭니다. [NTC 시험 ZIP](review/a3-ntc-push-pull/A3-NTC-330PF-TIMING-TRIAL.zip) · [시간 비교와 X61 계측](docs/power-startup-timing.md#a3-ntc-초도판)

**B1.11 Mini 리셋 비교**는 지그 C12만 1.5 nF에서 10 nF로 교체합니다. R27.2가 Pi 입력보다 늦게 올라오는 조건에서 FPGA 구성 시간이 영향을 주는지 확인합니다. X61의 슬롯은 별도로 검증합니다. [조립별 10장 회로도와 Gerber 측정 위치](review/index.html#b1-11-cem-release) · [기본 통합 실장 PDF](review/b1-cem-release-timer/B1.11-combined.pdf) · [시험용 제조 ZIP](review/b1-cem-release-timer/B1.11-MINI-10NF-TRIAL.zip) · [시험 조건과 한계](docs/manufacturing/b1-11-mini-startup.md)

**저상형 8층 A3의 TMP303C 비교판은 60 Ω 비드, 4 × 3 mm SPI 플래시와 10 kΩ 데이터 풀업 네 개를 사용합니다.** [TMP303C 비교판 KiCad·제작·조립 견적 ZIP](review/a3-spi-bias/A3-SPI-FIRST-ARTICLE-RFQ.zip) · [비교판 회로도 17장](review/a3-spi-bias/A3-SPI-bias-schematic.pdf) · [P0–P2 항목별 검증](docs/a3-review-findings.md) · [X61 3.3 V 검토](review/index.html#a3-slot-input)

TMP303C 비교판의 8층 PCB는 1차 보강에 이어 174개 비아의 랜드를 추가 보강했습니다. [레이어별 Gerber와 비아 공차 비교](review/index.html#a3-spi-via-rings)

TPS259470A와 TMP303C + TPS3898A를 쓰는 공통 설계 원본에는 비교 기준인 120 Ω 부품을 지정했습니다. [120 Ω 기준 KiCad](hardware/x61_accel_a3/x61_accel.kicad_pro) · [120 Ω 기준 회로도](docs/schematics/history/x61-accelerator-A3-U2-low-profile-120R.pdf) · [U2 변경과 검증 결과](docs/a3-u2-low-profile.md)

이전 온도 센서 시험판에서 U46은 U42 옆에서 센서 전압을 읽습니다. 공급·감지 트랙 25개를 각각 개방해 동박 연결을 확인했습니다. 실장과 X61 측정으로 회로 동작을 검증하는 단계입니다. [U46 회로와 배선 검증](docs/a3-thermal-rail-trial.md#센서-18-v-단선-및-과전압-감시) · [U46 KiCad·회로도·CAM·STEP·BOM/CPL](review/a3-direct-monitor/A3-thermal-window-routed-review.zip)

**[통합 검토 화면](review/index.html)**에서 저상형 A3와 B1을 엽니다. TMP303C를 사용하는 A3 SPI 비교판의 견적 ZIP에는 Type VII 166곳과 실장 위치 275개, C1 마스크·C2 비아와 홀 간격·C3 골드핑거·C4 양면 차동 임피던스 검사 쿠폰을 포함했습니다. [판본별 견적 화면과 수량별 계획값](review/manufacturing.html#current-budget) · [C4 거버와 시험 자료](review/manufacturing.html#a3-c4-tdr)

**[B1.5 벤치 설계 이력](docs/manufacturing/b1-aux-monitor.md)**는 Mini 3.3 V·1.5 V와 일반 PCIe의 3.3 V·12 V를 감시합니다. 3.3 Vaux가 필요한 일반 PCIe 카드는 리셋 감시를 추가할 수 있습니다. [회로도·3D·Gerber 검토](review/index.html#b1-aux-monitor) · [B1.5 KiCad·제조·조립 ZIP](review/b1-aux-monitor/B1.5-AUX-ENGINEERING.zip)

**B1.9**는 4층 독립 벤치에 공급원 전원 상실 예고 입력 JG1을 추가했습니다. JG1이 LOW이거나 열리면 JC1을 리셋합니다. 공급원 경보와 실제 소켓 파형, 공급원에서 감지하지 못하는 소켓 측 저전압은 실측 대상입니다. [설계와 검증](docs/manufacturing/b1-source-power-good.md) · [ATX 하네스와 접점 시험](docs/manufacturing/b1-atx-power-harness.md) · [시각 검토](review/index.html#b1-source-power-good) · [제조 검토 ZIP](review/b1-source-power-good/B1.9-CEM-ENGINEERING.zip) · [수량별 예산](review/manufacturing.html#current-budget)

**[B1.10 12 V 저전압 캐리어](docs/manufacturing/b1-12v-monitor.md)**는 소켓의 12 V 하강을 전용 기준과 비교기로 감지합니다. U21이 Pi 5 V를 감시해 저전압에서 U7의 감지 경로를 차단합니다. 4층 수동 배선·ERC·DRC·CAM을 검증했습니다. 초도품에서 FFC 역전류, Pi와 소켓의 PERST# 타이밍, 전원·REFCLK 복귀를 측정합니다. [회로·CAM·3D 검토](review/index.html#b1-12v-monitor) · [엔지니어링 ZIP](review/b1-12v-monitor/B1.10-CEM-ENGINEERING.zip) · [Pi 5 첫 링크 시험](docs/manufacturing/b1-perst-release.md#pi-5의-첫-링크-탐색) · [양면 조립 예산](docs/manufacturing/b1-12v-monitor.md#조달과-양면-조립-견적)

**B1.11 CEM 리셋 비교판**은 일반 PCIe 소켓의 리셋 해제용 U22를 기존 4층 기판에 추가했습니다. U12와 U22의 해제 경로는 계산상 131.17–159.32 ms이며 Pi 5의 첫 링크와 전원 복귀는 초도품에서 검증합니다. [회로·CAM·3D 검토](review/index.html#b1-11-cem-release) · [KiCad와 제조 ZIP](review/b1-cem-release-timer/B1.11-CEM-RELEASE-ENGINEERING.zip) · [시간 계산과 초도 시험](docs/manufacturing/b1-cem-release-timer.md)

B1.11의 통합 조립은 A3를 3.3 V로 시험하고, FFC를 옮겨 3.3 Vaux가 필요한 일반 PCIe 카드도 시험할 수 있도록 구성했습니다. 기본형과 동박·드릴을 공유하며 선택한 조합의 상면 스텐실과 BOM·CPL을 사용합니다. [실장 및 전원 연결표](docs/manufacturing/b1-11-populations.md) · [B1.11 옵션 제조 ZIP](review/b1-cem-release-timer/B1.11-POPULATION-OPTIONS.zip) · [두 소켓의 전체 조립과 체결 치수](docs/bench-mechanical-design.md#b111-통합-실장-전체-조립) · [캐리어 제작비 추정](docs/manufacturing/b1-11-quote.md)

A3 NTC와 B1.11 통합 실장의 커넥터 핀을 각각의 제조 ZIP에서 대조했습니다. Mini 소켓의 사용 전원과 lane·REFCLK·리셋 위치는 초도 시험 표에서 확인합니다. [B1.11 통합 실장과 A3 체결 STEP](docs/bench-mechanical-design.md#b111-통합-실장-전체-조립) · [핀별 대조](docs/data/a3-ntc-b1-11-interface.json) · [초기 전원·리셋 시험](docs/a3-b1-bring-up.md)

**[B1.2 벤치 제작·조립 검토 ZIP](review/b1-cam-assembly-rfq.zip)**에는 거버·드릴·IPC-D-356, 구매 BOM 43개, SMT 좌표 39개, 관통홀 좌표 4개, 5장 회로도와 캐리어 STEP이 있습니다. Mini와 일반 PCIe 모두 WAKE# 버퍼와 PERST# 게이트를 사용합니다. [WAKE# 회로·배선 검증](docs/interface-bench.md#wake-격리와-측정) · [B1 가공 및 조립 명세](docs/manufacturing/b1-review-package.md)

**[B1.9 슬롯 전원·REFCLK 계측 카드 P2](docs/manufacturing/b1-cem-power-probe-p2.md)**는 12 V 접점 전압과 REFCLK를 추가로 읽어 PERST# 차단과 복귀를 함께 관측합니다. [회로도·Gerber·3D 검토](review/index.html#b1-cem-power-p2) · [KiCad·제조·STEP ZIP](review/b1-cem-power-p2/B1-CEM-P2-ENGINEERING.zip)

**[일반 PCIe 슬롯 전원 계측 카드 P1](docs/manufacturing/b1-cem-power-probe.md)**은 JC1의 접점에서 12 V, 3.3 V와 AUX를 부하 시험하고 PERST#와 WAKE#를 읽는 2층 보드입니다. [3D·거버 검토](review/index.html#b1-cem-power-p1) · [KiCad·제조·STEP ZIP](review/b1-cem-power-p1/B1-CEM-P1-ENGINEERING.zip)

**[B1.3 CEM 주전원 감시 시제품](docs/manufacturing/b1-cem-monitor.md)**은 3.3 V와 12 V를 감시하고 전원 복귀 시 리셋 지연을 제공합니다. [회로도·3D·Gerber 검토](review/index.html#b1-cem-monitor) · [B1.3 KiCad·제조·조립 ZIP](review/b1-cem-monitor/B1.3-CEM-ENGINEERING.zip)

**[A3 부하 스텝 보드 L1](hardware/a3_pulse_load/README.md)**은 A3의 1.1 V 레일에 짧은 리드로 부하를 걸고 션트 양단에서 실제 전류를 계측하는 2층 지그입니다. [3D·아트웍과 A3 패드 지도](review/environment.html#a3-pulse-load) · [KiCad·제조·BOM/CPL·STEP ZIP](review/a3-pulse-load/A3-L1-PULSE-LOAD-ENGINEERING.zip)

**[A3·B1 초기 검증 절차](docs/a3-b1-bring-up.md)**에 전원 입력과 션트, A3 부하 레일과 리셋 측정점, USB-C 분리 시험 및 X61 교차 확인 순서를 정리했습니다. [저상형 입력 전원 계산](docs/a3-u2-low-profile.md#입력-복귀와-pcie) · [전원 감시와 시험점](docs/a3-power-monitor-review.md) · [저상형 A3를 포함한 B1 기구 조립](docs/bench-mechanical-design.md)

**[X61 CN10 수동 계측 카드 M1.2](docs/manufacturing/x61-cn10-probe.md)**은 WWAN 슬롯의 3.3 V 접점 5개, 옵션 접지 37·43번, 1.5 V 세 접점(6·28·48번), CLKREQ#, PERST#를 각각 읽는 2층 보드입니다. [3D·거버 검토](review/index.html#cn10-m1) · [KiCad·제조·STEP ZIP](review/x61-cn10-m1/X61-CN10-M1-ENGINEERING.zip) · [D.2 삽입과 케이스 간격 검사](review/index.html#p2d-cn10)

비교용 [8층 기준 PCB](hardware/x61_accel/x61_accel-manual-review.kicad_pcb)는 DRC 미연결 0건입니다. 기준판의 회로와 전원 과도응답은 기준판 자료에서 확인할 수 있습니다. [기준판 검사](docs/data/card-manual-review/status.json) · [선폭과 기판 두께](docs/pcb-trace-width-review.md) · [필터 부품과 해제 파형](docs/card-serdes-filter-qualification.md)

`hardware/x61_accel`은 기존 설계와 생성기 입력을 보관하는 디렉터리입니다. [6층 배선 이력](review/routing-six-layer-history.html)과 [입력 전원 분석 스냅샷](hardware/x61_accel/x61_accel-input-e887.kicad_pcb)을 보관합니다.

## 현재 구현

- 카드에 외부 시험용 **USB-C 포트와 FT232HQ USB–JTAG 브리지**를 구현했습니다. USB-C는 X61에서 분리한 카드에 사용합니다. CC의 1.5 A 이상 광고와 USB configured 상태가 함께 만족될 때만 USB 경유 FPGA 전원을 허용합니다. 기본 전류·A-to-C·suspend 상태는 브리지 전용입니다.
- 슬롯 우선 역류 차단 전원 선택, 정밀 저전압 감시, IO→core→aux 순서, 1.8 V JTAG 경로 선택·격리, PWR/PG/DONE LED와 측정점을 포함합니다. USB 브리지 설정 EEPROM은 FPGA 소프트웨어와 별개의 제조 설정입니다.
- B1은 Pi 5 호스트, 물리 x16/전기 x1 소켓과 Mini PCIe 소켓을 갖습니다. 하나의 Pi와 50 mm 이하 FFC를 전원이 꺼진 상태에서 옮겨 경로를 선택합니다. 두 고속 경로를 수동 분기하지 않습니다.
- [벤치 기구 M1](docs/bench-mechanical-design.md)은 베이스플레이트, Pi 고정 위치 2곳, Mini 지지대와 높이 조절 PCIe 브래킷을 STEP/DXF·조립 이미지로 제공합니다.

## 프로젝트와 문서

현재 E.1은 상단의 B1.14-ME와 함께 사용합니다. D.2를 비교할 때는 KiCad 9에서 ZIP 전체를 풀고 [A3 R4.10-P2D](review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D.zip)의 `Hardware/Card/x61_accel.kicad_pro`와 [B1.14-M 지그](review/b1-cem-release-timer/B1.14-M.zip)의 `hardware/b1-cem-release-timer/pcie_interface_bench.kicad_pro`를 엽니다. 각 ZIP의 벡터 회로도는 카드 `Drawings/P2D.pdf` 18장, 지그 `Review/B1.14-M.pdf` 10장입니다.

| 자료 | 내용 |
|---|---|
| [USB-C 하드웨어](docs/usb-c-hardware-design.md) · [전원 선택](docs/card-source-selection.md) | 카드 내 포트·브리지·보호·전류 허가·역류 방지 |
| [정밀 전원 설계](docs/card-power-design.md) · [과열 보호](docs/thermal-environment-design.md) | A3 NTC TH1 기본 59.8°C 차단·49.8°C 복귀, R173 교체 옵션, FPGA 접합 75°C 검증 목표 |
| [EMI·노이즈 기하 검사](docs/emi-noise-layout.md) · [전원 기동 시간](docs/power-startup-timing.md) | SW/감지선·기준면·실제 접지 경로 및 cold-boot 확인 조건 |
| [저상형 A3 제작·조립 견적](docs/manufacturing/a3-tps3898-rfq.md) · [TPS2553·B1 가격 기록](docs/manufacturing-estimate.md) | 5·10·20장 예산과 가공·조립 검토 범위 |
| [A3 PCIe 배선·REFCLK](docs/a3-pcie-signal-review.md) | 외층 차동 거리, 접지 귀환 비아, X61 종단과 계측 |
| [B1 배선 설계](docs/bench-routing.md) | 실제 공급업체 적층, 임피던스 계산, 차동·귀환·Kelvin·전압강하 |
| [검토 화면](docs/review-guide.md) · [회로도 검토](docs/schematic-review.md) | 현재 산출물과 회로 읽는 방법 |
| [현행 P0–P2 판정표](docs/a3-review-findings.md#현행-a3-ntc-검증) | 항목별 적용 회로, 동박 검증, 제조 출력 및 실물 확인 범위 |
| [3D·기구 검토](docs/3d-review.md) · [모델 출처](docs/library-sources.md) | 제조사/동일 패키지 모델 및 추가 IC 모델 확보 상태 |
| [Gerber·아트워크 검토](docs/artwork-review.md) · [부품 배치와 배선 가이드](docs/pcb-artwork-placement-guidelines.md) | CAM 재읽기, 원본 대응과 제조 검증 범위 |
| [배선 방식과 직접 검토](docs/routing-review-process.md) | 스크립트·자동배선 적용 범위, 1차 배선 후 층별 시각 검토와 수정 기록 |
| [호스트 검증](docs/host-validation.md) · [검증 계획](docs/verification.md) | X61 추정 WWAN 슬롯·BIOS·64비트 Linux와 실물 시험 |
| [R4.10 설계 및 실장 자료](review/a3-ntc-push-pull/A3-NTC-RAMP-R4.zip) | `Assembly/RAMP-BOM.csv`, `Assembly/RAMP-CPL.csv`, `Assembly/RAMP.step`을 함께 사용 |
| [A3 NTC 초도판 BOM·실장 좌표 ZIP](review/a3-ntc-push-pull/A3-NTC-FIRST-ARTICLE-RFQ.zip) · [B1.10 BOM·실장 좌표 ZIP](review/b1-12v-monitor/B1.10-CEM-ENGINEERING.zip) | 초도판의 부품 목록 및 실장 좌표 |
| [검증 기록](docs/validation-results.md) · [자료 목록](docs/sources.md) | A3·B1 검증 결과와 과거 설계 이력 |

[A1 설계 결정](docs/a1-design-review.md), [A2 PCB 설계](docs/a2-pcb-design.md), [A2/B0.1 PDF](docs/schematics/history/)는 과거 설계 이력입니다. 현재 A3/B1 부품 수·배선 상태나 USB 구현 여부를 그 기록에서 읽지 않습니다. 기존 [FPGA 초안](fpga/README.md)은 보존 자료이며 이번 하드웨어 작업의 완료 항목이 아닙니다.

## 검증과 남은 범위

현재 카드 작업 파일은 [8층 맞춤 요청 단면](docs/card-eight-layer-stack.md), 벤치는 [JLC04161H-3313, 4층 nominal 1.6 mm](hardware/pcie_interface_bench/jlc-primary-sources/README.md)을 사용합니다. 카드 외층 임피던스 계산의 출발점인 기존 JLC 6층 기록은 제조사 승인값이 아닙니다. 실제 압착 단면·동박·완성 접점 두께와 공정별 임피던스는 제조사 확인 대상이며, PCBWay 공개 계산에서 메인 브랜치의 TPS2553 A3 기판 5장과 한국 DHL은 $968.58입니다. 제조사 CAM 검토 뒤 단면과 금액을 확정합니다. [견적·전체 부품비 예산](docs/manufacturing-estimate.md) · [저상형 A3 가공 조건과 견적](docs/manufacturing/a3-tps3898-rfq.md).

제작사 공정 검토, X61 슬롯 실측, FFC/커넥터 채널, 기구 공차 및 전력·열·기동 파형 시험이 남습니다. 추가 IC 모델은 두 종류의 유통사 패키지 STEP와 네 종류의 공식 도면 기반 STEP로 채웠고, 실제 패드·방향 검증을 기록했습니다. Hirose J3 USB-C, TE JM1, Samtec JC1의 실제 제조사 모델과 U1의 동일 패키지 라이브러리 모델은 확보되어 있습니다. [추가 IC 모델 상태](docs/card-model-sources.md).

B1.10의 ERC·DRC·넷리스트는 제조 ZIP의 `Verification/`에 있습니다. PowerShell의 `./scripts/validate.ps1`은 저상형 A3, `./scripts/validate_interface_bench.ps1`은 기존 벤치 기준판을 검사합니다. 검토 산출물 재생성은 [검토 화면 안내](docs/review-guide.md#재생성)를 따릅니다. `build/`는 Git에 포함하지 않습니다.

원본 작업의 배포 라이선스는 아직 정하지 않았습니다. 포함된 심볼·모델의 출처와 권리 고지는 [THIRD_PARTY.md](THIRD_PARTY.md)를 확인합니다.
