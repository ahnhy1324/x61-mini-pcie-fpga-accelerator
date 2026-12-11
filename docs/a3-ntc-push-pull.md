# A3 NTC 열 보호 회로 시험

**A3 초도 견적은 PCB 하면 센서의 60°C 차단과 50°C 냉각 복귀를 적용한다.** 두 값은 첫 시제품의 동작 기준이다. 열 설계에서 이 값을 FPGA의 권장 접합 온도 0–85°C와 별도로 관리한다. 닫힌 X61에서 센서와 U1 접합의 온도차, 보호 반응 이후 추가 온도 상승, 연속 부하 온도를 측정해야 보호 온도를 확정할 수 있다. [현행 열 설계와 판정](thermal-environment-design.md) · [현행 A3 초도 견적](../review/a3-spi-bias/A3-SPI-FIRST-ARTICLE-RFQ.zip) · [Lattice 권장 동작 조건](https://www.latticesemi.com/api/document/download?id=50461#page=51)

## 회로와 부품 검증

시험 회로는 100 kΩ NTC TH1, 2 × 2 mm WSON 비교기 U45 TLV1812DSGR, U44 TPS3897ADRYR로 구성했다. U45 A는 과열과 NTC 단락 때 U44 SENSE를 낮추고, U45 B는 저온과 NTC 단선 때 U44 EN을 낮춘다. 두 조건이 정상일 때만 U44의 오픈드레인이 INPUT_OK를 놓는다. R178·R179 10 kΩ은 비교기 출력 배선이 열리면 해당 U44 입력을 LOW로 당긴다. U20은 같은 INPUT_OK에서 보호 입력의 전압을 독립 확인한다. U45의 동작 전압 하한 2.4 V는 분석에 사용한 VIN 하한 2.667 V보다 0.267 V 낮다. [변경 시트 16·18 벡터 PDF](../review/a3-ntc-push-pull/A3-NTC-thermal-sheets.pdf) · [TI 비교기와 POR](https://www.ti.com/lit/ds/symlink/tlv1812.pdf#page=15) · [TI U44 진리표](https://www.ti.com/lit/ds/symlink/tps3897.pdf#page=12)

| TH1 온도 문턱 | 명목 계산 | 공차 계산 |
| --- | ---: | ---: |
| 과열 차단 | 59.83°C | 57.06–61.35°C |
| 냉각 복귀 | 49.77°C | 48.14–52.18°C |
| 저온 차단 | −19.55°C | −24.11 ~ −17.88°C |
| 가온 복귀 | −9.62°C | −14.33 ~ −8.23°C |

VIN 2.667–3.597 V에서 저항, NTC R25와 B값, 비교기의 출력 전압·입력 오프셋·누설을 조합해 131,072개 공차 모서리를 계산했다. NTC의 저온 B값은 공개 B25/50·B25/85 자료에서 외삽했다. 비교기 출력 전압 표의 시험 조건은 12 V이고, 모델은 현행 VIN에서 양쪽 출력에 각각 최대 0.25 V 손실과 ±6 mV의 입력 오프셋 예산을 둔다. 위 표는 실물 선별 기준을 세우기 위한 수치다. 모델의 단선·단락 비교기 차동 여유는 각각 최소 194 mV와 386 mV다. 두 피드백 전류를 합쳐 한 풀다운에 주입하는 계산에서 열린 입력은 0.236 V로, U44 EN의 LOW 한계 0.4 V 아래다. [Murata NTC 데이터](https://www.mouser.com/datasheet/3/76/1/NCU15WF104F6SRC.pdf#page=2) · [TI U45 전기 특성](https://www.ti.com/lit/ds/symlink/tlv1812.pdf#page=8) · [U44 입력 한계](https://www.ti.com/lit/ds/symlink/tps3897.pdf#page=6)

### 같은 PCB에서 교체 가능한 열 보호 저항

NTC 회로를 통합한 PCB에서는 고온 비교기의 분압 저항 R173과 히스테리시스 저항 R172를 교체해 설정을 조정할 수 있다. 아래는 같은 공차 모델로 계산한 실장 후보이며, 초도 견적의 U42 TMP303C에는 이 저항 조합을 적용할 수 없다.

| R172 / R173 | 차단 / 복귀 명목값 | 차단 공차 범위 | 복귀 공차 범위 | 접합 75°C 목표까지 남는 여유¹ |
| --- | ---: | ---: | ---: | ---: |
| 464 kΩ / 57.6 kΩ · NTC 기본안 | 59.8 / 49.8°C | 57.1–61.3°C | 48.1–52.2°C | 13.7°C |
| 464 kΩ / 71.5 kΩ · R173 한 개 교체 | 65.6 / 55.5°C | 62.5–67.3°C | 53.6–58.1°C | 7.7°C |
| 422 kΩ / 82.5 kΩ · R172·R173 교체 | 70.2 / 59.3°C | 66.9–72.1°C | 57.2–62.1°C | 2.9°C |

¹ 차단 공차 상한을 75°C에서 뺀 값이다. 이 안에 차단점을 통과하는 순간의 접합–TH1 온도차, 그 뒤 추가 상승, 계측·모델 불확도를 모두 포함해야 한다. 정상 운전 센서 온도 상한은 차단 공차 하한보다 낮아야 한다. 70°C 조합은 계측·모델 불확도에만 3°C를 배정해도 여유가 소진된다. 65.6°C 조합의 저온 문턱은 기본안과 동일하다. 70.2°C 조합의 저온 차단·가온 복귀 명목점은 −19.14°C와 −9.17°C다. 단선과 단락 조건에서 두 조합의 최소 차동 여유는 각각 189 mV와 280 mV 이상이다. [Lattice 권장 접합 온도](https://www.latticesemi.com/api/document/download?id=50461#page=51) · [R173 71.5 kΩ](https://yageogroup.com/component-documentation/download/specsheet/RT0402BRD0771K5L) · [R173 82.5 kΩ](https://www.digikey.com/en/products/detail/yageo/RT0402BRD0782K5L/6616470) · [R172 422 kΩ](https://www.digikey.com/en/products/detail/panasonic-industry/ERJ-2RKF4223X/192357)

계산을 다시 실행하려면 저장소 루트에서 `python -c "import sys; sys.path.insert(0, 'scripts'); from stage_a3_ntc_push_pull import analyze; print(analyze(hot_divider_top_ohms=71500)); print(analyze(hot_feedback_ohms=422000, hot_divider_top_ohms=82500))"`를 사용한다. 각 조합에서 131,072개 공차 모서리를 평가한다. 설정 상향은 [닫힌 X61의 열 계측 결과](thermal-environment-design.md#초도판이-예상보다-뜨거울-때)로 결정한다.

TI 설명에 따르면 U45는 2.4 V 도달 뒤 최대 0.2 ms 동안 두 출력을 LOW로 둔다. C170을 포함한 고정 입력 전압의 개방 센서 정착 모델은 0.135 ms 이하다. C171 330 pF로 U44의 재허가 지연을 추가했다. CT 문턱과 충전 전류 공차 계산값은 1.068–1.820 ms다. 전원이 서서히 오르거나 브라운아웃이 있을 때, 그리고 U45 전파 지연이 큰 조건에서는 TH1 단선 상태의 INPUT_OK·U4 EN을 오실로스코프로 확인한다. 비교기 전원 핀, 접지 핀, U44 자체의 개방 등 부품 고장까지 R178·R179가 모두 검출한다는 가정은 두지 않았다. [TI 비교기 POR 및 응답](https://www.ti.com/lit/ds/symlink/tlv1812.pdf#page=15) · [TI U44 CT와 기동](https://www.ti.com/lit/ds/symlink/tps3897.pdf#page=7)

## 기동 시간과 PCB 배치

고정 VIN과 공통 시간 원점에서 열 경로가 U20의 CT2보다 먼저 안정된다는 조건으로 계산했다. 열 변환 대기가 빠지면 1 nF 대조군의 아날로그 지연 비교값은 **56.75 → 34.18 ms**다. 330 pF 실장안과 조합하면 **26.44 ms**이며 SPI 페이로드 예를 더하면 **48.87–53.76 ms**다. 이 수치에는 전원 상승, FPGA 내부 초기화 및 링크 준비가 추가된다. Mini Card의 가장 이른 리셋 해제 1 ms와 Detect 예산 20 ms에 대해서는 SPI 페이로드 예 하나만으로도 21 ms를 넘는다. 열 보호 회로 변경으로 X61 WWAN 냉간 부팅을 확정할 수 없으므로 슬롯 전원·PERST#·REFCLK와 카드의 DONE·Detect를 같은 시간축에서 실측한다. [기동 계산과 X61 회로 추적](power-startup-timing.md) · [Mini Card 표 3-2](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=44) · [PCI-SIG Detect 시간](https://pcisig.com/PCI%20Express/ECN/Base/RelaxedDetectTiming)

U45의 발 위치는 TI DSG0008A 예의 0.50 × 0.25 mm, 0.50 mm 피치, 0.90 × 1.60 mm 노출 패드와 두 0.90 × 0.70 mm 페이스트 창으로 맞췄다. 현행 8층 PCB의 0.10 mm 격자 배치 검사에서 0°·90° 후보를 조립 외곽 0.10 mm, 동박 0.125 mm, 드릴 0.25 mm로 비교했다. 이 범위에서 세 조건을 함께 만족한 후보는 없었다. 전면 (112.20, 113.00) mm에는 PCIe RX 쌍과 SPI가 있다. 하면 (127.10, 96.30) mm의 90° 후보는 조립 외곽을 확보하며 두 동박 물체와 한 드릴이 이격을 침범한다. 해당 넷은 GND와 JTAG_ISOLATE_N이다. 후속 레이아웃에서 이 위치부터 GND 스티칭과 JTAG 경로를 검토하고, TH1과 U45 사이의 고임피던스 감지 경로에는 접지 기준과 스위칭 노드 이격을 확보한다. 이 화면은 탐색 범위와 제시한 부품 한 개의 검토를 담는다. 보조 수동소자 배치와 전원·접지 구리면 검사도 남아 있다. [TI DSG0008A 기계·랜드·페이스트 도면](https://www.ti.com/lit/ds/symlink/tlv1812.pdf#page=48) · [비교기 소량 주문 품번](https://www.digikey.sg/en/products/detail/texas-instruments/TLV1812DSGR/22119545) · [U44 소량 주문 품번](https://www.digikey.kr/en/products/detail/texas-instruments/TPS3897ADRYR/2770717)

하면 후보 (127.10, 96.30) mm에 U45를 90°로 배치했다. JTAG 제어선은 하면에서 0.10 mm 일정 폭으로 우회시켰고, 접지 스티칭 비아 한 개를 (125.50, 95.80) mm로 옮겨 U45.4와 EP를 0.125 mm 일정 폭으로 연결했다. 구리면 재채움 후 이 배치 파일의 DRC는 0건이다. 기존 접지 기준면 검사 60구간과 스위칭 노드에서 감지선까지의 이격 112건은 기준판과 일치했다. U45의 신호 패드는 아직 넷을 할당하지 않았으므로, 이 결과는 배치와 기존 회로의 연결을 검증한다. STEP에는 KiCad 일반 WSON 모델을 적용했다. [하면 3D 확대](../review/a3-ntc-push-pull/A3-NTC-rear-placement.png) · [배치 PCB·STEP·DRC ZIP](../review/a3-ntc-push-pull/A3-NTC-U45-PLACEMENT-TRIAL.zip)

시험 KiCad 회로도 18장은 ERC 0건이다. 전체 넷은 425 → 429개이고, 핀 구성 변경은 열 보호 관련 10개 넷에 한정된다. 여기에는 U44 CT의 기존 단독 미연결 넷 삭제가 포함된다. 시험 ZIP에 벡터 PDF, XML 넷리스트, BOM, 공차·시간 모델 및 배치 검사를 담았다. 시험 회로 전부를 PCB와 연결한 뒤 전체 DRC·거버·조립 출력을 검증해야 한다. 현행 제조 검토판의 3D·CAM은 초도 견적 ZIP에서 확인할 수 있다. [NTC 회로 시험 ZIP](../review/a3-ntc-push-pull/A3-NTC-THERMAL-SCHEMATIC-TRIAL.zip) · [A3 초도 제작 검증](manufacturing/a3-spi-first-article.md)

## 센서·감시기와 비교기 바이패스 PCB

다음 PCB 시험본은 FPGA 하면의 (114.75, 100.50) mm에 TH1을 놓고, 기존 TMP303 출력선과 U42를 제거했다. TH1의 접지와 제거 작업에 영향을 받는 C59의 접지 경로는 각각 0.15 mm와 0.125 mm 일정 폭으로 연결했다. U44를 TPS3897A로 바꾸고, 1번 핀의 기존 접지를 분리한 뒤 2번 핀의 접지를 0.125 mm 트랙으로 연결했다. U45 쪽 C151은 조립 공간을 고려해 이미 C169에 쓰인 0201 TDK 100 nF로 변경했다. 비교기의 공급 핀에서 C151까지 0.15 mm, C151에서 U45 노출 접지 패드까지 0.125 mm로 연결했다. [C151 부품 데이터](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C0603X7S1A104K030BC) · [회로도·PCB·BOM·검증 ZIP](../review/a3-ntc-push-pull/A3-NTC-CIRCUIT-LAYOUT-TRIAL.zip)

이 시험본은 **ERC 0건, 형상 DRC 0건, 미연결 5건, 회로도 대비 미배치 풋프린트 11개**다. 회로도를 다시 내보내 429개 넷의 핀 구성이 앞선 시험안과 일치함을 확인했다. 현행 초도판과 비교한 접지 기준면 검사 60구간에서 AUX 2.5 V와 SERDES 1.1 V 켈빈선의 무동박 투영 면적이 각각 4.383 → 1.253 mm², 2.440 → 1.657 mm²로 줄었다. 기존 스위칭 노드에서 감지선까지의 이격 112건은 일치했다. 새 TH1 감지선과 비교기 출력은 이 검사의 범위 밖이다.

## 비교기 전원과 TH1 감지선 배선

최신 배선 시험본에서는 U45.8에 기존 `VIN_PROTECTED`를 연결했다. 부하가 작은 비교기와 분압기 전용 분기에는 B.Cu 0.10 mm와 In3.Cu 0.16 mm를 적용했다. 전원 경로의 공간을 확보하기 위해 J2_TMS 비아 하나를 0.10 mm 옮기고, In3·In5의 JTAG 제어 경로를 주변 동박과 대조해 다시 그렸다.

TH1.1에서 U45.3까지는 하면에서 인출한 뒤 In1.Cu에서 0.125 mm로 연결했다. 내층 길이는 **13.419 mm**다. C59의 접지는 인접 접지 비아로 연결해 기존 FPGA 디커플링 부품을 옮기지 않고 센서 인출 공간을 확보했다. U45 측 전환 비아와 JTAG 데이터선의 이격을 위해 In2의 USB_TDI_1V8_SRC 한 구간을 45°로 우회시켰다.

TH1 옆 PCB 하면 (114.70, 99.40) mm에 0402 C170 330 pF C0G를 배치했다. 감지 입력과 기존 접지 스티칭 비아까지 45° 꺾임과 0.125 mm 일정 폭을 적용했다. 패드 사이 경로에 드릴을 추가하지 않았다. 필터 분기를 포함한 THERM_NTC의 하면 트랙 길이는 **3.242 mm**다.

In1 감지선은 같은 층 접지 동박에서 0.5 mm를 넘는 중심선 구간이 관찰되지 않았다. 가장 가까운 같은 층 이종 동박은 **IO_1V8, 약 0.172 mm**다. 인접 내층 In2의 SERDES_1V1 포어와 **0.170 mm²**가 투영으로 겹친다. 센서의 필터와 분압기까지 실장한 뒤 스위칭과 PCIe 활동 중 감지 입력의 노이즈와 차단 오동작 여부를 확인한다. 이 도형 검사는 유도 잡음의 크기를 계산하지 않는다.

전원·센서에 추가한 비아 세 개는 Ø0.39 mm 랜드와 Ø0.15 mm 완성 홀을 사용했다. 보정 공구 Ø0.182 mm와 반경 공정 예산 20 µm를 적용한 링은 **84 µm**다. PCB 동박 형상의 공구–이종 동박 최소 이격은 **0.239 mm**, 인접 비아 보정 공구와의 최소 간격은 약 **0.581 mm**로 계산했다. 실제 제조 공구와 마스크·도금 형상은 통합판 CAM에서 확인한다.

### 고온 차단 출력과 프로브 배치

U45.1 → U44.3의 고온 허가선 `THERM_COOL`을 B.Cu와 In1.Cu에 연결했다. 폭은 **0.10 mm**로 일정하고, In1의 진행 방향 변화는 **45° 이하**다. In1 28.102 mm와 B.Cu 1.529 mm를 사용하며, In1에서 고정 동박과 최소 이격은 접지 비아까지 **0.135 mm**, 전원 동박까지 **0.145 mm**다. 추가 전환 비아 두 개는 Ø0.39 mm 랜드와 Ø0.15 mm 완성 홀이다. Ø0.182 mm 공구와 반경 공정 예산 20 µm를 적용한 링은 84 µm다. 공구와 이종 동박 최소 이격은 0.239 mm이며 인접 비아 공구까지는 최소 0.368 mm다.

신호 인출 공간을 확보하기 위해 B.Cu의 JTAG_ISOLATE_N 한 구간을 옮겼다. F.Cu의 TP30 `UEN`은 동일 넷의 Ø0.50 mm 미세 프로브 패드로 바꾸어 (127.925, 97.30) mm에 배치했다. 회로도·PCB의 풋프린트가 일치하며, 마스크는 열고 페이스트는 두지 않았다. USB-C 외부 벤치에서 TP30을 측정할 때는 미세 프로브를 쓴다.

KiCad **ERC 0건, 형상 DRC 0건, 미연결 2건, 미배치 10개**다. 기존 PCIe·REFCLK·USB 고속 배선 객체 187개와 해당 기준면 검사 구간, 기존 스위칭 노드 이격 112건은 일치했다. 검사한 기존 기준면 구간 60개 중 7개가 변경됐다. 아래 수치는 현행 초도판과 이번 시험판의 중심선 공백 길이를 비교한다. `CT_CORE_GROUP`에는 약 0.00214 mm²의 공백이 추가됐으며 중심선 단절은 0 mm다. 켈빈선의 접지 공백이 커진 네 구간은 후속 배선에서 개선하거나 실제 노이즈 검증을 거쳐야 한다.

| 상면 켈빈 감지선 | In1 접지 공백 길이, 초도판 → 시험판 |
| --- | ---: |
| AUX_2V5 | 5.774 → 3.217 mm |
| SERDES_1V1 | 2.024 → 1.422 mm |
| IO_1V8 | 0.418 → 0.663 mm |
| RX_1V1 | 0.677 → 1.178 mm |
| SERDES_2V5 | 0.419 → 1.127 mm |
| TX_1V1 | 0.407 → 0.908 mm |

현 시험 PCB에서 검토용 Gerber 15개와 Excellon 드릴을 새로 출력했다. 독립 파서로 검사한 PTH 656개와 NPTH 2개는 CAD의 홀·슬롯 위치와 일치한다. U1의 원형 SMD 플래시는 구리·마스크·페이스트에서 각각 381개였고, CAD와 중심 위치가 일치했다. TP30의 Ø0.50 mm 동박과 마스크 개구 및 페이스트 미출력을 확인했다. In1의 0.10 mm 고온 허가선 21개 선분과 Ø0.15 mm 도금 홀 두 개도 재임포트에서 확인했다. 외곽·실크·드릴을 포함한 양면 대조 이미지와 수치 증빙은 검토 ZIP의 `CAM-Review`와 `Checks`에 있다.

남은 두 연결은 U45의 두 번째 NTC 입력과 U44로 보내는 저온 허가 출력이다. 분압기·풀다운·복귀 타이머에 남은 수동소자 10개를 배치한다. R172·R173은 조립품을 X61에서 꺼낸 뒤 인접 부품을 떼지 않고 교체할 수 있는 위치를 확보하고, 조립도에서 두 저항을 식별한다. [8층 PCB·3D·검증 ZIP](../review/a3-ntc-push-pull/A3-NTC-CIRCUIT-LAYOUT-TRIAL.zip)
