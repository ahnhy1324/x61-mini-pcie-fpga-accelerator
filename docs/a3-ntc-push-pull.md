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

TI 설명에 따르면 U45는 2.4 V 도달 뒤 최대 0.2 ms 동안 두 출력을 LOW로 둔다. C170을 포함한 고정 입력 전압의 개방 센서 정착 모델은 0.135 ms 이하다. C171 330 pF로 U44의 재허가 지연을 추가했다. CT 문턱과 충전 전류 공차 계산값은 1.068–1.820 ms다. 전원이 서서히 오르거나 브라운아웃이 있을 때, 그리고 U45 전파 지연이 큰 조건에서는 TH1 단선 상태의 INPUT_OK·U4 EN을 오실로스코프로 확인한다. 비교기 전원 핀, 접지 핀, U44 자체의 개방 등 부품 고장까지 R178·R179가 모두 검출한다는 가정은 두지 않았다. [TI 비교기 POR 및 응답](https://www.ti.com/lit/ds/symlink/tlv1812.pdf#page=15) · [TI U44 CT와 기동](https://www.ti.com/lit/ds/symlink/tps3897.pdf#page=7)

## 기동 시간과 PCB 배치

고정 VIN과 공통 시간 원점에서 열 경로가 U20의 CT2보다 먼저 안정된다는 조건으로 계산했다. 열 변환 대기가 빠지면 1 nF 대조군의 아날로그 지연 비교값은 **56.75 → 34.18 ms**다. 330 pF 실장안과 조합하면 **26.44 ms**이며 SPI 페이로드 예를 더하면 **48.87–53.76 ms**다. 이 수치에는 전원 상승, FPGA 내부 초기화 및 링크 준비가 추가된다. Mini Card의 가장 이른 리셋 해제 1 ms와 Detect 예산 20 ms에 대해서는 SPI 페이로드 예 하나만으로도 21 ms를 넘는다. 열 보호 회로 변경으로 X61 WWAN 냉간 부팅을 확정할 수 없으므로 슬롯 전원·PERST#·REFCLK와 카드의 DONE·Detect를 같은 시간축에서 실측한다. [기동 계산과 X61 회로 추적](power-startup-timing.md) · [Mini Card 표 3-2](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=44) · [PCI-SIG Detect 시간](https://pcisig.com/PCI%20Express/ECN/Base/RelaxedDetectTiming)

U45의 발 위치는 TI DSG0008A 예의 0.50 × 0.25 mm, 0.50 mm 피치, 0.90 × 1.60 mm 노출 패드와 두 0.90 × 0.70 mm 페이스트 창으로 맞췄다. 현행 8층 PCB의 0.10 mm 격자 배치 검사에서 0°·90° 후보를 조립 외곽 0.10 mm, 동박 0.125 mm, 드릴 0.25 mm로 비교했다. 이 범위에서 세 조건을 함께 만족한 후보는 없었다. 전면 (112.20, 113.00) mm에는 PCIe RX 쌍과 SPI가 있다. 하면 (127.10, 96.30) mm의 90° 후보는 조립 외곽을 확보하며 두 동박 물체와 한 드릴이 이격을 침범한다. 해당 넷은 GND와 JTAG_ISOLATE_N이다. 후속 레이아웃에서 이 위치부터 GND 스티칭과 JTAG 경로를 검토하고, TH1과 U45 사이의 고임피던스 감지 경로에는 접지 기준과 스위칭 노드 이격을 확보한다. 이 화면은 탐색 범위와 제시한 부품 한 개의 검토를 담는다. 보조 수동소자 배치와 전원·접지 구리면 검사도 남아 있다. [TI DSG0008A 기계·랜드·페이스트 도면](https://www.ti.com/lit/ds/symlink/tlv1812.pdf#page=48) · [비교기 소량 주문 품번](https://www.digikey.sg/en/products/detail/texas-instruments/TLV1812DSGR/22119545) · [U44 소량 주문 품번](https://www.digikey.kr/en/products/detail/texas-instruments/TPS3897ADRYR/2770717)

하면 후보 (127.10, 96.30) mm에 U45를 90°로 배치했다. JTAG 제어선은 하면에서 0.10 mm 일정 폭으로 우회시켰고, 접지 스티칭 비아 한 개를 (125.50, 95.80) mm로 옮겨 U45.4와 EP를 0.125 mm 일정 폭으로 연결했다. 구리면 재채움 후 이 배치 파일의 DRC는 0건이다. 기존 접지 기준면 검사 60구간과 스위칭 노드에서 감지선까지의 이격 112건은 기준판과 일치했다. U45의 신호 패드는 아직 넷을 할당하지 않았으므로, 이 결과는 배치와 기존 회로의 연결을 검증한다. STEP에는 KiCad 일반 WSON 모델을 적용했다. [하면 3D 확대](../review/a3-ntc-push-pull/A3-NTC-rear-placement.png) · [배치 PCB·STEP·DRC ZIP](../review/a3-ntc-push-pull/A3-NTC-U45-PLACEMENT-TRIAL.zip)

시험 KiCad 회로도 18장은 ERC 0건이다. 전체 넷은 425 → 429개이고, 핀 구성 변경은 열 보호 관련 10개 넷에 한정된다. 여기에는 U44 CT의 기존 단독 미연결 넷 삭제가 포함된다. 시험 ZIP에 벡터 PDF, XML 넷리스트, BOM, 공차·시간 모델 및 배치 검사를 담았다. 시험 회로 전부를 PCB와 연결한 뒤 전체 DRC·거버·조립 출력을 검증해야 한다. 현행 제조 검토판의 3D·CAM은 초도 견적 ZIP에서 확인할 수 있다. [NTC 회로 시험 ZIP](../review/a3-ntc-push-pull/A3-NTC-THERMAL-SCHEMATIC-TRIAL.zip) · [A3 초도 제작 검증](manufacturing/a3-spi-first-article.md)

## 센서·감시기와 비교기 바이패스 PCB

다음 PCB 시험본은 FPGA 하면의 (114.75, 100.50) mm에 TH1을 놓고, 기존 TMP303 출력선과 U42를 제거했다. TH1의 접지와 제거 작업에 영향을 받는 C59의 접지 경로는 각각 0.15 mm와 0.125 mm 일정 폭으로 연결했다. U44를 TPS3897A로 바꾸고, 1번 핀의 기존 접지를 분리한 뒤 2번 핀의 접지를 0.125 mm 트랙으로 연결했다. U45 쪽 C151은 조립 공간을 고려해 이미 C169에 쓰인 0201 TDK 100 nF로 변경했다. 비교기의 공급 핀에서 C151까지 0.15 mm, C151에서 U45 노출 접지 패드까지 0.125 mm로 연결했다. [C151 부품 데이터](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C0603X7S1A104K030BC) · [회로도·PCB·BOM·검증 ZIP](../review/a3-ntc-push-pull/A3-NTC-CIRCUIT-LAYOUT-TRIAL.zip)

이 시험본은 **ERC 0건, 형상 DRC 0건, 미연결 5건, 회로도 대비 미배치 풋프린트 11개**다. 회로도를 다시 내보내 429개 넷의 핀 구성이 앞선 시험안과 일치함을 확인했다. 현행 초도판과 비교한 접지 기준면 검사 60구간에서 AUX 2.5 V와 SERDES 1.1 V 켈빈선의 무동박 투영 면적이 각각 4.383 → 1.253 mm², 2.440 → 1.657 mm²로 줄었다. 기존 스위칭 노드에서 감지선까지의 이격 112건은 일치했다. 새 TH1 감지선과 비교기 출력은 이 검사의 범위 밖이다.

미연결 다섯 건은 U45 전원 인입, 두 허가 출력, TH1에서 U45로 가는 감지선, U45의 두 감지 입력 사이에 있다. 전원 인입 후보는 JTAG 비아 이격에 걸렸고, TH1의 짧은 하면 인출 후보는 코어 디커플링 드릴 및 접지 트랙과 간섭했다. 현재 시험본에는 이 후보 배선을 적용하지 않았다. 남은 수동소자와 감지선까지 연결한 뒤 회로도 일치와 제조 출력을 검증한다.
