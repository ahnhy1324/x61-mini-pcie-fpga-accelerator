# 디버깅 LED, NC, USB-C 외부 시험

## 사용 조건과 구현 상태

USB-C는 **카드를 X61에서 분리한 상태에서 카드 자체 포트에 연결하여 전원 공급·프로그래밍·디버깅**하는 용도다. 노트북에 장착한 채 USB 케이블을 연결하는 사용 조건을 전제로 하지 않는다. 외장 USB–JTAG 보드를 기본안으로 하지 않는다.

현재 CAD에 구현한 것은 LED 3개, 감시 버퍼 2개, 저항 3개, 바이패스 커패시터 2개와 debug 회로도다. USB-C와 그 전원·브리지 회로는 아래의 **추가 설계 검토안이며 아직 CAD에 추가하지 않았다**. 기존 PCB 및 새 LED 회로의 전체 배선도 미완료다.

## LED와 감시 회로

| 표시 | 부품 | 켜짐의 의미 | 꺼졌을 때 확인 |
|---|---|---|---|
| PWR | D1 / R31 1kΩ | 현재 슬롯 입력 전압 존재 | 입력 전압과 극성, LED 실장 |
| PG | D2 / R32 1kΩ | IO→core→aux 기동 사슬의 마지막 PG_AUX가 high | TP4/5, PG_CORE, 각 rail, 입력 제한 |
| DONE | D3 / R33 1kΩ | 구성 DONE 노드가 high | TP1/2/3, 플래시와 JTAG |

