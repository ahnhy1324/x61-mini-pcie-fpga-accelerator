# X61 Mini PCIe FPGA Accelerator

ThinkPad X61의 Mini PCI Express 포트를 사용하는 FPGA 연산·데이터 처리 시험카드와 독립 PCIe 인터페이스 벤치 프로젝트입니다. 현재 작업 범위는 PCB 하드웨어이며 FPGA 소프트웨어는 개발·실행하지 않습니다.

[E.1h·B1.14-ME 제작 예산](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/p2e-me-budget.md) · [수량·포장별 예상 비용](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/manufacturing.html#p2e-budget) · 카드와 지그 5장씩 $2,657.13–2,761.00입니다. FPGA 소량 공급과 특수 공정비는 미확정입니다.

[S2 전원과 감시 회로 검토](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2e-resistors.md) · [DigiKey 소량 주문표](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/p2e-resistors.csv) · 카드 5장분 전원·감시 저항은 $61.77입니다. AUX 상한 여유는 3.764 mV, 감지 지연 3.5 ms에서 DONE은 96.874 ms로 계산했습니다. 지그 전류와 노이즈, 리셋 파형의 실측 전 제작은 보류합니다.

**[P2E E.1h · X61 WWAN 절전 전원과 열 차단점](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2e.md)** · [8층 KiCad·벡터 회로도·거버·BOM·STEP](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2E.zip) · [전원 배선 확대](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-P2E.svg) · [동작 조건과 양면 3D](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/index.html#p2e)

E.1은 슬롯 1.5 V로 주전원을 제어하는 시험판입니다. 슬롯에서는 J1.48 전원이 필요하며 USB-C는 분리 시험에만 사용합니다. **온도 차단점만 바꾸려면 기판을 다시 제작할 필요가 없습니다.** R173은 기본 57.6 kΩ입니다. 조기 차단용 49.9 kΩ과 지연 차단용 71.5 kΩ을 각각 대조했고 거버·드릴 17개가 일치했습니다. 산업용 U1은 조립 전 선택할 수 있습니다. 실측 전이며 제작과 장착은 보류합니다. 아래 D.2는 1.5 V가 필요 없는 비교판입니다.

[D.2와 E.1h 거버 비교](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-P2E-planes.svg) · [비아 가공과 층간 정렬 여유](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/emi-noise-layout.md) · [방전과 재기동 검증](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2e-cycle.md) · [두 저항 시험 위치도](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-P2E-pair.svg)

[E.1h 거버 18곳 확대](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-P2E-spacing.svg) · [동박 사이 틈 검사](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/data/a3-p2e-etch.json)

E.1g에서 U2.8 접지 비아를 패드 밖으로 빼고 C23 근처의 SerDes 감지선을 옮겼습니다. 23개 넷의 선분 113개를 110개로 정리했습니다. 거버에서 검사한 좁은 평행 틈과 작은 폐쇄 공백은 각각 0건입니다.

R1·R2 미실장 패드의 페이스트 개구 4개를 풋프린트에서 제거했습니다. KiCad의 양면 페이스트 거버와 조립용 스텐실이 일치합니다. [거버 확대도](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-P2E-stencil.svg) · [영문 제조 검토서](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2e-rfq.md) · [비아별 내층 간격표](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2e-inner.csv)

[E.1h 기동 시간과 보호 여유](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2e-timers.md) · [C144·C147 하면 교체도](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-P2E-timers.svg) · [교체표](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2e-timers.csv) · [기동과 리셋 계측 절차](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2e-start.md)

초도 실장은 C144 100 pF와 C147 1 nF를 유지합니다. 커패시터를 바꾸는 세 조합은 외부 지그의 기동 시험용입니다. 온도 차단점 조정은 별도입니다. E.1h의 C172·C173은 전원 지연 부품이므로 이전 FT232H 시험판의 4.7 µF 실장표를 적용하지 마세요.

8층과 홀 지름, 고속 차동쌍의 경로와 비아 중심을 유지했습니다. 비아 644개의 최소 랜드를 키웠고 238곳은 중심도 조정했습니다. 공구 지름 +50 µm에서 추가 반경 손실 25 µm를 가정하면 최소 링은 77.31 µm입니다. 손실 30 µm에서는 모두 3 mil 미만입니다. 같은 공구에서 두 중심의 상대 접근 50 µm를 가정하면 207,046쌍의 최소 간격은 280.24 µm입니다. [가공 조건별 비아 644개와 홀 간격 검사](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/environment.html#via-audit)에서 확인할 수 있습니다. 제조 공차와 실물 시험은 확인 전입니다. R174가 10 kΩ이면 R173만 바꿔 온도 차단점을 조정합니다. 방전을 앞당기는 2.87 kΩ / 499 Ω 시험은 두 저항을 함께 바꿉니다.

[E.1 열 보호와 기동 전류](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2e-limits.md) · [접점별 결과](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/data/a3-p2e-cn10.json)

**[E.1용 B1.14-ME 지그](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/b1-14-me.md)** · [KiCad·회로도·거버·STEP](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/b1-cem-release-timer/B1.14-ME.zip) · [상면 스텐실 비교](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/b1-cem-release-timer/B1.14-ME.svg)

E.1은 1.5 V도 감시하는 ME 실장을 사용합니다. 지그 R32를 제거하고 R30에 19.1 kΩ을 실장합니다. 3.3 V 전용 M은 D.2 비교용입니다.

**[M1.2 무부하 계측 카드](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/x61-cn10-probe.md)** · [52핀 대조표](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/x61-cn10-m1/Contacts.csv) · [E.1 기동과 복귀](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2e-start.md) · [계측 위치도](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-P2E-probes.svg) · [양면 간섭 검사](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2E-fit.svg)

E.1의 전원 허가에 쓰는 48번은 M1.2의 TP14에서 확인합니다. 6번 TP3, 28번 TP15와 분리했습니다. 가속카드 장착 후에는 R5.1에서 호스트 리셋, U7.5에서 FPGA 리셋을 읽습니다. E.1에서 U7.2와 R4.2는 접지입니다.

**[P2D D.2 · CORE 기동 전류와 과도 응답](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2d-core.md)** · [양면 교체 위치](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-P2D-core.svg) · [카드 ZIP과 시험용 BOM](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D.zip) · [전류와 전압 여유 비교](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/index.html#p2d-core)

기본 BOM과 8층 동박을 유지합니다. C25와 R139를 바꾼 외부 시험안은 카드 ZIP의 `Assembly/CORE`에 있습니다. 접점 하한에서 CORE 충전 전류는 계산상 503.41 → 477.84 mA입니다. 순차 기동 중 최대치는 U46의 518.87 mA로 같습니다. 지그의 500 mA 중지 기준과 X61의 슬롯 판정을 구분했습니다. 실측 전이며 제작과 X61 장착은 보류합니다.

**[P2D D.2 · X61 WWAN 전원과 리셋](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2d-cn10.md)** · [양면 장착도](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D-fit.svg) · [공간 검사 STEP](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D-clearance.step) · [M1.2 및 D.2 파형 기록 도구](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/x61-cn10-m1/X61-CN10-M1-ENGINEERING.zip) · [접점 조건별 비교](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/index.html#p2d-cn10)

D.2는 U7의 1번과 2번 사이에서 전원을 측정하고 5번에서 리셋 출력을 읽습니다. X7R 조립의 순차 기동 계산값은 상류 3.30 V에서 최대 477.80 mA, 카드 접점 하한 3.003 V에서 최대 518.87 mA입니다. X61의 실제 공급 능력과 간섭은 실측 전입니다. 제작과 장착은 보류합니다.

**[P2D D.2 · 냉기동 전류와 탈착식 측정 가이드](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2d-charge.md)** · [측정점 확대](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-P2D-charge.svg) · [가이드 STEP·DXF와 파형 판정기](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D.zip) · [오차 계산 화면](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/index.html#p2d-charge)

기존 8층 카드와 B1.14-M의 고정홀을 씁니다. 카드 ZIP의 `Checks/Charge`에서 Pi FFC와 USB-C를 분리한 첫 시험 절차를 확인합니다. R7 교정 목표에서 순차 기동 전류의 최대 보고값은 490.92 mA로 예상합니다. 오차 포함 500 mA가 되면 중지합니다. 열시험과 X61 장착 시 가이드를 제거합니다. 실측 전이며 제작을 보류합니다.

**[P2D Artwork D.2 · 표시 신호 배선과 전원면](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2d-routing.md)** · [거버 전후 확대](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-P2D-routing.svg) · [카드 KiCad·회로도·거버·BOM](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D.zip) · [배선 검토 화면](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/index.html#p2d-routing)

8층과 부품 배치를 유지했습니다. PG_BUF는 64.41 → 46.38 mm, DONE_BUF는 60.09 → 50.57 mm로 줄었고 비아 4개를 제거했습니다. 조립 및 제작 검토에는 D.2의 도면·거버·드릴을 함께 사용합니다.

[IO0 배선과 부팅 검토](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2d-spi.md) · [구성 플래시 변경 전후](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-P2D-IO0.svg) · [전송량별 계산](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/index.html#p2d-spi)

8층을 유지하고 구성 플래시 IO0의 비아 사이 배선을 일곱 선분에서 두 선분으로 줄였습니다. USB 전원 경로의 통과 폭은 0.298 mm입니다. 19.4 MHz·160 KiB의 X7R 계산은 99.183 ms이며 비압축 소계는 169.833 ms입니다. 실제 부팅과 X61 장착 검증 전까지 제작을 보류합니다.

**[P2D 전원부 X5R 실장 시험](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2d-x5r.md)** · [회로도 선택표](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/schematic-review.md) · [교체 위치도](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-P2D-X5R.svg) · [카드 설계 ZIP](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D.zip) · [거버와 전원 검증](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/data/a3-p2d-x5r.json)

같은 8층 기판의 전원부 10개 부품을 교체해 비교할 수 있습니다. 기본판은 X7R입니다. X5R 시험은 카드 ZIP의 `Assembly/X5R/`에서 변경 3쪽과 전용 BOM·CPL, B1.14-M 측정표를 함께 씁니다. 순차 충전은 486.48 mA, U5와 U46 충전 중첩은 642.84 mA로 추정합니다. 실측 전 제작을 보류합니다.

**[B1.14-M 지그와 P2D 조립·시험 기준](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/b1-14-monitor.md)** · [지그 KiCad·PDF·거버·드릴·STEP과 시험표](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/b1-cem-release-timer/B1.14-M.zip) · [감시 전압 측정점](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/b1-cem-release-timer/B1.14-M-probes.svg) · [전원 배선 전후 비교](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/b1-cem-release-timer/B1.14-copper.svg) · [Pi 5·카드 조립](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/bench-mechanical-design.md)

[4층 B1.14 기판](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/b1-14-mini-por.md)에서 R28과 R29만 바꿉니다. 전원 5핀과 접지 14핀이 연결된 조건에서 양쪽 보드의 접지 경로까지 반영한 U33 입력의 계산 여유는 36.58 mV에서 49.89 mV로 늘었습니다. 접촉 불량은 시험 중지 조건입니다. 순차 충전에서 486.5 mA, U5와 U46 충전이 겹치면 581.9 mA로 예상합니다. 실제 파형과 열·링크를 확인하기 전까지 제작을 보류합니다.

**온도 설정 변경에는 기존 NTC 기판을 씁니다.** R173 기본 57.6 kΩ에서 TH1 기준 공칭 차단과 복귀는 59.83/49.77°C입니다. 71.5 kΩ 시험값은 65.56/55.52°C입니다. [교체 위치](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/b1-cem-release-timer/B1.14-M-thermal.svg)와 [시험 기준](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/b1-14-monitor.md)을 확인합니다. 열 여유가 없으면 부하와 냉각을 먼저 개선합니다.

[R4.10-P2D 기동 중 전원 차단 시험](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-reset-p2d.md) · [KiCad·PDF·STEP·거버 ZIP](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D.zip) · [P2C와 P2D 상면 비교](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D.svg) · U46에 전용 방전 저항 R184를 추가한 8층 시험판입니다. R173 변경 시 두 저항값의 거버·드릴 17개와 실장 위치 296개가 일치했습니다. 재기동과 발열은 실측 전이며 제작은 보류합니다.

[동작 중 고온 신호 모의와 복귀 판정](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-reset-p2.md#동작-중-고온-차단과-복귀-시험)은 Pi 케이블을 분리한 B1.13과 기본 P2C를 사용합니다. 실제 차단 온도와 X61의 PCIe 재열거는 별도 검증 대상입니다.

[P2C 출력 커패시터 시험안](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2c-x6s.md) · [상면 교체 위치](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2-x6s.svg) · [설계 ZIP](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2.zip) 안의 `Assembly/X6S`에 시험용 실장표와 파형 검사 양식이 있습니다. 기존 기판의 네 자리만 교체합니다. 100 ms 기동 목표가 충전 속도에 따라 달라져 기본 조립은 유지하고 제작은 보류합니다.

**[이전 P2C와 B1.13 지그 조립](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/bench-mechanical-design.md)** · [Mini 및 일반 PCIe 조립도](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/tree/a3-u2-low-profile/review/b1-cem-release-timer/b1-13-assembly) · [지그 설계 ZIP과 측정표](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/b1-cem-release-timer/B1.13-MINI-POR.zip) · [냉간 기동 측정 순서](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/b1-13-mini-por.md)

B1.13은 U23을 LTC6995-2로 바꾸고 R69를 출력으로 연결했습니다. B1.12에 부품만 교체하면 반복 리셋이 발생할 수 있습니다. [거버 배선과 확인점](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/b1-cem-release-timer/B1.13-Mini-por.png)에서 R69와 R72를 확인합니다. 전원 상승 2 mV/ms와 링크 훈련 20 ms를 가정한 Pi 대기 여유는 4.22 ms이고, 1 mV/ms에서는 53.44 ms 부족합니다. 실물 검증 전까지 제작을 보류합니다.

이전 P2C의 PERST#는 R5.1, FPGA 쪽은 U7.5입니다. R4.2와 U7.2는 접지입니다. B1.13 지그에서 P2C를 시험할 때는 `Verification/B1.13-events.csv`를 사용합니다. 받침 높이는 카드와 소켓을 실제로 맞춰 선정합니다. 1.10 mm 카드에서 기구 모델의 간섭이 확인됐습니다.

**[A3 R4.10-P2C 리셋 시험판](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2.zip)**은 U7 비교기 옆에 0402 저항 세 개를 모아 [리셋 신호 3개를 다시 배선](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2.svg)했습니다. 감지망은 13.87 mm에서 3.56 mm로 줄었습니다. J1.22 입력 동박은 3.04 pF로 추정하며 실장품에서 7 pF 한도를 확인해야 합니다. 이 배선 변경에는 새 PCB가 필요합니다. P2의 U7.2는 접지이고 슬롯 PERST# 측정점은 R5.1입니다. 기본 ERC·DRC·미연결·회로도 불일치 각 0건이며, 전원 전환과 열거 실측 전이라 제작을 보류합니다.

[P2C 열 보호 측정점과 하면 R173](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2-thermal.svg) · [기동 지연과 TP39](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2-gate.svg) · [외부 지그 측정 순서](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-reset-p2.md#p2c-기동-지연과-측정점)

**P2C에서 U47의 C172를 100 pF에서 220 pF로 바꾸고 상면 TP39에 U46의 ON 신호를 연결했습니다.** P2B에서도 C172만 교체할 수 있습니다. 새 측정점은 P2C에 있습니다. U5와 U46의 충전 분리 여유는 빠른 조건에서 146.9 µs에서 489.5 µs로 늘었습니다. 열 차단 설정은 별도의 R173으로 조정합니다.

[C24 거버와 전류 비교](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2-filter.svg) · [조립 변경표](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-reset-p2.md#p2b-조립-변경과-부품-선택)

P2B부터 C24는 0603입니다. 설계 ZIP의 파일명은 P2로 유지하고 18장 표제란에 R4.10-P2C를 표시했습니다. 입력 C7·C11·C16 각 10 µF와 C167 560 pF는 한 세트입니다. C167만 바꾸면 R7 오차 포함 추정치가 680.26 mA로 지그 중단 기준을 초과합니다. C161.1을 포함해 비아 충전·평탄화·도금 대상은 186개입니다.

[P2 체결부와 USB-C 시험점 변경 전후](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2-interfaces.svg)에서 오른쪽 체결 영역과 TP14 노출부 사이의 여유를 0.025 mm에서 0.550 mm로 늘렸습니다. [측정 좌표, J3 납땜과 실크 검사](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-reset-p2.md#체결부와-외부-시험점)를 확인하세요. 추가 검사 5가지를 켠 상태에서도 DRC 위반은 0건입니다.

[P2 전원 배선 수정 전후](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2-width.svg)에서 같은 직선의 폭 변화는 83곳에서 5곳으로, 내층은 29곳에서 0곳으로 줄었습니다. 최소 구리 연결 폭 0.10 mm 위반 6곳을 고쳤고 8층 거버에서 트랙 4,511개의 위치와 폭을 대조했습니다. [제조 검사와 남은 문제](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-reset-p2.md#전원-배선과-제조-검사)를 확인합니다.

[P2 감시선과 접지 동박 전후 도면](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2-monitors.svg)에서 빨간 구간을 확인할 수 있습니다. 같은 넷의 비아 진입부를 제외한 상면 감시선 아래 접지 공백 합계는 5.890 mm에서 3.146 mm로 줄었습니다. AUX·RX·TX·SerDes 1.1 V에 공백이 남습니다. [거버 판독 결과와 시험 항목](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-reset-p2.md#감시선과-접지-동박)을 함께 확인합니다.

[P2의 C8·C9](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-reset-p2.md#u4-출력단-c8c9-선정)는 각 10 µF X7R입니다. IO 전체는 38.6 µF이고 U4 옆 두 부품의 실효 용량 추정치는 11.96 µF입니다. 같은 로트에서 바이어스·온도·소신호를 반영한 합계 10 µF 이상과 부하 해제 시 1.890 V 이하를 확인해야 합니다. [장착 검토](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/a3-x61-fit.md)에 0603 커패시터 15개의 최대 외형을 반영했습니다. P2 ZIP의 `Drawings/Layers`에 양면 CAD 대조, U1 정합도, 거버 15장과 드릴 2장이 있습니다.

[이전 B1.12 지그 기동 계산](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-reset-p2.md#p2-전원-기동과-구성-시간)에서 JP1을 3.370 V ±0.25%로 관리하고 충전을 분리하면 오차 포함 추정치가 487.23 mA로 500 mA까지 12.77 mA가 남습니다. 추가 지연을 포함한 19.4 MHz, 160 KiB 예시에서 기본 C144 100 pF는 99.183 ms, 외부 시험용 68 pF는 98.673 ms입니다. 비압축 712,082 B라면 기본값에서 169.833 ms입니다. 실측 전이며 X61 슬롯에 외부 전압을 인가하지 않습니다.

[X61 재기동과 유지 조건](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-reset-p2.md#x61-재기동과-유지-조건)에서 상류 3.003 V, 접점당 100 mΩ, 공통 경로 추가 100 mΩ, 세 출력 상한을 가정했습니다. 벅 정지 후 안정된 입력의 복귀 여유는 +108.60 mV입니다. 분리 충전 중에는 유지 여유가 +34.85 mV이고 U5·U46 충전이 겹치면 +1.04 mV까지 줄어듭니다. 슬롯 전압과 부하 과도는 실측해야 합니다.

**이전 비교 기준은 [저상형 A3 브랜치](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/tree/a3-u2-low-profile)의 NTC-RAMP R4.10과 B1.12입니다.** [가속카드 ZIP](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4.zip)을 풀어 `Hardware/Card/x61_accel.kicad_pro`를 엽니다. 회로도 18장은 `Drawings/RAMP.pdf`에 있습니다. 8층 PCB, 실장품 294개의 BOM·CPL·STEP, 거버와 드릴을 함께 검토합니다. [B1.12 지그 ZIP](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/b1-cem-release-timer/B1.12-MINI-DELAY.zip)에 4층 PCB와 10장 회로도가 있습니다.

[X61 전원과 리셋 계측 기준](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/x61-slot-margin.md)을 추가했습니다. 카드 전원 3접점과 접지 12접점에 3.003 V를 고정한 계산에서 U46 단독 충전은 522.2 mA, U5와 겹칠 때는 626.2 mA입니다. U7 전원 하한까지 약 2 mV만 남습니다. PERST#가 2.000 V일 때 HIGH 여유가 부족하므로 X61의 실제 전원과 리셋, 절전 전류를 확인하기 전까지 제작을 보류합니다. R4.10 ZIP에 X61 측정 양식과 판독기를 넣었습니다.

R4.10은 J1.22 리셋 입력을 수정했습니다. R5를 560 kΩ으로 올리고 U7과 C5를 슬롯 전원으로 옮겼습니다. FPGA 쪽 풀업은 1.8 V를 유지합니다. [거버 배선 비교](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-perst.svg)와 [입력 규격 및 측정 절차](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-ntc-r4.md#j122-리셋과-입력-한계)를 확인하세요. 리셋 변경은 새 기판이 필요합니다. 기존 NTC 기판의 열 차단점은 하면 R173 한 개로 시험할 수 있습니다. 제작은 보류합니다.

R4.9에서는 슬롯 전원이 꺼져도 J1.7을 접지하던 R3을 제거하고 슬롯 전압으로 구동하는 Q1을 넣었습니다. [전후 거버](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-clkreq.svg)와 [계측 절차](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-ntc-r4.md#j17-클럭-요청과-전원-차단)를 확인하세요. 전원 제거 시 누설, 방전 시간과 실제 X61에서의 열·기동 검증이 남았습니다.

R4.8에서 R171을 상면으로 옮겨 플래시 U6.2와 도금홀을 공유합니다. [양면 거버 비교](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-io1.svg)에서 IO1의 8.43 mm 분기를 없앤 위치를 볼 수 있습니다. R25와 도금홀 두 곳도 옮겨 새 PCB가 필요합니다. USB-C 실드 탭 4곳은 별도 납땜 공정을 지정합니다. [추가 DRC와 조립 검토](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/validation-results.md#추가-drc)

R4.7에서 R22와 R120을 소켓에서 더 멀리 옮기고 도금홀 한 곳을 조정했습니다. [전후 거버](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-edge.svg) · [장착 도면과 실측 절차](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/a3-x61-fit.md) · [M1.2 슬롯 계측 카드](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/x61-cn10-m1/X61-CN10-M1-ENGINEERING.zip) · [52핀 대조표](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/x61-cn10-m1/Contacts.csv)

R4.10 기준판의 기본 실장에서 C144는 220 pF, C173은 10 nF입니다. [같은 기판의 기동 시간 시험](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-timing.svg)은 외부 지그용입니다. 열 차단 온도는 하면 R173 하나로 따로 조정합니다. [현재 설계 근거와 실측 절차](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-ntc-r4.md) · [통합 검토 화면 실행 방법](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/review-guide.md)

**R4.10의 기동 시험은 R4.10 기본 조립으로 시작합니다.** [네 부품 교체안](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-ntc-r4.md#b112에서-네-부품을-교체하는-시험)은 19.4 MHz에서 100 ms 직전까지 계산한 전송량을 169,273 B에서 236,149 B로 늘립니다. C24 후보의 실효용량 추정은 2.378 µF로 3 µF 기준에 미달해 보류했습니다. [양면 교체 위치도](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-four.svg)의 C166은 비워 둡니다. R173은 기본 57.6 kΩ을 유지합니다.

[구성 데이터와 기동 시간 계산](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-ntc-r4.md#구성-전송량-산정)에서 비압축 프레임과 EBR 56개를 개별 초기화한 전송량을 다시 계산했습니다. 느린 전원, 62 MHz 설정에 예비 1 ms를 포함하면 기본 조립은 106.899 ms, 두 부품 교체 시험안은 101.563 ms, 네 부품 교체 시험안은 98.281 ms입니다. 이 조건의 40% 읽기 구간은 설정 시간이 부족합니다. [Pi 5와 지그에서 저속 읽기를 시험하는 방법](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-ntc-r4.md#b112에서-194-mhz로-비압축-기동을-확인하는-방법)은 별도로 정리했습니다.

입력 전류와 PCIe 초기화, X61 열·기구 조건은 실측 전입니다. 최신판 발주는 보류했습니다. 이 페이지 아래의 파일과 수치는 `main`에 보존한 TPS2553 기준판에 해당합니다.

**main 기준판은 가속카드 A3와 인터페이스 벤치 B1입니다.** A3 8층과 B1의 KiCad 배선을 완료했으며 ERC, DRC, 미연결, 회로도–PCB 대조는 각각 0건입니다. A3 제조 출도는 실물·CAM 검증 전까지 보류합니다. 벤치는 5장 회로도, 53개 부품, 327개 패드이며 [B1 배선 보고서](hardware/pcie_interface_bench/routing-report.json)에서 ERC/DRC/parity 및 미연결 결과를 확인합니다. B1의 배선 완료·DRC 0·미연결 0 판정은 실물 채널·전력·제조 검증과 구분합니다.

**[통합 설계 검토 화면](review/index.html)**, [배선 수정 이력](review/routing.html), [EMI·열·노이즈 화면](review/environment.html), [제작 견적 화면](review/manufacturing.html)에서 회로도, KiCad 3D, Gerber 및 기구 조립을 함께 검토합니다. 저장소를 받은 뒤 `review/index.html`을 브라우저로 열면 됩니다. 기준판 A3의 [층별 거버·드릴](review/index.html#current-artwork)과 [부품·핀·네트 지도](review/assembly.html)를 같은 화면에서 엽니다. [화면 사용법](docs/review-guide.md)

**[A3 8층 KiCad 프로젝트](hardware/x61_accel_a3/x61_accel.kicad_pro)**를 KiCad 9에서 엽니다. [검토 패키지](review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip)에는 17장 회로도, 8층 PCB, ERC·DRC·넷리스트, Gerber·PTH/NPTH, 조립 STEP과 BOM·CPL이 있습니다. [P0–P2 결과](docs/a3-review-findings.md) · [배선·CAM·3D](review/environment.html#a3-direct-monitor) · [넷리스트·CAM 검사 결과](docs/data/a3-routed-review.json)

**[PCBWay 제조 견적용 CAM](review/a3-routed-cam-rfq.zip)**에 8층 적층표, 골드핑거 베벨·키 홈 확대 도면, IPC-D-356, 충전·캡 도금 좌표 166개와 동일 판본의 Gerber/Drill을 담았습니다. [골드핑거 가공 도면](review/assets/manufacturing/a3-contact-bevel.svg) · [제조사 전달용 요구사항](docs/manufacturing/a3-routed-cam-rfq.md)

**[현행 A3 조립 견적 ZIP](review/a3-routed-assembly-quote.zip)**에는 구매 BOM과 실장 좌표 269개 및 확인한 부품 공급 상태가 있습니다. [부품 조달과 실장비](docs/manufacturing/a3-routed-procurement.md)

현행 검토 자료와 이전 판본은 Git의 변경 이력과 [검토 화면 안내](docs/review-guide.md)에서 찾을 수 있습니다. X61의 U2 높이를 낮춘 시험판은 별도 브랜치에서 확인합니다. [시험판 상세와 검토 ZIP](docs/a3-x61-fit.md#남은-하면-부품)

**[B1 벤치 제작·조립 검토 ZIP](review/b1-cam-assembly-rfq.zip)**에는 거버·드릴·IPC-D-356, 구매 BOM 29개, SMT 좌표 25개, 관통홀 좌표 4개, 5장 회로도와 캐리어 STEP이 있습니다. 일반 PCIe 소켓의 접지 수정 전후도 담았습니다. [접지 기준면 확대](review/assets/artwork/bench-launch-comparison.png) · [B1 가공 및 조립 명세](docs/manufacturing/b1-review-package.md)

**[A3·B1 초기 검증 절차](docs/a3-b1-bring-up.md)**에 전원 입력과 션트, A3 부하 레일과 리셋 측정점, USB-C 분리 시험 및 X61 교차 확인 순서를 정리했습니다. [최종 PCB의 입력 전원 계산](docs/data/a3-routed-input.json) · [현행 A3를 포함한 B1 기구 조립](docs/bench-mechanical-design.md)

비교용 [8층 기준 PCB](hardware/x61_accel/x61_accel-manual-review.kicad_pcb)는 DRC 미연결 0건입니다. 기준판의 회로와 전원 과도응답은 기준판 자료에서 확인할 수 있습니다. [기준판 검사](docs/data/card-manual-review/status.json) · [선폭과 기판 두께](docs/pcb-trace-width-review.md) · [필터 부품과 해제 파형](docs/card-serdes-filter-qualification.md)

`hardware/x61_accel`은 기존 설계와 생성기 입력을 보관하는 디렉터리입니다. [6층 배선 이력](review/routing-six-layer-history.html)과 [입력 전원 분석 스냅샷](hardware/x61_accel/x61_accel-input-e887.kicad_pcb)을 보관합니다.

## 현재 구현

- 카드에 외부 시험용 **USB-C 포트와 FT232HQ USB–JTAG 브리지**를 구현했습니다. USB-C는 X61에서 분리한 카드에 사용합니다. CC의 1.5 A 이상 광고와 USB configured 상태가 함께 만족될 때만 USB 경유 FPGA 전원을 허용합니다. 기본 전류·A-to-C·suspend 상태는 브리지 전용입니다.
- 슬롯 우선 역류 차단 전원 선택, 정밀 저전압 감시, IO→core→aux 순서, 1.8 V JTAG 경로 선택·격리, PWR/PG/DONE LED와 측정점을 포함합니다. USB 브리지 설정 EEPROM은 FPGA 소프트웨어와 별개의 제조 설정입니다.
- B1은 Pi 5 호스트, 물리 x16/전기 x1 소켓과 Mini PCIe 소켓을 갖습니다. 하나의 Pi와 50 mm 이하 FFC를 전원이 꺼진 상태에서 옮겨 경로를 선택합니다. 두 고속 경로를 수동 분기하지 않습니다.
- [벤치 기구 M1](docs/bench-mechanical-design.md)은 베이스플레이트, Pi 고정 위치 2곳, Mini 지지대와 높이 조절 PCIe 브래킷을 STEP/DXF·조립 이미지로 제공합니다.

## 프로젝트와 문서

KiCad 9에서 [현행 A3 프로젝트](hardware/x61_accel_a3/x61_accel.kicad_pro)와 [B1 프로젝트](hardware/pcie_interface_bench/pcie_interface_bench.kicad_pro)를 엽니다. [현행 A3 전체 17장 회로도](docs/schematics/x61-accelerator-A3-current.pdf)와 [B1 회로도 PDF](docs/schematics/pcie-interface-bench-B1-review.pdf)를 함께 볼 수 있습니다.

| 자료 | 내용 |
|---|---|
| [USB-C 하드웨어](docs/usb-c-hardware-design.md) · [전원 선택](docs/card-source-selection.md) | 카드 내 포트·브리지·보호·전류 허가·역류 방지 |
| [정밀 전원 설계](docs/card-power-design.md) · [과열 보호](docs/thermal-environment-design.md) | 감시 임계값, 60°C 차단·50°C 복귀, 기동 순서와 동적 검증 |
| [EMI·노이즈 기하 검사](docs/emi-noise-layout.md) · [전원 기동 시간](docs/power-startup-timing.md) | SW/감지선·기준면·실제 접지 경로 및 cold-boot 확인 조건 |
| [제작 견적](docs/manufacturing-estimate.md) | PCBWay 카드 / JLCPCB 벤치 5·10·20장 가격과 미포함 항목 |
| [B1 배선 설계](docs/bench-routing.md) | 실제 공급업체 적층, 임피던스 계산, 차동·귀환·Kelvin·전압강하 |
| [검토 화면](docs/review-guide.md) · [회로도 검토](docs/schematic-review.md) | 현재 산출물과 회로 읽는 방법 |
| [3D·기구 검토](docs/3d-review.md) · [모델 출처](docs/library-sources.md) | 제조사/동일 패키지 모델 및 추가 IC 모델 확보 상태 |
| [Gerber·아트워크 검토](docs/artwork-review.md) · [부품 배치와 배선 가이드](docs/pcb-artwork-placement-guidelines.md) | CAM 재읽기, 원본 대응과 제조 검증 범위 |
| [배선 방식과 직접 검토](docs/routing-review-process.md) | 스크립트·자동배선 적용 범위, 1차 배선 후 층별 시각 검토와 수정 기록 |
| [호스트 검증](docs/host-validation.md) · [검증 계획](docs/verification.md) | X61 추정 WWAN 슬롯·BIOS·64비트 Linux와 실물 시험 |
| [A3 BOM·실장 좌표 ZIP](review/a3-routed-assembly-quote.zip) · [B1 BOM](hardware/pcie_interface_bench/bom.csv) | 현행 부품 목록과 A3 실장 좌표 |
| [검증 기록](docs/validation-results.md) · [자료 목록](docs/sources.md) | A3·B1 검증 결과와 과거 설계 이력 |

[A1 설계 결정](docs/a1-design-review.md), [A2 PCB 설계](docs/a2-pcb-design.md), [A2/B0.1 PDF](docs/schematics/history/)는 과거 설계 이력입니다. 현재 A3/B1 부품 수·배선 상태나 USB 구현 여부를 그 기록에서 읽지 않습니다. 기존 [FPGA 초안](fpga/README.md)은 보존 자료이며 이번 하드웨어 작업의 완료 항목이 아닙니다.

## 검증과 남은 범위

현재 카드 작업 파일은 [8층 맞춤 요청 단면](docs/card-eight-layer-stack.md), 벤치는 [JLC04161H-3313, 4층 nominal 1.6 mm](hardware/pcie_interface_bench/jlc-primary-sources/README.md)을 사용합니다. 카드 외층 임피던스 계산의 출발점인 기존 JLC 6층 기록은 제조사 승인값이 아닙니다. 실제 압착 단면·동박·완성 접점 두께와 공정별 임피던스는 제조사 확인 대상이며, PCBWay 공개 계산에서 현행 8층 A3 기판 5장과 한국 DHL은 $968.58입니다. CAM 승인 후 단면과 금액을 확정합니다. [견적·전체 부품비 예산](docs/manufacturing-estimate.md) · [A3 현행 제작 검토 ZIP](review/a3-routed-cam-rfq.zip).

제작사 공정 검토, X61 슬롯 실측, FFC/커넥터 채널, 기구 공차 및 전력·열·기동 파형 시험이 남습니다. 추가 IC 모델은 두 종류의 유통사 패키지 STEP와 네 종류의 공식 도면 기반 STEP로 채웠고, 실제 패드·방향 검증을 기록했습니다. Hirose J3 USB-C, TE JM1, Samtec JC1의 실제 제조사 모델과 U1의 동일 패키지 라이브러리 모델은 확보되어 있습니다. [추가 IC 모델 상태](docs/card-model-sources.md).

PowerShell에서 `./scripts/validate.ps1`과 `./scripts/validate_interface_bench.ps1`을 실행합니다. 보고서에서 ERC, DRC, 미연결과 회로도 대조를 확인합니다. 검토 산출물 재생성은 [검토 화면 안내](docs/review-guide.md#재생성)를 따릅니다. `build/`는 Git에 포함하지 않습니다.

원본 작업의 배포 라이선스는 아직 정하지 않았습니다. 포함된 심볼·모델의 출처와 권리 고지는 [THIRD_PARTY.md](THIRD_PARTY.md)를 확인합니다.
