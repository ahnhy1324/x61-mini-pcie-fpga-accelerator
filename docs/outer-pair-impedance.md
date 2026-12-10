# A3·B1.2 외층 차동 임피던스 검토

A3와 B1.2 KiCad 원본에서 각각 7개씩 차동쌍을 읽었다. 트랙 폭은 100 Ω용 0.125 mm와 90 Ω용 0.143 mm로 통일되어 있다. 균일 결합 구간의 설계 간격은 각각 0.200 mm와 0.150 mm다. 기준면은 A3의 F.Cu–In1.Cu/B.Cu–In6.Cu, B1.2의 F.Cu–In1.Cu/B.Cu–In2.Cu다. 양면의 설계 외층 단면은 99.4 µm 절연재, Dk 4.10, 35 µm 동박 및 트랙 위 마스크 15.2 µm다. 마스크의 평탄부 두께 25.4 µm, Dk 3.8, 식각에 따른 상하 선폭 차이 12.7 µm는 저장된 JLC 단면으로부터 가져왔다. [트랙별 기하와 단면 입력](data/a3-b1-outer-pair-impedance.json) · [JLC 자료](../hardware/pcie_interface_bench/jlc-primary-sources) · [JLC 계산 입력 설명](https://jlcpcb.com/help/article/user-guide-to-the-jlcpcb-impedance-calculator)

| 차동쌍 | 요청 범위 | 저장된 JLC 단면 계산 | JLC 단면 재현 | KiCad 공칭 단면 계산 | 공정 민감도 예시 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 100 Ω | 90–110 Ω | 99.57 Ω | 100.90 Ω | 102.21 Ω | 90.52–114.36 Ω |
| 90 Ω | 81–99 Ω | 89.58 Ω | 90.91 Ω | 92.05 Ω | 81.51–102.98 Ω |

유한차분으로 두 트랙에 ±0.5 V를 가하고, 실제 유전체와 진공에서 각각 구한 정전 에너지로 단위 길이 차동 정전용량을 계산했다. 사용한 관계식은 `Zdiff = 1/(c√(C·C₀))`다. 격자 1.25/1.50 µm 비교는 두 쌍 모두 0.46 Ω 이내였다. 2 µm 격자에서 경계를 절연재 두께의 7배에서 9배로 옮긴 영향은 0.15 Ω 이내였다. JLC 저장값과 독립 계산의 차이는 1.33 Ω 이내다. 표의 공정 민감도는 절연재 90–110 µm, Dk 3.9–4.3, 동박 28–41 µm 및 폭·간격의 반대 방향 10 µm 변화를 조합한 네 가지 예시다. 실제 공차와 통계 분포는 공급사가 제시한다. [결합 전송선 모델](https://eng.libretexts.org/Bookshelves/Electrical_Engineering/Electronics/Microwave_and_RF_Design_II_-_Transmission_Lines_%28Steer%29/05%3A_Coupled_Lines_and_Applications/5.05%3A_Symmetric_Coupled_Transmission_Lines)

## B1.2 REFCLK 계측창

Mini의 F.Cu와 CEM의 B.Cu에서 각 두 개의 **0.20 × 0.80 mm** 개구가 트랙 위에 있다. 트랙 중심 간격은 0.325 mm, 개구 사이 마스크는 공칭 0.125 mm다. 개구 아래의 인접 GND 면을 각 트랙 폭 전체에서 확인했다. 한쪽 트랙 모서리부터 개구 가장자리까지 공칭 0.0375 mm이며, 마스크가 옆으로 0.05 mm 치우치면 한쪽 트랙을 0.0125 mm 덮을 수 있다. 실제 접촉 면적과 마스크 폭은 초도품에서 확인한다. [개구 Gerber와 등록 오차 검사](data/b1-refclk-probe.json)

프로브를 대지 않은 상태에서 국부 단면은 코팅 구간 102.2 Ω, 두 개구 구간 110.6 Ω, 마스크가 전혀 없는 비교 단면 111.8 Ω으로 계산됐다. 개구 통과 시간은 편도 약 4.3 ps다. 양쪽이 동일한 코팅선으로 이어지는 0.80 mm 무손실 개구만 모델링하면 반사는 100 MHz에서 −73.4 dB, 2.5 GHz에서 −45.5 dB, 5 GHz에서 −39.5 dB다. 이 값은 개구 하나의 효과를 비교하기 위한 것이며, 프로브 부하, 마스크 가장자리의 3D 프린징, 접촉 도금, 비아, FFC와 소켓의 영향은 계측에 남긴다. 개구를 유지하고 실제 마스크 치수와 저부하 프로브를 적용한 REFCLK 파형을 확인한다. [계측 위치와 순서](interface-bench.md#refclk-계측)

## A3의 짧은 결합 이탈 구간

- **FPGA_TX**의 B.Cu 쪽 전환에서 각 트랙 길이 1.293 mm, 두 트랙의 최소 가장자리 간격은 0.493 mm다. 0.200 mm의 균일 결합 모델을 이 구간에 적용할 수 없다. 비아를 포함한 이 전환은 조립 채널의 반사 검사 대상으로 표시했다.
- **USB-C** J3의 인출 넷 전체에는 D+ 비아 1개와 D− 비아 2개가 있다. 실제로는 두 삽입 방향 모두 J3의 활성 핀에서 R44/R45의 패드 1까지 각각 **4.075 mm와 관통 비아 1개**를 통과한다. D+는 상면에서, D−는 하면에서 두 방향의 경로가 합쳐진다. 상면·하면을 이동하는 위치와 반대편 접점 분기는 서로 달라 모드 변환과 개방 분기의 영향은 단면 모델로 판정할 수 없다. D4 커패시턴스와 연결부를 포함해 외부 USB-C 양 방향의 고속 열거와 전송을 확인한다. [회로도 11·12장](../review/a3-direct-monitor/A3-60R-schematic.pdf) · [네 핀에서 각 저항까지의 경로](data/a3-b1-outer-pair-impedance.json)

## 제조·초도품 판정

A3와 B1.2 각각 양면의 두 선폭 조합을 동일 생산 패널에 담도록 RFQ를 갱신했다. 제조사는 실제 압착 단면, 완성 트랙의 상하 폭과 가장자리 간격, 마스크 두께, 측정 상승시간·기준면, 평탄부 TDR 데이터를 제출한다. B1.2의 계측창이 들어간 비교 구조는 별도 진단 항목이다. B1.2의 90 Ω CEM 데이터 단면으로 Pi 5의 FFC 전송선과 연결하며, 첫 시험은 Gen1 x1, 별도 Gen2 시험은 5.0 GT/s에서 실시한다. 최종 채널은 실제 케이블, 소켓, DUT와 함께 확인한다. [RFQ의 TDR 판정표](manufacturing/outer-pair-tdr.md) · [Raspberry Pi 5 FFC의 90 Ω 사양](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf) · [A3·B1.2 초기 시험](a3-b1-bring-up.md)

같은 분석은 KiCad Python으로 재생성할 수 있다. PCB 기하 검사의 Shapely와 SciPy는 `build/routing-deps`에, 기존 Gerber 검사기가 가져오는 Gerbonara는 `build/fabrication-deps`에 둔다. `scripts/check_outer_pair_impedance.py docs/data/a3-b1-outer-pair-impedance.json`을 실행한다.
