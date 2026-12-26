# 입력 전원과 계산상 운전 범위

## A3 NTC와 B1.11

**A3 NTC 슬롯 전원**은 X61의 2·24·52번을 기준으로 계산했다. 상류 3.003 V, 접점당 50 mΩ에서 카드 445.2 mA, NT8.1 복귀 여유 +47.2 mV다. 접점당 100 mΩ과 상류 100 mΩ을 함께 적용하면 −7.4 mV다. B1.11은 JP1 3.3165 V, 각 55 mΩ에서 R7 약 410.7 mA다. 실측 전까지 초도 시험은 R7 0.50 A 이하로 제한한다. [A3 NTC 슬롯 입력과 저전압 복귀](a3-ntc-slot-input.md) · [조건별 전압과 전류](../review/index.html#ntc-slot)

## 저상형 A3의 입력 여유

이하 전압 강하와 전류는 각 비교판의 계산 이력이다.

저상형 비교판의 U2는 TPS259470ARPWR이며 R13은 3.92 kΩ이다. 85°C 동박, U2 45 mΩ, U33 50 mΩ, 각 전원 접점 50 mΩ, 귀환·리플 여유 40 mV와 효율 하한 75%를 사용했다. `VIN_PROTECTED`의 네 포트를 당시 8층 기판에서 다시 계산했다. 두 메시 해상도의 전달 저항 차이는 최대 0.232 mΩ다. 0.70 A 집중 부하에서 NT8–U5 강하와 AUX 차단 여유는 각각 30.91 mV, 20.40 mV다. [비교판 면저항 추출](data/a3-low-profile-vin-sheet.json) · [전압 및 부하 모델](data/a3-low-profile-input.json) · [TI TPS25947](https://www.ti.com/lit/ds/symlink/tps25947.pdf)

| 3.003 V 입력 가정 | 슬롯 구리와 접점 | 카드 입력 전류 | NT8.1 예상 전압 | 부하 복귀 여유 |
| --- | ---: | ---: | ---: | ---: |
| X61 CN10의 2·24·52 전원 접점 | 32.72 mΩ | 0.443 A | 2.883 V | +44.38 mV |
| 5개 전원 접점 | 24.72 mΩ | 0.443 A | 2.887 V | +48.02 mV |

이 표는 슬롯을 직접 공급하는 모델이다. B1 단자부터 A3까지의 결합 손실은 아래 별도 표에 포함했다. 76.52 µF 명목 보호 입력 용량과 명목 슬루율 2.94 V/ms의 커패시터 충전 전류 추정은 225 mA다. 커패시터 +20%, 슬루 제어 커패시터 −5% 비교에서는 284 mA다. 이 값은 부하 과도 또는 합산 피크의 상한으로 쓰지 않는다. 전류 제한의 실물 문턱과 시동 파형을 JP1·TP7·R7에서 확인한다. [저상형 U2 입력 검토](a3-u2-low-profile.md#입력-복귀와-pcie)

## TPS2553 사용 이력의 입력 여유

현행 R114는 **58.3 kΩ, KOA Speer RN73R1ETTP5832B25**다. R115 10 kΩ과 U20.9의 0.400 V 기준에서 NT8의 명목 차단점은 **2.732 V**, 공차를 포함한 하강 범위는 **2.694–2.770 V**, 상승 상한은 **2.839 V**다. 감지점은 TP7에 연결된 `NT8.1`이다. R114의 초기 0.1%, 65 K에 대한 25 ppm/K, 납땜열 시험값 ±(0.05% + 0.05 Ω)를 적용했다. KOA는 납땜열 편차가 저항값에 따라 달라질 수 있다고 명시한다. 납땜열 항을 두 배로 잡으면 계산 여유는 하강 약 **+19.42 mV**, X61 부하 재기동 약 **+4.31 mV**다. [KOA RN73R 규격](https://www.koaspeer.com/pdfs/RN73R.pdf#page=2) · [TI TPS386000 문턱과 히스테리시스](https://www.ti.com/lit/ds/symlink/tps386000.pdf) · [회로도와 PCB의 계산 증빙](data/a3-buck-input-review.json)

3.003 V 공급, 접점당 50 mΩ, 별도 귀환·리플 등 40 mV, 총 효율 하한 75%, U33 50 mΩ와 U2 135 mΩ를 적용했다. 슬롯·선택 전원은 중심선 저항, `VIN_PROTECTED`는 85°C의 저장 동박과 비아 배럴을 면저항으로 계산했다. 아래 두 경우는 A3 카드 쪽 접점 수 비교다. [4개 포트 면저항 추출](data/a3-vin-sheet.json) · [계산 원자료](data/a3-routed-input.json)

| 입력 접점 | 접점·슬롯 구리 저항 | 계산 부하 전류 | NT8.1 예상 전압 | 부하 재기동 여유 |
| --- | ---: | ---: | ---: | ---: |
| X61 CN10의 2·24·52 공급 가정 | 33.173 mΩ | 0.450 A | 2.8444 V | **+5.480 mV** |
| B1 Mini 경로의 5개 공급 접점 | 25.176 mΩ | 0.449 A | 2.8481 V | **+9.228 mV** |

0.70 A 집중 부하에서 NT8–U5 최대 차이는 **31.037 mV**, 5 mV의 국부 오차와 10 µV의 감지 배선 오차를 적용한 하강 여유는 **+20.271 mV**다. 이전 57.6 kΩ에서의 면저항 결과는 **−6.30 mV**였다. 세 벅 VIN의 45° 변경 단계에서는 30.704 → 30.737 mV였고, 이후 In3의 세 굽힘을 정리하면서 30.690 mV로 바뀌었다. U31 및 주변 신호 배선 수정 후 현행 PCB에서 같은 면저항 계산을 다시 수행했다. 전압 여유가 개선된 주된 이유는 분압기 문턱 조정이다. 지정된 R114의 납땜 후 저항을 계측하고, 최저 슬롯 입력에서 TP7, U5 VIN, INPUT_OK, 션트 전류를 동시에 캡처한다. 이 측정에서 공급 하강 중 AUX dropout 이전 차단과 공급 복귀 중 재기동을 확인한다. [회로도·계측 절차](a3-b1-bring-up.md)

보호 입력의 실장 커패시터는 명목 **76.52 µF**다. `I=C×dV/dt` 비교에서 정상상태 부하가 동시에 걸릴 경우 TPS2553의 최저 제한 0.786 A에 해당하는 슬루율은 명목 4.40 V/ms, C +20%에서 3.66 V/ms다. 실제 커패시터는 벅 활성 전에 충전을 시작하며 TPS2553의 상승 시간 시험은 1 µF 조건이다. TP33, TP7, TP6과 전류를 동시 캡처해 짧은 전류 제한을 확인한다. [TI TPS2553 §6.5·§8.3](https://www.ti.com/lit/ds/symlink/tps2553.pdf)

## B1에 장착한 A3의 전원 여유

이 절은 구형 조합이다. 현행 B1.11과 NTC의 접점 전류 집중은 [지그의 전류 한계](a3-ntc-slot-input.md#지그의-전류-한계)를 참조한다.

B1에서 `JP1.2–JP1.1`의 PCB 납땜 랜드를 공급 기준으로 삼았다. B1 양전원 동박의 전원 접점 5개, R7, B1 귀환 구리, Mini 소켓 접점, A3 입력 동박과 두 전원 스위치를 계산에 넣었다. B1은 60°C의 공정 최소 동박 조건, A3는 85°C 조건을 적용했다. A3의 별도 귀환·리플 예산 40 mV도 유지했다. 접점은 TE 전기 시험의 초기 55 mΩ과 환경 시험 후 증가 20 mΩ을 산정에 사용했다. 반환 접점 하나에 55/75 mΩ을 배정한 것은 전압 강하 예산이며, 운용 전에는 모든 전원·GND 접점의 연속성을 확인한다. [결합 모델 원자료](data/b1-a3-supply.json) · [TE 108-99102 §3.5](https://datasheet.octopart.com/1759503-1-TE-Connectivity---AMP-datasheet-15006385.pdf#page=3)

| B1 조건 | JP1 | A3 C134 입력 | A3 전류 | NT8 복귀 여유 |
| --- | ---: | ---: | ---: | ---: |
| 3.35 V ±1% 하한, 전원 접점 5개, 55 mΩ | 3.3165 V | 3.230 V | 0.403 A | +331 mV |
| 같은 설정, 접점 5개를 75 mΩ로 가정 | 3.3165 V | 3.220 V | 0.404 A | +321 mV |
| 같은 설정, 전원 접점 하나 개방, 복귀 여유 최저 | 3.3165 V | 3.227 V | 0.403 A | +328 mV |
| JP1을 3.003 V로 낮춘 계산 조건 | 3.003 V | 2.911 V | 0.450 A | +4.98 mV |

C134 양단은 카드 측 슬롯 입력이고, A3 TP7은 보호 스위치 이후의 입력이다. B1 TP9는 R7 출력이며 그 뒤에 소켓까지의 동박과 접점이 있다. JP1의 nominal 설정은 **3.35 V**, 허용 범위는 **3.3165–3.3835 V**로 잡아 납땜 랜드에서 무부하와 부하 중 확인한다. **3.003 V는 카드 쪽 저전압 시험의 기준점**이다. B1에서 저전압을 재현할 때는 JP1을 낮추면서 C134 양단의 실제 전압을 기록한다. [Mini Card Rev. 1.2 §3.4.3](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=55)

접점별 전류를 따로 계산했다. 전원 접점 하나가 개방되고 나머지 접점들의 저항이 0–75 mΩ로 크게 다른 계산에서, A3의 0.70 A 입력 할당 중 최대 **0.634 A**가 한 접점에 집중됐다. 이는 JM1의 접점당 **0.50 A**보다 높다. B1 Mini의 초기 시험 한계는 R7을 흐르는 전류 **0.50 A 이하**로 잡는다. 션트는 표준값 10 mΩ이며 60°C, 초기 공차 및 납땜열 시험 편차를 적용한 비교 상한은 **10.676 mΩ**다. 정상 모델의 R7 양단은 약 **4.32 mV**이며 실제 전류 환산에는 조립 후 션트 측정값 또는 별도 전류 프로브를 사용한다. 초기 제한에서 기동이 실패하면 JP1·R7·TP7의 파형을 기록한다. [TE JM1 접점 전류](https://www.te.com/en/product-2041262-1.html) · [Vishay R7 공차와 납땜열 시험](https://www.vishay.com/docs/30122/wslp.pdf) · [초기 시험 절차](a3-b1-bring-up.md)

```powershell
$kicad = 'C:/Program Files/KiCad/9.0/bin'
New-Item -Force -ItemType Directory build | Out-Null
& "$kicad/kicad-cli.exe" sch export netlist --format kicadxml -o build/a3-routed.xml hardware/x61_accel_a3/x61_accel.kicad_sch
& "$kicad/python.exe" scripts/check_routed_card_input.py --netlist build/a3-routed.xml --sheet-receipt docs/data/a3-low-profile-vin-sheet.json --output build/a3-low-profile-input.json
& "$kicad/python.exe" scripts/check_b1_a3_supply.py --a3-netlist build/a3-routed.xml --a3-sheet-receipt docs/data/a3-low-profile-vin-sheet.json --output build/b1-a3-supply.json
```

## 기존 입력 모델과 조건

2026-09-06 채택 사양은 **U33 TPS2117DRLR, R114 YAGEO57.6kΩ, R115 Stackpole10kΩ**다. CORE 총0.30A(analog0.19A 포함), IO0.10A, AUX 부하 합계0.12A를 유지한다. R115는 명목·0402 footprint를 유지하면서 실제 품번과 납땜 후 오차를 정한 것이다. 임의 FPGA 구성의 소비전력 보증이나 전체 PCB 제조 승인을 뜻하지 않는다.

| 항목 | 채택 부품·값 |
|---|---|
| U33 | TPS2117DRLR, 기존DRL8 핀 기능·패키지 유지 |
| R114 | YAGEO RT0402BRD0757K6L,57.6kΩ0.1%25ppm,최대높이0.35mm |
| R115 | Stackpole RNCF0402TKY10K0,10kΩ0.01%5ppm,최대높이0.35mm |
| AUX regulator | R11 KOA12.9k / R12 Panasonic3.92k, 명목2.574490V |
| AUX/SERDES2.5 감시 | Stackpole10k / KOA1.98k |

## 운전·공정 조건

입력 연속할당은0.70A다. CORE가 analog0.19A를 전부 쓰면 fabric의 산술 잔여는0.11A이며, 회로가 이 값으로 정전류 제한하는 것은 아니다. FPGA 소프트웨어나 특정 연산 구성은 이 PCB 작업에 포함하지 않는다.

| 조건 | 입력 계산에 사용한 경계 |
|---|---|
| 공급전압 | 3.003V 이상 |
| 슬롯 접점 | Mini Card의 5개 접점 조건과 Wistron CN10의 3개 주 전원 접점 조건을 각각 평가한다. 공급 접점당 50 mΩ를 한 번 적용한다. |
| 효율 / 기타전력 | 75% 이상 / PWM·논리·LED·감시·분압 합계150mW 이하 |
| U33 / U2 실효RON | 50mΩ 조립 수용조건 / TPS2553 DBV 최대135mΩ |
| 별도 입력 GND·리플·기타 강하 | 40mV; 이미 계산한 접점 손실을 중복하지 않음 |
| C11↔U5 국소 GND·기타 | 별도5mV |
| 온도·공정 | 85°C,내층Cu24.9µm/외층28µm/비아벽16µm/폭×0.95 |

U33의 50 mΩ와 buck high-side 100 mΩ는 이 설계의 실측 조건이다. TI의 TPS2117 최대 RON 표에서 3.3 V·200 mA·85°C는 31 mΩ, 1.6 V·200 mA·85°C는 37 mΩ이다. 현행 X61 모델 451 mA에서는 U33 50/60/70/75 mΩ 가정에 대해 정적 복귀 여유가 각각 +11.325/+6.584/+1.825/−0.560 mV다. [TI §6.5](https://www.ti.com/lit/ds/symlink/tps2117.pdf#page=6) · [동작점 측정 방법](card-rail-drop-budget.md#페라이트-비드와-입력-스위치-열간-검증)

AUX의 기존500µA 감시 reserve는 두225µA monitor와잔여50µA다. **C17→FB1=0.080275A, C17→FB2=0.040225A, 긴 공급경로 총0.1205A**로 배정한다. R11/R12 feedback은 명목약153µA,상계160µA의 별도 C17 국소 부하여서 source총공급은0.12066A다. 이160µA를 긴 비드 경로에 다시 더하거나,150mW overhead에 포함된 분압전력을 입력전력에 두 번 더하지 않는다. 최종 GND 계산에서는 U5에 묶었던160µA를 실제R12.2로 옮긴다.

## 실제8층 e887 입력 검토

[고정8층 입력 보고서](card-input-eight-review.md)는 e8879f14…aad86의 실제 구리·공유 via barrel을 사용했다. SOURCE에서는 pad/annulus 지름길을 빼고, VIN은 실제 양의 폭 접촉을 유지한다. VIN spreading이 이상화되어 엄밀한 전체 저항 상한은 아니며 최종 배선의 새 구리·비아·기준면 검증이 남아 있다. [행렬·조건·소스SHA](data/card-input-eight-review.json)

| canonical DC 출력 상한에서 계산한 항목 | 값 |
|---|---:|
| 입력전류 | 0.450415A |
| C11 감시점 | 2.831726V |
| U3/U4/U5 VIN | 2.831589/2.832085/2.831183V |
| 입력할당 잔여 | 0.249585A |
| INPUT 정상유지 여유 | 79.318mV |
| loaded 복귀 여유, 감시wire10µV 포함 | 11.215mV |

R114의 공식 납땜열은±(0.5%+0.05Ω),R115는±0.05%다. 초기공차·65K TCR까지 합쳐 계산한 INPUT falling범위는 **2.656023–2.752408V**, rising최대 **2.820501V**다. 이 한도는 단일납땜시험의 보수적 누적이며 무조건수명보증은 아니다. 미지정generic R115에500ppm을 임의로 적용하지 않았다. 양쪽에YAGEO공식열오차를 넣는 구매가정은 loaded복귀가실패해 실제정밀도선정이필요했다. [부품별비교](data/card-input-eight-solder-comparison.json)

## X61 CN10 주 전원 접점으로 다시 계산

Wistron 06216-1은 CN10의 39·41번 3.3 V를 옵션으로 표시한다. 현행 8층 PCB에서 2·24·52만 공급하는 모델은 입력 **0.451410 A**, C11 **2.831836 V**, 복귀 여유 **11.325 mV**다. 같은 PCB의 5접점 조건은 복귀 여유 **15.569 mV**다. 부하 전력을 일정하게 두면 세 접점 조건에 공급 전압이 10.799 mV 더 내려가거나 직렬 저항이 23.826 mΩ 더해지는 지점에서 복귀 여유가 0이 된다. 실제 호스트 전원 경로와 과도 응답을 확인한다. [X61 WWAN 회로와 접점 조건](host-validation.md#x61-메인보드-회로도로-확인한-wwan-경로) · [현재 보드의 접점 모델](data/card-manual-review/x61-cn10-contact-sensitivity.json) · [저전압 복귀 민감도](data/a3-review-findings.json)

## AUX dropout과 보호 범위

TPS62825A의2.4V 입력하한만으로2.574490V 출력을 유지할 수는 없다. `VIN_min=VOUT+IOUT(R_HS+R_L)`의100%duty식을 사용한다. high-side최대RON은 보증되지 않아100mΩ를 시험조건으로 두며, L3는20°C40mΩ에85°C 구리계수를 적용했다. [TI TPS62825A §7.3.3](https://www.ti.com/lit/gpn/tps62825a)

AUX DC최대2.611432V,8mV ripple,출력0.12066A에서 필요한 U5VIN은 **2.637557V**다. 정상 headroom은193.626mV다. 최소INPUTfall에서 C11→U5의 실제행렬 기반 임의0.7A집중상계3.056mV와국소5mV,감시wire10µV를 빼면 **10.400mV**가 남는다. 급격한 고장·감시전파시간·ramp·transient는 이 DC계산으로 보증하지 않는다.

CORE/IO regulator최대는 아직 canonical초기+TCR범위이며, 모든저항의 공식solder검증을 완료했다고할수없다. 이를분리하기위해세출력이권장상한1.155/1.890/2.625V인별도입력전력상계도계산했다. 입력0.453609A/loaded복귀10.284mV이며, 이 값은 출력전압자체의 안전성을대신검증하지않는다.

입력UV/과열은 INPUT_OK를 낮춰 IO→CORE→AUX 및reset해제를억제한다. 8채널Kelvin감시와U2과전류보호는유지한다. 부하가 할당을 넘으면전압·온도·current-limit조건으로reset/호스트link소실이생길수있으나정확0.30A에서반드시차단되는구조는아니다.

## 이전6층 계산의 보관 범위

[이전 입력 solver](../scripts/calculate_card_operating_envelope.py)와 [JSON](data/card-input-operating-envelope.json)은6층2c627/07e22d의 고정망, 당시generic입력저항±0.25%조건을 보관한다. 최신출력DC값을그망에대입한0.450900A/18.177mV는역사적비교이며, 새R115의65K+공식납땜열·최종8층결과가아니다. 현재입력판정은 위actual8snapshot과최종같은구리증명에연결한다. 원래RAW/GND062모델의부하전류와이역사적6층망을섞지않는다.

## 기동·전환·역류·외부 USB

TPS2117의3.3V cold-start delay1.2ms/soft-start1.3ms, switchover15µs는 typical이다. 입력 간 전환은 break-before-make이므로 출력 dip이 생기며, 현재 출력 커패시터로 무중단 전환을 보증하지 않는다. **기본 운전은 안정된 단일 전원에서 기동**하고, 호스트/케이블 전환은 reset·전원 재인가를 허용한다. hot insertion이나 powered host 전환을 이 카드의 보장 기능으로 두지 않는다. input CT와 rail별 qualification 지연은 유지한다. [TI TPS2117 §6.6·§7.3–7.7](https://www.ti.com/lit/ds/symlink/tps2117.pdf), [기동 시간 설계](power-startup-timing.md)

MODE=slot, PR1=150k/100k의 우선순위 연결은 유지한다. 슬롯이 없으면 MODE/PR1 low에서 허가된 USB3.3V를 선택한다. 빠른 입력 붕괴 때 상대 입력2.5V 조건을 벗어나면 재기동할 수 있다. 역류 차단은 출력−입력의 유한 문턱/응답 시간을 가진다. 순간 역전류0을 약속하지 않으며, 두 입력 동시 시험에서는 backfeed와 overshoot를 기록한다. [TI TPS2117 §7.4–7.7](https://www.ti.com/lit/ds/symlink/tps2117.pdf)

USB-C는 카드를 X61에서 분리한 외부 시험에 쓴다. 기존 CC≥1.5A·configured·비절전 hardware grant를 유지하고, 허가 전에는 브리지만 동작한다. USB main 운전은 **부하 중 U33.VIN2≥3.003V**와 동일 downstream 전류·열·ripple 경계를 만족시키는 시험 조건으로 정한다. USB VBUS→U31/U32 손실·브리지100mA 할당은 main0.70A와 별도로 측정한다. 이 문서의 슬롯 접점 모델을 USB 케이블 전압 강하 모델로 전용하지 않는다.

## 검증 상태와 조립 후 시험

R11/R114의 동일 사양 조달 변경 후에도 native ERC0·421net 전체 연결·입력 및 전원 계산 수치가 동일하다. 최대높이는 R11 0.40mm/R114 0.35mm이며 PCB 속성은 최종 통합에서 갱신한다. [2026-09-06 변경 데이터](data/card-procurement-r11-r114.json)

U33/R114 초기 적용에서17장 SCH native ERC0와421net의 모든(ref,pin) 연결 동일을 확인했다. 이후 AUX7개부품 값과 승인된 C26/C27/R16의 ref 제한 갱신에서도17장 ERC0·421net 연결 불변을 재확인했다. 이 단계는 native PCB/모델/rule/project 바이트를 변경하지 않았으며, [정확한 부품 delta](data/card-aux-schematic-application.json)를 배선 후보에 통합한다. 전체 PCB 배선 완료나 조립 검증 결과와 구분한다.

조립품의 첫 시험은 전류 제한된 외부 전원과 미구성 FPGA로 rail 기동·실제 입력 전류·INPUT_OK/ALL_RAILS_OK/PROGRAM_N을 관찰한다. 이어 부하0→기본 범위, 공급 하강·복귀, USB attach/configured/suspend, 과열 trip/restart를 시험한다. mux실효RON·각 접점/GND 강하·효율·추가전력·리플·C11/U5 상대 offset·AUX dropout 경계가 위 조건을 만족하는지 기록한다. 전환/급격한 전원 차단에서는 비정상 역류·overshoot와 재기동을 확인하고 무중단 동작을 합격 기준으로 요구하지 않는다. 확인하지 않은 항목을 실측 완료로 표시하지 않는다.

```powershell
& 'C:/Program Files/KiCad/9.0/bin/python.exe' scripts/calculate_card_operating_envelope.py --output docs/data/card-input-operating-envelope.json
& 'C:/Program Files/KiCad/9.0/bin/python.exe' scripts/calculate_card_thermal.py --output docs/thermal-environment-calculation.json
```
