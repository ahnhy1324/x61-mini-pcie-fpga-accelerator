# A3 U2 저상형 시험판과 X61 첫 기동 조건

U2를 TI TPS259470ARPWR로 바꾸고 Sheet 2와 8층 PCB를 갱신했다. 조립 STEP의 U2 높이는 **1.00 mm**로 하면 한도 1.35 mm까지 **0.35 mm**가 남는다. C167 680 pF는 보호 출력의 상승 속도를 설정하고, C168 220 nF는 하면에서 IN–GND의 바이패스를 보강한다. IO_OK 비아를 0.30 mm 옮겼다. 카드 실물 삽입 여유는 X61 소켓과 하부 섀시에서 확인한다. [TI 전기 특성과 RPW0010A 도면](https://www.ti.com/lit/ds/symlink/tps25947.pdf) · [TDK C168 규격](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C0603X6S1A224K030BC)

[시험판 KiCad·회로도·3D·Gerber·Drill·IPC-D-356·BOM/CPL](../review/a3-direct-monitor/A3-U2-LOW-PROFILE-ENGINEERING.zip) · [Sheet 2 확대](../review/a3-direct-monitor/a3-u2-low-profile-schematic.png) · [하면 Gerber 확대](../review/a3-direct-monitor/a3-u2-low-profile-cam.png) · [하면 조립 3D 확대](../review/a3-direct-monitor/a3-u2-low-profile-3d.png)

## 전기·제조 검사

- KiCad 9.0.7의 17장 ERC, PCB DRC, 미연결, 회로도–PCB 대조는 각각 0건이다. U2·C167·C168의 핀 변경을 제외한 XML 넷리스트의 핀 집합은 기존 A3와 같다. R13에는 3.92 kΩ을 적용했다. 추가 배선은 수평·수직·45°이며 전체 비정형 직선은 461개에서 451개로 줄었다. 두 트랙 접합의 45.1° 초과 굽힘은 0곳이다. PCIe·REFCLK·USB 기준면 창 24곳의 중심선 공백과 창 안의 비접지 면적은 같다.
- TI의 2 × 2 mm 도면으로 단자 10개의 STEP를 만들었다. 모델의 단자가 각각 대응하는 KiCad 구리 랜드 안에 든다. B.Cu·B.Mask의 U2 플래시는 각각 14개로, 모서리 L 랜드 네 곳이 두 플래시씩이다. B.Paste의 U2 스텐실 플래시 16개와 C167·C168의 하면 랜드를 원본과 맞췄다. 조립 STEP과 CPL의 실장 대상은 각각 271개다.
- 새 거버 15개와 PTH·NPTH를 독립 파서로 다시 읽었다. U1 동박과 마스크 각 381개, 외곽 및 드릴·장공 653개를 대조했다. IPC-D-356 비아 647개의 솔더마스크 필드는 PCB의 양면 텐팅 설정과 맞췄다. Type VII 대상 좌표는 168개다. 새 좌표는 U2.8·R136.1·TP36.1이며 이동 전 TP36.1 위치는 목록에서 제거됐다. [넷·실장 좌표·CAM·전원 계산](data/a3-u2-low-profile.json)

## 입력 복귀와 PCIe

85°C 동박 모델의 전원 복귀 여유는 3.003 V 기준 X61 3접점에서 **+5.48 → +44.37 mV**, B1 5접점에서 **+9.23 → +48.01 mV**다. 계산 부하는 각각 0.4434 A와 0.4428 A다. R13의 명목 전류 제한은 0.850 A이며, TI가 다른 저항값에서 보증한 한계값을 이 값의 보증 공차로 쓰지 않았다. [TI Table 6.5와 식 7](https://www.ti.com/lit/ds/symlink/tps25947.pdf)

B1의 JP1, R7, 캐리어 동박과 접촉 저항을 함께 넣은 계산에서 JP1 3.3165 V, 5접점 55 mΩ 조건의 R7은 0.405 A이고 NT8 복귀 여유는 +331 mV다. JP1을 3.003 V로 낮춘 경우는 R7 0.452 A, NT8 복귀 여유 +4.98 mV다. 캐리어에 전압 여유를 확보하고 R7에서 실제 돌입 전류를 확인한다.

C167을 680 pF로 두면 TI 전형식의 출력 슬루율은 약 2.94 V/ms다. 76.52 µF 부하의 커패시터 전류는 명목 0.225 A, C167 −5%와 출력 용량 +20%를 적용하면 0.284 A다. 전형 슬루율로 2.839 V까지 약 0.97 ms이며 여기에 eFuse 기동 지연이 더해진다. 입력 UVP, 호스트 전압 상승, 전류 제한 foldback 및 벅 기동은 시제품에서 확인한다. [TI §6.7·§7.3.5](https://www.ti.com/lit/ds/symlink/tps25947.pdf)

기존 A3의 보수적 아날로그 지연 모델 92.288 ms와 SPI 데이터 전송 예 22.429–27.319 ms를 적용하면 120 ms Detect 비교 시점까지 0.394–5.283 ms가 남는다. 새 eFuse의 약 0.97 ms 상승 구간 전부가 추가된다고 놓으면 −0.57–+4.32 ms가 된다. 이는 기존 스위치와 비교한 확정 지연이 아니며, 호스트 전원·eFuse·FPGA 초기화가 겹치는 구간과 실제 설정 데이터 길이는 계측이 필요하다. 과전류·열 보호 후 eFuse의 전형적인 재시도 110 ms도 정상 첫 기동 경로와 구분한다. X61에서는 TP33·TP7·TP35·TP1·TP3와 카드의 PERST#·REFCLK를 동시에 기록한다. [기동 모델과 호스트 기준](power-startup-timing.md) · [A3·B1 계측 절차](a3-b1-bring-up.md)

현행 공개 제조 견적은 기존 U2가 들어간 A3에 해당한다. 이 시험판의 출력은 첫 기동·실물 장착 및 제조사 공정 검토에 사용한다.
