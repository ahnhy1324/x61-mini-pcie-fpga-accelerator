# A3 1.1 V 레일 독립 저전압 감시

U43 LTC2962가 CORE, SERDES, RX, TX 1.1 V를 각각 감시한다. 네 레일이 복귀 문턱을 넘고 RT 지연이 끝나야 U43의 오픈 드레인 출력이 `CORE_GROUP_OK`를 해제한다. 외부 1.2 V 기준전압이 서서히 떨어질 때 검출 문턱도 함께 낮아졌던 회로를 이 방식으로 교체했다. U20은 IO, 보호 입력, SERDES AUX, AUX를 담당하며 U21 자리를 U43에 재사용했다. [ADI LTC2962 전기 특성과 설정 표](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC2962-2963-2964.pdf#page=13) · [이전 기준전압 검토](card-core-monitor-placement.md)

[현행 U20·U43·감지점 검토](a3-power-monitor-review.md) · [TPS2553 시험판 원본](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip) · [TPS2553 시험판 회로도 14쪽](schematics/history/x61-accelerator-A3-TPS2553.pdf#page=14) · [원래 문턱 모델](data/card-direct-monitor.json)

## 1.1 V 감시선을 연결한 당시의 A3 8층 배선판

NT3의 FPGA 부하 감지점을 유지한 상태에서 `R104.2/R105.1 → U43.15`를 연결했다. In1의 18.380 mm와 하면의 1.328 mm 모두 0.125 mm 폭이다. 비아는 두 개이며 동쪽 접속을 위해 저속 `CFG1`, `AUX_GROUP_OK`, `JTAG_TDI`의 일부만 옮겼다. 넷리스트 418개, BOM 301행, CPL 271행은 직전판과 일치한다. [동박 확대](../review/a3-direct-monitor/serdes-1v1-final.png) · [넷·좌표·출력 해시](data/a3-routed-review.json)

In1은 저속 감시선과 같은 층의 GND를 유지한다. 구리 면적은 9.477 mm² 줄었고 In6의 감소는 0.718 mm²다. 두 층의 GND는 각각 한 영역으로 연결된다. PCIe·REFCLK·USB의 동박 160개와 검토 창 24개의 기준면 형상이 직전판과 일치한다. In4의 IO 동박은 0.280 mm² 줄었고, 0.10 A 조건의 NT1–FPGA 최대 강하는 두 판본 모두 1.338 mV다. 두 해상도의 열간 모델에서 SERDES 1.1 V의 완만한 저전압 검출 여유는 **+1.070 mV**, 이전 과도응답을 사용한 조건부 복귀 여유는 **+4.066 mV**다. TX는 각각 **+0.691/+0.692 mV**로 여유가 작아 실제 부하 스텝과 USB·PCIe 동시 동작 검증이 남는다. [동박·접지 모델](data/a3-routed-review.json)

KiCad 9.0.7에서 **ERC·DRC·회로도–PCB 불일치·미연결이 모두 0건**이다. 17개 Gerber/Drill 파일을 독립 파서로 다시 읽어 U1 구리 패드 및 마스크 381개와 드릴·슬롯 658개를 대조했다. U43.15는 후면 솔더 랜드와 관통홀 가장자리가 겹치므로 **Ø0.15 mm 드릴에 비전도성 수지 충전·평탄화·동도금 캡(Type VII)**을 지정했다. PCB 공급사는 이 지점을 포함한 169개 가공 좌표를 CAM에서 확인해야 한다. [동일 판본의 가공 명세와 견적 자료](../review/a3-routed-cam-rfq.zip) · [PCBWay Type VII](https://www.pcbway.com/pcb_prototype/PCB_Via_Covering.html)

### 배선 완료판의 부하 스텝

위 PCB에서 CORE 및 SERDES 세 분기의 동박 저항을 다시 추출하고, 현행 FB3–FB5 및 C25–C27·C77/C78 구성으로 64개 수동 모델 조건을 계산했다. 합계 최대 300 mA, 0.5/10 µs 부하 인가·해제, 상류 5/35 mΩ 및 4 mV 피크 리플을 적용했다. 저용량 조건의 상한 여유는 SERDES **+0.698 mV**, TX **+0.699 mV**다. 순간 최저값을 감시기 정적 문턱과 비교한 여유는 SERDES **+3.990 mV**, RX **+0.995 mV**, TX **+0.593 mV**다. 이 결과에는 실제 벅 루프와 펄스 필터, 패키지 인덕턴스 및 온도에 따른 비드 곡선이 포함되지 않는다. 측정 오차와 실제 부품 편차를 포함한 검증 여유가 매우 좁아 시제품 파형 확인이 필요하다. [PCB 해시·포트 행렬·64개 조건](data/a3-routed-pdn-transient.json) · [TDK MPZ1608S121ATDH5](https://product.tdk.com/en/search/emc/emc/beads/info?part_no=MPZ1608S121ATDH5)

## 보호 입력·CORE·SERDES AUX 통합판

SERDES AUX 2.5 V는 `U20.8 → R112.2/R113.1`을 연결했고, 부하 전압은 `U1.V11 → NT7 → R112.1`에서 감지한다. U20 서쪽 F.Cu에서 보호 입력의 Kelvin 분기를 5.59 mm에서 1.815 mm로 줄였다. 동쪽 In5에서 C71.1 쪽 CORE 감지 분기를 6.610 mm로 다시 그려 R112 감시 비아와 이격했다. SERDES AUX 감시선 전체는 54.806 mm이고, 새 감시 구간의 선폭은 0.125 mm다. 분압기 값, 418개 넷의 핀 연결, BOM 301행, CPL 271행이 직전판과 일치한다. [동박 확대](../review/a3-direct-monitor/serdes-aux-coexist.png) · [넷별 연결과 좌표](data/a3-vin-core-serdes-aux.json)

In4의 IO 1.8 V 구리는 29.166 mm² 줄었다. 온도와 동박 두께를 반영한 저항 모델에서 0.10 A를 FPGA 볼에 집중했을 때 NT1부터 볼까지 가장 큰 전압 강하는 **1.250 → 1.338 mV**다. PCIe·REFCLK·USB의 기존 동박 160개는 일치하며, 접점 개구를 제외한 24개 투영 경로의 중심선 공백은 0 mm다. `HOST_TX_N` 하부 기준면의 측면 검토 구역에서 0.0686 mm²가 추가로 비었다. SERDES AUX의 긴 감지선은 기동·부하 스텝과 USB 통신 중 오검출 여부를 확인해야 한다. [레이어별 면적과 두 메시의 결과](data/a3-vin-core-serdes-aux.json)

KiCad 9.0.7에서 ERC, DRC 형상 위반과 회로도–PCB 불일치는 0건이다. **`SENSE_SERDES_1V1`의 U43.15 한 곳이 미연결**이다. 독립 CAM 검사에서 Gerber 15개와 PTH/NPTH, U1 구리·마스크 각 381개, 홀·슬롯 655개를 확인했다. ZIP에 동일 PCB의 전·후면 CAD/Gerber 비교, 조립 STEP, 17장 회로도와 확대용 240 dpi PNG를 함께 넣었다. [동일 판본의 CAM·ERC·DRC·3D](../review/a3-direct-monitor/A3-VIN-CORE-SERDES-AUX-REVIEW-ONLY.zip)

## 보호 입력과 CORE를 연결한 8층 시험판

보호 입력 분압기 R114/R115를 서쪽 U20으로 옮기고, NT8은 TP7에 연결된 `VIN_PROTECTED` 비아에서 별도 감지 배선을 시작한다. NT8→R114는 전면 5.591 mm이며 기존 관통 비아를 재사용한다. R114/R115→U20.9의 분압 출력은 하면 4.356 mm다. 두 경로의 폭은 0.125 mm다. C11 대신 서쪽 접점을 쓰면 현재 부하 모델에서 **8.728 mV 높게** 읽고, 0.70 A 집중 부하를 허용한 계산에서 U5.6까지 **최대 16.932 mV** 더 떨어진다. 기존 R114를 그대로 쓰면 U5 최대부하 dropout에 대한 저전압 검출 여유가 **−3.476 mV**다. 시험판은 같은 명목 57.6 kΩ의 Vishay TNPW040257K6BEED를 적용해 납땜열 공차를 낮췄다. 하강 문턱은 **2.666970–2.741219 V**, 상승 최대는 **2.809035 V**이며, 기존 5 mV 국소 접지·기타 예산과 10 µV 감지 배선 예산을 적용한 검출 여유는 **+7.471 mV**다. 부품 조달과 입력 붕괴·기동 파형은 실물에서 확인한다. [Vishay 납땜열 시험](https://www.vishay.com/docs/28758/tnpw_e3.pdf#page=14) · [TI TPS386000 전기 특성](https://www.ti.com/lit/ds/symlink/tps386000.pdf#page=7)

CORE는 C71.1로 이어지는 기존 관통 비아 `(121.40, 104.80) mm`에서 분압기 R102까지 전용 트랙을 냈다. U1.N9의 NT2는 이 시험판에서 제거했다. CORE는 U43.14, RX는 U43.16에 연결되며 기존 비교기 문턱과 시퀀스의 논리는 같다. CORE 분압 출력은 In5 5.937 mm와 하면 2.152 mm를 모두 0.125 mm로 배선했다. 전용 픽업 비아가 In3에 연결되면 58.193 mm²의 추가 CORE 포어가 가는 감지 분기 하나에 매달렸다. 해당 비아에만 포어 금지 구역을 넣어 기존 In3 CORE 면적을 회복했다. [새 배선과 기준면](../review/a3-direct-monitor/vin-core-routing.png) · [시험판 전원·미사용 핀·픽업 상세](../review/a3-direct-monitor/A3-VIN-CORE-power-and-io-detail.pdf)

시험판 양전원과 GND를 각각 두 해상도로 계산했다. 85°C 양전원 모델에서 CORE 픽업 대비 FPGA 볼까지의 추가 최대 강하가 **2.889 mV**, 직전 U1.N9 픽업보다 낮아지는 최대치는 **0.367 mV**다. 새 분압기와 U43의 접지 편차를 적용한 느린 저전압 검출 여유는 **+3.954 mV**다. 앞선 저용량 부하 스텝의 전압을 사용한 조건부 복귀 여유는 **+3.272 mV**다. 적용한 부하, 기준점과 두 메시의 결과를 원자료에 담았다. [전원·GND 계산](data/a3-vin-core-routing-trial.json)

시험 PCB의 **ERC 0건, 형상 DRC 0건, 회로도–PCB 불일치 0건, 미연결 2건**이다. 남은 두 곳은 SERDES 1.1 V와 SERDES AUX 2.5 V다. 고속 트랙·비아 160개와 PCIe·REFCLK·USB 인접 접지면 투영 24개를 대조했다. In1/In6 GND는 각 0.753 mm², In4 IO 구리는 0.281 mm² 순감소했다. 두 새 감시선과 CORE In5 배선은 0.50 mm 접점 구간을 제외한 인접 GND 중심선 공백이 0 mm다. 독립 CAM 검사에서 Gerber 15개, PTH·NPTH 홀과 슬롯 651개, U1의 전면 구리·마스크 381개 및 이동한 분압기의 하면 동박·마스크·페이스트를 대조했다. [KiCad·ERC·DRC·넷리스트·CAM·BOM·CPL·STEP](../review/a3-direct-monitor/A3-VIN-CORE-routing-trial-REVIEW-ONLY.zip) · [좌표·문턱·출력 해시](data/a3-vin-core-routing-trial.json)

이전 SERDES AUX 경로를 그대로 겹친 시험에서 단락 3건과 이격 위반 3건이 나왔다. 서쪽 F.Cu에서 새 보호 입력 감지선과, 동쪽 In5.Cu에서 CORE 픽업과 충돌한다. 두 충돌을 모두 없앤 SERDES AUX 경로가 필요하다. [충돌 위치와 DRC 원본](../review/a3-direct-monitor/A3-VIN-CORE-routing-trial-REVIEW-ONLY.zip)

## 슬롯·CORE 전원 배선과 기구 여유

In3 `SLOT_3V3`의 키 홈 인접 0.80–1.00 mm 구간 다섯 개를 폭 1.00 mm의 수평·수직·45° 구간 세 개로 바꿨다. 수직 중심선을 X=109.50→109.34 mm로 이동해 외곽과 구리 가장자리 이격을 0.503→0.562 mm로 확보했다. 기존 중심선에 1.00 mm를 그대로 적용한 시험에서는 키 홈 이격이 0.403 mm로 내려가 0.500 mm 요구를 위반했다. 새 경로의 인접 GND 동박 및 드릴 이격은 0.219/0.319 mm다. In5 `CORE_1V1`의 0.415 mm 목을 1.00→1.10 mm로 확대했다. 이 구간의 `FT_TDI` 동박 이격은 0.147 mm다. 두 전원 경로의 모델상 DC 변화는 미미했다. [좌표·DC 모델·CAM 대조](data/a3-direct-review-recheck.json) · [배선 전후](../review/a3-direct-monitor/slot-core-width.png)

전원 배선 수정 단계의 Gerber 변경은 In3.Cu와 In5.Cu에 있다. 전면 구리·마스크·실크·외곽·드릴을 공통 좌표에 겹쳐 U1의 381개 랜드를 확인했다. 후속판은 왼쪽 체결홀의 R133과 삽입부 R22를 이동했다. KiCad 9.0.7에서 ERC, 형상 DRC, 회로도–PCB 대조 위반은 각각 0건이며 전압 감시 배선 미연결이 4건이다. 후속판의 419개 넷, PCB 관통 비아 643개, 고속 링크의 인접 접지면 투영 24개를 비교했다. 추가 Gerber 변경은 하면 동박·마스크·페이스트·실크에 있다. BOM 301행과 CPL 271행을 재생성하고 실장품 전체의 값과 위치를 대조했다. [공통 좌표 CAM 확대](../review/a3-direct-monitor/registered-cam.png) · [후속 기구 수정과 현행 해시](data/a3-mechanical-clearance.json)

## 회로와 문턱

U43의 PG1–4를 자체 REF에 묶어 네 채널에 +ADJ를 설정하고 DVCC를 GND에 연결했다. RDIS와 MR_N은 VIN_PROTECTED에 연결한다. R118의 100 kΩ 풀업과 후단 FPGA 시퀀스 연결은 승계했다. C149는 220 nF X7R, C144는 470 pF C0G ±1%다. U20 채널 2는 2.704 V 보호 입력을, 채널 3은 2.420 V SERDES AUX를 감시한다. IO와 AUX 문턱은 1.744 V와 2.420 V다. [ADI 핀 기능](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC2962-2963-2964.pdf#page=9) · [TI TPS386000](https://www.ti.com/lit/ds/symlink/tps386000.pdf)

| 감시 | Kelvin | U43 핀 | 상단 / 하단 | 하강 문턱 명목 | 계산 최저–최고 | 열간 DC 포함 조건부 복귀 여유 |
|---|---|---:|---:|---:|---:|---:|
| CORE | NT2 | 16 | 1.13 kΩ / 1 kΩ | 1.065 V | 1.05733–1.07270 V | +3.609 mV |
| SERDES | NT3 | 15 | 2.40 kΩ / 2.15 kΩ | 1.05814 V | 1.05165–1.06464 V | +4.095 mV |
| RX | NT5 | 14 | 1 kΩ + 118 Ω / 1 kΩ | 1.059 V | 1.05245–1.06556 V | +0.967 mV |
| TX | NT6 | 13 | 2.40 kΩ / 2.15 kΩ | 1.05814 V | 1.05165–1.06464 V | **+0.727 mV** |

문턱은 `VADJ × (1 + R상단/R하단) ± IMON × R상단`으로 계산했다. U43의 497.5–502.5 mV와 ±15 nA, 저항 초기 공차와 65°C 온도 변화, 저항별 납땜 편차 예산 ±0.05% 및 접점당 0.05 Ω를 적용했다. CORE의 1.13 kΩ은 YAGEO RT0402BRD071K13L이며, 1 kΩ은 Stackpole RNCF0402TKY1K00이다. RX의 직렬 저항은 Susumu RG1005P-1180-B-T5다. 네 분압기의 합계 부하는 1.1 V에서 약 1.52 mA다. [ADI 전기 특성](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC2962-2963-2964.pdf#page=3) · [YAGEO 1.13 kΩ](https://www.digikey.com/en/products/detail/yageo/RT0402BRD071K13L/1069090) · [Stackpole 1 kΩ](https://www.digikey.com/en/products/detail/stackpole-electronics-inc/RNCF0402TKY1K00/5432231) · [Susumu 118 Ω](https://www.digikey.com/en/products/detail/susumu/RG1005P-1180-B-T5/1254482)

### PCB 동박의 열간 전압차

현 배치의 동박 폴리곤과 비아를 두 해상도의 DC 유한요소 모델로 계산했다. 85°C, 내층 24.9 µm, 외층 28 µm, 비아 벽 16 µm, 동박 도전율 계수 0.95를 적용했다. Mini PCIe 접지 14개를 모델 경계로 두고 FPGA 접지 볼 85개에 0.52 A를 배분하는 최악 조건을 계산했다. 두 해상도 가운데 불리한 값을 적용했다. 양전원 동박에서 감지점 대비 FPGA 볼의 추가 강하는 CORE 최대 2.214 mV, TX 최대 0.485 mV였다. SERDES와 RX의 상한은 이 모델에서 반올림하면 0 mV다.

| 레일 | FPGA 접지와 비교기 유효 접지 사이의 최대 검출 손실 | 보정 후 느린 저전압 검출 여유 |
|---|---:|---:|
| CORE | 5.609 mV | +4.507 mV |
| SERDES | 5.598 mV | +1.054 mV |
| RX | 5.495 mV | +1.959 mV |
| TX | 5.493 mV | +0.673 mV |

느린 검출 여유는 문턱 하한에서 FPGA 최소 1.045 V와 접지·공급의 독립 최악 편차를 뺐다. 조건부 복귀 여유는 이전 저용량 부하 스텝의 탭 최저 전압에서 문턱 상한, 이번 접지 편차와 분압 부하·배선용 임시 0.5 mV를 뺐다. TX 복귀 여유는 118 Ω 직렬 저항을 사용한 이전 배치에서 −0.199 mV였고, 새 분압기와 동박에서는 +0.727 mV다. 이 계산 범위는 정적 동박과 기존 과도응답 탭 전압이다. 접점·패키지 임피던스, 고주파 리턴 및 비교기의 펄스 응답은 계측이 필요하다. [현재 계산값과 메시 해시](data/card-direct-monitor.json) · [이전 과도응답 모델](data/card-monitor-ground.json)

SERDES와 TX에는 기존 0402 위치에 2.40 kΩ / 2.15 kΩ, ±0.02%, ±5 ppm/°C를 적용했다. TX에서 ±0.05%, ±10 ppm/°C 사양을 쓰면 검출 여유가 음수로 계산된다. 2.40 kΩ은 DigiKey에서 재고 없이 릴 단위로 표시됐고, 2.15 kΩ도 공인 유통사의 소량 조달 확인이 남았다. 과전압은 [별도 전압 예산](card-power-design.md)에서 검토한다. [Susumu RG 규격](https://media.digikey.com/pdf/Data%20Sheets/Susumu%20PDFs/RG%20series.pdf#page=3) · [2.40 kΩ 주문 품번](https://www.digikey.in/en/products/detail/susumu/RG1005V-242-P-T1/1248654) · [2.15 kΩ 품번](https://www.ic-components.es/products/Susumu/RG1005V-2151-P-T1.jsp)

### 기존 0.400 V 감시기의 분압비 한계

기존 지역별 배선 구조에 TPS386000을 사용하고 분압 저항만 조정하는 방안을 계산했다. 비교기 SENSE 하강 하한은 0.396 V이며, 최악 상승 문턱은 0.404 V에 최대 히스테리시스 0.010 V를 더한 0.414 V다. 위 부하 스텝 탭 전압과 열간 동박 모델을 기준으로, 이상 분압기의 배율 `K = 1 + R상단/R하단`은 감지에 필요한 최소 레일 문턱을 0.396으로 나눈 값 이상이고, 정상 복귀에 허용되는 최고 문턱을 0.414로 나눈 값 이하여야 한다. 저항 공차와 입력 바이어스 전류를 0으로 둔 경우에도 네 채널에서 범위가 겹치지 않는다. [TI TPS386000 전기 특성](https://www.ti.com/lit/ds/symlink/tps386000.pdf#page=7) · [탭 전압과 접지 편차](data/card-direct-monitor.json)

| 레일 | 검출에 필요한 K 하한 | 복귀에 허용되는 K 상한 | K 하한 적용 시 복귀 여유 |
| --- | ---: | ---: | ---: |
| CORE | 2.658644 | 2.599773 | −24.37 mV |
| SERDES | 2.653024 | 2.581491 | −29.61 mV |
| RX | 2.652765 | 2.576154 | −31.72 mV |
| TX | 2.653986 | 2.573357 | −33.38 mV |

RX는 현재 A3의 1.1 V 감시 목표로 계산했다. Lattice의 VCCHRX 동작 하한은 0.30 V이며 수신 파형 및 종단 조건과 함께 적용한다. 계산은 지역별 재배치 설계의 접지·과도응답 검증을 대신하지 않는다. LTC2962 계열은 DC 히스테리시스 없이 펄스 필터를 사용하므로 기존 TPS386000과 복귀 문턱 계산이 다르다. [Lattice 표 3.2](https://www.latticesemi.com/api/document/download?id=50461#page=51) · [ADI 비교기 동작](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC2962-2963-2964.pdf#page=16)

C144의 명목 리셋 복귀 지연은 5.64 ms다. 데이터시트의 1.5 nF 조건 상한 24 ms를 선형 환산한 7.61 ms는 추정치이며 470 pF에서의 보증 상한이 아니다. RST의 짧고 얕은 저전압 펄스 반응도 확인한다. X61의 실제 슬롯에서 전원 상승, REFCLK, PERST_N, PROGRAM_N, INIT_N, DONE을 같은 시간축으로 계측해야 PCIe 부팅 예산을 검증할 수 있다. [ADI RT 특성](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC2962-2963-2964.pdf#page=16) · [PCIe 시간 관계](power-startup-timing.md)

### U20 보호 입력 지연

Sheet 16의 설명에서 감시기 참조를 U21에서 U43으로 고쳤으며, U20 CT2의 실제 병렬 부품과 U8 CT의 C152를 명시했다. 수정 전후의 419개 넷에서 핀과 핀 유형을 모두 대조했다. [수정한 Sheet 16](../review/a3-direct-monitor/Sheet16-power-sequence.pdf)

C147(5.6 nF)과 C166(6.8 nF)을 U20.4와 접지 사이에 병렬로 연결했다. 두 부품은 0402 C0G ±2%이며 합계 명목 값은 12.4 nF다. C140·C143·C146은 1 nF C0G ±5%를 유지하고 0201을 사용했다. U20 주변에 네 타이밍 채널과 기존 접지 비아가 모인다. 참조번호는 KiCad의 B.Fab을 켜거나 실장 좌표에서 확인할 수 있다. [5.6 nF](https://www.digikey.com/en/products/detail/murata-electronics/GRM1555C1H562GE01D/16033494) · [6.8 nF](https://www.digikey.com/en/products/detail/murata-electronics/GRM1555C1H682GE01D/16033407) · [1 nF](https://www.digikey.com/en/products/detail/murata-electronics/GRM0335C1H102JE01D/16033845)

`C × VTH / ICT`에 TI의 CT2 한계와 ±2% 부품 공차 및 60 K 온도 변화를 적용하면 보호 입력의 지연은 **39.214–70.037 ms**다. TMP302 준비 시간의 35 ms 설계 기준보다 하한이 4.214 ms 길다. 넷리스트에서 U22가 `CORE_GROUP_OK` 뒤에 AUX를 켜고, U20의 두 AUX 감시 출력은 `AUX_GROUP_OK`에 묶인 것을 확인했다. 보호 입력 70.037 ms, IO 5.577 ms, U43 7.610 ms 추정, 병렬 AUX 감시 중 늦은 쪽 5.814 ms, U8 1.750 ms를 합하면 **90.788 ms**다. 레일 상승, FPGA 구성 및 링크 진입 시간은 별도다. 100 ms 목표의 실물 확인이 필요하다. [TI TPS386000 CT 특성](https://www.ti.com/lit/ds/symlink/tps386000.pdf) · [열 차단과 기동 시간 근거](power-startup-timing.md)

## 배치와 제조 출력

8층 검토 PCB에 3 × 3 mm U43을 배치했다. 주변 랜드는 ADI UD 도면의 0.70 × 0.25 mm, 0.50 mm 피치이고 중앙 랜드는 1.45 × 1.45 mm다. 3D 검토에는 같은 몸체 외형의 KiCad 모델을 사용했다. 그 모델의 중앙 패드 치수는 1.70 mm이며 솔더 랜드는 PCB 도면 치수를 따른다. U43 전원과 설정 핀, U20 입력 리셋 연결 일부에는 0.125/0.150 mm 수동 배선을 넣었다. [ADI UD 도면](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC2962-2963-2964.pdf#page=18)

U43의 중앙 패드와 GND·DVCC 핀을 기존 접지 비아에 연결했다. TX의 높은 임피던스 노드는 R110.2, R111.1, U43.13을 잇는 하면 0.125 mm 선분 다섯 개다. R165와 이 부품으로 이어지던 In2 구간 및 관통 비아 두 개를 제거했다. NT6에서 R110.1로 이어지는 Kelvin 경로는 같은 좌표를 사용한다.

CORE와 SERDES는 R162·R163을 제거하고 R102–R103, R104–R105의 중간점을 각각 하면 0.125 mm로 연결했다. NT2·NT3에서 분압기 상단으로 가는 기존 Kelvin 경로와 하단의 접지 위치를 유지했다. 이 변경으로 앞뒷면을 잇던 미연결 네 곳이 줄었다.

U20 타이밍과 접지에 새로 그린 19개 선분은 모두 0.125 mm다. U43 전원·접지에는 0.150 mm 구간을 사용했다. KiCad의 기판 두께 필드는 1.018799 mm이며 적층 표에서 동박과 유전체의 합은 1.0188 mm다. 양면 솔더마스크를 합한 모델은 1.0492 mm다. [적층 및 도금 후 접점 두께 요구](card-eight-layer-stack.md)

### 입력 감지선과 고속 리턴 경로

NT8을 C11 쪽 1번 패드 중심 `(116.495, 80.225) mm`에 고정한 채 −45°에서 +45°로 돌렸다. 2번 패드는 약 0.707 mm 북쪽으로 이동했고, 기존 감지선의 첫 두 구간을 폭 0.125 mm의 45°와 수평 구간으로 이었다. 새 전면 동박에서 `KELVIN_VIN_PROTECTED`와 U3의 `SW_U3` 간 최소 가장자리 이격은 **0.197 → 0.509 mm**다. 보호 입력 픽업과 스위칭 루프의 거리를 늘린 수치이며, 실제 감시 입력의 리플은 벤치에서 관측해야 한다. [전후 동박 확대](../review/a3-direct-monitor/input-kelvin-clearance.png) · [TI TPS62825A PCB 배치 지침](https://www.ti.com/lit/ds/symlink/tps62825a.pdf#page=22)

KiCad에서 영역을 다시 채우고, F.Cu와 B.Cu의 PCIe 데이터 12개, REFCLK 6개, USB 6개 넷·층 조합을 각각 인접 In1/In6 GND에 투영했다. 신호 비아 중심 반경 0.55 mm와 Mini Card 접점 진입부 `Y ≥ 118.05 mm`를 제외한 중심선 공백은 모두 0 mm이며, 진입부를 포함한 수치도 JSON에 보관했다. 트랙·비아 160개 항목의 좌표·층·폭·드릴을 대조했다. In1/In6의 양의 접지 동박을 이전판과 비교한 대칭 차집합 면적은 두 층 모두 0 mm²였다. 제조사 적층과 비아 전환부 임피던스, 실물 파형 확인은 제작 검토 항목이다. [중심선·접지면 좌표 검사](data/card-direct-monitor.json) · [TI 고속 인터페이스 배치 지침 §2.4](https://www.ti.com/lit/an/spraar7j/spraar7j.pdf#page=6)

### In5 보호 입력 전원선

`VIN_PROTECTED`의 `(107.65, 91.35) → (107.65, 92.95) mm` 사이에서 0.50 → 0.35 → 0.60 mm로 바뀌던 선폭을 **0.50 mm**로 통일했다. 접지 비아 옆 본선을 0.08 mm 옮기고 45°로 이었다. `USB_BRIDGE_5V` 비아까지 가장 가까운 동박 간격 **0.140 mm**와 드릴 가장자리 간격 **0.240 mm**는 이전판과 같다. 0.15 mm를 옮긴 시험본의 `USB_CC_HIGH_N` 간격은 0.108 mm였으며 KiCad에서 이격 위반이 나왔다. [전원선 전후 확대](../review/a3-direct-monitor/input-feed-width.png)

85°C, 내층 최소 동박 24.9 µm, 비아 벽 16 µm의 저항 모델로 다시 계산했다. 동일 부하에서 U2.6에서 C11.1까지의 양전원 동박 강하는 **20.307 → 20.139 mV**, X61 슬롯 입력 조건의 C11 복귀 여유는 **+15.867 → +16.042 mV**다. 보호 입력의 전압은 실제 감시 IC까지 배선한 뒤 검증한다. [기판 해시·이격 좌표·전원 계산](data/card-direct-monitor.json)

### In3 보호 입력 비아 양쪽 선폭

비아 `(106.90, 94.35) mm` 양쪽의 0.30–1.00 mm 트랙 일곱 개를 수평과 45°의 **0.45 mm 네 구간**으로 바꿨다. 새 트랙에서 인접 접지 비아의 동박과 드릴 가장자리까지 각각 0.159 mm와 0.258 mm이며, In3 CORE 전원면까지는 0.151 mm다. 이전판과 같은 전류 조건에서 C11.1의 양전원 동박 강하는 20.139 mV다. PCIe·REFCLK·USB의 160개 배선과 비아, In1/In6 양의 GND 구리, 24개 고속 신호의 인접 접지면 투영 결과를 대조했다. [In3 비아 전후 확대](../review/a3-direct-monitor/in3-input-feed.png) · [선폭·이격·전기 검증](data/card-direct-monitor.json)

### RX 1.1 V 감지 분기

U43.14, R164.2, R109.1을 잇는 하면 감지선이 한 구간에서 0.480 mm 겹쳤다. 분기를 `(122.45, 99.60) mm` 한 점에 모으고 0.125 mm 폭을 유지했다. 실제 중심선 합계는 6.989 → 6.823 mm로 줄었다. `KELVIN_TX_1V1`까지 최소 동박 이격은 0.135 → 0.138 mm, 드릴 가장자리 이격은 0.278 mm다. 세 패드의 연결과 양쪽 접지면 동박을 대조했다. [분기 전후 확대](../review/a3-direct-monitor/rx-sense-junction.png) · [좌표와 검증 결과](data/card-direct-monitor.json)

KiCad 9.0.7 검사에서 ERC, DRC 형상 오류·경고, 회로도–PCB 불일치가 각 0건이다. **미연결은 4건**이다. U43.16–CORE, U43.15–SERDES 1.1 V, U20.9–보호 입력, U20.8–SERDES AUX가 남았다. 각 네트의 분압기는 서로 연결되어 있으며 감시기까지의 경로가 남아 있다. 새 회로에 대한 제조 출도에는 이 배선과 전압 검증이 필요하다.

U43의 RX를 14번에서 16번으로 옮기는 PCB 시험에서 RX를 연결하고 CORE와 SERDES의 랜드 바깥에 비아 후보를 확보했다. CORE 분압기 쪽에는 연결 가능한 비아 후보가 없었고, SERDES 양쪽 후보를 0.125 mm 신호선과 기존 홀 이격으로 연결할 층내 경로도 찾지 못했다. 시험에서 U20 근처로 옮긴 보호 입력과 SERDES AUX 분압기는 검출 입력 구간이 짧아졌지만, 두 분압기의 Kelvin 픽업 인입을 완성하지 못했다. 현행판은 기존 핀 할당과 분압기 배치를 사용한다.

Gerbonara로 새 Gerber 15개와 PTH/NPTH 드릴을 읽었다. 8층 동박, 외곽, 홀·슬롯 649개와 전면 U1 381개·후면 U43 17개의 동박 및 마스크 중심을 대조했다. 검토 BOM 301행과 실장 좌표 271행에서 감시 회로 관련 17개 참조번호의 값이 일치한다. 같은 KiCad 기판에서 생성한 조립 STEP은 ZIP의 `Evidence/3D`에 있다. [전면 Gerber와 CAD 비교](../review/a3-direct-monitor/top-gerber-vs-cad.png) · [하면 Gerber와 CAD 비교](../review/a3-direct-monitor/bottom-gerber-vs-cad.png) · [전면 3D](../review/a3-direct-monitor/assembly-top.png) · [하면 3D](../review/a3-direct-monitor/assembly-bottom.png)

### SERDES 1.1 V 연결 시험

시험 회로도에서 U43.14를 SERDES, U43.15를 CORE, U43.16을 RX에 할당했다. R104.2·R105.1에서 U43.14까지 0.125 mm 폭을 사용했으며, In4에서 21.15 mm, In5에서 24.69 mm를 지나고 새 관통 비아 세 개를 사용했다. KiCad와 넷리스트에서 SERDES 세 접점의 연결을 확인했다. ERC·DRC 형상 위반·회로도 대조는 각 0건이며 시험본의 미연결은 CORE 1.1 V, SERDES 2.5 V, 보호 입력의 세 곳이다. [시험본 Sheet 15](../review/a3-direct-monitor/Sheet15-serdes-routing-trial.pdf) · [KiCad와 검사 원본](../review/a3-direct-monitor/A3-SERDES-routing-trial-REVIEW-ONLY.zip)

이 경로의 채택을 보류했다. 재채움 후 In4의 IO_1V8 동박은 592.879 → 573.911 mm²로 줄었다. 85°C·100 mA 정적 모델에서 C8.1 대비 가장 먼 FPGA IO 볼의 최대 강하는 5.372 → 5.404 mV였다. In5 감시선의 인접 접지면 중심선 공백은 비아 진입부를 제외하고 2.526 mm이며, 기존 TX 감시선에도 0.157 mm의 공백이 새로 생겼다. PCIe·REFCLK·USB의 160개 배선 및 비아 형상은 일치했다. 24개 넷·층 조합에서 접지 투영 중심선 공백 증가는 0 mm이고, HOST_TX_N의 인접 접지 검토 창에서 공백 면적은 0.078 mm² 늘었다. 다음 배치 검토에서는 U43 근처에 분압 중간점을 확보해 IO 전원면을 가로지르는 길이를 줄인다. [경로와 손실 동박 확대](../review/a3-direct-monitor/serdes-routing-trial.png) · [전원면·접지·독립 CAM 검사](data/card-serdes-routing-trial.json)

SERDES 2.5 V 분압기 자리를 임시로 비우고 U43.13 가까이 R104·R105를 배치한 기하 검토에서 0.125 mm 감지선의 예상 길이는 2.136 mm였다. 이 배치에는 TX 입력 재할당과 SERDES 2.5 V 재배치가 필요하다. 서쪽 기존 Kelvin 비아에서 동쪽으로 가는 별도 신호층 통로는 검사 범위에서 찾지 못했다. 감시 IC를 서쪽에 추가하는 방안은 C94·C97·C98 등 USB 전원 부품과 비아 간섭이 있었다. 단일 채널 TPS3899DL01DSER도 검토했다. 조정형의 하강 문턱 공차 ±2.5%와 최대 히스테리시스 8%를 적용했다. 실제 하강 문턱 하한을 1.045 V로 맞추면, 분압기와 PCB 오차를 빼도 최악 복귀 문턱은 `1.045 × 1.025 × 1.08 / 0.975 ≈ 1.1865 V`로 현행 SERDES 전원 상한 1.155 V를 넘는다. [TI TPS3899 §5.5](https://www.ti.com/lit/ds/symlink/tps3899.pdf#page=7) · [Lattice ECP5/ECP5-5G 전원 동작 범위](https://www.latticesemi.com/api/document/download?id=50461#page=51)

### 동·서 감시기 분할 검토

LTC2964의 채널별 오픈 드레인 출력으로 서쪽 IO·CORE·SERDES·AUX, 동쪽 RX·TX·SERDES AUX·보호 입력을 각각 읽는 구성을 검토했다. 채널별 출력의 복귀에는 조정 지연이 없고, 공통 `RST`는 네 입력이 모두 유효해야 해제된다. 동쪽 보호 입력 채널의 허가가 있어야 IO와 CORE가 켜지고 그 뒤에 RX·TX·SERDES AUX가 살아난다. 따라서 보호 입력 허가에 동쪽 감시기의 공통 `RST`를 연결하면 기동이 멈춘다. 채널별 출력을 사용할 경우 기존의 입력 안정 지연과 전원 인가 중 출력 유효 조건을 별도로 구현해야 한다. [ADI LTC2964 동작과 전원 인가](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC2962-2963-2964.pdf#page=11)

ADI UDC 도면의 3 × 4 mm 패드 형상으로 서쪽 U20 주변 13,954개, 동쪽 U43 주변 15,042개 좌표·방향 조합을 검사했다. 기존 비아와 관련 없는 동박까지 그대로 두는 자리는 찾지 못했다. 동쪽 `(123.6, 97.5) mm` 후보는 기존 부품 코트야드와 드릴에서 이격되며 `CORE_GROUP_OK`, `VIN_PROTECTED`, GND의 하면 트랙 재배치가 필요하다. 서쪽에서 부품 코트야드 간섭이 없는 가까운 후보는 `USB_MAIN_FAULT_N` 관통 비아에도 걸린다. PCB 배치와 시퀀스가 함께 검증되기 전까지 두 후보는 현행 패키지에 적용하지 않는다. [ADI UDC 권장 랜드](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC2962-2963-2964.pdf#page=19)

감시선을 줄이기 위해 기존 픽업을 서쪽 전원 접점으로 바꾸는 경우도 계산했다. 85°C 양전원 동박 모델에서 C148.1·TP7.1은 기존 C11.1보다 약 9.00 mV, U20.1은 8.74 mV 높게 읽는다. SERDES AUX에서는 40 mA를 FPGA V11 한 볼에 인가할 때 FB2.2가 기존 NT7.1보다 3.119 mV 높다. 이 접점으로 옮기면 해당 조건에서 실제 부하 전압이 더 내려가야 같은 문턱을 통과하므로, 기존 Kelvin 픽업을 사용한다. [열간 동박 모델과 접점별 수치](data/card-direct-monitor.json)

### C11 보호 입력의 단일 채널 감시 시험

U44 TPS3897ADRYT를 사용하는 별도 회로도에서 NT8 및 C11 측 Kelvin 픽업을 유지했다. U44의 오픈 드레인 출력을 U42 온도 센서와 같은 `INPUT_OK`에 연결했다. U20 채널 2 입력을 접지했으며 CT2와 RESET2_N은 NC 처리했다. 17장 ERC 위반은 0건이다. 기존 다섯 넷의 핀 변경과 U20의 두 NC를 XML로 대조했다. [시험 회로도 Sheet 14–16](../review/a3-direct-monitor/A3-local-vin-sheets.pdf) · [KiCad 회로도·넷리스트·ERC·BOM](../review/a3-direct-monitor/A3-local-vin-schematic-trial.zip)

R114/R115는 45.3 kΩ/10 kΩ이다. 0.495–0.505 V 기준, ±15 nA와 저항 공차·온도·납땜 예산을 적용하면 상승 문턱은 **2.718–2.813 V**, 명목 2.765 V다. 5 mV 히스테리시스를 적용한 명목 하강 문턱은 2.737 V다. TI는 히스테리시스 최대치를 제시하지 않아 실제 하강 한계와 과도응답 여유를 계측해야 한다. C147+C166 합계 11.2 nF, CT 충전 전류 260–360 nA, CT 문턱 1.180–1.299 V에서 RC 지연은 35.911–57.177 ms다. 이 RC를 순차 단계에 대입한 지연 소계는 77.927 ms다. 여기에는 전원 상승·IC 전파 지연·FPGA 구성이 빠져 있다. [TI TPS3897 전기 특성과 타이밍](https://www.ti.com/lit/ds/symlink/tps3897.pdf#page=6)

동쪽 분압기 주변에서 50 µm 간격으로 49,490개 위치·방향을 확인했다. 현 부품·비아·동박을 그대로 두고 실장과 배선을 완료할 자리는 확인되지 않았다. `(122.70, 104.70) mm`의 후보는 C135 전원 바이패스 이동과 배선 재검증이 필요하다. 현행 PCB의 보호 입력 감시선은 미연결 상태다.

### SERDES AUX 2.5 V 연결 시험

U20.8과 R112.2/R113.1을 최신 8층 PCB에서 연결했다. U20 아래 `(105.05, 98.31) mm`에 관통 비아를 넣기 위해 In3의 `ALL_RAILS_OK`, In4의 `USB_EECS`와 `DONE_BUF`를 옮겼다. In4 AUX 전원선의 짧은 구간은 0.50 mm 폭으로 유지하면서 0.16 mm 이동했다. 새 감시선은 전 구간 0.125 mm이며 0.35/0.15 mm 관통 비아 네 개를 사용한다. R112/R113의 값과 NT7 Kelvin 픽업을 유지했다. [배선층 확대](../review/a3-direct-monitor/serdes-aux-routing-trial.png) · [시험 KiCad·Gerber·Drill·BOM/CPL·STEP](../review/a3-direct-monitor/A3-SERDES-AUX-routing-trial-REVIEW-ONLY.zip)

KiCad에서 ERC, 형상 DRC, 회로도–PCB 불일치는 각각 0건이다. 시험판의 미연결 세 곳은 CORE 1.1 V, SERDES 1.1 V, 보호 입력이다. 수정한 네 기존 넷과 SERDES AUX 감시선의 패드 연결을 별도로 확인했다. 419개 넷의 이름과 핀, 기존 160개 PCIe·REFCLK·USB 트랙·비아가 일치한다. 독립 CAM 검사에서 Gerber 15개, PTH/NPTH, 드릴·슬롯 653개를 읽었다. [배선 좌표·넷별 검사·CAM 해시](data/card-serdes-aux-routing-trial.json)

경로 전체 길이는 **54.81 mm**다. In5에서 우회 경로를 적용해 인접 GND 중심선 공백을 **2.370→0.648 mm**로 줄였다. In4의 In6 접지면 투영 공백은 0.673 mm다. 관통 비아 네 개로 In1과 In6 GND 구리가 각 1.621 mm² 줄었다. 고속선 24개 넷·층 조합에서 중심선 공백 증가는 0 mm이며, 하면 `HOST_TX_N` 비교 창의 공백은 0.069 mm² 늘었다.

In4의 IO 전원 구리는 **592.879→563.713 mm²**로 줄었다. 85°C·100 mA 저항 모델에서 C8.1 대비 FPGA IO 볼의 최대 강하는 **5.372→5.404 mV**로 변했다. 두 In5 경로의 IO 구리·트랙·비아 형상이 같음을 확인하고 이 계산을 적용했다. In4에서 새 감시선과 `DONE`·`USB_EEDO`의 최소 동박 이격은 약 0.1465 mm이며, 동박 간격 0.30 mm 이내의 감시선 중심선 길이는 각각 6.57/3.41 mm다. 현재 제작 검토판에는 이 경로 채택을 보류한다. 남은 과제는 짧은 감시 경로와 In4 IO 구리의 손실을 함께 줄이는 배치다. [접지·전원면·인접 넷 수치](data/card-serdes-aux-routing-trial.json)
