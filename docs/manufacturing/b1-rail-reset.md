# B1.7 CEM 전압 감지 개선판

현행 CEM 초도 검토 회로와 제조 파일은 B1.8에서 관리한다. [B1.8 설계와 실측 절차](b1-cem-low-overdrive.md)

Raspberry Pi 5 기반 4층 캐리어의 일반 PCIe 슬롯 전원 감지를 수정했다. 실장 상태의 리셋 응답과 Pi 열거를 확인하는 초도 제작판이다. [KiCad 프로젝트](../../hardware/b1-rail-reset/pcie_interface_bench.kicad_pro) · [통합 검토 화면](../../review/index.html#b1-rail-reset) · [제조 검토 ZIP](../../review/b1-rail-reset/B1.7-CEM-ENGINEERING.zip)

## 회로 수정

| 항목 | B1.7 실장 |
| --- | --- |
| U10·C15 | REF3425IDBVR 2.5 V 기준, 1 µF X7R. GND force/sense와 출력 force/sense를 각각 U10 랜드 가까이에서 연결 |
| R54 | 270 Ω. Pi 5 V가 급락할 때 C15에서 비교기의 기준 입력 세 개로 흐르는 총 전류를 9.57 mA 이내로 제한하는 계산. U9 미사용 비교기 IN−는 자체 전원, IN+는 GND, 출력은 NC |
| R39/R40 | 1.54 kΩ/464 Ω, 각 0.05%·10 ppm/K. 12 V 최악 정상 상한 12.96 V에서 분압기 합산 84.0 mW |
| R37/R38, R41/R42 | 88.7 Ω/499 Ω. 3.3 V와 선택형 AUX 고속 감지 |
| R23/R25 | 4.75 kΩ/20.0 kΩ. U5의 3.3 V·12 V 느린 감지가 정상 공급 범위에 들어와서도 PERST#를 묶어 두던 조건을 수정 |

U5의 정적 문턱은 3.3 V에서 2.846–2.905 V, 12 V에서 10.385–10.616 V다. 선택형 AUX는 2.845–2.905 V다. 세 상한이 각 고속 감지 문턱의 하한보다 낮다. U12의 복구 타이머와 Pi RST_B·PWR_EN 조건은 기존대로 적용한다. 기본 Mini는 3.3 V와 1.5 V를 공급한다. A3만 시험할 경우 R30을 제거하고 R32를 10 kΩ으로 실장한다. 일반 PCIe에서 AUX가 필요하면 전원을 모두 끄고 R35·R46을 제거한 뒤 R33·R47을 실장하고 JP2.4에 AUX를 공급한다. [TI REF3425 데이터시트](https://www.ti.com/lit/ds/symlink/ref34.pdf#page=4) · [TI 비교기 입력 규격](https://www.ti.com/lit/ds/symlink/tlv3601.pdf#page=5) · [ADI LTC2962 감시기](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc2962-2963-2964.pdf#page=3)

## 리셋 응답 계산과 실측

| 레일 | 하강 문턱 범위 | 30 pF·급락 | 30 pF·2 V/µs | 30 pF·1 V/µs | 30 pF·0.5 V/µs |
| --- | ---: | ---: | ---: | ---: | ---: |
| 12 V | 10.687–10.987 V | 76 ns | 355 ns | 640 ns | 1,209 ns |
| 3.3 V·AUX | 2.916–2.977 V | 63 ns | 134 ns | 205 ns | 348 ns |

표는 감지 한계 후 **50 mV 오버드라이브**까지의 시간과 비교기·논리·출력에 배정한 **60 ns**를 합산한다. 같은 12 V 1 V/µs 하강에서 10 mV 오버드라이브를 적용하면 **467 ns**다. 10 mV 지연은 TI 전형 특성에 근거한 추정이다. 정상 범위 안에서 칩 공차와 리플을 감당하는지는 12 V 하한에서 53.4 mV, 3.3 V 하한에서 22.7 mV인 계산 여유와 실제 파형을 함께 본다. [10/20/30 pF 모델 및 부품 공차](../data/b1-rail-reset-timing.json) · [TLV3602 동특성](https://www.ti.com/lit/ds/symlink/tlv3601.pdf#page=8) · [CEM 전원 하강 감지 창](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=27)

먼저 DUT 없이 [P1 접점 지그](b1-cem-power-probe.md)를 사용한다. 12 V는 1·2 V/µs, 3.3 V와 AUX는 0.5·1 V/µs 및 급락에서 접점 전압·비교기 양 입력·JC1.A11을 같은 시간축에 기록한다. 규격 하한 통과부터 A11이 0.8 V 이하가 되는 시간의 목표는 500 ns다. 얕은 하강, 반복 펄스, Pi 5 V 동시 상실에서 R54 양단과 Pi 쪽 잔류 전압을 추가로 본다. 복구 때는 마지막 공급 정상부터 100 ms 이상, REFCLK 안정부터 100 µs 이상, 접점 HIGH가 2.0 V 이상인지 확인한다. 정상 부하를 연결하기 전에 PSU의 전류 제한과 세션별 실제 전압을 기록한다. [CEM 전원·리셋 타이밍 표](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=36)

## 제조 출력과 초도 예산

KiCad 9.0.7에서 8장 ERC, 4층 PCB DRC·미연결·회로도 대조 각각 0건이다. 171개 넷을 B1.6과 대조했고 변경 배선은 기준 전압, 5 V와 접지에 국한했다. 신규 선분 26개는 폭 0.18 mm, 수평·수직·45°다. PCIe와 REFCLK 선분·비아 178개 및 그 주변 0.5 mm 내부 기준면을 대조했다. [회로도](../../review/b1-rail-reset/B1.7-schematic.pdf) · [전기·기구·CAM 증빙](../data/b1-rail-reset-checks.json)

독립 Gerber·Excellon 읽기에서 11개 층, PTH 460개·NPTH 10개, 수정 부품과 DNP의 상면 랜드 40개를 확인했다. 기본 구매 BOM 97개, SMT 좌표 93개와 관통홀 좌표 4개가 일치한다. STEP에서 97개 실장 참조번호와 모델 전체 솔리드의 유효성 및 외형을 확인했다. [3D와 거버 비교](../../review/index.html#b1-rail-reset)

PCB 공정과 단면 조립을 적용한 사전 예산은 B1.6의 JLCPCB 비교액에 부품 교체·추가 피더 여유 $6–18/장과 소량 수급 여유를 반영해 5장 **$545–675**, 10장 **$870–1,120**, 20장 **$1,515–2,000**을 잡았다. REF3425IDBVR·464 Ω·499 Ω 실제 조달 경로에 따라 달라진다. 부품 수급·배송·세금 및 제조사 실제 견적은 별도다. [B1.6 견적 기준](b1-fast-reset.md#초도-견적-예산) · [REF3425IDBVR 유통 정보](https://www.digikey.com/en/products/detail/texas-instruments/REF3425IDBVR/7702383) · [464 Ω 유통 정보](https://www.lcsc.com/product-detail/C1721198.html) · [499 Ω 유통 정보](https://www.digikey.com/en/products/detail/susumu/RG1608N-4990-W-T5/1257670)
