# A3 SERDES 전원 필터 검증 이력

아래는 필터·비드 교체 시험의 기준판이다. 현행 A3의 실장 부품과 위치는 조립 견적용 BOM·CPL에서 확인한다. [현행 A3 조립 BOM·CPL](../review/a3-routed-assembly-quote.zip)

`SERDES_1V1`과 `TX_1V1`의 47 µF·22 µF 교체 후보는 하강 여유를 개선한다. 부하 해제 시의 최악 상한 여유는 각각 **−18.72 mV, −18.77 mV**다. 같은 모델에서 비드 교체, U3 분압 조정, 세 분기의 RC 감쇠도 전 조건에서 요구 범위를 충족하지 못했다. 시험용 변경표를 작성했고 A3 기본 실장에는 변경 후보를 반영할 전기적 근거가 아직 부족하다. [부품과 작업 위치](../hardware/x61_accel/a3-serdes-filter-bench-rework.csv) · [모델 원자료](data/card-serdes-filter-comparison.json)

![A3 부하 해제 시 필터 구성별 SERDES 및 TX 전압 변화](../review/assets/artwork/card/coordinate-overlays/serdes-filter-release.png)

후속 회로에서 U3를 1.123494 V로 낮추고 네 저전압 감시 채널의 증폭기를 추가했다. 26 Ω 비드의 분기별 인덕턴스 편차를 넣은 490 mA 스트레스 모델에서 상한과 복귀의 최소 여유는 각각 +0.88/+0.89 mV다. 유효 용량을 더 낮게 두면 상한을 초과하므로 제작 채택은 보류했다. 총 300 mA 운전 범위에서 120 Ω 비드를 유지한 폴리머 감쇠 후보와 배치도 별도로 검토했다. [감시 회로, 시트 확대와 KiCad 검증](card-core-monitor-candidate.md) · [300 mA 및 폴리머 감쇠 검증](card-serdes-damper-review.md)

같은 120 Ω 정격 중 낮은 저주파 인덕턴스의 TDK 부품을 검토하고, 기존 8층 배선에서 다섯 커패시터와 비드 세 개의 랜드를 검사했다. [후속 회로 및 아트워크](card-serdes-compact-filter.md)

## 전압과 노이즈 비교

