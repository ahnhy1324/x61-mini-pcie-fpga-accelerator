# B1 소켓 전원·REFCLK 계측 카드 P2

P2는 Raspberry Pi 5 벤치의 일반 PCIe 소켓 JC1에 삽입하는 수동 x1 계측 카드다. 전원 부하를 걸면서 12 V 접점 전압, 3.3 V, 선택형 AUX, PERST#, 100 MHz REFCLK를 기록할 수 있다. 12 V 부하 단자와 전압 감지점을 따로 배치했다. 데이터 lane은 개별 NC이며 링크 시험에는 검증된 Endpoint를 사용한다. [조립과 Gerber 검토](../../review/index.html#b1-cem-power-p2) · [KiCad·CAM·STEP ZIP](../../review/b1-cem-power-p2/B1-CEM-P2-ENGINEERING.zip)

| 측정 또는 부하 | P2 접점 | 사용하는 점 |
| --- | --- | --- |
| 12 V 전류 부하 | A2·A3·B1–B3 | 상면 TP1–TP2. 기존 0.50 A 시험 상한을 적용한다. |
| 12 V 접점 전압 | A2 / A4 | 하면 TP13 `K+` / TP14 `K-`. 절연 차동 프로브로 측정한다. |
| 3.3 V | A9·A10·B8 | 상면 TP3–TP4. 부하 합계 1.00 A 이하. |
| 3.3 Vaux | B10 | 상면 TP5–TP6. AUX가 사용되는 구성에서 연결한다. 75 mA는 WAKE 사용 시험값이다. |
| PERST# | A11 | 하면 TP7. 전원 차단·복귀에 같은 프로브를 사용한다. |
| REFCLK | A13 + / A14 − | 하면 TP10 + / TP11 −. TP12는 프로브 로컬 GND다. |
| WAKE# | B11 | 상면 TP8. |

TP13의 짧은 감지선은 A2 랜드에서 갈라지므로 TP1까지의 부하용 동박 강하를 제거할 수 있다. TP14는 A4에서 공통 GND로 이어진다. 커넥터 접촉 및 카드 접지 분포는 측정에 포함된다. 처음에는 무부하와 0.50 A에서 TP13–TP14와 TP1–TP2를 동시에 비교해 부하 연결의 영향을 확인한다. **전자부하는 TP1–TP2에 연결한다.** [P1 부하 제한과 절차](b1-cem-power-probe.md#접점과-부하)

두 REFCLK 선은 하면에서 **각 6.404 mm**이며 같은 폭의 수평·수직·45° 배선과 1.50 mm 팁 피치를 사용한다. 팁은 배선 끝에 있고 종단저항은 두지 않았다. 프로브 팁과 리드를 합쳐 차동 입력 용량 1 pF 이하인 고입력 임피던스 액티브 프로브를 적용하고, 프로브를 떼었을 때와 장착했을 때의 클럭 변화를 확인한다. 이 카드의 2층 구조와 커넥터 인출부는 CEM 기준 부하나 임피던스 인증용 채널이 아니므로 주기·안정화 시점의 관측에 사용한다. 지터·진폭 적합성을 판정할 때는 규격의 별도 측정 부하를 사용한다. [CEM REFCLK 계측 Figure 7](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=24) · [액티브 팁 부하 예](https://download.tek.com/manual/P7700-TriMode-Probe-Technical-Reference-077112401.pdf#page=52)

## 파형 확인

1. 모든 전원을 분리한 상태에서 P2를 장착하고 Pi FFC를 JH2에 연결한다. 12 V 부하는 상면 TP1–TP2에서 연결하고, 하면에 계측 리드를 고정한다. 공급원을 켜서 P2 PERST#가 HIGH에 도달했는지 확인한다.
2. 12 V 국부 하강 시험에서는 JG1을 정상 HIGH로 유지하고 TP13–TP14, 3.3 V 및 사용 중인 AUX, TP7과 JG1을 같은 트리거에서 기록한다. 12 V 국부 고장을 주입할 때 시작·최저 전압 및 11.04 V 부근의 실제 기울기를 기록한다. 공급원 차단을 시험할 때는 JG1이 먼저 떨어지는지도 기록한다. [500 ns 파형 CSV 판정](b1-source-power-good.md#동기-파형-csv-판정)
3. 복귀 시험은 전원·PERST#·REFCLK를 같은 트리거로 본다. 마지막 레일이 유효 범위에 들어온 뒤 **100 ms**, REFCLK 안정 뒤 **100 µs**가 모두 지난 다음 PERST#가 HIGH가 되는지 확인한다. 장시간 전체 파형과 REFCLK 고속 파형은 같은 트리거로 수집하고 PERST# 에지를 양쪽에서 기록해 시간축을 대조한다. [B1.10 리셋 해제 CSV 판정](b1-perst-release.md#캡처와-판정) · [CEM Table 2 복귀 시간](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=36)

캐리어 자체를 디버깅할 때는 B1.10 상면의 TP5.1에서 PERST#를 보고 C22.2에서 접지를 잡는다. 전원을 분리하고 짧은 저용량 프로브 팁을 고정한다. 소켓 접점 타이밍은 P2의 TP7에서 읽고, TP5와 TP7을 동시 계측할 경우 프로브를 하나씩 부착한 파형과 대조해 합산 부하의 영향을 확인한다. P2의 TP5는 3.3 Vaux 부하점이다. [B1.10의 TP5·C22 위치](../../review/b1-12v-monitor/B1.10-CAM-PERST.png)

12 V 국부 하강에서 A11이 늦어지면 B1.10 하면의 U18 입력과 출력도 함께 기록한다. 캐리어 전용 분석기는 P2 접점의 판정과 별개로 비교기·리셋 경로의 지연 범위를 표시한다. [B1.10 계측 위치와 동기 CSV](b1-12v-monitor.md#동기-파형으로-지연-구간-확인)

## 제작 및 검사 범위

P1의 29.70 × 34.05 mm 외곽, 36개 접점, 1.57 mm 명목 두께, 20° 모따기와 하드골드 조건을 적용한다. Samtec 카탈로그의 명목 삽입 깊이 7.65 mm에서 TP13/TP14 랜드의 삽입 쪽 가장자리는 소켓 입구보다 **1.25 mm** 위에 있다. 깊이 8.00 mm를 적용해도 **0.90 mm**가 남는다. 규격서 명목값으로 계산한 축 방향 여유이므로 초도품에서 소켓 입구와 프로브 몸체 간격을 확인하고, 전원을 끈 상태에서 팁을 고정한다. [Samtec 카드 삽입 치수](https://www.hkjdwchip.com/image/files/samtec-pcie06402fdth-datasheets-2643.pdf#page=1) · [JC1 제조사 도면](https://suddendocs.samtec.com/prints/pcie-xxx-02-x-d-th-2-mkt.pdf)

 Ø1.20 mm 부하 연결 홀 6개, Ø0.30 mm 접속 비아 11개를 사용한다. 프로브 랜드는 마스크가 열린 동박이며 실장품과 페이스트 개구는 없다. [공통 P1/P2 가공 치수](b1-cem-power-probe-fab.txt) · [P2 회로도](../../review/b1-cem-power-p2/P2-schematic.pdf) · [검증 기록](../../review/b1-cem-power-p2/validation.json)
