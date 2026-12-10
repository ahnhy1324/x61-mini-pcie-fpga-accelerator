# B1.4 Mini PCIe·CEM 전원 감시 시험 벤치

B1.4는 외부 전류 제한 PSU로 카드에 전원을 공급하고 Raspberry Pi 5로 저전력 PCIe x1 카드를 시험하는 4층 캐리어다. Mini 소켓의 3.3 V와 1.5 V를 U6에서 감시하고, CEM 소켓의 3.3 V와 12 V를 U5에서 감시한다. 회로도 2장과 7장은 Mini, 3장과 6장은 CEM이다. [회로도·3D·아트웍](../../review/index.html#b1-mini-monitor) · [KiCad, Gerber, Drill, BOM, CPL 및 STEP](../../review/b1-mini-monitor/B1.4-MINI-CEM-ENGINEERING.zip)

## Mini 소켓 조립과 운용

| 시험 카드 | R30 | R32 | JP1 전원과 리셋 |
| --- | --- | --- | --- |
| 1.5 V 사용 Mini 카드 | 19.1 kΩ 실장 | DNP | 3.3 V 및 1.5 V 모두 공급. 한 레일이 떨어지면 TP2의 PERST#를 LOW로 당긴다. |
| A3 등 3.3 V 전용 카드 | 제거 | 10 kΩ 수동 실장 | 3.3 V를 공급한다. U6의 1.5 V 감시 입력은 3.3 V의 별도 분압으로 충족된다. |

R31은 두 구성 모두 10 kΩ을 사용한다. R30과 R32를 함께 실장하면 3.3 V만으로 감시를 통과할 수 있으므로 A3 구성으로 바꿀 때 R30을 먼저 제거한다. R32는 기본 BOM과 실장 좌표에서 빼고, 동박과 마스크 개구만 남겼다. ZIP의 수동 실장표를 참조한다. 전원을 분리한 상태에서 구성 변경과 FFC 교체를 한다. 1.5 V를 사용한다는 DUT 자료가 없을 때는 먼저 해당 핀에 다른 기능이 배정됐는지 확인한다.

U6의 open-drain RST#를 R27로 당기고 U3의 세 번째 입력에 연결했다. Pi RST_B와 PWR_EN이 HIGH인 상태에서도 필요한 전압이 내려가면 U6가 TP2에서 리셋을 건다. 1.5 V 감시는 JM1.48로 들어가는 전원 경로, 3.3 V 감시는 U3 쪽 션트 후단에서 읽는다. U6는 3.3 V에서 동작하며, 완전 전원 차단 때는 U3의 Ioff와 출력 풀다운 R19가 TP2를 LOW로 유지한다. R19를 통한 출력 전압은 실제 DUT 입력을 연결한 상태에서 확인한다. [LTC2962 데이터시트](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc2962-2963-2964.pdf#page=8) · [SN74LVC1G11 데이터시트](https://www.ti.com/lit/ds/symlink/sn74lvc1g11.pdf)

| 항목 | 계산 범위 | 초도 시험 설정 |
| --- | --- | --- |
| 3.3 V 상승·하강 문턱 | 3.083–3.147 V | 부하 상태 3.20 V 이상 |
| 1.5 V 상승·하강 문턱 | 1.442–1.469 V | 해당 레일을 쓰는 DUT에서 부하 상태 1.49 V 이상 |
| 3.3 V 전용 구성의 보조 감시 문턱 | 0.992–1.008 V | U6의 실제 3.3 V 감시가 계속 리셋을 담당 |
| Mini 감시 회로 복귀 지연 | 1500 pF 기준 12–24 ms | C12 ±5% 선형 환산 11.4–25.2 ms, 실제 파형 측정 |

분압 문턱은 데이터시트 비교기 오차, ±15 nA 감시 입력 누설, 0.1% 저항, 25 ppm/K의 65 K 변화, 실장 오차 0.05% + 0.05 Ω을 반영했다. +ADJ에는 보장 히스테리시스가 없어 PSU를 문턱 근처에 두면 리셋 재시도가 발생할 수 있다. Mini Card 1.2의 1.5 V 범위는 1.425–1.575 V다. 정상 부하 시험에는 계산된 상한에 여유를 둔 1.49 V를 사용한다. Mini 카드의 1.425 V 규격 끝점까지 내리는 전압 마진 시험에서는 감시 동작의 영향을 분리해 기록한다. [Mini Card 1.2 §3.3](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=55) · [U6 전기 특성](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc2962-2963-2964.pdf#page=3) · [계산 및 CAD 검사 결과](../data/b1-mini-monitor.json)

## CEM 3.3 Vaux와 규격 적용 범위

JC1 B10의 3.3 Vaux는 JP2.4에서 R11을 거쳐 공급한다. 해당 레일은 U2/R17과 DUT WAKE#를 구동한다. 일반 cold-boot에서 DUT 자료가 3.3 Vaux 생략을 허용하면 JP2.4를 개방한다. WAKE#를 관찰하려면 JP2.4를 별도로 공급하고 TP17 및 TP6을 기록한다. 초기 75 mA 제한은 이 벤치의 시험값이다. B1.4의 PERST#는 CEM의 **두 주전원만** 감시하므로 3.3 Vaux 상실 시 리셋이 걸리지 않는다. 3.3 Vaux에 의존하는 DUT의 AUX 전원 고장과 D3cold 복귀 적합성을 시험하려면 추가 검증이 필요하다. [CEM 4.0 §2.3](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=28) · [P1 소켓 접점 계측 지그](b1-cem-power-probe.md)

CEM Table 2의 TFAIL은 500 ns다. U5 데이터시트가 보장하는 하강 지연은 10% 오버드라이브에서 최대 40 µs이므로 B1.4를 TFAIL 시험용 기준 호스트로 사용할 수 없다. Mini 감시에도 동일한 비교기를 쓴다. 빠른 레일 고장은 실제 접점 파형과 TP2·TP5에서 리셋 응답을 확인한다. 수동 저전력 시험에서는 PSU를 먼저 안정화한 뒤 Pi를 켠다. Mini 전원 안정 후 1 ms, CEM 100 ms, 각 REFCLK 안정 후 100 µs 여유는 해당 소켓에서 검증한다. [CEM 타이밍 Table 2](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=36) · [Mini Card 타이밍 Table 3-2](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=44)

## 사용 사례와 초도 시험

Pi 포럼에는 같은 Pi 5에서 AX210은 열거됐지만 QCA9882 Mini PCIe 카드가 Detect를 벗어나지 못한 사용자 사례가 있다. Arch Linux 포럼에는 BCM970015에서 드라이버와 영상 재생을 확인한 별도 사례가 있다. 이런 사용 기록을 바탕으로 부하, PERST#, REFCLK, Gen1 x1 링크, Linux 열거, 드라이버 순으로 각각 결과를 판정한다. [QCA9882 사용자 기록](https://forums.raspberrypi.com/viewtopic.php?t=400043) · [BCM970015 사용자 기록](https://bbs.archlinux.org/viewtopic.php?id=135034)

1. DUT 없이 JP1에서 3.3 V와 1.5 V를 공급한다. TP9 및 TP11에서 전압을 확인하고 TP1, R18.1, TP2로 호스트 제어와 소켓 리셋을 읽는다.
2. Pi 제어가 HIGH인 상태에서 1.5 V와 3.3 V를 한 레일씩 내린다. 부하를 연결한 경우 소켓 접점 전압도 읽는다. 리셋이 LOW인 시간, 임계점과 전원 회복에서 TP2 복귀까지 기록한다. 3.3 V 전용 구성에서도 3.3 V 단독 고장과 R32 구성의 기동을 반복한다.
3. 알려진 정상 DUT로 Gen1 x1부터 확인한다. 레일과 REFCLK를 같은 시간축 위에서 관찰한다. CEM의 WAKE# 시험은 AUX를 공급하고 P1을 사용한다. [A3·B1 초기 검증 절차](../a3-b1-bring-up.md)

## 제조 파일 대조

ERC/DRC/미배선/회로도-기판 일치 검사는 모두 0건이다. Mini 구역에 추가한 96개 선분은 0.15 또는 0.18 mm 고정 폭과 0°·45°·90° 배선을 사용했다. 기존 PCIe·REFCLK·USB 14개 도체의 CAD 및 Gerber 선분이 일치하고 두 내부 GND 기준면이 연속이다. 0.5 mm 고속 경로 검토 범위의 내층 동박 변경 면적은 각 층에서 0.00001 mm² 미만이다.

Gerber 11장을 독립 재임포트했다. U6 랜드 17개, 마스크, 분할 페이스트 4개, R32 마스크와 페이스트 생략, PTH 348개 및 NPTH 10개를 대조했다. 기본 조립 BOM 58개와 SMT 좌표 54개, 관통홀 좌표 4개가 들어 있다. STEP에서도 U6, C12와 두 소켓 모델을 확인했다. [상면 3D](../../review/b1-mini-monitor/B1.4-top.png) · [Gerber와 드릴 확대](../../review/b1-mini-monitor/B1.4-MINI-GERBER.png) · [검증 결과](../data/b1-mini-monitor.json)

B1.4 STEP 조립체는 OpenCascade의 형상 유효성 검사를 통과했다. B1.3과 소켓·FFC·전원 커넥터 6개의 배치와 형상이 일치했다. 새 실장 부품 8개에서 장착된 A3까지 최소 18.02 mm, 캐리어 Ø6 mm 체결 외형까지 35.25 mm, Mini FFC 예상 공간까지 15.75 mm다. 이 값은 명목 CAD 형상의 정적 간격이다. 소켓 접점의 탄성·공차와 FFC 장력은 실제 장착에서 확인한다. [STEP 기구 대조 결과](../data/b1-mini-mechanical.json) · [베이스와 카드 지지](../bench-mechanical-design.md)

## 제작 예산

회로 변경분은 B1.3 기준 기본 실장 8곳과 U3 교체 1곳이다. B1.2 견적 모델과 비교하면 B1.4는 58개 부품, SMT 품번 23종 및 관통홀 실장 4개다. 두 QFN의 X-ray, 추가 피더 8종, 4층 B1.2 기판 가격을 적용했다. JLCPCB Standard PCBA를 캐리어의 비교 기준으로 사용했다. LTC2962 2개/장에는 공개 단가의 10·25개 구간을 적용했고, 나머지 변경 부품의 증분에는 장당 $1.20–2.80을 계획값으로 두었다. [JLCPCB Standard PCBA 요율](https://jlcpcb.com/help/article/pcb-assembly-price) · [LTC2962 공개 단가](https://www.digikey.com/en/products/detail/analog-devices-inc/LTC2962HUD-PBF/9555593) · [B1.2 기판·조립 기준 예산](current-board-budget.md)

| 주문 수량 | 기판·조립·부품의 계획 범위 |
| --- | --- |
| 5장 | $381–392 |
| 10장 | $570–593 |
| 20장 | $938–985 |

금액은 주문 합계의 USD이며 공급처 및 조립사의 실제 수락 견적은 아직 없다. 운임·세금·부품 배송과 Pi, 케이블, PSU, 고정 지그는 별도다. 튜브 포장 QFN의 조달·급지와 커넥터 실장 방식은 조립 견적에 명시한다. [19.1 kΩ JLCPCB 등록](https://jlcpcb.com/partdetail/YAGEO-RT0603BRD0719K1L/C861184) · [C12 공개 유통 사양](https://www.digikey.kr/ko/products/detail/kemet/C0603C152J5GACTU/2199972)
