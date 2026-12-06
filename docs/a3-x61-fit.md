# A3 X61 WWAN 장착 검토

현행 A3의 하면 IC 4개는 발주 품번 도면의 최대 높이 1.45 mm가 PCI Express Mini Card의 1.35 mm 한도를 0.10 mm 넘는다. 장착 승인에는 패키지·배치 수정과 X61 하부 실측이 필요하다. Lenovo의 HMM 제1100절 계열 도면은 WWAN/Turbo Memory 슬롯과 X61/X61s의 M2 × 2.5 mm 웨이퍼헤드 나사 두 개 및 0.157 N·m 권장 토크를 명시한다. 실제 소켓과 PCB 하부 구조물의 높이는 별도로 측정한다. [Mini Card Figure 2-6](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=18) · [Lenovo HMM](https://thinkpads.com/support/hmm/hmm_pdf/42x3550_04.pdf#page=83)

## 실장 높이와 수정 방향

| 부품 | 현행 발주 품번 | 현행 STEP | 도면 최대 | 수정 경로 |
| --- | --- | ---: | ---: | --- |
| U2·U31 | TPS2553DBVR | 1.550 mm | 1.450 mm | 같은 품번을 상면으로 이설하는 안과 DRV 0.80 mm 패키지로 바꾸는 안을 비교한다. DRV를 쓰면 EN·FAULT 핀과 노출 패드 처리, 온도별 최대 RON 변경을 반영하고 슬롯·USB 입력 여유를 재계산한다. [TI 데이터시트](https://www.ti.com/lit/ds/symlink/tps2553.pdf) |
| U8 | TPS3808G18DRVR | 0.820 mm | 0.800 mm | WSON을 현행 PCB와 BOM에 반영했다. 데이터시트 기준 하면 한도까지 0.550 mm 여유다. [TI 핀 표와 패키지 도면](https://www.ti.com/lit/ds/symlink/tps3808.pdf) |
| U14 | 93LC56BT-I/OT | 1.550 mm | 1.450 mm | 같은 128×16 Microwire EEPROM의 2×3 mm DFN 계열 또는 상면 이설을 검토한다. DFN 선택 시 핀 번호와 NC·EP 처리, FT232H 연결을 다시 확인한다. [Microchip SOT-23 도면](https://ww1.microchip.com/downloads/en/DeviceDoc/21794b.pdf#page=14) · [DFN 품번](https://www.digikey.com/en/products/detail/microchip-technology/93LC56BT-I-MC/857484) |
| U40 | TPS22918DBVR | 1.550 mm | 1.450 mm | 상면 이설을 우선 검토한다. VBUS/OUT·CT·QOD 경로를 다시 배선하고 브리지 돌입전류 및 출력 방전 조건을 대조한다. [TI 부품 정보](https://www.ti.com/product/TPS22918/part-details/TPS22918DBVR) |

C94와 C132·C133·C137·C138·C139의 KiCad 공용 0805 모델은 1.250 mm로 표시된다. 두 발주 품번의 몸체 두께는 0.85 ± 0.10 mm다. 최대 몸체 0.95 mm 기준으로 하면 한도까지 0.40 mm가 남는다. 패키지 도면 최대 높이와 STEP 공용 모델의 형상을 각각 기록했고, 최종 장착 판정에는 납땜 및 기판 공차와 굽힘을 적용한다. [Samsung 4.7 µF 품번](https://weblib.samsungsem.com/mlcc/mlcc-ec-data-sheet.do?partNumber=CL21A475KOCLRN) · [Samsung 22 µF 품번](https://product.samsungsem.com/mlcc/CL21A226MOCLRN.do)

U8의 핀은 `1 VIN_PROTECTED`, `2 IO_1V8`, `3 CT_U8_RESET`, `4 ALL_RAILS_OK`, `5 GND`, `6 PROGRAM_N`, `7 EP/GND`다. C152의 130 pF는 유지하고 U8의 남서쪽으로 옮겼다. CT는 B.Cu 0.125 mm의 수평·수직·45°로 1.930 mm를 연결하며 비아는 없다. In6 기준면이 중심선 전 구간을 덮는다. 인접 동박 비교 창의 커버리지는 94.53%에서 84.75%로 줄었으며 CT 기생 용량과 리셋 지연은 실물에서 측정한다. U8 EP의 페이스트 개구 두 곳은 구리 랜드의 약 62.0%를 덮는다. U8.7 두 곳과 C152.2 한 곳의 기존 관통 비아를 IPC-4761 Type VII 충전·평탄화·캡 목록에 추가했다. [배선 전후 확대](../review/a3-direct-monitor/a3-u8-wson-comparison.png) · [넷리스트·CAM 대조](data/a3-u8-wson-review.json) · [TI Table 5-1과 DRV0006A 도면](https://www.ti.com/lit/ds/symlink/tps3808.pdf)

## 삽입부·체결부·USB-C

- **접점 끝단.** 모델에 포함된 상면 몸체의 최인접 부품은 R5로 끝단에서 4.900 mm다. 하면은 R120 5.700 mm, R22 5.910 mm, U22 6.020 mm다. R120의 명목 여유는 F1 규격 5.10 mm 대비 0.600 mm, 소켓 몸체를 5.60 mm로 가정하면 0.100 mm다. 5.60 mm 가정은 소켓 업체와 실제 보드 확인 대상이며 실장 외곽을 포함한 KiCad의 보수적 범위는 5.455 mm부터 시작한다. [Full-Mini 무부품 구역](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=19) · [기존 실장 외곽 좌표](data/a3-mechanical-clearance.json)
- **고정홀.** Ø2.60 mm 두 NPTH 중심에 놓은 5.80 mm 사각 구역과 STEP 몸체의 최소 간격은 왼쪽 R133 0.515 mm, 오른쪽 U30 0.500 mm다. 이 수치는 몸체 바운딩 박스 기준이다. 이전에 확인한 왼쪽 R133 조립 외곽은 0.060 mm 여유다. 실물 나사 머리·와셔와 스탠드오프를 확인할 때 이 두 값을 함께 사용한다. [5.80 mm 체결 구역 도면](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=19) · [실장 외곽과 동박 감사](data/a3-mechanical-clearance.json)
- **J3.** 최신 조립 STEP에서 금속 쉘의 최저점은 하면 라미네이트 바깥으로 0.3512 mm, 하면 부품 착좌면 아래로 0.2662 mm다. 앞서 기록한 0.385 mm는 별도의 명목 1.0 mm J3 조립 모델에서 잰 값이다. X61 실측에는 카드가 기울어진 삽입 중의 공간과 체결 후 공간을 모두 기록한다. 외부 USB-C 케이블은 카드를 꺼낸 상태에서 연결한다. [Hirose 공식 모델 근거](3d-review.md#j3-usb-c--hirose-공식-모델)

## 재현 자료

현행 리뷰 ZIP의 STEP SHA와 PCB SHA를 먼저 대조했다. OpenCascade에서 269개 실장 모델을 직접 불러와 참조번호를 CPL에 대조하고, STEP의 라미네이트와 모델 착좌면을 따로 사용했다. J1과 J2는 구리 접점 구조다. J3처럼 양면에 걸치는 부품의 돌출량은 양면을 확인했다. 부품 몸체를 비교하므로 커넥터 삽입 각도, 휨, 절연 시트와 실장 공차는 X61에서 측정한다. [위치와 높이 그림](../review/a3-direct-monitor/a3-x61-fit.svg) · [부품별 모델 좌표와 출처](data/a3-x61-fit.json) · [STEP 검사 스크립트](../scripts/check_a3_x61_fit.py)
