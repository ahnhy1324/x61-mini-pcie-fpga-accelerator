# B1.3 일반 PCIe 주전원 감시 시제품

B1.2의 CEM 출력은 Pi RST_B와 PWR_EN이 HIGH이고 U4에 3.3 V가 남아 있으면, 12 V 단독 손실 상태에서도 PERST#를 계속 해제할 수 있다. B1.3의 U5는 **CEM 3.3 V와 12 V를 각각 감시**한다. 같은 SOT-23-6 랜드의 U4를 3입력 AND인 SN74LVC1G11DBVR로 바꾸고 세 번째 입력에 `C_RAILS_OK`를 연결했다. 두 레일을 공급하는 전류 제한형 PSU와 Pi 5의 별도 전원을 사용한다. [U4 데이터시트](https://www.ti.com/lit/ds/symlink/sn74lvc1g11.pdf) · [PCIe CEM 규격과 변경 이력](https://pcisig.com/specification-overview/pci-express-cem)

## 문턱과 시간

LTC2962의 +ADJ 기준 0.4975–0.5025 V, 감지 입력 전류 ±15 nA, 분압기 0.1%와 25 ppm/°C, 65 K 변화 및 저항마다 0.05% + 0.05 Ω의 실장 예산을 계산했다. 분압기의 접지는 U5 근처의 두 연속 GND 면으로 돌아간다. 반대쪽 보드 접점까지의 실제 오차를 초도품에서 확인한다. [ADI 전기 특성과 타이머](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc2962-2963-2964.pdf#page=3) · [CEM §2.9 및 표 4-1](https://studylib.net/doc/28475669/pcie-cem-r5.1)

| 감시점 | 분압기 | 명목 문턱 | 부품 코너 | 초도품 정상 상태의 하한 목표 |
|---|---:|---:|---:|---:|
| C9.1의 CEM 3.3 V | R23 5.23 kΩ / R24 1.00 kΩ | 3.115 V | 3.083–3.147 V | 3.20 V |
| JC1.A2의 CEM 12 V | R25 21.5 kΩ / R26 1.00 kΩ | 11.250 V | 11.126–11.375 V | 11.50 V |

정상 하한 목표는 전류 제한형 시험 벤치에 적용한다. 외부 PSU는 3.30 V 및 12.00 V를 시작값으로 두고, 전압은 부하가 걸린 접점 기준으로 본다. 두 레일이 모두 문턱을 넘은 뒤 U5는 내부 타이머로 **160–240 ms**를 기다린다. Pi의 두 신호가 이미 HIGH이면 이 시간 뒤 TP5가 HIGH가 된다. CEM의 전원 안정→PERST# 100 ms 및 REFCLK 안정→PERST# 100 µs는 DUT 정상 범위와 클럭 파형에서 직접 확인한다. 타이머는 두 레일의 상태를 기준으로 하며 REFCLK의 유무를 감시하지 않는다. U5의 하강 지연 최대 40 µs는 입력 과구동 **10%** 조건이다. 실제 시험에서는 매우 짧거나 문턱에 가까운 펄스도 별도로 확인한다. [CEM 전원·리셋 시간](https://docs.altera.com/r/docs/683059/26.1.1/p-tile-avalon-streamingip-for-pci-express-user-guide/pci-express-resets?contentId=AoCCTrcuVLokXm7Jg6H2nw) · [Raspberry Pi FFC](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf)

## 초도 시험

1. CEM 계측 카드 P1을 장착해 3.3 V·12 V와 GND를 소켓 접점에서 읽는다. TP13·TP15, C9, R22.2, TP4, R20.1, TP5와 같은 시간축의 REFCLK를 기록한다. R22.2는 U5 출력이고 R20.1은 Pi 입력이다. 사용한 PSU 한계, DUT 부하, 프로브와 온도를 남긴다.
2. Pi와 FFC를 분리한 뒤 3.3 V 로직 시험 신호를 사용한다. 두 로직 입력을 HIGH로 유지하고 12 V만 끄는 경우와 3.3 V만 내리는 경우를 각각 시험한다. 두 전원을 다시 올릴 때는 순서를 바꿔 보고, 정상 부하에서 접점 전압·복귀 시간·TP5의 반복 펄스 여부를 확인한다. 특히 U4 전원이 1.65 V 아래로 내려가는 구간에서 TP5가 다시 오르는지 확인한다.
3. Pi를 연결한 콜드 부팅에서 DUT 전원을 먼저 안정시킨다. 두 레일을 바꿔가며 내렸다 복귀시킨 뒤 TP5가 호스트 리셋을 따르는지 확인한다. Pi가 먼저 링크 탐색을 끝냈으면 새로 열거되는지 별도로 기록한다. 정상 동작에서는 64비트 Linux에서 보드별 링크 속도와 폭, BAR 및 PCIe 오류를 기록한다. [P1 계측 카드](b1-cem-power-probe.md) · [A3·B1 실물 기동 및 열거](../a3-b1-bring-up.md)

Mini 경로는 동일한 B1.2 로직으로 동작한다. 1.5 V를 사용하는 Mini 카드, CEM 3.3 Vaux, 공급 과전압, 별도 PSU의 방전과 역급전, Pi가 살아 있는 상태의 재열거는 각각 실측 대상이다. 카드나 FFC를 옮길 때는 Pi와 DUT 전원을 함께 끈다.

## 아트웍과 견적

새 회로는 JC1 아래에 있고 신규 트랙은 0.15/0.18 mm의 일정 폭과 수평·수직·45° 선분을 쓴다. 원본과 새 Gerber의 PCIe·REFCLK·USB **14개 도체**를 대조했다. In1/In2의 새 비아 이격부는 두 연속 기준면을 유지하고, 차동 트랙 중심에서 0.5 mm 이내의 동박 차이는 층당 0.000001 mm² 미만이다. 외곽, 하면 마스크·페이스트·실크는 독립 재임포트에서 일치했다. U5 동박 랜드 17개와 마스크, 분할 페이스트, PTH 328개와 NPTH 10개를 확인했다. 조립 STEP에는 U5와 기존 두 소켓 모델이 들어 있으며, H6 Ø6 mm 체결 외곽과 가장 가까운 신규 부품의 명목 간격은 2.72 mm다. [검증 수치](../data/b1-cem-monitor.json) · [KiCad·Gerber·Drill·BOM·CPL·STEP](../../review/b1-cem-monitor/B1.3-CEM-ENGINEERING.zip)

기존 B1.2 견적에 대해 새 실장은 U5·C10·R22–R26 7곳과 U4 교체 1곳이다. 공개 유통가에서 U5가 약 **$9.56/1개, $7.44/10개**다. 이 비교에는 부품 배송, 수입 비용, 피더와 검사비가 들어가지 않는다. 시제품을 견적할 때는 ZIP의 B1.3 BOM/CPL과 CAM을 한 세트로 사용하고 조립 담당자가 튜브 포장 수량과 QFN 검사를 별도 확인한다. [U5 공개 단가](https://www.digikey.com/en/products/detail/analog-devices-inc/LTC2962HUD-PBF/9555593) · [U4 품번](https://www.digikey.com/en/products/detail/texas-instruments/SN74LVC1G11DBVR/637183) · [B1.2 기존 비용](current-board-budget.md)
