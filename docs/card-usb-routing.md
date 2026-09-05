# A3 USB 고속선 및 12 MHz 발진자 배선

[route_card_usb.py](../scripts/route_card_usb.py)의 `prepare(board)`는 메모리의 보드에 USB 배선을 추가한다. J3와 FPGA/카드 엣지는 고정하고, FT232H·ESD·0Ω 링크·발진자는 실제 courtyard를 기준으로 별도 배치한다. USB 외 기존 배선을 삭제하거나 변경하지 않는다. 고속선 단계 다음, GND 및 나머지 지원 배선 단계 이전에 호출한다.

## J3 → ESD → FT232H

Hirose CX90M의 PCB 접점은 A7/B6/B7/A6 순서로 interleave되어 있다. D+ 복제 접점을 F.Cu에서 모아 공통 via 하나로 B.Cu로 옮기고, D−는 두 복제 접점을 각각 dogbone via로 B.Cu로 옮겨 합친다. 한 삽입 방향에서 실제로 신호를 전달하는 D+/D− 경로는 각각 via 하나를 지난다. 두 D− via의 drill은 SMT land 끝 밖에 있으며 이 신호 via들은 via-in-pad가 아니다.

D4 TPD4E05U06의 pin10→1은 D+, pin9→2는 D−, pin7→4와 pin6→5는 CC1/CC2의 PCB 관통 배선이다. 이들 NC pad는 데이터시트가 선택적 straight-through routing 용도로 허용한 단자이며, schematic에서도 passive와 같은 net으로 변경했다. 실제 연결은 D4 내부 단락을 가정하지 않고 PCB copper로 만든다. [TI TPD4E05U06 핀 기능과 layout](https://www.ti.com/lit/ds/symlink/tpd4e05u06.pdf)

결합된 외층 구간은 trace 폭 **0.143 mm**, edge gap **0.150 mm**를 사용한다. connector 접점·ESD pad·0402 저항·QFN pad에서는 국소적으로 간격이 벌어진다. R44/R45는 같은 높이의 대칭적인 0Ω 링크다. 명목 90Ω 배선 치수와 land/via 불연속을 구분하며 실제 채널의 TDR·eye 측정 결과로 표현하지 않는다.

## 실제 copper에서 다시 계산한 경로

`verify(board)`는 waypoint 상수나 준비 단계의 길이 보고를 재사용하지 않는다. 로드한 PCB의 track/via와 pad 좌표로 그래프를 만들고, 두 삽입 방향의 최단 활성 경로를 독립적으로 계산한다. 다음 수치는 USB 배선 후보의 readback 결과다.

| 삽입 방향 | 활성 접점 | D+ / D− 길이 | Skew | 각 활성 경로의 via |
| --- | --- | --- | --- | --- |
| A | A6 / A7 | 7.919987 / 7.919987 mm | 0 mm | 1 / 1 |
| B | B6 / B7 | 7.919987 / 7.919987 mm | 0 mm | 1 / 1 |

길이는 J3 **PCB pad 중심**부터 U11 pad 중심까지의 copper centerline, 명목 1.0 mm through-via 통과 길이, 0Ω 부품 pad 중심 간격을 포함한다. 커넥터 내부 접촉자·케이블·실장 공차는 포함하지 않는다. 미사용 접점에서 분기점까지의 stub는 D+ 각각 1.524975 mm, D− 각각 2.304975 mm이며 D− 값에는 via 통과 길이가 포함된다. 두 방향 모두 0.127 mm 이하의 skew와 동일 via 개수를 assertion으로 검사한다.

USB_PORT net는 분기를 포함하므로 모든 branch copper의 합계를 두 극성의 활성 지연으로 비교하지 않는다. FT 쪽 USB_DP/USB_DM에는 두 net만 대상으로 한 skew 규칙을 적용하고, PORT는 위 방향별 경로 검사로 보완한다. PCIe·REFCLK의 일반 규칙은 KiCad의 `within_diff_pairs`를 사용해 서로 다른 pair를 하나의 bus로 비교하지 않는다. [KiCad skew 규칙 정의](https://docs.kicad.org/doxygen/panel__setup__rules__help__2constraints_8h.html)

## 발진자와 실크

Y1은 FT232H의 XI/XO 핀 가까운 B.Cu에 두고 두 crystal 신호를 같은 면에서 연결한다. C107/C108 load-cap 분기를 포함한 copper centerline 총길이는 XI 4.958137 mm, XO 5.967132 mm다. 두 신호는 differential pair가 아니므로 서로 길이를 맞추기 위해 불필요한 배선을 추가하지 않는다. load-cap과 crystal case의 GND 연결은 이어지는 GND 지원 배선에서 검사한다. [FT232H 데이터시트](https://www.ftdichip.cn/Support/Documents/DataSheets/ICs/DS_FT232H.pdf)

Y1의 `x61:Crystal_ABM8N_3225_USB`는 KiCad stock 3225 footprint를 기반으로 하며 한 실크 선의 끝만 0.61 mm 짧게 했다. 이 변경으로 FT232H pin1 triangle과의 겹침을 없앴다. pad, mask, paste, courtyard, Fab pin1 chamfer 및 3D 모델은 원본과 같다. 커스텀 footprint로 등록하여 변경한 실크를 stock과 같은 파일인 것처럼 취급하지 않는다.

## 재검사 명령

KiCad 9의 Python에서 실제 라우팅 PCB를 읽기 전용으로 검사한다.

```powershell
& 'C:/Program Files/KiCad/9.0/bin/python.exe' scripts/route_card_usb.py --verify hardware/x61_accel/x61_accel.kicad_pcb --report build/card-routing/usb-graph-check.json
```

후보 검증에서는 zone refill 후 USB copper의 clearance, hole clearance, short, skew, courtyard 위반이 없음을 확인했다. 최종 보드에서는 전체 부품의 배치·실크, GND 지원 배선, 저속 라우터 결과를 합친 뒤 같은 검사를 다시 수행한다. 위 후보 수치는 전체 보드 배선 완료나 실물 USB 통신 시험 결과를 뜻하지 않는다.
