# A3 X61 WWAN 장착 검토

현행 A3의 하면 IC 4개는 발주 품번 도면의 최대 높이 1.45 mm가 PCI Express Mini Card의 1.35 mm 한도를 0.10 mm 넘는다. 장착 승인에는 패키지·배치 수정과 X61 하부 실측이 필요하다. Lenovo의 HMM 제1100절 계열 도면은 WWAN/Turbo Memory 슬롯과 X61/X61s의 M2 × 2.5 mm 웨이퍼헤드 나사 두 개 및 0.157 N·m 권장 토크를 명시한다. 실제 소켓과 PCB 하부 구조물의 높이는 별도로 측정한다. [Mini Card Figure 2-6](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=18) · [Lenovo HMM](https://thinkpads.com/support/hmm/hmm_pdf/42x3550_04.pdf#page=83)

## 실장 높이와 수정 방향

| 부품 | 현행 발주 품번 | 현행 STEP | 도면 최대 | 수정 경로 |
| --- | --- | ---: | ---: | --- |
| U2·U31 | TPS2553DBVR | 1.550 mm | 1.450 mm | DRV 0.80 mm 후보의 핀·전압강하를 검토했다. U2는 X61 입력 복귀 여유 때문에 상면 이설 또는 입력 경로 재설계가 필요하다. U31은 USB 분기의 DRV 국부 배치를 검토한다. [TI 핀 배정과 전기 특성](https://www.ti.com/lit/ds/symlink/tps2553.pdf#page=4) |
| U8 | TPS3808G18DRVR | 0.820 mm | 0.800 mm | WSON을 현행 PCB와 BOM에 반영했다. 데이터시트 기준 하면 한도까지 0.550 mm 여유다. [TI 핀 표와 패키지 도면](https://www.ti.com/lit/ds/symlink/tps3808.pdf) |
| U14 | 93LC56BT-I/OT | 1.550 mm | 1.450 mm | 동일 128×16 EEPROM의 `93LC56BT-I/MNY` TDFN-8을 시험했다. 최대 높이는 0.80 mm다. 아래 상면 배치에는 VCC·GND·EP 연결이 들어갔고 네 Microwire 신호의 배선이 남아 있다. [Microchip 핀표·패키지 도면](https://ww1.microchip.com/downloads/aemDocuments/documents/MPD/ProductDocuments/DataSheets/93AA56X-93LC56X-93C56X-2-Kbit-Microwire-Compatible-Serial-EEPROM-Data-Sheet.pdf) |
| U40 | TPS22918DBVR | 1.550 mm | 1.450 mm | 현행 부품의 상면 이설을 우선 검토한다. STDFN 저상 후보를 검토했으며 아래에 USB 전원 투입·차단 순서의 차이를 기록했다. [TI 부품 정보](https://www.ti.com/product/TPS22918/part-details/TPS22918DBVR) |

C94와 C132·C133·C137·C138·C139의 KiCad 공용 0805 모델은 1.250 mm로 표시된다. 두 발주 품번의 몸체 두께는 0.85 ± 0.10 mm다. 최대 몸체 0.95 mm 기준으로 하면 한도까지 0.40 mm가 남는다. 패키지 도면 최대 높이와 STEP 공용 모델의 형상을 각각 기록했고, 최종 장착 판정에는 납땜 및 기판 공차와 굽힘을 적용한다. [Samsung 4.7 µF 품번](https://weblib.samsungsem.com/mlcc/mlcc-ec-data-sheet.do?partNumber=CL21A475KOCLRN) · [Samsung 22 µF 품번](https://product.samsungsem.com/mlcc/CL21A226MOCLRN.do)

U8의 핀은 `1 VIN_PROTECTED`, `2 IO_1V8`, `3 CT_U8_RESET`, `4 ALL_RAILS_OK`, `5 GND`, `6 PROGRAM_N`, `7 EP/GND`다. C152의 130 pF는 유지하고 U8의 남서쪽으로 옮겼다. CT는 B.Cu 0.125 mm의 수평·수직·45°로 1.930 mm를 연결하며 비아는 없다. In6 기준면이 중심선 전 구간을 덮는다. 인접 동박 비교 창의 커버리지는 94.53%에서 84.75%로 줄었으며 CT 기생 용량과 리셋 지연은 실물에서 측정한다. U8 EP의 페이스트 개구 두 곳은 구리 랜드의 약 62.0%를 덮는다. U8.7 두 곳과 C152.2 한 곳의 기존 관통 비아를 IPC-4761 Type VII 충전·평탄화·캡 목록에 추가했다. [배선 전후 확대](../review/a3-direct-monitor/a3-u8-wson-comparison.png) · [넷리스트·CAM 대조](data/a3-u8-wson-review.json) · [TI Table 5-1과 DRV0006A 도면](https://www.ti.com/lit/ds/symlink/tps3808.pdf)

## U14 TDFN 상면 배치 시험

Microchip의 고정 16비트 TDFN 핀에 `1 CS`, `2 CLK`, `3 DI`, `4 DO`, `5 GND`, `8 VCC`를 연결했다. 6·7은 개별 NC, EP(9)는 GND다. 시험 회로도에서 ERC 0건을 확인했고, XML 넷리스트에서 U14 외의 모든 기능 연결을 현행 A3와 대조했다. 시험 PCB는 위에서 본 좌표 `(116.50, 89.20) mm`에 180°로 배치했다. 기존 하면 위치에 TDFN을 놓으면 `CFG2`, `SPI_CS_N`, `/debug/DONE_BUF`, `USB_EEDATA` 비아와 간섭한다. [Microchip 핀 배정 및 MN 도면](https://ww1.microchip.com/downloads/aemDocuments/documents/MPD/ProductDocuments/DataSheets/93AA56X-93LC56X-93C56X-2-Kbit-Microwire-Compatible-Serial-EEPROM-Data-Sheet.pdf#page=32) · [FT232H EEPROM 조건](https://ftdichip.com/wp-content/uploads/2024/09/DS_FT232H.pdf#page=49)

상면 후보에서 3.3 V 본선을 **0.30 mm 일정 폭**으로 패키지 남쪽에 다시 그렸고 GND는 EP를 거쳐 `(117.15, 89.00) mm`의 관통 비아로 FT232H 접지 랜드에 연결했다. 이 홀은 양면 실장 랜드와 겹쳐 via-in-pad 충전·평탄화·캡이 필요하다. U14의 VCC·GND·EP는 연결됐으며 패드·동박·홀의 DRC 오류와 회로도 대조 문제는 0건이다. 미연결 4건은 U14의 CS·CLK·DI·DO이며 실크 경고 4건도 남아 있다. 시험판은 배선 경로 검토 상태다. [현행 PCB와 패키지·전원 시험 확대](../review/a3-direct-monitor/a3-u14-top-placement-study.png)

## 입력 스위치의 저상 패키지 검토

`TPS2553DRVR`의 핀은 `1 OUT`, `2 ILIM`, `3 FAULT_N`, `4 EN`, `5 GND`, `6 IN`, `7 EP/GND`다. TPS2553의 Active High와 자동 복귀를 유지하는 품번이다. TI 최대 온저항은 DBV 135 mΩ, DRV 140 mΩ(105°C) / 150 mΩ(125°C)다. 아래 값은 **현행 동박과 전원 조건에서 스위치 온저항만 바꾼 계산**이다. 새 랜드와 인출의 동박 저항은 아직 포함하지 않았다. [TI Table 6-4·6-5 및 DRV 도면](https://www.ti.com/lit/ds/symlink/tps2553.pdf#page=6) · [현행 입력 계산 조건](data/a3-routed-input.json) · [현행 USB 계산 조건](data/a3-usb-envelope-review.json)

| 검토 조건 | DBV 135 mΩ | DRV 140 mΩ | DRV 150 mΩ |
| --- | ---: | ---: | ---: |
| U2, X61 3접점 부하 시 입력 복귀 여유 | +5.480 mV | +3.131 mV | −1.578 mV |
| U2, B1 5접점 부하 시 입력 복귀 여유 | +9.228 mV | +6.886 mV | +2.189 mV |
| U31, USB 입력 4.75 V에서 U32 입력 전압 | 4.574 V | 4.571 V | 4.564 V |
| U31, USB 입력 4.40 V에서 U32 입력 전압 | 4.213 V | 4.209 V | 4.201 V |

U31 계산은 3.3 V에서 0.70 A, 벅 효율 75% 조건이다. 4.40 V 입력에서는 현행 DBV부터 U32의 4.399 V PWM 정확도 조건 아래에 있다. U2는 105°C 상한에서도 현행 복귀 여유가 2.349 mV 줄어든다. 두 위치에서 기존 SOT-23의 인출만 지우고 DRV를 놓은 시험은 외부 넷의 동박과 겹쳐 국부 재배치가 필요하다.

U40의 `SLG59M1658VTR`은 1.0 × 1.6 mm STDFN이고 높이는 공칭 0.55 mm, 최대 0.60 mm다. 외부 램프 커패시터와 내부 방전을 제공한다. 브리지 4.8 µF에서 방전 저항 100–300 Ω를 적용한 90→10%의 무부하 RC 계산은 1.05–3.16 ms다. 제조사는 VDD·드레인 안정 후 ON을 올리는 순서를 제시한다. 현행 U40은 ON과 IN이 모두 VBUS에 묶여 있어 해당 순서를 만족하려면 제어 회로를 추가해야 한다. 출력 커패시터를 바꾸면 USB 돌입을 다시 검증해야 한다. [Renesas 패키지 도면](https://www.renesas.com/en/document/dst/slg59m1658v-datasheet#page=12) · [Renesas 전원 순서](https://www.renesas.com/en/document/dst/slg59m1658v-datasheet#page=10) · [현행 USB 브리지 전원](usb-c-hardware-design.md#전원-허용-조건과-전류)

## 삽입부·체결부·USB-C

- **접점 끝단.** 모델에 포함된 상면 몸체의 최인접 부품은 R5로 끝단에서 4.900 mm다. 하면은 R120 5.700 mm, R22 5.910 mm, U22 6.020 mm다. R120의 명목 여유는 F1 규격 5.10 mm 대비 0.600 mm, 소켓 몸체를 5.60 mm로 가정하면 0.100 mm다. 5.60 mm 가정은 소켓 업체와 실제 보드 확인 대상이며 실장 외곽을 포함한 KiCad의 보수적 범위는 5.455 mm부터 시작한다. [Full-Mini 무부품 구역](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=19) · [기존 실장 외곽 좌표](data/a3-mechanical-clearance.json)
- **고정홀.** Ø2.60 mm 두 NPTH 중심에 놓은 5.80 mm 사각 구역과 STEP 몸체의 최소 간격은 왼쪽 R133 0.515 mm, 오른쪽 U30 0.500 mm다. 이 수치는 몸체 바운딩 박스 기준이다. 이전에 확인한 왼쪽 R133 조립 외곽은 0.060 mm 여유다. 실물 나사 머리·와셔와 스탠드오프를 확인할 때 이 두 값을 함께 사용한다. [5.80 mm 체결 구역 도면](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=19) · [실장 외곽과 동박 감사](data/a3-mechanical-clearance.json)
- **J3.** 최신 조립 STEP에서 금속 쉘의 최저점은 하면 라미네이트 바깥으로 0.3512 mm, 하면 부품 착좌면 아래로 0.2662 mm다. 앞서 기록한 0.385 mm는 별도의 명목 1.0 mm J3 조립 모델에서 잰 값이다. X61 실측에는 카드가 기울어진 삽입 중의 공간과 체결 후 공간을 모두 기록한다. 외부 USB-C 케이블은 카드를 꺼낸 상태에서 연결한다. [Hirose 공식 모델 근거](3d-review.md#j3-usb-c--hirose-공식-모델)

## 재현 자료

현행 리뷰 ZIP의 STEP SHA와 PCB SHA를 먼저 대조했다. OpenCascade에서 269개 실장 모델을 직접 불러와 참조번호를 CPL에 대조하고, STEP의 라미네이트와 모델 착좌면을 따로 사용했다. J1과 J2는 구리 접점 구조다. J3처럼 양면에 걸치는 부품의 돌출량은 양면을 확인했다. 부품 몸체를 비교하므로 커넥터 삽입 각도, 휨, 절연 시트와 실장 공차는 X61에서 측정한다. [위치와 높이 그림](../review/a3-direct-monitor/a3-x61-fit.svg) · [부품별 모델 좌표와 출처](data/a3-x61-fit.json) · [STEP 검사 스크립트](../scripts/check_a3_x61_fit.py)
