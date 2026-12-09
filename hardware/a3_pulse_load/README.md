# A3 1.1 V 부하 스텝 보드 L1

개방된 작업대의 A3에서 1.1 V 레일 과도응답을 측정하는 18.00 × 12.05 mm 2층 보드다. 외부 펄스 발생기로 AO3400A를 켜면 **DUT+ → R1 → Q1 → R2 → DUT GND**에 전류가 흐른다. 전압은 A3 커패시터 양단에서, 부가 전류는 L1의 1 Ω 션트 R2에서 읽는다. 시험 보드와 배선을 장착한 상태에서는 X61에 넣지 않는다. [TI 부하 스텝과 짧은 연결](https://www.ti.com/document-viewer/lit/html/SSZTAL4) · [AO3400A 핀과 전기 사양](https://www.aosmd.com/sites/default/files/res/datasheets/AO3400A.pdf)

## 부하와 배선

- L1 **TP1 + / TP2 G**는 A3 커패시터의 1번 전원 / 2번 GND에 연결한다. 전원을 끈 상태에서 극성을 확인하고 기존 커패시터를 실장한 채로 둔다. 처음에는 자유 리드 길이 각각 5 mm 이하를 목표로 하고, 두 선을 나란히 고정해 패드에 힘이 걸리지 않게 한다. L1 TP1에 별도 전압원을 병렬로 연결하면 카드로 역급전할 수 있다.
- **TP3 PULSE**를 펄스 발생기에 연결하고 **TP6 G**를 발생기 기준으로 사용한다. 보드에 걸리는 파형을 실제로 측정하여 0–3.3 V, LOW 초기 상태, 음전압·과도 오버슈트 없음을 확인한다. 발생기의 50 Ω 부하 설정과 실제 개방 전압을 대조한다. TP6는 TP2와 기판에서 연결된다.
- **TP4 I+ / TP5 I−**는 R2 양쪽 랜드로 따로 배선된 감지점이다. 절연 차동 프로브를 쓴다. 예를 들어 실측 R2가 1.000 Ω이면 26.0 mV는 26.0 mA다. 접지형 발생기와 프로브를 여러 곳에 연결하면 A3의 로컬 귀환이 외부로 연결될 수 있으므로, 공통 기준 한 점을 잡고 나머지 채널은 절연한다. A3 쪽 전압도 해당 커패시터의 로컬 GND 기준으로 잰다.

| 레일 | A3 부하 연결 | A3 전압 측정 | L1 R1 값과 주문 품번 | L1 단독 상한 |
| --- | --- | --- | --- | ---: |
| RX | C26 하면 | C79 하면 | **42.2 Ω** 기본 RC1206FR-0742R2L | 27.01 mA |
| TX | C27 하면 | C80(T10)과 C161(T7) 하면 | 20.0 Ω RC1206FR-0720RL | 55.56 mA |
| SERDES | C25 하면 | C81 하면 | 11.3 Ω RC1206FR-0711R3L | 94.85 mA |
| CORE 단독 | C12 상면 | C12 상면과 C71 하면 | 4.02 Ω RC1206FR-074R02L | 232.40 mA |

단독 상한은 1.155 V에서 R1·R2가 각각 초기 공차 −1%이고 Q1과 리드의 저항을 0으로 둔 계산이다. 저항 TCR, 펄스 게이트 결합과 동적 전류는 실측에 포함한다. RX·TX·SERDES·CORE 그룹의 시험 상한은 각각 **30 / 60 / 100 / 300 mA**이며, **300 mA는 CORE 및 세 아날로그 분기의 합계**다. 위 값에 A3 자체 전류와 다른 부하 보드의 전류를 더한다. 가장 낮은 4.02 Ω을 쓰면 R1 최악 전력은 약 0.215 W이므로 해당 저항의 주위 온도는 정격 감산점인 70°C 미만에서 유지한다. 기본 주문 BOM은 42.2 Ω으로 고정되어 있다. [Yageo 저항 사양](https://www.mouser.com/datasheet/2/447/yageodocoutput-523238.pdf) · [42.2 Ω](https://www.digikey.com/en/products/detail/yageo/RC1206FR-0742R2L/728906) · [20.0 Ω](https://www.digikey.com/en/products/detail/yageo/RC1206FR-0720RL/731618) · [11.3 Ω](https://www.digikey.com/en/products/detail/yageo/RC1206FR-0711R3L/731448) · [4.02 Ω](https://www.digikey.com/en/products/detail/yageo/RC1206FR-074R02L/728862)

## 전류 파형과 판정

1. **L1 자체의 초도 확인.** A3를 연결하기 전에 절연된 1.1 V 소스에서 기본 부하를 검증한다. 전류 제한을 각 시험의 허용 범위 이내로 두고, 무전원 저항 및 Q1 방향을 검사한다. 션트는 전원 차단 상태에서 4선으로 교정하고, LOW 누설과 HIGH 스텝의 전류·펄스 폭·오버슈트를 기록한다. 발생기는 낮은 반복률과 듀티에서 시작한다.
2. **A3 기본판과 60 Ω판을 같은 조건에서 비교.** 한 채널씩 낮은 전류부터 시작한다. 두 보드를 동시에 쓰려면 발생기의 두 채널을 동기화하고, 부가 전류 양쪽과 A3 대기전류를 포함한 한도를 확인한다. 0.5 µs 및 10 µs 조건은 션트로 관측한 전류 전이로 기록한다. 시작 시각, 10–90% 시간, 전류 오버슈트, 부하 폭과 샘플링을 저장한다. 수동 저항 부하의 전류는 DUT 레일을 따라 변하므로 모델의 독립 전류원 조건과 차이가 난다. TX 부하점 C27은 공통 분기점이다. A3 내부의 T7/T10 전류 배분은 관측 근거가 있을 때만 기록한다.
3. **전압과 보호를 같이 봄.** C79 최저점과 TP37, C80/C161 최고점, C81의 2.2 MHz와 고조파를 같은 설정의 기본판과 비교한다. A3 프로젝트 목표인 1.045–1.155 V와 리셋·PG 상태는 계측 불확도를 포함해 판단한다. PCB 입력과 정상·열 안정 온도, 실물 C25 상태 및 리드 길이를 기록한다. 10 nH의 부가 인덕턴스도 0.3 A/0.5 µs에서 약 6 mV를 만든다. 프로브의 LOW 구간 영점과 단자 쇼트 노이즈를 기록하고, A3 레일은 A3 패드에서 읽는다. [Lattice 표 3.2](https://www.latticesemi.com/api/document/download?id=50461#page=51) · [A3 전체 브링업](../../docs/a3-b1-bring-up.md#11-v-부하-스텝-판정)

## 제조와 근거

2층 FR-4, 명목 1.00 mm, 양면 35 µm 구리, ENIG, Ø0.30 mm PTH 5개, 상면 SMT 5개다. Ø1.00 mm 상면 TP 6개는 납땜 리드 또는 프로브용이다. 양의 부하와 션트의 전류 경로는 0.60–0.65 mm, 션트 감지와 게이트 신호는 0.25 mm다. 공통 귀환은 하면 포어로 연결한다. 드릴·동박·마스크·페이스트와 조립 STEP을 재확인했다. 저항과 MOSFET의 STEP는 KiCad 표준 패키지 모델이다. 생산 업체의 공정 확인과 실물 계측 기록은 남아 있다.

- [KiCad](a3_pulse_load.kicad_pro) · [회로도 PDF](../../review/a3-pulse-load/L1-schematic.pdf) · [상면 거버](../../review/a3-pulse-load/L1-top-gerber.png) · [하면 거버](../../review/a3-pulse-load/L1-bottom-gerber.png)
- [KiCad·Gerber·드릴·STEP·BOM/CPL·검증 ZIP](../../review/a3-pulse-load/A3-L1-PULSE-LOAD-ENGINEERING.zip) · [제조 검사와 A3 실제 패드 좌표](../../review/a3-pulse-load/validation.json)

KiCad 9에서 네이티브 출력은 [내보내기 스크립트](../../scripts/export_a3_pulse_load.ps1)로 재생성한다. [패키징 스크립트](../../scripts/package_a3_pulse_load.py)는 KiCad Python에서 실행하고, `--step-python`에는 Open CASCADE Python 환경을 지정한다. 저장소의 CAM·STEP 검증은 기존 Gerbonara·resvg 및 OCP 도구 경로를 사용한다.