전압 여유 단위는 mV다. 하강은 저전압 감시기의 최대 하강 문턱, 상한은 FPGA의 1.155 V 권장 상한을 기준으로 잡았다. 각 값은 별개 모델 조건에서 구한 최솟값이다. AC 열은 SERDES/TX 순서의 2.2 MHz 소신호 전달량이며, 더 음수인 값이 더 큰 감쇠를 뜻한다. Lattice 표 3.2의 ECP5UM 동작 범위는 CORE/VCCA/VCCHTX **1.045–1.155 V**, VCCHRX **0.30–1.155 V**다. A3는 VCCHRX도 1.1 V를 인가하고 다른 1.1 V 레일과 같은 감시 조건을 적용한다. [Lattice 표 3.2](https://www.latticesemi.com/api/document/download?id=50461#page=51) · [Lattice 권장 필터](https://www.latticesemi.com/api/document/download?id=50482#page=10)

| 구성 | SERDES / TX 하강 여유 | CORE / SERDES / RX / TX 상한 여유 | SERDES / TX 전달량 |
| --- | ---: | ---: | ---: |
| A · A3 기본 용량 시나리오, 120 Ω | −9.31 / +0.58 | −2.98 / −35.59 / −12.22 / −25.65 | −49.17 / −57.03 dB |
| B · C25 47 µF, C27 22 µF, 120 Ω | +7.56 / +7.47 | −0.76 / −18.72 / −11.63 / −18.77 | −48.64 / −55.78 dB |
| C · B에 FB3/FB5 70 Ω | +16.20 / +15.44 | −0.37 / −10.68 / −12.04 / −11.16 | −41.26 / −48.39 dB |
| D · B에 FB3/FB5 26 Ω | +22.90 / +21.61 | +0.07 / −6.28 / −12.92 / −6.36 | −33.46 / −40.58 dB |

- **부하 범위.** CORE 최대 300 mA와 필터 후단 SERDES/RX/TX 100/30/60 mA의 부하 변화, 개별·동시 인가와 해제, 0.5/10 µs 에지, U3 출력 임피던스 5/35 mΩ와 유효 용량 19.19/36 µF를 비교했다. A에서 C25의 유효 용량은 6 µF로 가정했다. 종전 단일 분기 분석은 3–9 µF를 다룬다. 제조사 2.5 Gb/s 채널 전류 50/0.5/13 mA를 사용한 별도 민감도에서도 B의 SERDES 상한 여유는 −8.72 mV다. 데이터시트 전류는 듀얼의 두 채널을 켜고 절반으로 환산했으므로 단일 채널의 실측 스텝과 차이가 날 수 있다. [Lattice 표 3.9](https://www.latticesemi.com/api/document/download?id=50461#page=55) · [기존 단일 분기 계산](card-pdn-transient.md)
- **U3 분압 조정.** 현재 보호 회로에서 B는 해제 상한을 만족시키려면 설정점 하강량이 약 18.77 mV 필요하다. 각 감시 문턱의 느린 저전압 감지 여유를 모두 사용할 수 있다고 가정해도, 정적 부하 복귀를 지키는 하강량은 약 4.00 mV다. 가장 낮은 DCR의 D도 RX 때문에 12.92 mV가 필요하고 허용량은 5.17 mV다. 이 비교는 분압기 이상 조정에 대한 필요조건이다. [정적 감시 여유](card-rail-drop-budget.md#a3-현행-8층-동박에서-재계산)
- **120 Ω 유지와 별도 RC 감쇠.** C81/C79/C80의 100 nF를 실장한 채 각 접점에 짧은 직렬 RC를 병렬로 연결하는 후보를 모델링했다. 32 µF 유효·0.27 Ω에서 1,200 nH/35 mΩ 상류/19.19 µF/동시 해제 한 조건의 최소 상한 여유는 +0.70 mV다. 소스·에지를 전 범위로 바꾸면 −8.68 mV까지 감소한다. 가지당 유효 64 µF에서도 −6.26 mV이고, 예시 0805 100 µF 한 개의 본체가 최대 1.45 mm로 Mini Card 하면 한도 1.35 mm를 초과한다. RC는 벤치에서만 비교할 후보로 남긴다. [ADI 직렬 RC 감쇠 회로](https://www.analog.com/en/resources/app-notes/an-1368.html) · [100 µF 부품 사양](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/6152/GRM-KIT-OVER100-DE-E.pdf#page=1) · [Mini Card 기구 사양](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf)
- **계산 한계.** 양극 동박은 A3의 PCB 메시와 넷리스트에서 추출했다. 시간영역 해석은 각각의 페라이트를 R+L로, U3를 저항과 커패시터로 모델링했다. PCB 리턴·패키지 ESL, 벅 제어 루프 및 열·전류에 따른 비드 임피던스가 남아 있다. AC 비교는 Murata 25°C/0 A 모델의 1 MHz 이상 구간을 썼다. 비드의 Ω 표기는 100 MHz 사양이다. [Murata 비드 사양](https://www.murata.com/products/productdata/8796738650142/ENFA0003.pdf) · [Murata SPICE](https://www.murata.com/tool/data/spicedata/netlist-ferritebead) · [동박 포트·유효 용량 입력](data/card-serdes-filter-inputs.json)

## 부품과 실장 대조

유효 용량은 1.155 V에서 온도·AC 진폭을 함께 바꾼 Murata 전형 곡선 최솟값에 납품 공차 0.8과 프로젝트 추가 감산 0.95 두 항을 곱했다. 전형 곡선을 이용한 계산값이며 제조사 보증 하한은 별도로 필요하다. [C25 제조사 곡선](https://ds.murata.com/simsurfing/mlcc.html?partnumbers=%5B%22GRM188R60J476ME15%22%5D) · [C27 제조사 곡선](https://ds.murata.com/simsurfing/mlcc.html?partnumbers=%5B%22GRM155R60J226ME11%22%5D)

| 위치 | 후보 | 유효 용량 −55~85°C / 0~85°C | 최대 본체 높이 |
| --- | --- | ---: | ---: |
| C25 · B.Cu (120.50, 83.75) mm | Murata GRM188R60J476ME15D, 0603 | 16.179 / 18.428 µF | 1.00 mm |
| C27 · B.Cu (113.30, 107.75) mm | Murata GRM155R60J226ME11D, 0402 | 7.025 / 7.588 µF | 0.70 mm |

두 후보는 현재의 명목 풋프린트 크기와 일치한다. 실장 랜드는 패드 간격/길이/폭 순서로 C25 **0.65/0.90/0.95 mm**, C27 **0.40/0.56/0.62 mm**다. 제조사 리플로 권장 범위 C25 0.70–0.90/0.70–0.80/0.80–1.00 mm, C27 0.40–0.60/0.40–0.50/0.50–0.70 mm와 일부 차이가 있다. C25의 Mini Card 하면 높이 잔여 0.35 mm에는 솔더·기판 휨·케이스 공차가 들어가야 한다. 벤치 교체 직후 양단 젖음과 들뜸을 확인하고, X61에 적용할 부품은 실장 공정 및 장착 상태에서 확인한다. [Murata 실장 랜드 표](https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM188R60J476ME15-01A.pdf#page=27) · [C27 주문 품번 사양](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/7201/GRM155R60J226ME11D.pdf) · [시험 기준판 CPL](../review/fabrication/card-review-cpl.csv)

## 시험 위치와 통과 조건

1. X61 밖에서 전류 제한이 있는 슬롯 모사 벤치로 A부터 검사한다. 슬롯과 외부 USB-C 전원 시험은 각각 수행한다. C25의 실장 제조사 품번을 기록하고, B는 C25/C27만 교체한다. C/D에서 FB3/FB5를 교체하기 전에 B 파형을 저장한다.
2. 출력은 U3 쪽 C12.1, SERDES는 C81.1, RX는 C79.1, TX는 C80.1에서 각 부품의 인접 접지를 기준으로 관측한다. C78.1은 TX의 별도 T7 볼 비교점이다. 벌크 C25/C26/C27과 FB3/FB4/FB5 앞도 같은 트리거로 비교한다. 저용량 프로브나 짧은 동축을 사용하고, 접지 리드와 계측기 오차를 기록한다.
3. 부하 스텝은 한 레일씩 낮은 값으로 시작한다. 레일에서 접지로 전류를 빼는 전자부하를 사용하고 실제 전류 파형을 함께 측정한다. 100/30/60 mA 시험과 CORE 동시 시험에서는 FPGA가 이미 쓰는 전류를 합산해 상용 동작 시의 총전류 한도를 지킨다. 인가와 해제 각각에서 전압 극값·이탈 시간·링잉·`ALL_RAILS_OK`·`PROGRAM_N`을 기록한다. 저온·상온·열 안정 상태에서 기동과 복귀도 확인한다.
4. 1.1 V 설계 레일의 최솟값·최댓값이 계측 오차 포함 A3 목표 1.045–1.155 V 안에 있어야 하고, 유효 부하 스텝에서 불필요한 리셋이 없어야 한다. 각 레일이 저전압일 때 감시기가 동작하고, 정상 전압에서 다시 올라오는지도 확인한다. B/C/D의 2.2 MHz 및 고조파 전압을 A와 비교하고 보드의 PCIe Gen1 링크를 확인한 뒤 부품 변경 여부를 판정한다. [ECP5 전원 제한](https://www.latticesemi.com/api/document/download?id=50461#page=51)

## 재현

NumPy, SciPy와 Murata BLM18 모델 ZIP을 사용한다. `--plot`으로 PNG를 저장하려면 Matplotlib도 설치한다. TI 공급 PSpice 모델의 무필터 레귤레이터 확인 회로는 ngspice 47에서 기대한 약 1.136 V에 도달하지 못했다. 이 실행 결과는 능동 벅 응답 계산에서 제외했다. [확인 회로와 결과](data/card-serdes-ti-model-screen.json) · [TI 배포 파일](https://www.ti.com/lit/zip/slvmdh7)

```text
python scripts/compare_card_serdes_filters.py --bead-zip BLM18.zip --output build/filter-comparison.json --waveforms build/filter-waves.json
```
