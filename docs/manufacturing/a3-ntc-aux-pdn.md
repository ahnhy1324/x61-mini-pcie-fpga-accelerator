# A3 NTC 2.5 V 전원과 C24 배치 검토

**발주 보류 · 2026-12-27.** 기존 견적판의 C24 전원 패드는 V10에서 33.05 mm 떨어져 있다. 별도 시험판은 같은 8층을 사용하고 기존 V10 충전 비아 위에 C24를 놓았다. 2.2 MHz에서 V11이 보는 계산 임피던스가 줄지만, 높은 U5 출력과 부하 해제가 겹치면 두 판 모두 상한을 초과할 수 있다. B1.11 첫 시험의 R7 총전류 한도는 오차를 포함해 500 mA다. 아직 실측 파형은 없다.

[검토 화면](../../review/index.html#ntc-aux) · [기존 견적 자료](../../review/a3-ntc-push-pull/A3-NTC-FIRST-ARTICLE-RFQ.zip) · [기본 실장 C24 시험판 일괄 다운로드](../../review/a3-ntc-push-pull/A3-NTC-C24-ENGINEERING.zip)

## 무엇을 옮겼나

[표 3.1의 ECP5 전원 권고](https://www.latticesemi.com/api/document/download?id=50482#page=10)에 따라 VCCAUX와 VCCAUXA를 별도 120 Ω @ 100 MHz 비드로 분리하고 각각 벌크와 핀별 100 nF를 유지했다. 표의 10 µF는 설계 출발값이다. 시험판의 C24는 이미 C77에 쓰는 22 µF X5R을 선택했다. 2.6 V에서의 유효 용량은 명목값보다 작다. 동일 부품의 25°C, 0.5 Vrms 자료에서 2.6145 V일 때 7.29 µF, 10 mVrms에서는 7.01 µF다. 고온과 노화까지 포함한 보장값은 없다. [Murata 부품표](https://static6.arrow.com/aropdfconversion/4c0f276007c1992926909eb9afdade403a8740fb/grm155r60j226me11.pdf#page=2) · [SimSurfing](https://ds.murata.com/simsurfing/mlcc.html?lcid=en-us) · [TDK 100 nF](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C0603X7S1A104K030BC)

| 항목 | 기존 NTC 견적판 | NTC-C24-EVAL 기본 실장 |
|---|---|---|
| Sheet 5 C24 | GRM188Z71A106KA73D, 0603 | GRM155R60J226ME11D, 0402 |
| Sheet 6 C82·C83 | GRM155R71A104KA01D, 0402 | C0603X7S1A104K030BC, 0201 |
| C24.1–V10 / V11 직선거리 | 33.05 / 33.23 mm | 0 / 0.80 mm. 기판 반대쪽 |
| C24.1–V10 / V11 양극 동박 | 138.89 / 141.45 mΩ | 1.96 / 4.52 mΩ |
| C82.1–V10 / C83.1–V11 양극 동박 | 1.96 / 7.36 mΩ | 4.46 / 9.06 mΩ |
| FB2–C24 In3.Cu 분기 | 23.18 mm | 삭제. FB2–V10 In4.Cu 유지 |
| 비아 / PTH / NPTH / Type VII | 657 / 661 / 2 / 190 | 656 / 660 / 2 / 190 |

0603을 그대로 넣을 만한 인근 빈자리는 FPGA_TX와 HOST_TX의 드릴·차동선이 차지한다. 그 넷은 유지했다. 23개 요소를 지우고 B.Cu 0.18 mm 선분 6개로 전원과 접지를 연결했다. 전원 분기는 45°로 꺾고, C24·82·83의 GND 패드는 X 115.56 mm에 정렬했다. 세 부품의 접지가 한 경로를 공유한다. C82·83 각각의 고주파 경로가 길어지는 대가가 있어 핀 근방 실측이 필요하다. 견적판의 NT4는 P15이고 가장 가까운 커패시터는 **C76**이다. C73은 P6 쪽이다. NT7은 V11이다.

![전후 Gerber와 드릴](../../review/a3-ntc-push-pull/A3-NTC-C24-Gerber.svg)

[시험판 하면 3D 렌더](../../review/a3-ntc-push-pull/A3-NTC-C24-bottom.png)에서 중앙 가로 0402 아래에 0201 두 개가 보인다. Gerber 그림은 상면 투영, 3D는 실제 하면 방향이다.

## U5·U20의 정적 여유

R11 12.9 kΩ과 R12 3.92 kΩ, 0.600 V 기준으로 U5는 2.574490 V다. 기존 오차 계산은 2.537801–2.611432 V이다. 두 감시기의 상·하단은 각각 10 kΩ 및 1.98 kΩ이다. 0.400 V 하강 기준에 대입하면 2.420202 V다. 최저 하강 2.387615 V, 최고 하강 2.453006 V, 최고 복귀 2.513718 V를 사용했다. [TPS386000 사양](https://www.ti.com/lit/ds/symlink/tps386000.pdf#page=7) · [TPS62825A](https://www.ti.com/lit/ds/symlink/tps62825a.pdf#page=5) · [ECP5 동작 범위 표](https://www.latticesemi.com/api/document/download?id=50461#page=51)에서 VCCAUX는 2.375–2.625 V, VCCAUXA는 2.374–2.625 V다. 두 분기 모두 더 엄격한 2.375 V를 하한으로 적용했다.

85°C, 외층 28 µm, 내층 24.9 µm, 홀 벽동 16 µm, 시트 도전율 계수 0.95로 각 층의 패드·트랙·존을 합치고 드릴과 비아를 반영했다. 단자는 등전위로 축약했다. 전원 메시 최대 면적 0.04 / 0.01 mm², GND 0.08 / 0.02 mm² 및 외곽 단순화 2 / 1 µm를 비교했다. 견적판 최대 전달저항 원소 차이는 GND 0.615, RAW 0.263, AUX 0.257, SerDes 0.281 mΩ다. 두 계산의 일치만으로 제조 오차가 제한되지는 않는다.

- 양극은 L3.2에서 FB1·2로 80 / 40 mA와 분압기당 0.22 mA를 동시에 공급한다. R11.1을 기준으로 비드까지의 공통 강하를 구하고, 각 분기의 볼별 부하 분포 극단에서 탭 전압과 탭 바깥 손실을 구한다. 두 포트 사이 동박 저항은 Tii + Tjj − 2Tij이다.
- 접지는 J1 GND 접점을 공통 전위로 둔다. U1 GND 85개에 520 mA가 임의로 나뉘는 경우를 계산한다. 접지 처리한 미사용 수신 입력 Y7·Y8을 전류 귀환 볼로 세지 않는다. U3–5의 입력·출력 차와 분압 전류를 반영하고 보조 부하는 U20.12로 모았다. EP 또는 커넥터 접지 접촉 편차, 패키지 내부 임피던스는 분리하지 못한다.
- U5의 접지 영향은 G(U5.4) + (R11/R12) × [G(U5.4) − G(R12.2)]이다. U20은 G(U20.12)와 R107.2 또는 R113.2에 같은 식을 적용한다. 두 비율에 독립적으로 ±1%를 걸어 접지 오차를 평가했다. Kelvin 선로 전류와 감시기 바이어스 25 nA를 추가했다.
- 복귀 여유는 U5 최저값에서 리플 피크 8 mV, 최고 복귀, 공통 동박, 비드, 탭, 접지, 센스선, 추가 0.5 mV를 뺀 값이다. 0.5 mV는 비교용 예비량이다. 계측 불확도나 전체 공정 허용오차로 간주하지 않는다.

| 미세 메시, 견적판 | AUX / P15 | SerDes / V11 |
|---|---:|---:|
| 비드 전 / 후 탭까지 강하, 비드 제외 | 6.945 / 3.388 mV | 6.984 / 2.915 mV |
| 복귀에 불리한 접지 / 센스선 | 0.584 / 0.025 mV | 1.363 / 0.021 mV |
| DCR 25 / 55 mΩ 가정 시 복귀 여유 | +2.636 / +0.230 mV | +3.294 / +2.087 mV |
| 계산상 복귀 여유가 소진되는 비드 DCR | 57.86 mΩ | 106.89 mΩ |
| 느린 하강 시 최저 동작전압보다 먼저 감지할 여유 | +5.16 mV | +7.80 mV |
| 고전압 코너에서 남는 추가 상승 여유 | 4.45 mV | 4.45 mV |

C24 시험판에서도 마지막 세 가지 전압 여유 차이는 0.01 mV 이내다. 이 계산에는 감시기의 전파 지연과 빠른 딥이 포함되지 않는다. 55 mΩ은 고온 민감도 조건이다. [BLM18SG121TN1D](https://www.digikey.com/en/products/detail/murata-electronics/BLM18SG121TN1D/1016155)의 정격과 구분한다.

## 과도응답 및 노이즈

U5 출력을 이상 전압원으로 두고 공통 동박과 FB1·2 전류 두 개, 커패시터 전압 여덟 개를 동시에 풀었다. 전원 볼 6개를 따로 구동하고 귀환은 85개에 균등 배분한다. 각 분기의 부하가 한 번씩 상승 또는 하강할 때 시작 시간과 구동 볼을 바꿔 최댓값을 합친 결과다. 그래프는 P15와 V11에서 동시에 부하를 해제한 한 사례다. 극단값을 합친 표와 다르다.

| 조건 | AUX / SerDes 상향 피크 | 2.2 MHz V11 임피던스 | V11로의 전압 전달 |
|---|---:|---:|---:|
| 견적판 | 25.63 / 16.33 mV | 150.63 mΩ | −43.82 dB |
| C24 재배치 | 25.59 / 15.73 mV | 20.62 mΩ | −57.30 dB |
| 견적판 FB1만 TDK 비교 | 10.59 / 14.23 mV | 150.63 mΩ | −43.89 dB |
| 견적판 FB1·2 모두 TDK 비교 | 10.17 / 6.74 mV | 150.74 mΩ | −32.94 dB |

동일 조건 비교에 6 µF / 70 nF, ESR 12 / 35 mΩ, 0.5 µs, 80 / 40 mA를 사용했다. AC는 ESL 1.5 / 0.8 nH, 비드 경로당 3 nH를 가정했다. C24 분기에 12 nH를 추가하면 견적판 V11은 311 mΩ, 재배치판에 1 nH를 추가하면 30 mΩ이다. 실제 기생 성분은 미측정이다. [Murata 모델](https://www.murata.com/tool/data/spicedata/netlist-ferritebead)의 1 MHz 성분으로 884 nH와 18 mΩ을 사용했다. [TDK MPZ1608S121ATDH5](https://product.tdk.com/en/search/emc/emc/beads/info?part_no=MPZ1608S121ATDH5)는 [등가회로](https://product.tdk.com/system/files/dam/technicalsupport/tvcl/pdf/beads_automotive_power_mpz1608_ecm.pdf#page=1)의 260 nH와 27 mΩ이다. 2.2 MHz 계산에는 복소 임피던스를 사용했다. 이 비드는 실장 변경하지 않았다.

저주파 RL 근사와 3 / 9 µF, 비드 450–1200 nH, 15–55 mΩ 조합에서 견적판 AUX의 상향 피크는 최대 45.59 mV다. **견적판의 예비 선별 범위**는 저온·고온을 포함한 U5 직류 최솟값 2.5376 V 이상, 최댓값 2.5702 V 이하다. 55 mΩ 복귀 하한과 위 민감도 상한을 안쪽으로 반올림했다. 명목값 2.57449 V조차 이 보수적 상한보다 높다. 이 범위를 양산 허용규격으로 쓰거나 분압기를 일괄 하향하지 않는다. 실제 U5 제어 루프와 C15, 전류제한, 공진 주파수에서의 비드 특성, 핀 부하가 필요하다.

## 기동 전류와 첫 시험

B1.11 3.35 V ±1%의 하단 3.3165 V, 55 mΩ, AUX 120 mA, 95%까지 1 ms를 비교했다. 각 전압에서 부하와 C(V) × dV/dt를 합하고 입력망을 반복 계산했다. 기존 22 µF의 [Samsung 자료](https://product.samsungsem.com/mlcc/CL10A226MPCNUB.do)는 0.5 Vrms, C23 및 기존 100 nF의 Murata 곡선은 1 Vrms, 새 C24는 0.5 Vrms다. 두 TDK 100 nF는 명목값이다. 25°C의 서로 다른 시험 조건을 결합한 민감도 비교다.

| 조합 | 명목 용량 / R7 요구량 | 바이어스 보정 / R7 요구량 | 보정 시 500 mA에 이르는 AUX 부하 |
|---|---:|---:|---:|
| 견적판 소량 실장 | 64.6 µF / 597.7 mA | 39.48 µF / 524.2 mA | 99.3 mA |
| C24 시험판 기본 실장 | 76.6 µF / 633.1 mA | 39.68 µF / 524.7 mA | 약 98.9 mA |
| C24 위치 변경과 소량 부품을 결합한 계산만 | 76.6 µF / 633.2 mA | 39.68 µF / 524.7 mA | 98.8 mA |

견적판 소량 실장에서 C17·18의 22 µF 두 개를 10 µF로 바꾸면 계산상 493.8 mA, 접점당 75 mΩ이면 495.8 mA다. 비드 전단 14.21 µF 중 70.4% 이상을 유지해야 [TPS62825A의 유효 출력 용량 10 µF](https://www.ti.com/lit/ds/symlink/tps62825a.pdf#page=14)를 확보한다. 여유가 작아 두 판 모두 C17·18은 유지한다.

1. B1에서 R7과 TP10, IO, CORE, TP1을 동시 기록한다. 전류 제한 진입, 재시도, 비단조 상승, 500 mA 초과 시 시험을 중단한다. [기동 시험과 데이터 형식](a3-ntc-inrush.md)을 따른다. X61 접속은 별도 검증 후 진행한다.
2. 차동 프로브나 짧은 접지 경로를 사용한다. C76과 C24 또는 C82·83 양단을 TP10과 동시 기록한다. 부하 인가와 해제를 모두 본다. C24 시험판의 V10은 C24.1, 기존 판은 C82.1이다. V11은 R112의 Kelvin 쪽에서 저주파를 보조 확인한다. 긴 SENSE 선에서 고주파를 판정하지 않는다.
3. 측정 불확도를 포함해 동작 중 각 분기 2.375–2.625 V 범위, 감시기 안정 복귀와 리셋 재진입 여부를 확인한다. 코어 1.155 V 상한과 PERST#·DONE 타이밍도 별도 확인한다. 고온에서 탈락하면 R173을 먼저 올리지 말고 부하·방열과 레일을 재평가한다.

## 검증 범위와 재현

시험판 ZIP은 기본 실장 한 종류다. 기존 견적판과 합치지 않는다. KiCad 9에서 18장 ERC, 전체 트랙 DRC, 미연결, 회로도 일치 위반은 모두 0건이다. 429개 넷의 핀 집합이 같고 값·풋프린트 변경은 세 부품뿐이다. Gerbonara로 8층·PTH·NPTH와 물리 IPC-D-356을 대조해 접점 1,984개, 도체망 422개, 단선·단락·고립 동박 0건을 확인했다. KiCad의 비아 마스크 필드는 기판 설정에서 재구성했고 NT1 등 넷 타이는 물리 시험망으로 병합했다.

80 µm 스텐실 가정에서 개구 면적비 0.66 미달과 비충전 보어가 페이스트·마스크에 함께 노출된 곳은 0개다. 최소 개구 사이 간격은 위 0.13, 아래 0.14 mm다. R1·R2·C166은 계속 DNP다. 제조 검토 시 Assembly/Stencil-Review와 CAM의 원본 페이스트를 구분한다. STEP 286개 중 나머지 283개는 경계 상자가 동일하다. 변경품 주변의 명목 모델 간 최소 평면 간격은 0.45 mm다. 기본 3D 모델의 크기는 공차 상한을 반영하지 않는다. 실제 X61 하면 간격과 조립 수율, 업체 공구 보정과 0201 실장비는 미확정이다.

기존 판과 시험판의 U1 381개 패드 중심과 면적을 F.Cu·F.Mask·F.Paste 각각에서 확인했다. Edge.Cuts는 좌표와 명령이 동일하다. 0.05 mm 윤곽선의 중심선 치수는 30.00 × 50.95 mm다. Gerber 작업 파일의 30.05 × 51.00 mm는 선폭을 포함한다. STEP 기재 0.9488 mm에 외층 동박 양면 각 0.035 mm를 더한 설계 두께는 1.0188 mm다. 실크는 마스크 개구를 차감해 출력했다.

시험판 비아 656개와 도금 홀 및 비도금 홀 합계 662개를 다시 대조했다. 패드와 직접 겹치는 172곳, 마스크 개구에 가까운 18곳에 충전·캡을 적용한다. 공구 지름 +32 µm 가정에서 인접 타 넷 동박까지의 최소 간격은 228.0 µm다. 최소 링 96.5 µm에서 반경 손실 20 µm를 빼면 76.5 µm로 [PCBWay 고급 공정](https://www.pcbway.com/advanced-pcb-capabilities.html) 비교 기준 3 mil까지 0.3 µm만 남는다. 시험판 ZIP의 Checks/C24-trial-via-process.csv와 C24-trial-mask.csv에 전 위치를 수록했다.

저장소 루트에서 KiCad Python에 scripts, build/routing-deps, build/fabrication-deps를 추가한다. OpenCASCADE 검사는 별도 Python 3.12와 build/ocpdeps를 사용한다. 아래 명령의 python은 이 환경의 KiCad Python이다.

```text
python scripts/extract_a3_ntc_aux.py build/ntc-aux2 all
python scripts/stage_a3_ntc_c24.py build/ntc-aux2/local --cli kicad-cli
python scripts/check_a3_ntc_aux_pdn.py
python scripts/package_a3_ntc_c24.py build/ntc-aux2 --cli kicad-cli --step-python python3.12
python scripts/build_review.py --refresh-index
```

[견적판 동박 행렬](../data/a3-ntc-aux-ports.json) · [바이어스 샘플](../data/a3-ntc-aux-bias.json) · [코너별 계산 및 파형](../data/a3-ntc-aux-pdn.json). 시험판 행렬은 ZIP의 Checks/trial-mesh.json에 있다. 원본 Murata 모델이 있으면 계산 명령의 --murata 인수로 BLM18 ZIP 경로를 지정해 두 주파수 성분을 재확인할 수 있다.