U10 `SN74LVC2G17DCKR`가 DONE/PG의 느린 open-drain 상승을 Schmitt 입력으로 받는다. U9 `SN74LVC2G06DCKR`는 그 출력을 반전하여 LED cathode를 sink한다. 두 IC는 1.8V를 쓰고 C84/C85 100nF로 바이패스한다. LED 전류는 3.3V 계통에서 공급하여 FPGA 구성 핀과 PG pull-up에 LED 부하를 직접 걸지 않는다. [TI Schmitt 버퍼](https://www.ti.com/lit/ds/symlink/sn74lvc2g17.pdf), [TI open-drain 드라이버](https://www.ti.com/lit/ds/symlink/sn74lvc2g06.pdf).

LED는 저전류 적색 0603 후보로, 최종 MPN과 약 1mA에서의 밝기는 선정 전이다. 3.3V, Vf=2.0V, sink=0.1V 가정 시 약 1.2mA다. 3.6V와 저항 -1%, Vf=0이라는 보수적 상한에서도 채널당 3.64mA로 드라이버의 1.65V/4mA 시험 조건 이내다. 실제 Vf·밝기·온도는 부품 선정 후 확인한다. 슬롯 소비 예산에는 세 LED와 버퍼를 합쳐 12mA를 추가 할당한다.

PWR와 PG는 FPGA 코드 없이 관찰할 수 있다. PG는 regulator 상태 표시이며 정밀 전압 감시나 완전한 brownout 보호가 아니다. TPS62822의 PG falling threshold보다 FPGA rail의 권장 동작 하한이 높을 수 있으므로 각 rail 전압과 과도 파형을 별도로 확인한다. DONE은 구성 신호 관측이며 PCIe 링크 성공이나 사용자 로직 정상 표시가 아니다. 전원 상승 중 잠깐의 점등, 미실장 FPGA의 pull-up만으로 DONE high가 되는 경우도 있어 LED만으로 합격 판정하지 않는다. USB 전원 회로를 구현할 때 PWR 공급점은 슬롯 입력에서 선택된 공통 3.3V 입력으로 옮긴다.

## NC 처리

현재 의도적 미연결은 **252개 핀**이다. 회로도의 파란 X인 `no_connect`와 PCB의 고유 `unconnected-...` net으로 처리되어 있다. FPGA의 미사용 일반 I/O, 실제 NC/RESERVED, 미사용 카드 기능 및 CT 개방 설정을 포함한다. [핀별 NC 목록](../hardware/x61_accel/nc-audit.csv)에 위치와 이유를 기록했다. `unused_io.kicad_sch`, `unused_io_2.kicad_sch`와 해당 부품의 로컬 시트에서 확인한다.

NC와 아직 연결해야 하는 미배선은 다르다. 검사 스크립트는 NC 목록의 각 핀이 실제 PCB에서도 고유 미연결 net인지 확인한다. 미사용 SERDES RX 입력은 자료에 따라 접지하고, 일반 미사용 I/O 전체를 임의로 접지하지 않는다.

## 측정 및 JTAG 절차

| 패드 | 신호 | 용도 |
|---|---|---|
| TP11 | GND | 저속 측정 기준 |
| TP7 / TP8 / TP9 / TP10 | VIN_PROTECTED / CORE_1V1 / IO_1V8 / RAW_2V5 | 약 3.3 / 1.101 / 1.800 / 2.496V 확인 |
| TP4 / TP5 | PG_IO / PG_AUX | 첫 단계 및 마지막 단계의 PG; 중간 PG_CORE는 U3 PG·R34·U5 EN 노드에서 확인 |
| TP6 | INPUT_FAULT_N | 입력 제한·고장 상태, low가 active |
| TP1 / TP2 / TP3 | PROGRAM_N / INIT_N / DONE | 구성 리셋 및 구성 상태 |

1. 배선·제조 검토를 완료한 조립품에서 전원 단락과 LED 극성을 확인한다. 현재 미완성 PCB를 바로 제작·통전하지 않는다.
2. 현 회로는 슬롯 또는 전류 제한된 Mini PCIe 시험 지그로 공급한다. USB 전원은 아직 구현 전이다. PWR, rail 값, PG 순서, PROGRAM_N 해제를 순서대로 측정한다.
3. J2의 1=VTREF, 2=GND, 3=TCK, 4=TMS, 5=TDI, 6=TDO에 **1.8V 대응 JTAG**를 연결한다. VTREF는 감지용이며 외부 전원 입력이 아니다. 앞면 상단의 `1` 표시로 방향을 확인하며 표준 케이블 핀 배열로 간주하지 않는다.
4. 하나의 프로그래머로 낮은 TCK부터 IDCODE/체인 검출을 확인한다. 전원 꺼진 대상에 JTAG를 구동하지 않는다. 향후 내장 브리지를 쓸 때는 J2를 동시에 구동하지 않도록 OE/선택 회로를 둔다.
5. PROGRAM_N을 open-drain 시험 지그로 잠시 low로 하여 재구성과 INIT_N/DONE 변화를 관찰한다. 신호를 외부 push-pull high로 강제하지 않는다.
6. 분리 상태의 USB 시험은 전원·구성·JTAG를 검증한다. 호스트 PCIe 링크는 별도 슬롯 시험에서 검증한다. 64비트 Linux 프로그래머의 실제 장치 지원과 체인 검출은 후속 검증 항목이며 이번에 FPGA 코드나 드라이버를 작성·실행하지 않았다.

## 카드 내 USB-C 추가안

구조: `USB-C → USB 2.0 브리지 → 방향 고정 3.3↔1.8V 변환 → FPGA JTAG`. USB는 FPGA bitstream 유무와 독립적으로 열거되어야 한다. 브리지 후보는 MPSSE JTAG를 제공하는 FT2232H다. 이 부품의 VCCIO는 2.97–3.63V이며 코어의 1.8V를 JTAG I/O 전압으로 혼동하면 안 된다. [FTDI MPSSE 자료](https://ftdichip.com/software-examples/mpsse-projects/), [FTDI 작성 데이터시트, TME 배포본 §5](https://www.tme.eu/Document/80a7b330537d6d3474d253e37f85f4f9/ft2232h.pdf).

| 추가 블록 | 설계 조건 |
|---|---|
| USB-C USB 2.0 receptacle | CC1/CC2에 각각 Rd 5.1kΩ; D+끼리, D−끼리 커넥터 부근에서 결합; SBU/SS 미사용 처리 |
| USB 보호 | 저용량 D+/D− ESD, VBUS 보호·입력 전류 제한, 커넥터 shield 귀환 및 짧은 보호 경로 |
| 브리지 | FT2232H 후보, 12MHz 기준·전원·reset·필요 EEPROM 포함; Linux 도구의 MPSSE 경로 확인 |
| JTAG 변환 | TCK/TMS/TDI는 FPGA 방향, TDO는 브리지 방향; VTREF 감지, IO rail 미기동 시 OE off, Ioff 지원 부품 선정 |
| USB 보드 전원 | VBUS 5V → 3.3V buck 후보 TPS62162 → 선택된 공통 입력 → 기존 TPS2553 및 FPGA rail |
| 전원 선택 | 슬롯 3.3V와 USB 유래 3.3V는 TPS2116 후보 mux로 분리; 각 입력 역류 및 USB VBUS 역급전 시험 |
| 시험 제어 | 브리지는 먼저 열거; USB 허용 전류 확보 전 FPGA rail enable 금지; USB suspend/분리 시 출력 비활성화 |

이 표는 기능 설계이며 부품 핀 연결·분압/필터값·전원 상태표를 완료한 회로가 아니다. Type-C 연결 기준은 [USB-IF 규격 §4.5](https://www.usb.org/sites/default/files/USB%20Type-C%20Spec%20R2.0%20-%20August%202019_0.pdf), 전원 후보는 [TPS6216x](https://www.ti.com/lit/ds/symlink/tps62160.pdf)와 [TPS2116](https://www.ti.com/lit/ds/symlink/tps2116.pdf)을 기준으로 후속 상세화한다.

Rd만으로 1.5A/3A 사용 권한을 얻지는 않는다. 기본 USB 2.0 연결에서는 열거 전·후 및 suspend 전류 제한을 지켜야 하며, 더 큰 전류는 CC 광고를 검출하여 결정해야 한다. FPGA 시험 목표 출력 1.365W에 rail 변환 85%, USB buck 90%를 가정하면 USB 입력 약 1.78W다. 여기에 브리지·LED·시동 전류가 더해지므로 **일반 USB 500mA에서 항상 충분하다고 확정하지 않는다**. 전류 부족 시 프로그래밍 전용 저부하 모드를 적용하는 하드웨어 enable 정책을 마련한다.

포트 위치는 카드 분리 상태에서 케이블을 꽂고 probe를 댈 수 있도록 정한다. 카드 내 브리지·전원 회로를 배치하면서 기존 상단 부품을 재배치한다. 장착 중 케이블 접근성을 요구하지 않되, 최종 소켓 몸체가 X61에 다시 장착할 때 간섭하지 않는지는 커넥터 도면으로 확인한다. 이것을 외장 프로그래머로 변경하거나 USB-C 검토를 중단하는 이유로 삼지 않는다.

USB-C 상세 CAD 작업의 완료 기준은 ① USB만으로 브리지 열거와 rail 기동 ② 양 전원 조합에서 역류 없음 ③ 전원 꺼짐 시 JTAG 무구동 ④ JTAG IDCODE 및 구성 접근 ⑤ C-to-C 양 방향과 A-to-C 시험이다. PCIe 호스트 연결 없이 PCIe 링크 검증까지 가능하다고 보지 않는다.
