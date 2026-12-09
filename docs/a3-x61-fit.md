# A3 X61 WWAN 장착 검토

현행 A3의 하면 IC U2는 발주 품번 도면의 최대 높이 1.45 mm가 PCI Express Mini Card의 1.35 mm 한도를 0.10 mm 넘는다. 장착 승인에는 패키지·배치 수정과 X61 하부 실측이 필요하다. Lenovo의 HMM 제1100절 계열 도면은 WWAN/Turbo Memory 슬롯과 X61/X61s의 M2 × 2.5 mm 웨이퍼헤드 나사 두 개 및 0.157 N·m 권장 토크를 명시한다. 실제 소켓과 PCB 하부 구조물의 높이는 별도로 측정한다. [Mini Card Figure 2-6](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=18) · [Lenovo HMM](https://thinkpads.com/support/hmm/hmm_pdf/42x3550_04.pdf#page=83)

## 실장 높이와 수정 방향

| 부품 | 현행 발주 품번 | 현행 STEP | 도면 최대 | 수정 경로 |
| --- | --- | ---: | ---: | --- |
| U2 | TPS2553DBVR | 1.550 mm | 1.450 mm | 상면 이설 또는 입력 경로 재설계가 필요하다. [TI 전기 특성](https://www.ti.com/lit/ds/symlink/tps2553.pdf#page=6) |
| U31 | TPS2553DRVT | 0.820 mm | 0.800 mm | WSON으로 변경했다. 제조사 도면 기준 하면 한도까지 0.550 mm 여유다. [TI 부품과 포장](https://www.ti.com/product/TPS2553/part-details/TPS2553DRVT) |
| U8 | TPS3808G18DRVR | 0.820 mm | 0.800 mm | WSON을 현행 PCB와 BOM에 반영했다. 데이터시트 기준 하면 한도까지 0.550 mm 여유다. [TI 핀 표와 패키지 도면](https://www.ti.com/lit/ds/symlink/tps3808.pdf) |
| U14 | 93LC56BT-E/MNY | 0.750 mm, 상면 | 0.800 mm | 128×16 Microwire TDFN-8. 상면 개별 높이 한도 2.40 mm까지 1.60 mm 여유. [Microchip MN 도면](https://ww1.microchip.com/downloads/aemDocuments/documents/MPD/ProductDocuments/DataSheets/93AA56X-93LC56X-93C56X-2-Kbit-Microwire-Compatible-Serial-EEPROM-Data-Sheet.pdf#page=32) |
| U40 | TPS22919DCKR | 1.100 mm | 1.100 mm | SC-70-6으로 변경했다. 하면 한도까지 0.250 mm 여유다. [TI DCK0006A 도면](https://www.ti.com/lit/ds/symlink/tps22919.pdf#page=24) |

C94와 C132·C133·C137·C138·C139의 KiCad 공용 0805 모델은 1.250 mm로 표시된다. 두 발주 품번의 몸체 두께는 0.85 ± 0.10 mm다. 최대 몸체 0.95 mm 기준으로 하면 한도까지 0.40 mm가 남는다. 패키지 도면 최대 높이와 STEP 공용 모델의 형상을 각각 기록했고, 최종 장착 판정에는 납땜 및 기판 공차와 굽힘을 적용한다. [Samsung 4.7 µF 품번](https://weblib.samsungsem.com/mlcc/mlcc-ec-data-sheet.do?partNumber=CL21A475KOCLRN) · [Samsung 22 µF 품번](https://product.samsungsem.com/mlcc/CL21A226MOCLRN.do)

U8의 핀은 `1 VIN_PROTECTED`, `2 IO_1V8`, `3 CT_U8_RESET`, `4 ALL_RAILS_OK`, `5 GND`, `6 PROGRAM_N`, `7 EP/GND`다. C152의 130 pF는 유지하고 U8의 남서쪽으로 옮겼다. CT는 B.Cu 0.125 mm의 수평·수직·45°로 1.930 mm를 연결하며 비아는 없다. In6 기준면이 중심선 전 구간을 덮는다. 인접 동박 비교 창의 커버리지는 94.53%에서 84.75%로 줄었으며 CT 기생 용량과 리셋 지연은 실물에서 측정한다. U8 EP의 페이스트 개구 두 곳은 구리 랜드의 약 62.0%를 덮는다. U8.7 두 곳과 C152.2 한 곳의 기존 관통 비아를 IPC-4761 Type VII 충전·평탄화·캡 목록에 추가했다. [배선 전후 확대](../review/a3-direct-monitor/a3-u8-wson-comparison.png) · [넷리스트·CAM 대조](data/a3-u8-wson-review.json) · [TI Table 5-1과 DRV0006A 도면](https://www.ti.com/lit/ds/symlink/tps3808.pdf)

## U14 TDFN 상면 배치

U14를 상면 (116.50, 89.20) mm에 180°로 옮겼다. Sheet 12는 CS 1번, CLK 2번, DI 3번, DO 4번, GND 5번, VCC 8번, EP 9번을 표시한다. 6번과 7번에는 개별 NC 표시를 넣었고 EP는 별도 GND 배선으로 보인다. XML 넷리스트의 기능 연결 418개를 직전 판본과 비교했다. U14 핀 재배정만 바뀌었으며 ERC·DRC·미연결·회로도 대조는 모두 0건이다. [현행 회로도 12쪽](schematics/x61-accelerator-A3-current.pdf#page=12) · [핀·배선 검사](data/a3-u14-top-review.json)

EEPROM 신호는 0.10 mm로 연결했다. 네 신호 중 CLK만 In3로 넘어가며 나머지는 각 기존 접속점까지 전면 경로를 사용한다. USB 3.3 V 본선은 패키지 남쪽 F.Cu에서 0.30 mm 폭으로 통과한다. D3를 좌측 0.12 mm, 아래쪽 0.32 mm 옮겨 LED와 DO가 교차하지 않게 했다. PG·DONE·D3·U14 실크와 핀 1 표시를 Gerber 확대에서 확인했다. (114.85, 88.475) mm의 Ø0.15 mm 비아 하나가 U14.5와 USB 브리지 U11.49 랜드에 걸친다. 양면 충전·평탄화·캡 대상으로 제조 자료에 포함했다. [Gerber 확대](../review/a3-direct-monitor/a3-u14-cam.png) · [FT232H EEPROM 사양](https://ftdichip.com/wp-content/uploads/2024/09/DS_FT232H.pdf#page=49)

## U31 USB 주 전원 스위치

U31을 하면 (105.800, 91.050) mm에 놓았다. Sheet 10의 실제 핀은 1 OUT, 2 ILIM, 3 FAULT_N, 4 EN, 5 GND, 6 IN, 7 EP/GND다. TI의 Active High, 자동 복귀와 역전압 차단 기능을 유지하는 소형 릴 품번이다. U31을 제외한 XML 넷리스트의 단자 연결이 직전 판본과 모두 같다. GND 핀과 EP를 하면 0.20 mm 동박으로 연결했다. 입력과 출력의 국부 배선은 0.30 mm이며, 주분기 기존 0.50 mm 인출에 연결한다. C131의 입력 배선과 C94의 접지 복귀를 조정했다. 기존 8층에서 변경한 선분은 수평·수직·45°이고 변경한 접합부는 모두 45° 이하다. [회로도 10쪽](schematics/x61-accelerator-A3-current.pdf#page=10) · [하면 Gerber 확대](../review/a3-direct-monitor/a3-u31-cam.png) · [배선·넷리스트 대조](data/a3-u31-wson-review.json)

Gerber에서 U31의 구리와 마스크 랜드 7곳을 각각 대조했다. 6번·7번의 Ø0.20 mm 및 2번의 Ø0.15 mm 관통 비아가 랜드에 걸치므로 충전·평탄화·동 캡을 지정했다. U31 EP의 두 스텐실 개구는 구리 랜드 면적의 약 62%다. 조립 STEP에서 WSON 높이는 0.82 mm다. [제조 검토](manufacturing/a3-routed-cam-rfq.md) · [TI 부품 도면](https://www.ti.com/lit/ds/symlink/tps2553.pdf)

새 동박의 커넥터 VBUS→U31 입력은 37.72 mΩ, U31 출력→U32 입력은 34.75 mΩ다. 스위치 최대 150 mΩ, 75% 벅 효율, 0.70 A 출력 모델에서 J3 4.75 V이면 U32에 4.555 V가 들어와 PWM 정확도 조건 4.399 V 대비 156 mV 여유가 있다. J3 4.40 V이면 U32 입력은 4.192 V로 같은 조건보다 낮다. C131 접지·입력 루프의 과도 파형, USB 케이블 강하와 기동 전류는 분리된 카드에서 측정한다. [전류 및 전압 계산](usb-c-hardware-design.md#전원-허용-조건과-전류) · [동박 수치](data/a3-u31-wson-review.json)

## U40 USB 브리지 전원 스위치

U40은 기존 PCB의 하면 (123.700, 78.100) mm에 TPS22919DCKR로 실장한다. Sheet 11에서 1 VIN과 3 ON은 VBUS, 2는 GND, 5는 QOD, 6은 브리지 전원이다. 4번은 제조사 지정 NC이며 회로도와 PCB에 접속을 남기지 않았다. C93은 기존 램프 커패시터 자리에서 VBUS–GND 1 µF, 16 V X7R 바이패스로 변경했다. VBUS 직접 연결은 명목 3.3 µF다. 상면 기존 전원과 D5 분기 사이에 0.50 mm 경로를 만들고 U40 하면 입력·출력은 0.30–0.35 mm로 그렸다. R43 100 Ω의 방전 연결은 유지한다. [회로도 11쪽](schematics/x61-accelerator-A3-current.pdf#page=11) · [TPS22919 데이터시트](https://www.ti.com/lit/ds/symlink/tps22919.pdf)

핀 4를 제외한 U40 기능과 C93.2의 넷이 유지됐다. U40의 6개 랜드와 C93의 2개 랜드를 각각 하면 Gerber 구리·마스크와 대조했다. U40.3에 겹치는 기존 Ø0.20 mm 관통 비아를 제조사 충전·평탄화·동 캡 요청에 포함했다. U40과 C93의 식별 문자를 실제 실크에서 확인했다. [하면 Gerber 확대](../review/a3-direct-monitor/a3-u40-cam.png) · [넷리스트·전원 계산](data/a3-u40-sc70-review.json)

## 남은 하면 부품

U2 DBV 온저항 상한 135 mΩ 조건에서 계산한 X61 3접점 입력 복귀 여유는 +5.480 mV다. 같은 PCB에서 WSON 온저항 140 mΩ를 적용하면 +3.131 mV, 150 mΩ를 적용하면 −1.578 mV다. 기존 도면과 저항을 유지할 수 있는 상면 이설을 우선 검토한다. [TI Table 6-4·6-5](https://www.ti.com/lit/ds/symlink/tps2553.pdf#page=6) · [입력 조건 및 계산](data/a3-routed-input.json)

U2의 저상 후보 `TPS259470ARPWR`는 높이 최대 1.00 mm, 최대 온저항 45 mΩ, 상시 역류 차단, 조정식 전류 제한 및 open-drain FAULT를 제공한다. 현행 동박에서 소자 온저항만 대입한 X61 3접점 복귀 여유는 +47.076 mV이고 B1 5접점 조건에서는 +50.713 mV다. R_ILM 3.92 kΩ의 계산상 공칭 한도는 0.850 A다. 부품 데이터시트의 한계값은 인접한 0.50 A와 1.007 A 시험점에 제시되므로 0.850 A에서 기존 부품과 같은 한계 범위라고 가정할 수 없다. DVDT, 시동 중 foldback, 전원 감소 시 차단, 역전압 FAULT와 100 ms 안의 PCIe 기동을 다시 검증해야 한다. RPW의 5·6번 전류 랜드를 수용하도록 시험 PCB에서 전원·FAULT와 인접 저속 배선을 다시 그렸다. 8층에서 ERC·DRC·미연결·회로도 대조는 0건이고 추가 배선은 수평·수직·45°다. 변경된 동박 저항까지 반영한 전원 재기동 여유는 X61 3접점 **+44.105 mV**, B1 5접점 **+47.749 mV**다. PCIe·REFCLK·USB 기준면 검토 창 24개에서 중심선 아래 공백과 창 면적의 공백은 늘지 않았다. [TI 전기 특성·RPW 도면](https://www.ti.com/lit/ds/symlink/tps25947.pdf) · [DigiKey 품번](https://www.digikey.com/en/products/detail/texas-instruments/TPS259470ARPWR/14123984)

시험판의 C167은 680 pF이며 TI의 전형 슬루율 식에서 약 2.94 V/ms다. 76.52 µF 명목 부하에 약 0.225 A, C167 −5%와 출력 커패시터 +20%가 겹치면 약 0.284 A의 커패시터 충전 전류가 계산된다. 이 수치에는 foldback 동작과 기동 중 벅·호스트의 응답이 포함되지 않는다. 기존 1 µF C19의 배선은 U2 입력 패드에서 약 3.53 mm이며, RPW의 IN–GND 바로 옆에서 연결하는 바이패스 배치를 검토 중이다. 낮은 높이의 U2 후보는 현행 제조 ZIP에 반영하기 전 이 배치와 기동 조건을 확인한다. [TI §7.3.4·§8.4.1](https://www.ti.com/lit/ds/symlink/tps25947.pdf) · [C167 용량·공차](https://www.murata.com/-/media/webrenewal/tool/library/common-pdf/static-model/component-list-s-mlcc-2608.ashx?cvid=20261106010000000000&la=en-us#page=168)

## 삽입부·체결부·USB-C

- **접점 끝단.** 모델에 포함된 상면 몸체의 최인접 부품은 R5로 끝단에서 4.900 mm다. 하면은 R120 5.700 mm, R22 5.910 mm, U22 6.020 mm다. R120의 명목 여유는 F1 규격 5.10 mm 대비 0.600 mm, 소켓 몸체를 5.60 mm로 가정하면 0.100 mm다. 5.60 mm 가정은 소켓 업체와 실제 보드 확인 대상이며 실장 외곽을 포함한 KiCad의 보수적 범위는 5.455 mm부터 시작한다. [Full-Mini 무부품 구역](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=19) · [기존 실장 외곽 좌표](data/a3-mechanical-clearance.json)
- **고정홀.** Ø2.60 mm 두 NPTH 중심에 놓은 5.80 mm 사각 구역과 STEP 몸체의 최소 간격은 왼쪽 R133 0.515 mm, 오른쪽 U30 0.500 mm다. 이 수치는 몸체 바운딩 박스 기준이다. 이전에 확인한 왼쪽 R133 조립 외곽은 0.060 mm 여유다. 실물 나사 머리·와셔와 스탠드오프를 확인할 때 이 두 값을 함께 사용한다. [5.80 mm 체결 구역 도면](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=19) · [실장 외곽과 동박 감사](data/a3-mechanical-clearance.json)
- **J3.** 최신 조립 STEP에서 금속 쉘의 최저점은 하면 라미네이트 바깥으로 0.3512 mm, 하면 부품 착좌면 아래로 0.2662 mm다. 앞서 기록한 0.385 mm는 별도의 명목 1.0 mm J3 조립 모델에서 잰 값이다. X61 실측에는 카드가 기울어진 삽입 중의 공간과 체결 후 공간을 모두 기록한다. 외부 USB-C 케이블은 카드를 꺼낸 상태에서 연결한다. [Hirose 공식 모델 근거](3d-review.md#j3-usb-c--hirose-공식-모델)

## 재현 자료

OpenCascade에서 269개 실장 모델을 직접 불러와 참조번호를 CPL에 대조하고, STEP의 라미네이트와 모델 착좌면을 따로 사용했다. J1과 J2는 구리 접점 구조다. J3처럼 양면에 걸치는 부품의 돌출량은 양면을 확인했다. 부품 몸체를 비교하므로 커넥터 삽입 각도, 휨, 절연 시트와 실장 공차는 X61에서 측정한다. [위치와 높이 그림](../review/a3-direct-monitor/a3-x61-fit.svg) · [부품별 모델 좌표와 출처](data/a3-x61-fit.json) · [STEP 검사 스크립트](../scripts/check_a3_x61_fit.py)
