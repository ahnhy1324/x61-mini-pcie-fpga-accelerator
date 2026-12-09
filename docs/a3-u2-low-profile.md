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

## TMP303C 기동 시험

TMP303CDRLR은 전원 투입 직후 `THERMAL_FAULT_H`를 HIGH로 두고 온도 변환을 시작한다. Q1이 이를 받아 `INPUT_OK`를 LOW로 유지한다. 온도가 허용 범위에 들어와 센서가 LOW를 내고 U20의 입력 감시도 통과하면 R116이 `INPUT_OK`를 올린다. R167은 센서 출력이 열렸을 때 Q1 입력을 VIN 쪽으로 당긴다. U42는 기존 FPGA 아래의 DRL0006A 자리를 쓴다. C151 100 nF 및 FPGA 디커플링의 위치를 유지했다. Toshiba 도면에서 Q1의 핀은 1 게이트, 2 소스, 3 드레인이다. [TI TMP303 §7.5·§8.3](https://www.ti.com/lit/ds/symlink/tmp303.pdf#page=10) · [Toshiba Q1 핀과 전기 특성](https://toshiba.semicon-storage.com/info/docget.jsp?did=13823&prodName=SSM3K56MFV)

| 항목 | 시험 회로 |
| --- | --- |
| 고온 차단·복귀 | 명목 60°C / 50°C |
| 저온 차단·복귀 | 명목 −20°C / −10°C |
| 첫 온도 변환 | U42 공급이 1.4 V를 넘은 뒤 20–35 ms |
| U20 CT2 | C147 2.2 nF C0G ±2%, C166 DNP. 계산 6.957–12.426 ms |
| 아날로그 지연 소계 | 같은 시작 시점으로 비교하면 90.788 → 약 55.8 ms. 나머지 U20 두 단계에 명목식의 고정항을 더하면 약 56.8 ms |

센서와 CT2의 시작 전압은 다르다. 위 소계는 `max(35, 12.426) + (90.788 − 70.037)`로 비교한 값이다. eFuse 상승, 전원 레일 상승, FPGA 구성 및 링크 진입은 별도다. TI는 동작 중 후속 온도 변환 간격을 약 1초로 제시한다. 고온 투입과 정상 복귀에서 TP7과 TP35를 동시에 보고, 부하 중 센서 위와 FPGA 패키지 위 온도를 나란히 기록한다. 저전압 복귀에서는 잠깐의 `INPUT_OK` 펄스도 확인한다. Q1의 25°C 문턱 하한은 1 mA 시험의 0.4 V로 센서 LOW 최대 0.4 V와 맞닿는다. 91 kΩ 풀업에서 허용할 수 있는 전류가 훨씬 작으므로 `INPUT_OK` HIGH를 고온·저전압에서 실측하거나, 입력 LOW 규격에 여유가 있는 오픈드레인 반전 소자를 검토한다. [TI 전원 투입과 후속 변환](https://www.ti.com/lit/ds/symlink/tmp303.pdf#page=10) · [Toshiba 문턱과 전달 특성](https://toshiba.semicon-storage.com/info/docget.jsp?did=13823&prodName=SSM3K56MFV)

**배선과 제조 검토**는 ERC·DRC·회로도 대조·미연결 모두 0건이다. U42의 기존 출력 비아를 `THERMAL_FAULT_H`로 사용하고, R167을 Q1 옆으로 옮겼다. U20과 U4 쪽의 입력 허가망은 Q1 및 U22/R116 쪽까지 연속된다. 새 배선은 0.125/0.15 mm의 균일 폭과 수평·수직·45°를 사용한다. `THERMAL_FAULT_H`의 일부는 In1.Cu, `INPUT_OK`의 일부는 In6.Cu에서 배선했다. 포어 재충전 후 PCIe·REFCLK·USB의 기준면 검사 창 24곳을 대조했으며, 중심선 공백과 창 안의 비접지 면적이 기존 저상형 보드와 일치했다. 전체 접지 동박 면적은 In1에서 12.39 mm², In6에서 13.90 mm² 줄었고 기존 트랙과 비아를 포함한 양쪽 접지 동박은 각 층에서 한 영역으로 연결됐다. 이 비교는 PCB 기하 검사다. [넷과 검증 수치](data/a3-tmp303c-startup-trial.json)

독립 거버 재읽기에서 15개 레이어와 드릴·장공 656개를 대조했다. U1 구리·마스크 381개와 U42/Q1/R167의 랜드 6/3/2개가 PCB 좌표에 맞는다. C166은 미실장으로 표시하며 재시험용 구리·마스크 두 곳은 남기고 페이스트 개구는 제거했다. 새 관통 비아 3곳은 SMT 랜드 밖에 있다. CPL과 STEP의 실장 부품은 각각 272개이며, Q1은 Toshiba VESM 치수를 바탕으로 작성한 0.50 mm 명목 모델이다. [Toshiba 패키지 치수](https://toshiba.semicon-storage.com/ap-en/semiconductor/design-development/package/detail.VESM.html) · [시험판 하면 CAM 확대](../review/a3-direct-monitor/a3-tmp303c-cam.png) · [Sheet 15–16 벡터 PDF](../review/a3-direct-monitor/A3-TMP303C-sheets.pdf)

**[TMP303C 배선 완료 검토 ZIP](../review/a3-direct-monitor/A3-TMP303C-ROUTED-ENGINEERING.zip)**에서 시험판 KiCad 원본, 17장 회로도, Gerber·Drill·IPC-D-356, BOM/CPL, 조립 STEP과 검사 보고서를 함께 엽니다. 이 페이지 상단의 저상형 ZIP은 TMP302 열 보호 구성을 사용한다. TMP303C 시험판의 출도 전에는 Q1이 완전히 열릴 때 `INPUT_OK`가 실제 상승하는지, 고온 투입과 brownout 중 전체 I/O Enable이 LOW로 유지되는지, X61에서 첫 링크가 기동하는지 확인한다.
