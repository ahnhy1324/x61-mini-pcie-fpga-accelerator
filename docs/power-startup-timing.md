# 과열 보호를 포함한 전원 기동 시간 비교

## [A3 R4.10-P2C의 충전 분리와 구성 시간](manufacturing/a3-reset-p2.md#p2-전원-기동과-구성-시간)

[P2C 기동 지연과 TP39](../review/index.html#p2-gate)에서 U5와 U46의 동시 충전 가능성을 확인한다. P2C 기본 C144는 100 pF, C172는 220 pF다. 19.4 MHz와 추가 지연을 적용하면 160 KiB는 99.183 ms, 비압축 712,082 B는 169.833 ms다. 실제 동작 시간은 미확인이다. [입력 커패시터와 타이머 조립표](manufacturing/a3-reset-p2.md#p2b-조립-변경과-부품-선택)와 같은 BOM을 사용한다.

P2에서 C5는 IO 전원에 연결된다. [C8·C9 각 10 µF](../review/index.html#p2-io)로 바꿔 IO 전체는 38.6 µF다. IO 충전 시 지그 입력은 230.05 mA로 추정한다. 최대 전류는 U46 충전 단계에서 발생한다. 3.370 V ±0.25%로 관리한 B1.12에서 세 출력 상한과 전류 측정 오차를 적용한 분리 충전 예는 487.23 mA다. JP1이 3.3165 V면 494.45 mA다. [P2 기동 비교](../review/index.html#p2-startup)에서 C144 단독 교체와 충전 중첩을 확인할 수 있다. P2 판독에는 P2 설계 ZIP의 기동·파형 양식만 사용한다.

## R4.10 기준판과 이전 실장

[X61 실기 전용 계측과 판정](x61-slot-margin.md)에서 두 전원 중 늦은 시각, 카드 3.3 V부터 DONE까지의 100 ms 목표 및 실제 PERST# 선행 조건을 따로 검사한다.

## [A3 NTC-RAMP R4.10과 B1.12](manufacturing/a3-ntc-r4.md)

[R4.10의 프레임별 전송량](../review/index.html#r47-transfer)을 기준으로 이 절의 기동 시간을 정정했다. EBR 56개를 각각 초기화한 712,082 B 소계다. 앞선 기판 비교에 사용한 십진수 5.42 Mbit는 R4.10의 최댓값으로 사용하지 않는다.

[두 커패시터를 교체하는 시험](../review/index.html#r46-trial)에는 느린 U2, 저속 192클럭과 tVMC를 더했다. 62 MHz에서 기본 조립 105.899 ms, 시험 조립 100.563 ms로 계산된다. 40% 읽기 창 가정에서 설정 여유는 −5.84 ns다. 기본 지그 전압 하한에서 시험 조립은 500 mA를 넘는다. [기본 실장과 시험 전압 조건](manufacturing/a3-ntc-r4.md#전류와-전압-조건)을 구분한다.

아래 비교는 U2 공칭 기울기를 쓰고 저속 전송과 tVMC를 별도로 둔다. U5 PG 뒤에 U47·C172 100 pF를 넣어 공칭 440 µs를 기다린다. U46 TPS22997에 C173 10 nF를, U43에 C144 220 pF를 적용했다. [기동 시간 비교](manufacturing/a3-ntc-r4.md#c144로-기동-시간을-조정하는-시험)에서 공칭 상승 94.19 ms, 느린 상승 두 배 99.46 ms, 시작 지연까지 두 배 103.71 ms다. 33 ms 초기화를 모두 직렬 합산한 예다. B1.12 동시 기동에서 리셋 해제 계산 하한은 115.99 ms다. TP37 조기 해제와 U5·U46 충전 중첩부터 확인하고 TP1·DONE·PERST#·REFCLK를 지그와 X61에서 각각 대조한다. [조건별 계산](../review/index.html#ntc-r4)

R4.10의 [SPI 배선과 읽기 시간](manufacturing/a3-ntc-r4.md#spi-읽기-여유와-100-ms의-관계)은 위 계산에 저속 시작 192클럭과 tVMC를 더한다. 62 MHz에서 94.30~103.82 ms다. 실제 읽기 에지와 Quad 모드를 확인하기 전에는 100 ms 충족을 전제하지 않는다. [조건별 비교](../review/index.html#r43-spi)

[U2 기동과 C167](../review/index.html#r43-vin)에서 U2까지 느려질 때의 예시는 기본 820 pF에서 105.899 ms, 1 nF에서 106.61 ms다. U46의 tD는 출력 10%까지라서 이후 상승 시간은 1.125 × tR만 더한다. [초기화 중첩 가정](manufacturing/a3-ntc-r4.md#fpga-초기화와-외부-대기가-겹치는-경우)에서는 마지막 전원 기준 101.79 ms, POR 참고치 기준 101.10 ms다. 빠른 돌입 전류 계산과 느린 기동 시간 계산은 서로 다른 조건이다.

## 이전 [A3 NTC-RAMP R2](manufacturing/a3-ntc-ramp.md#보호-입력과-pcie-시간)

R2는 CT2 C147을 1 nF로 바꾸고 C166을 미실장으로 둔다. U46 상승까지 포함한 5.42 Mbit 전송과 33 ms 초기화 비교값은 91.50~94.11 ms다. [B1 리셋 기준과 기동 순서](../review/index.html#aux-start)에 따라 여유가 바뀐다. 동시 기동에서 DONE과 Detect 시점은 미검증이다.

## A3 NTC 초도판

현행 기동 검사는 **B1.11 통합 실장**과 A3 NTC를 기준으로 한다. 지그 C12를 1.5 nF에서 10 nF로 교체하면 U6가 마지막으로 준비될 때 Mini 리셋을 더 길게 유지할 수 있다. 10 nF에서 전원 상승을 제외한 A3 1 nF의 긴 구성 예에 남는 시간은 동시 시작 시 +4.70 ms, 전원 문턱을 9.54 ms 일찍 지나는 예에서 −4.84 ms다. 호스트가 더 늦게 준비되거나 전원을 먼저 올리는 경우는 따로 계산한다. [B1.11 비교표와 한계](manufacturing/b1-11-mini-startup.md) · [두 A3 조립과 두 지그 값의 계산](data/b1-11-mini-startup.json)

**전원 상승도 직렬로 더한 경우**에는 U33·U2·세 벅에 약 8.03 ms가 더 걸린다. 기본·소량 1 nF 모두 TP1까지 42.21 ms, 초기화 33 ms와 긴 SPI 예까지 102.53 ms다. 10 nF 지그의 동시 기동 여유는 −3.33 ms, U6가 선행하면 −12.87 ms다. 330 pF 카드에서는 각각 +4.41 / −5.14 ms다. 680 pF의 U2 대기와 초기화 중첩은 미측정이다. [전류와 상승 시간 계산](manufacturing/a3-ntc-inrush.md#pcie-시간-검토)

### 전원 상승을 제외한 비교

NTC 초도판은 U20의 입력 전압 확인과 U45·U44의 온도 허가를 병렬로 기다린다. 고정된 공급과 공통 시작점에서 온도 허가 경로의 계산값은 **2.15 ms**다. 이 값은 U45가 2.4 V에 도달한 뒤 POR 최대 0.20 ms, 개방 센서 경로의 RC 검토값과 U44의 C171 충전 범위 상한을 합산한 것이다. U20의 CT2가 **6.96–12.43 ms**여서 이 조건에서는 입력 전압 확인이 지배한다. TP35의 INPUT_OK부터는 후속 전원 감시가 약 **20.75 ms**이고, 두 단계에 각 0.5 ms를 추가한 비교값은 전체 **34.18 ms**다. KiCad에서 다시 내보낸 429개 연결과 18장 회로도에서 U45·U44 및 U20의 분기, 시간 설정 소자와 C166 미실장을 대조했다. [A3와 B1 넷리스트 대조](data/a3-ntc-pcie-startup-audit.json) · [A3 NTC 회로도](../review/a3-ntc-push-pull/A3-NTC-schematics.pdf) · [TI TLV1812 POR](https://www.ti.com/lit/ds/symlink/tlv1812.pdf#page=15) · [TI TPS3897 전기 특성](https://www.ti.com/lit/ds/symlink/tps3897.pdf#page=6)

4.45–5.42 Mbit를 49.6 MHz Quad SPI로 읽는 페이로드 예를 더하면 **56.61–61.50 ms**다. Lattice가 정한 최대 초기화 시간 33 ms를 전부 별도로 더하면 **89.61–94.50 ms**다. 실제 시동 클럭, 레일 상승, 초기화 시간의 중첩과 링크 준비는 보드에서 계측한다. Mini Card가 허용하는 최초 PERST# 해제 1 ms에 Gen1 Detect 시간 20 ms를 더한 21 ms 시점에는, 초기화 시간을 분리한 페이로드 예만 적용해도 **35.61–40.50 ms**가 부족하다. B1.11 통합 조립의 기본 C12 단독 지연 모델은 11.4–25.2 ms이며, JM1 리셋에는 Pi의 요청과 DUT 공급 타이밍도 영향을 준다. DUT 선행 투입과 동시 투입을 구별해서 기록한다. [Lattice FPGA 초기화와 클럭](https://www.latticesemi.com/api/document/download?id=50461#page=85) · [SPI 페이로드 예](https://www.latticesemi.com/api/document/download?id=50462#page=11) · [Mini Card 표 3-2](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=44) · [PCI-SIG Gen1 Detect](https://pcisig.com/PCI%20Express/ECN/Base/RelaxedDetectTiming)

같은 PCB에서 C140·C143·C146을 330 pF로 바꾸면 아날로그 모델은 **26.44 ms**, SPI 페이로드까지 **48.87–53.76 ms**로 줄어든다. X61 CN10의 실제 슬롯 전원과 PERST#, REFCLK 및 FPGA DONE·Detect를 두 조립에서 비교한다. [330 pF 조립과 검증 절차](manufacturing/a3-ntc-fast-ct-trial.md) · [실물 측정 절차](a3-b1-bring-up.md#4-pcie-시간과-x61-교차-확인)

## 이전 TMP303C SPI 비교판

이 비교판에서는 U42가 VS 1.4 V 이후 첫 온도 변환에 20–35 ms, U20의 CT2가 2.2 nF에서 6.957–12.426 ms를 사용한다. C166은 미실장이다. 두 시작점을 같게 놓고 더 늦은 조건에 U20·U43·U8의 후속 지연을 합치면 55.751 ms이며, 후속 TPS386000 두 단계에 각 0.5 ms를 더한 비교값은 56.751 ms다. 실제 기동 시간에는 전원 상승, 두 시작점 차이, U44 전파·리셋, 풀업 상승, FPGA 구성 및 링크 준비가 들어간다. [SPI 비교판의 분압 문턱과 감지점](a3-power-monitor-review.md) · [SPI 비교판과 330 pF 시험의 넷리스트 계산](data/a3-fast-ct-trial.json) · [SPI 비교판 17장 회로도](../review/a3-spi-bias/A3-SPI-bias-schematic.pdf)

60°C 차단 후 50°C 부근 냉각 복귀와, 50–60°C 구간에서 전원이 완전히 꺼졌다 들어오는 조건은 별도로 기록한다. TI §8.3.2의 기동 설명과 적용 예제의 파형은 각각 기동 히스테리시스 창과 차단점 아래/위를 다룬다. 그 예제만으로 50–60°C 전 구간의 최초 허가 상태를 확정하기 어려우므로 TP7·U42 OUT·TP35·U4 EN을 실제 센서 온도와 함께 본다. [TI TMP303 기동과 응용 파형](https://www.ti.com/lit/ds/symlink/tmp303.pdf#page=10)

## 60 Ω 초도판의 FPGA 구성과 호스트 시간

Master SPI의 IO0–3에 10 kΩ씩을 적용한 8층 초도판에 4 × 3 mm U6 W25Q32JWUUIQ를 사용한다. R170/R171의 조립 외곽은 삽입 끝에서 5.76 mm다. 5.60 mm는 소켓 깊이 가정이며 실제 CN10 치수와 납땜 외곽을 확인한다. [SPI 바이어스 설계와 근거](a3-spi-bias-review.md) · [SPI 비교판 RFQ ZIP](../review/a3-spi-bias/A3-SPI-FIRST-ARTICLE-RFQ.zip)

U1의 CFGMDN[2:0]은 Master SPI에 해당하는 010이다. R17·R19를 각각 4.7 kΩ에서 **470 Ω ±1%**로 바꿔 두 LOW 스트랩을 Lattice 권장 500 Ω 미만에 맞췄다. ±100 ppm/K, 65 K 변화까지 포함한 상한은 **477.76 Ω**이다. HIGH 스트랩 R18은 4.7 kΩ이다. 넷리스트에서 U6의 CLK, CS#, IO0–3와 FPGA 접점을 대조했다. INIT_N 상승 시 두 LOW와 한 HIGH의 실제 전압을 확인한다. [Lattice sysCONFIG §4.6.1·§6.1.1](https://www.latticesemi.com/api/document/download?id=50462#page=15) · [저항 사양](https://yageogroup.com/component-documentation/download/specsheet/RC0402FR-07470RL) · [SPI 비교판 회로도 3쪽](../review/a3-spi-bias/A3-SPI-bias-schematic.pdf#page=3)

아래 예는 전원 유효와 센서 1.4 V의 시작점을 같게 놓고, 아날로그 지연 56.75 ms에 SPI 페이로드 예 22.43–27.32 ms를 더한 **79.18–84.07 ms**를 사용한다. 초기 FPGA 구성 클럭, 레일 상승, SERDES 초기화 및 링크 검출 시간을 포함하지 않은 설계 비교다. 해당 SPI 예는 62 MHz 선택값의 −20% 코너와 Quad 전송을 가정한다. W25Q32JW의 Quad 읽기에는 QE 상태도 필요하다. 초도 계측에서는 CS#과 첫 SPI 명령, 클럭 속도 변화, INIT_N, DONE, PERST#와 Detect를 한 시간축에서 확인한다. [Lattice 구성 데이터와 MSPI 모드](https://www.latticesemi.com/api/document/download?id=50462#page=30) · [Winbond Quad I/O 읽기](https://www.mouser.com/datasheet/2/949/w25q32jw_spi_revf_09042018-1489621.pdf#page=33)

| 호스트 PERST# 해제 가정 | 해제 후 20 ms 시점 | 위 구성 예를 뺀 여유 |
| --- | ---: | ---: |
| Mini Card 표의 최소 1 ms | 21 ms | −63.07 ~ −58.18 ms |
| CEM의 최소 100 ms | 120 ms | +35.93 ~ +40.82 ms |

Mini Card가 허용하는 가장 빠른 해제 시점에는 SPI 비교판의 기동 모델이 부족하다. CEM 시간으로 계산하면 추가 지연을 계측할 여유가 있다. X61 WWAN의 실제 PERST# 스케줄은 장착 후 확인한다. B1.10에서 기준 카드로 CEM 소켓을 검증하고 A3는 Mini 소켓에서 별도 시험한다. [Mini Card 표 3-2](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=44) · [CEM 전원·리셋](https://www.pedestrian.com.cn/_downloads/c39b0aace5fdb29356a8a917948fec41/PCIE_V2.0.pdf#page=36) · [PCI-SIG Detect 시한](https://pcisig.com/PCI%20Express/ECN/Base/RelaxedDetectTiming)

Lattice는 마지막 VCC·VCCAUX·VCCIO8 인가부터 INIT_N 상승까지 `tICFG` 최대 **33 ms**를 명시한다. 앞의 79.18–84.07 ms 모델에는 이 내부 초기화와 외부 PROGRAM_N 보류의 실제 중첩이 들어 있지 않다. 33 ms를 전부 추가하는 민감도 사례에서는 **112.18–117.07 ms**가 되어 CEM의 비교 시한 120 ms까지 **2.93–7.82 ms**가 남는다. 실제 중첩, 전원 상승, 첫 SPI 명령 및 SERDES 준비는 파형으로 확인한다. B1.10의 표준 C12는 U6에 11.4–25.2 ms 수준의 별도 지연을 주므로, 벤치의 정상 열거만으로 Mini의 1 ms 근접 조건을 검증할 수 없다. [Lattice 표 3.42](https://www.latticesemi.com/api/document/download?id=50461#page=85) · [벤치 Mini 리셋 시험](manufacturing/b1-perst-release.md#mini-소켓의-정상-전압-범위와-리셋-시험)

## 330 pF 시험 조립과 X61 슬롯 타이밍

C140·C143·C146에 330 pF ±2% C0G를 사용하면 IO 및 병렬 AUX의 후속 지연이 같은 계산 조건에서 **7.74 ms** 줄어든다. 아래 시간은 회로·부품값에 따른 비교값이다. 실제 부하에서 레일 과도 응답과 링크를 검증할 때까지 초도 RFQ는 1 nF 대조군으로 사용한다. [시험 조립과 실물 판정](manufacturing/a3-fast-ct-trial.md) · [330 pF KiCad·BOM·CPL ZIP](../review/a3-spi-bias/A3-330pF-TIMING-TRIAL.zip)

| 비교 지점 | 1 nF 대조군 | 330 pF 시험군 |
| --- | ---: | ---: |
| 아날로그 지연 비교 | 56.75 ms | 49.01 ms |
| SPI 페이로드까지, 내부 초기화 비합산 | 79.18–84.07 ms | 71.44–76.33 ms |
| 내부 초기화 33 ms 전량 합산 민감도 | 112.18–117.07 ms | 104.44–109.33 ms |
| 위 합산값을 제한 120 ms에 적용한 잔여 시간 | +2.93 ~ +7.82 ms | +10.67 ~ +15.56 ms |

X61 회로도에서 시스템 전원 시퀀서의 `B1_ON`은 R489 뒤에서 `B_ON`과 R948의 `VCC3WAN_ON`으로 갈라진다. R948 경로는 U69 RD3_DRV(27번 핀)를 거쳐 Q75를 구동한다. 슬롯 3.3 V는 Q75 뒤의 `VCC3WAN`이며, 옵션 D92는 회로도에서 DY로 표시된다. 같은 U69의 `B_PGS`는 ICH8의 `BPWRG/PWROK`로 가고, CN10.22는 `-PLTRST_NEAR`를 받는다. 공개 회로는 슬롯 쪽 `VCC3WAN`을 PWROK에 별도로 되먹임하는 경로를 보여주지 않는다. Intel이 PWROK 정의에 제시한 플랫폼 전원 유효 99 ms를 CN10 전원→PERST#의 보장 시간으로 사용하지 않는다. 슬롯에 카드가 연결된 상태의 C134.1–.2와 호스트 PERST#(E.1·D.2는 R5.1, 이전 R4.10은 U7.2), 메인보드 REFCLK를 같은 부팅에서 기록한다. [Wistron 전원 시퀀스 64쪽](https://www.informaticanapoli.it/download/SCHEMIELETTRICI/IBM-LENOVO/IBM_X61.pdf#page=64) · [U69와 Q75 72–73쪽](https://www.informaticanapoli.it/download/SCHEMIELETTRICI/IBM-LENOVO/IBM_X61.pdf#page=72) · [CN10 42쪽](https://www.informaticanapoli.it/download/SCHEMIELETTRICI/IBM-LENOVO/IBM_X61.pdf#page=42) · [Intel ICH8 PWROK](https://www.intel.com/content/dam/www/public/us/en/documents/datasheets/io-controller-hub-8-datasheet.pdf#page=73)

## U46 센서 전원 검토본의 기동

U46 검토 ZIP에서 새로 내보낸 넷리스트로 U45 PG와 U46 OUTA/OUTB가 `INPUT_OK`에 연결되고 U46 VDD가 `VIN_PROTECTED`에서 공급되는 것을 확인했다. `THERMAL_1V8`에는 U42 VS 및 두 HYSTSET, C151, R167, R168, U45 OUT과 C171이 연결된다. B1의 Mini 및 CEM 리셋·REFCLK 경로와 A3의 U7/U8 경로도 같이 검사했다. [KiCad 넷·문턱·타이머 계산](data/a3-u46-pcie-startup-audit.json) · [센서 레일과 감지점](a3-thermal-rail-trial.md)

C151.1에서 센서 전압이 1.4 V를 지난 때부터 센서 변환 35 ms, 후속 지연 모델 20.751 ms, SPI 페이로드 전송 예 22.429–27.319 ms를 합하면 **78.180–83.069 ms**다. 실제 합계에는 C151.1이 1.4 V가 되기까지의 시간, 각 레일 상승과 풀업, SPI 초기화와 SERDES 준비를 더한다. 실제 X61의 PERST#와 LTSSM Detect를 같은 시간축에서 계측해야 한다. Mini Card의 전원 유효→PERST# 1 ms와 Gen1의 Fundamental Reset 종료→Detect 20 ms는 별개다. [Mini Card 표 3-2](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=44) · [PCI-SIG Detect 요구](https://pcisig.com/PCI%20Express/ECN/Base/RelaxedDetectTiming) · [실물 파형 판정](a3-b1-bring-up.md#시간-기록과-판정)

U46 ZIP을 저장소 아래에 푼 상태에서 `scripts/check_a3_pcie_startup.py audit --a3-project <U46의 x61_accel.kicad_pro> <결과.json>`을 실행한다. 기본 `audit`는 저장소의 저상형 A3 기준 프로젝트와 이전 60 Ω 견적 및 B1.10을 확인한다.

NTC 기본 조립은 `audit --ntc <결과.json>`으로 통합 B1.11과 대조한다. 다른 조립은 `audit --a3-quote <ZIP 경로> <결과.json>`으로 지정한다. ZIP의 KiCad에서 넷리스트를 다시 내보내 전체 넷 연결, 부품 상세와 미실장 목록을 대조한다. NTC 회로가 있으면 330 pF 시험판과 [R173 교체판](manufacturing/a3-ntc-r173-rework.md)에도 통합 B1.11을 사용한다. 교체판은 1 nF와 R173 71.5 kΩ 조합만 허용하며, 교체 부품 한 줄과 작업 후 BOM·CPL을 대조한다. 이전 SPI 초도판의 상대 지그는 B1.10이다.

## TPS2553/TMP302 기준판의 설정과 연결

기준판의 아날로그 지연 모델은 90.788 ms다. 뒤에 나오는 86.309 ms는 그 이전 12 nF 단일 커패시터 시험판의 비교값이다. [기준판 Sheet 14–17](../review/a3-direct-monitor/A3-power-sheets-14-17.pdf) · [기준판 넷리스트 계산](data/a3-pcie-startup-audit.json)

| 동작 | 연결 및 계산 근거 |
| --- | --- |
| 보호 입력에서 IO 허가 | U20.4 CT2에 C147 5.6 nF + C166 6.8 nF. 전류·문턱·용량 공차 모델 39.214–70.037 ms. U20.16과 TMP302 U42.3은 오픈드레인 `INPUT_OK`에서 함께 U4.1을 제어한다. |
| IO에서 CORE 허가 | U20.5 CT1에 C140 1 nF. 계산 5.577 ms. U22 첫 번째 AND의 두 입력은 `INPUT_OK`, `IO_OK`다. |
| CORE·SERDES·RX·TX에서 AUX 허가 | U43.1 RDIS, .2 MR 및 .4 VCC는 모두 `VIN_PROTECTED`에 연결되고 .3 DVCC는 GND다. RDIS가 HIGH이므로 저전압 감시와 RT 지연이 활성이다. C144 470 pF는 명목 약 5.66 ms, 1.5 nF 시험 최대값으로 환산한 모델 상한은 7.610 ms다. 네 채널을 U43.5 한 출력으로 확인한다. |
| AUX와 SERDES AUX에서 전체 허가 | U20.3 CT3 C146 및 U20.2 CT4 C143은 각각 1 nF, RESET3/4는 같은 오픈드레인 넷이다. 두 채널 중 늦게 끝나는 시간에 맞추며, 계산은 5.814 ms다. |
| FPGA 구성 허가 | U8 MR=`ALL_RAILS_OK`, SENSE=`IO_1V8`. 두 조건이 충족된 뒤 C152 130 pF 시험점의 0.75/1.25/1.75 ms를 적용한다. RESET이 해제되면 R20 10 kΩ으로 `PROGRAM_N`이 상승한다. |

TI TPS386000 §9.1.4의 **명목** 식 `0.5 ms + C[nF]/0.242`로 CT2·CT1·병렬 AUX 단계는 각각 51.740, 4.632, 4.632 ms다. 90.788 ms 모델에 이 식의 고정항을 세 번 적용한 민감도는 **92.288 ms**다. 이 값을 부품이 보증하는 최악 시간으로 사용하지 않는다. U20 충전 전류는 CT 0.5 V 시험값이고, U43 7.610 ms도 직접 보증된 470 pF 시험값이 아니다. TMP302의 35 ms는 1.4 V 이상에서 출력이 유효해지는 대표값이므로 CT2 하한과의 4.214 ms 차이는 고온 전원 투입 실측으로 확인한다. [TPS386000 표와 식 8](https://www.ti.com/lit/ds/symlink/tps386000.pdf#page=27) · [LTC2962 RT와 RDIS](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc2962-2963-2964.pdf#page=8) · [TPS3808 Rev N §6.6](https://www.ti.com/lit/ds/symlink/tps3808.pdf#page=7) · [TMP302 §8.2.3 및 §9](https://www.ti.com/lit/gpn/tmp302)

## SPI 플래시와 리셋 순서

현재 R4.10의 U6는 `W25Q32JWUUIQ` 4 × 3 mm다. 이전 6 × 5 mm 판의 `W25Q32JWZPIQ`와 풋프린트가 다르다. [현재 배선과 기동 계산](manufacturing/a3-ntc-r4.md#r410-플래시-배선과-기동-한계)에서 R23 위치를 확인한다. 두 판의 U6 VCC와 /CS 풀업 R23은 `IO_1V8`이다. SPI를 처음 읽기 전에 U6.8이 **1.70 V 이상**에 안정된 뒤 U6.1이 LOW가 될 때까지 **20 µs 이상**이 필요하다. 전원 사이클로 플래시 초기화를 확보하려면 U6 전원이 **0.80 V 미만에서 100 µs 이상** 머물러야 한다. 두 시간은 Winbond 특성 평가값이다. 별도의 5 ms는 쓰기 명령 간격에 적용한다. IO→CORE→AUX 순서와 `PROGRAM_N` 유지가 Lattice VCCIO8 우선 상승 및 VCCA→VCCAUXA 순서에 맞도록 구성돼 있다. U6 실측 전압과 /CS 파형으로 확인한다. [W25Q32JW Rev F §9.3과 전원 사이클 그림](https://www.mouser.com/datasheet/2/949/w25q32jw_spi_revf_09042018-1489621.pdf#page=59) · [Lattice §3.4–3.5](https://www.latticesemi.com/api/document/download?id=50461#page=52)

### 이전 B1.10과의 시간 비교

R4.8까지 J1.7 `CLKREQ#`를 R3으로 접지했다. [R4.10 Q1](manufacturing/a3-ntc-r4.md#j17-클럭-요청과-전원-차단)은 SLOT_3V3가 공급될 때 요청한다. J1.22 `PERST#`는 SLOT_3V3에서 동작하는 U7을 거쳐 U1.R1에 전달된다. R4는 출력만 IO_1V8로 당긴다. [J1.22의 전류와 용량 검사](manufacturing/a3-ntc-r4.md#j122-리셋과-입력-한계)를 먼저 한다. B1.10은 FFC의 호스트 `RST_B`와 `PWR_EN`을 Mini U3 또는 CEM U4에서 받는다. CEM은 U7 뒤의 소켓 전원 감시와 U12의 해제 지연, JG1 공급원 신호를 함께 적용한다. DUT가 받는 `PERST#`는 Mini JM1.22/TP2 또는 CEM JC1.A11/TP5에서 캡처한다. B1의 DUT 선행 전원과 Pi 후행 기동은 완성 카드의 링크를 비교하는 시험 조건이다. X61의 동시 전원 인가 시간은 X61에서 따로 계측한다. [Mini Card §3.2.4.2](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=44) · [Pi 5 FFC 규격 §2.1](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf) · [B1.10 리셋 회로와 파형](manufacturing/b1-perst-release.md)

비교용으로 두 기준 원점이 같고 호스트가 전원 유효 100 ms에 PERST#를 해제한다고 두면 검토할 Detect 시점은 120 ms다. 이 조건에서 92.288 ms와 비압축 플래시 전송 예 22.429–27.319 ms를 먼저 빼면 **0.394–5.283 ms**가 남는다. 내부 초기화의 겹치지 않는 부분, SPI 초기 저속 헤더, 레일 상승, 사용자 모드·SERDES 준비를 이 수치에 반영하지 않았다. X61이나 B1의 실제 시간을 이 예에서 추정할 수 없으므로 호스트마다 파형을 기록한다. [CEM §2.6.2와 100 ms](https://docs.amd.com/r/en-US/pg054-7series-pcie/Configuration-Access-Specification-Requirements) · [PCI-SIG Gen1/Gen2 Detect 20 ms 근거](https://pcisig.com/PCI%20Express/ECN/Base/RelaxedDetectTiming) · [실측 입력과 판정](a3-b1-bring-up.md#4-pcie-시간과-x61-교차-확인)

## NTC 시험 PCB의 센서·기준 저항 배선

현재 A3의 8층 PCB를 기준으로 TLV1812DSGR와 TPS3897ADRYR를 적용한 후속 NTC 회로를 검토했다. 1 nF 대조군의 아날로그 비교값은 34.18 ms이며, 330 pF 시험군과 함께 계산하면 26.44 ms다. 이 회로에는 새 PCB 배치·배선이 필요하고, 두 문턱과 X61의 실제 전원·리셋 시간은 실물에서 확인한다. 아래 배선 결과는 당시 TMP302 기준판의 시험 경과다. [후속 NTC 회로·문턱·배치 간섭](a3-ntc-push-pull.md)

8층 시험 PCB에서 TH1을 같은 좌표에서 180° 회전해 R167.2까지 **0.125 mm 일정 폭, 2.646 mm**로 연결했다. 인접 동박과 드릴의 최단 거리는 각각 **0.138 mm, 0.238 mm**다. R167.1은 U42 자리에 쓰였던 좌표의 Ø0.40/0.20 mm 비아에 **0.15 mm**로 연결했다. C168을 180° 돌려 필터의 접지 단자를 인접 비아에 연결했고, C151 접지는 U44 출력 배선을 조금 옮겨 기존 접지 비아를 사용했다. R170·R172의 접지는 같은 Ø0.40 mm 기존 비아에서 합류한다. [하면 배선 확대](../review/a3-direct-monitor/A3-NTC-sensor-routing.png) · [전면 배선 확대](../review/a3-direct-monitor/A3-NTC-comparator-routing.png)

구리면을 다시 채운 PCB는 **ERC 0건, 형상 DRC 0건, 회로도–PCB 불일치 0건, 미연결 16건**이다. 미연결은 TH1과 U44의 감지선, 문턱 기준선, INPUT_OK와 VIN_PROTECTED에 있다. 당시 기준판과 비교한 PCIe·REFCLK·USB의 접지 기준면 검사 구간 24개는 일치했다. 이 결과는 아날로그 입력의 실제 결합 노이즈나 열 차단 성능을 포함하지 않는다. U44 근처에 입력 저항과 바이패스 커패시터를 모을 공간이 필요하며 C151의 전원 연결과 U44의 두 감지 입력을 짧게 닫아야 한다. [TI 비교기 배치 지침](https://www.ti.com/lit/ds/symlink/tlv9022-q1.pdf#page=35) · [검사 및 원본 해시](data/a3-ntc-routing-checkpoint.json)

시험 출력으로 Gerber 15개, PTH·NPTH Drill 2개를 다시 내보냈다. 독립 파서에서 U1의 동박·마스크 381개와 홀·슬롯 657개를 대조했다. 당시 TMP302 제조 검토본과 비교해 내층 동박 6장, 양쪽 드릴 형상과 기판 외곽이 일치했다. BOM·실장 좌표에서 C166 DNP와 TH1·C168 회전을 확인했다. 이 PCB와 CAM은 연결이 남은 시험본이다. [시험 KiCad·STEP·BOM/CPL·CAM 및 ERC/DRC](../review/a3-direct-monitor/A3-NTC-routing-checkpoint.zip)

## 오픈드레인 비교기 한 개를 쓰는 NTC 배치·배선 시험

U44 TLV9022DSGR의 오픈드레인 두 개를 U20.16과 같은 INPUT_OK에 연결했다. A는 NTC의 과열·단락, B는 단선에서 LOW로 당긴다. R168은 이 출력에서 센서에 양귀환을 건다. R173 267 kΩ은 공통 출력이 LOW일 때 B의 단선 문턱도 낮춰, A가 LOW로 내린 상태에서도 단선을 검출한다. 상측 분압기는 R171 100 kΩ, R172 698 kΩ, R173 267 kΩ의 세 저항이다. 두 출력 상태를 각각 계산했으며 R116은 39 kΩ이다. [TI 핀 배치 및 전기 특성](https://www.ti.com/lit/ds/symlink/tlv9022.pdf#page=11) · [DSG0008A 패드 도면](https://www.ti.com/lit/ds/snosda3h/snosda3h.pdf#page=73) · [DigiKey 주문 품번](https://www.digikey.com/en/products/detail/texas-instruments/TLV9022DSGR/15856746)

| 모델 항목 | 결과 |
|---|---:|
| TH1의 온도 상승 차단 | 57.46–61.72°C |
| 하강 복귀 | 50.78–54.85°C |
| 단선 최소 여유, 출력 HIGH / LOW | 230.81 / 273.24 mV |
| 정상 0°C 최소 여유, 출력 HIGH / LOW | 418.27 / 213.76 mV |
| 이상적인 TH1 단락 판정 최소 여유 | 355.16 mV |
| 고정 VIN, C168과 기생 합계 최대 1.10 nF의 단선 RC 모델 | 0.695 ms |
| C147 2.2 nF·C166 DNP에서 CT2 범위 / 외부 지연 소계 상한 | 6.957–12.426 ms / 33.177 ms |

VIN 2.667–3.600 V, 근사 베타식, ±6 mV 차동 오류, 감지 누설 ±0.1 µA, 출력 부하 누설 5 µA, 비교기 LOW 최대 0.175 V를 적용했다. 0.175 V는 데이터시트의 4 mA 조건이며 모델의 총 싱크 상한은 115 µA 미만이다. 기동 RC 계산은 이미 안정된 VIN에서 각 출력 상태의 충전 시간을 더한 배정이다. TI Rev H는 POR 기능 명시를 삭제했고, 듀얼 비교기 기동 시간은 **20 µs typical**만 제시한다. CT2 하한을 사용해도 고온 투입과 brownout에서 순간 INPUT_OK 해제가 없는지 파형 확인이 필요하다. [TI Rev H 듀얼 비교기 특성](https://www.ti.com/lit/ds/symlink/tlv9022.pdf#page=12) · [Rev H 변경 이력](https://www.ti.com/lit/ds/symlink/tlv9022.pdf#page=36) · [계산 및 원본 해시](data/a3-ntc-direct-trial.json)

8층 시험 PCB에는 TH1과 U44 및 모든 부품을 배치했다. U44의 두 출력은 전면 0.125 mm 일정 폭으로 묶었고, 4번 및 EP 접지는 0.15 mm로 기존 GND 비아에 연결했다. 비교기는 분리 게이트가 필요했던 안과 같은 전면 빈 공간을 쓴다. 겹쳤던 실크 문구를 옮겨 KiCad에서 **ERC 0건, DRC 형상 위반 0건, 회로도–PCB 불일치 0건**을 확인했다. **미연결 22건**은 보호 입력·접지·공통 출력 및 세 아날로그 넷에 남아 있다. STEP에는 KiCad의 동일 치수 WSON 패키지 모델을 사용했다. 당시 제조 검토본에는 TMP302를 사용했다. [시험 회로도·PCB·STEP·BOM·ERC/DRC](../review/a3-direct-monitor/A3-NTC-open-drain-placement.zip) · [비교기 전면 배선 확대](../review/a3-direct-monitor/A3-NTC-open-drain-layout.png)

## NTC 센서의 과열·단선·단락 검출 시험

TH1은 기존 U42 중심에서 **0.56 mm** 떨어진 하면에 놓았다. C59의 접지 경로는 0.125 mm, TH1의 접지는 0.15 mm 일정 폭으로 그렸다. 기존 FPGA 디커플링의 위치는 그대로다. 국부 PCB는 **KiCad 형상 위반 0건**이다. 이 PCB는 TH1.1에 센서 패드 하나만 있는 배치 검증용으로, 회로도와 일치하는 완성 배선이 아니다. U44·U45는 상단 체결 금지구역, 패드·비아와 0.25 mm 드릴 이격을 적용하면 같은 전면 빈 구역에 자리가 겹친다. LM26 WSON 후보도 센서를 기존 위치에 유지하려면 디커플링 또는 전원 비아를 옮겨야 한다. [TH1 하면 확대](../review/a3-direct-monitor/A3-NTC-local-placement.png) · [TI LM26 기계 도면](https://www.ti.com/lit/ds/symlink/lm26lv.pdf#page=36)

TH1은 100 kΩ Murata NCU15WF104F6SRC이고 U44의 A가 과열·단락, B가 단선을 감시한다. A의 양귀환은 R168 620 kΩ이다. B의 문턱은 R171 5.6 kΩ과 R172 100 kΩ으로 약 94.7% VIN이다. 어느 출력이든 LOW일 때 U45가 기존 U20.16과 같은 INPUT_OK를 LOW로 당긴다. R116을 91 → 39 kΩ으로 줄여 gate 누설을 반영했다. 공차를 적용한 LOW 싱크 배정은 약 95.0 µA, 2.667 V에서 HIGH 하한 추정은 1.986 V다. U22의 해당 전압 Schmitt 문턱은 양쪽 데이터시트 시험점을 보간한 값으로, 최종 확인은 실제 VIN 및 온도에서 한다. [Murata R/T 규격](https://www.murata.com/-/media/webrenewal/products/thermistor/ntc/ncu/ncu15-s.ashx?cvid=20240402040000000000&la=en-us#page=3) · [TI 비교기 전기 특성·POR](https://www.ti.com/lit/ds/symlink/tlv7011.pdf#page=8) · [TI 오픈드레인 게이트 §5.5](https://www.ti.com/lit/ds/symlink/sn74lvc1g09b-q1.pdf?ts=1779098429464#page=5) · [TI U22 문턱](https://www.ti.com/lit/ds/symlink/sn74hcs08.pdf#page=5)

| 항목 | 시험 모델 |
|---|---:|
| 센서 국부 온도 상승 시 차단 | 57.30–62.96°C |
| 센서 국부 온도 하강 시 복귀 | 50.04–55.49°C |
| 단선·0°C 정상·단락의 최소 판정 여유 | 31.08 / 538.70 / 345.66 mV |
| 센서 전류 및 자기 발열 전력 상한 | 26.08 µA / 23.74 µW |
| C168 포함 단선 감지 RC 응답 | 최대 0.677 ms 모델 |
| U20 CT2의 2.2 nF 자격 확인 지연 | 6.957–12.426 ms 모델 |
| PCB 외부 지연 추정 소계 | 33.177 ms |

온도 범위 계산은 근사 베타식, ±8 mV 오프셋 배정, 2–15 mV 히스테리시스, 각 출력에서 전원 레일과 0.35 V 이내 차이, 감지 노드 ±0.1 µA 누설 배정을 사용했다. 0.35 V는 비교기의 5 V 시험 규격을 가져온 설계 배정이다. 비교기의 기동은 명목 20 µs이며 최악 한계는 데이터시트에 없다. 단선 RC 모델은 비교기 A가 높은 상태에서 계산했다. 급격한 전원 투입과 brownout에서 C168과 두 출력이 천이하는 동안 순간 허가가 나오는지 측정해야 한다. 채택 전에는 온도 챔버에서 실제 TH1 저항 곡선과 FPGA 접합–센서 온도차를 확인하고, 스위칭 노드와 멀리 연속 접지면을 따라 감지선을 배선한 뒤 EMI 중 오동작을 확인한다. 기동 소계에는 레귤레이터 상승, 구성, PCIe 초기화가 포함되지 않는다.

시험의 **ERC 0건**과 **423개 넷**을 확인했다. 기존 418개 넷 가운데 GND, VIN_PROTECTED, INPUT_OK의 관련 핀만 교체하고 감지용 넷 5개를 추가했다. C151·C167의 주문 품번과 C166 DNP를 시험 BOM에 반영했다. 당시 배선 완료판에는 TMP302를 사용했다. [시험 Sheet 15–16 벡터 PDF](../review/a3-direct-monitor/A3-NTC-thermal-sheets.pdf) · [시험 KiCad·BOM·ERC·넷리스트·국부 DRC ZIP](../review/a3-direct-monitor/A3-NTC-thermal-trial.zip) · [계산 및 검증 JSON](data/a3-ntc-thermal-trial.json)

## LM57 열 차단 및 입력 지연 시험 회로

`LM57BISDX-10/NOPB`를 사용한 시험 회로는 U42의 open-drain 과열 출력을 같은 `INPUT_OK`에 연결한다. TI 표 4에 따라 SENSE1 226 kΩ, SENSE2 499 kΩ이면 **60.27°C**에 차단하며 LM57B의 ±1.5°C 오차와 9.6–10.6°C 히스테리시스를 적용한 복귀 범위는 **48.17–52.17°C**다. LM57은 2.4–5.5 V에서 동작하며 기존 입력 감시의 상승 문턱 하한보다 낮다. TRIP_TEST는 GND에 두고 NC 두 개는 각각 표시했다. 91 kΩ 풀업의 최대 전류는 3.6 V에서도 약 40 µA로, LM57의 0.2 V 최대 저출력 규격 조건인 600 µA 이하다. [TI LM57 핀·전기 규격](https://www.ti.com/lit/ds/symlink/lm57.pdf#page=4) · [온도 설정 표](https://www.ti.com/lit/ds/symlink/lm57.pdf#page=20)

TI 전기 특성의 디지털 출력 활성화 최대값은 **2.9 ms**다. 이 조건에서 C147을 2.2 nF C0G ±2%로 바꾸고 C166을 DNP로 지정해 CT2 시간을 **6.957–12.426 ms**로 계산했다. 하한은 온도 스위치의 2.9 ms보다 4.057 ms 길다. U20 입력 감시와 U8·U43 등의 기존 직렬 지연을 합친 외부 지연 추정 상한은 **33.177 ms**, TMP302 기준판 대비 **57.611 ms 감소**다. U43의 470 pF 지연은 기존 추정치이며, 이 계산은 레일 상승·FPGA 구성·링크 진입을 포함하지 않는다. 고온 전원 투입에서 센서 전원·OUT·INPUT_OK를 함께 측정해 CT2 동안 실제로 허가가 차단되는지 확인해야 한다. [LM57 tEN](https://www.ti.com/lit/ds/symlink/lm57.pdf#page=9) · [시험 Sheet 15–16](../review/a3-direct-monitor/A3-fast-thermal-sheets.pdf) · [넷리스트·계산·배치 검사](data/a3-fast-thermal-trial.json)

시험안은 **ERC 0건**이다. 418 → 422개 넷의 차이는 U42의 전원·접지·출력 핀 변경, 두 설정 저항, U42의 두 NC에 한정했다. WSON의 0.60 × 0.25 mm 랜드, 0.50 mm 피치, 2.30 mm 행 간격, 1.10 × 1.50 mm EP는 NGR0008B 도면에서 대조했다. 기준점에서 가장 가까운 하면 무간섭 위치는 **12.84 mm** 떨어져 있다. 현재 센서에서 1 mm 이내의 최선 후보는 C47·C70 실장 외곽과 간섭하며 C151의 위치도 함께 조정해야 한다. 위치 이동 시 코어 디커플링 연결과 열 결합을 다시 확보해야 하므로 배선 완료판에는 이 변경을 적용하지 않았다. LM57B WSON은 TI에서 활성 품번이지만 공식 재고 화면과 DigiKey 대포장 목록만 확인돼 소량 인도는 미확정이다. [시험 KiCad 회로도·풋프린트·ERC·넷리스트](../review/a3-direct-monitor/A3-fast-thermal-schematic-trial.zip) · [NGR0008B 기계 도면](https://static.chipdip.ru/lib/783/DOC059783035.pdf#page=36) · [TI 주문 정보](https://www.ti.com/product/LM57/part-details/LM57BISDX-10/NOPB) · [DigiKey 품번](https://www.digikey.in/en/products/detail/texas-instruments/LM57BISDX-10-NOPB/2075513)

FPGA 중심에서 1.41 mm 떨어진 하면에 LM57을 옮기는 8층 시험도 수행했다. C37을 0201로 줄여도 새 랜드가 CORE_1V1 및 INPUT_OK 비아와 충돌했고 C38·C151의 배치와 설정 저항의 연결에도 이격 문제가 남았다. 이 시험은 DRC 57건, 미연결 5건이었다. 당시 PCB와 제조 검토본은 TMP302의 60°C/50°C 명목값을 적용했다. [배치 시험과 현행 하면 수정 기록](data/a3-core-bottom-width.json)

## 기준이 되는 reset 관계

PCI-SIG Mini Card Rev1.2의 p44 표 3-2를 텍스트와 원본 페이지 그림으로 대조했다. 전원 유효 후 CLKREQ# assertion은 최대 100µs, 전원 유효 후 PERST# 입력 해제는 최소 **1ms**, REFCLK 안정 후 PERST# 해제는 최소 100µs다. §3.2.4.3은 PERST#의 추가 기능 요구를 CEM에 참조한다. 이 Mini Card 표와 데스크톱 CEM의 100ms를 한 숫자로 합치거나, 표의 1ms만으로 참조된 모든 기능 요건이 없어졌다고 해석하지 않는다. **이 자료만으로 X61 WWAN 슬롯이 100ms 대기한다고 보장할 수 없다.** [PCI-SIG Mini Card Rev 1.2 표 3-2](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=44)

별개로 PCIe Fundamental Reset 종료 후 LTSSM Detect 진입의 기존 요구는 20ms다. PCI-SIG의 2021 Relaxed Detect Timing ECN은 **5GT/s보다 빠른** 장치에만 100ms 완화를 설명하므로 이 Gen1/Gen2 대상에 가져오지 않는다. Altera의 Gen1/Gen2 기동 설명 역시 전원 안정 후 reset 구간, reset 뒤 Detect, link 활성화/구성 접근을 구분한다. [PCI-SIG ECN 설명](https://pcisig.com/PCI%20Express/ECN/Base/RelaxedDetectTiming), [Altera FPGA Configuration via Protocol, p2](https://cdrdv2-public.intel.com/650344/wp-01132-stxv-cvpcie.pdf)

보드의 U8 출력은 **PROGRAM_N(구성 제어)**이고, 호스트 J1.22의 **PERST_N은 U7을 거쳐 FPGA R1에 전달되는 PCIe reset**이다. 둘은 다른 신호다. U8을 짧게 하면 구성 시작이 빨라질 수 있지만 호스트가 보낸 PERST#를 늘리지는 않는다. PERST#를 늦게 내부에 전달하는 것만으로 호스트의 탐색 마감이 연장되지도 않는다. Linux rescan으로 나중에 나타나는 결과는 디버깅에 유용하지만 cold-boot 규격 준수의 대체가 아니다.

## 이전 U21 단일 CT 커패시터 비교

TMP302는 전원 유효 후 35ms 준비 시간이 §8.2.3에서 typical, §9에서 기능 설명 문장으로 나온다. 보증 최대 연속 과열 응답 시간이 아니다. 이 35ms를 설계 기준으로 초기 입력 확인 시간을 남긴다. 당시 C147은 U21 CT4에 연결됐고 IO/CORE/AUX의 다른 일곱 CT는 각 1 nF였다. [TMP302 §8.2.3·§9](https://www.ti.com/lit/gpn/tmp302)

TPS3808에는 짧은 지연을 만드는 GND 직결 strap이 없다. CT 개방은 12/20/28ms, VDD 설정은 180/300/420ms다. **CT=130pF의 0.75/1.25/1.75ms**는 전기 특성표에 직접 제시된다. 130pF는 CT–GND 커패시터이며 전압 strap이 아니다. [TPS3808 Rev N, §6.6 및 §7.3.2](https://www.ti.com/lit/gpn/tps3808)

| C147 | U8 CT | 입력 지연 계산 최소–최대 | 35ms 기준 최소 여유 | 지연 소계 계산 상한 |
|---|---|---:|---:|---:|
| 15nF 5% | 개방, 기존안 | 45.986–87.217ms | 10.986ms | 132.661ms |
| 15nF 5% | 130pF | 45.986–87.217ms | 10.986ms | 106.411ms |
| 12nF 5% | 개방 | 36.788–69.774ms | 1.788ms | 115.217ms |
| 12nF 5% | 130pF | 36.788–69.774ms | 1.788ms | 88.967ms |
| **12nF 1%** | **130pF** | **38.337–67.116ms** | **3.337ms** | **86.309ms** |
| 10nF 1% | 130pF | 최소 31.948ms | −3.052ms | 75.123ms, 센서 기동 기준 불충족 |

`t=C×VTH/ICT`에 TPS386000 문턱·충전 전류 한계, capacitor 공차와 C0G 30ppm/K×60K를 적용했다. 세 단계의 1nF CT 상한은 합계 17.443ms다. CT 전류는 VCT=0.5V 시험점 수치이고 PCB 누설/충전 곡선/기생까지 포함한 생산 보증은 아니다. [TPS386000 전기 특성 및 CT 설명](https://www.ti.com/lit/ds/symlink/tps386000.pdf), [재현 계산](power-startup-timing.json)

12nF 5%보다 1%를 추천하는 이유는 더 이른 release를 만드는 최악 공차 여유를 약 1.55ms 늘리고, 늦은 release 상한을 약 2.66ms 줄이기 때문이다. U8을 줄여도 앞의 IO/CORE/AUX 정상 전압 확인은 남는다. U8의 최소 0.75ms는 FPGA PROGRAMN의 최소 accepted pulse 110ns보다 충분히 길지만, 이것만으로 과도 전압·노이즈 면역을 입증하지는 않는다.

| 채택 부품 | 실제 규격 | 확인 상태 |
|---|---|---|
| C147 KEMET **C0603C123F3GACTU** | 12nF,25V,C0G,1%,0603,max0.87mm | 제조사 exact specsheet; DigiKey 현재 페이지 5,026개, MOQ1 확인 |
| 새 C152 Murata **GRT1555C1H131FA02D** | 130pF,50V,C0G,1%,0402,max0.55mm | 제조사 exact reference sheet; 소량 CT 판매 목록 확인 |

[KEMET exact 문서](https://search.kemet.com/download/specsheet/C0603C123F3GACTU), [Murata exact 문서 2026-04-17](https://pim.murata.com/asset/pim4/ceramicCapacitorSMD/GRT1555C1H131FA02-01A-EN_PDF_CERAMICCAPACITORSMD), [C147 구매 페이지](https://www.digikey.com/en/products/detail/kemet/C0603C123F3GACTU/8572414), [C152 구매 페이지](https://www.digikey.com/en/products/detail/murata-electronics/GRT1555C1H131FA02D/16033897)

기존 U21 설계는 C152를 U8에 근접 배치하고 외부 CT 총량을 140 pF 이하로 할당했다. 130pF±1%와 drift 이후 PCB/패드 여유는 약 8.46pF다. U8에 **1.9ms의 engineering 할당**을 잡으면 소계는 86.459ms가 된다. 이 1.9ms는 TI가 새로 보증한 140pF 최대값이 아니다. 당시 90 ms 전원·리셋 측정 목표에서 레일 상승·전파에 약 3.5 ms를 할당했다. 다만 TPS62825A 설명의 ‘EN 후 약 250µs’는 보증 최대 ramp가 아니다. [TPS62825A §7.3.4](https://www.ti.com/lit/gpn/tps62825)

## FPGA 구성 시간은 별도

Lattice DS §3.31의 **tICFG 최대 33ms**는 VCC/VCCAUX/VCCIO8 중 마지막 공급 이후 INITN 상승까지의 항목이다. PROGRAMN을 low로 유지하면 초기화 상태를 떠나지 않으므로 내부 SRAM 초기화와 외부 reset 대기는 일부 겹칠 수 있다. 33ms를 통째로 누락하거나 항상 직렬 합산하는 방식 모두 실제 시점 관계를 확인해야 한다. **INITN 상승→bitstream→DONE/user mode→SERDES/PCIe Detect**도 각각 다르다. [ECP5 DS 표 3.42](https://www.latticesemi.com/view_document?document_id=50461), [sysCONFIG §5.1–5.4](https://www.latticesemi.com/view_document?document_id=50462)

[sysCONFIG 표 B.2·B.4](https://www.latticesemi.com/api/document/download?id=50462#page=58)의 프레임 수로 계산하면 비압축 582,274 B에 초기값이 서로 다른 EBR마다 2,318 B가 더해진다. 56개를 모두 개별 초기화할 때 소계 712,082 B다. 62 MHz 설정, −20%, 4비트로 이 부분만 읽어도 23.48~28.71 ms다. 저속 시작, 헤더, 속도 변경과 웨이크업은 따로 확인한다. [R4.10 계산 근거](manufacturing/a3-ntc-r4.md#구성-전송량-산정)

따라서 부품 두 개로 아날로그 지연을 줄일 수는 있지만, 이 변경만으로 일반 PCIe endpoint의 cold-boot 적합성을 닫을 수 없다. FPGA 소프트웨어 작업은 이번 범위에 추가하지 않는다.

## 이전 TMP303C 저상형 A3의 리셋 연결과 파형 검증

C147과 C166의 랜드는 U20.4 CT2와 GND에 연결된다. C147 2.2 nF만 실장하며 C166은 DNP다. WSON U8.3에는 C152 130 pF를 사용한다. [저상형 비교판 핀·실장 및 타이머 계산](data/a3-low-profile-pcie-startup-audit.json)

전원 유효, U42 공급과 OUT, INPUT_OK, 각 레일, ALL_RAILS_OK, PROGRAM_N, INIT_N, DONE, 호스트 PERST#, REFCLK와 링크 상태를 동일 시간축에 기록한다. U20 공급과 SENSE2가 계속 정상이면 냉각 시 U44가 INPUT_OK를 놓으며 입력 CT2는 다시 시작되지 않는다. 보호 입력도 하강한 경우에는 SENSE2의 상승과 CT2 복귀가 추가된다. 정상 기동, 고온 기동, brownout 복귀 및 온도 차단 후 복귀를 각각 시험한다. X61과 B1에서 호스트 리셋 파형을 각각 기록하고 구성·Detect 완료 시점을 비교한다. [온도 시험 절차](thermal-environment-design.md#조립품-시험과-합격-조건) · [실제 측정 위치](../review/a3-direct-monitor/a3-tps3898-thermal-probe-map.svg)
