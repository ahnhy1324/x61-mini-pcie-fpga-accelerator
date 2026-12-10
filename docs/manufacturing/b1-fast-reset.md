# B1.6 CEM 전원 이상 리셋 검토판

Raspberry Pi 5 기반 시험 벤치의 일반 PCIe 소켓 JC1에 빠른 저전압 리셋을 추가했다. KiCad 9.0.7 기준 회로도는 8장이고 4층 PCB 배선과 제조 출력 검증을 마쳤다. **전원 하강 타이밍과 호스트 운용은 초도 실측이 필요하다.** [B1.6 KiCad 프로젝트](../../hardware/b1-fast-reset/pcie_interface_bench.kicad_pro) · [B1.6 통합 검토 화면](../../review/index.html#b1-fast-reset) · [B1.6 제조 검토 ZIP](../../review/b1-fast-reset/B1.6-CEM-ENGINEERING.zip)

## 회로 동작

- U7은 Pi 쪽 5 V가 0 V일 때 벤치 전원 분압망을 비교기 입력과 절연한다. U8/U9는 JC1과 같은 션트 후단의 3.3 V, 12 V, 선택형 3.3 Vaux를 U10의 1.25 V 기준과 비교한다. U7의 네 번째 채널은 SEL4를 GND로 고정하고 양단을 NC 처리했다. Pi FFC에서 비교기 4채널의 데이터시트 상한 28 mA를 포함해 40 mA 미만을 설계 예산으로 잡았다. FFC 전류와 전원 인가 시 돌입은 계측 항목이다. [TMUX1511](https://www.ti.com/lit/ds/symlink/tmux1511.pdf#page=3) · [TLV3602](https://www.ti.com/lit/ds/symlink/tlv3601.pdf#page=7) · [REF3112](https://www.ti.com/lit/ds/symlink/ref31.pdf) · [Raspberry Pi FFC](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf#page=6)
- 저전압이 감지되면 U11과 U13이 즉시 U15를 고임피던스로 전환하고, 소켓 옆의 U14가 PERST#를 LOW로 구동한다. U14는 **Pi 5 V**에서 동작하므로 슬롯 3.3 V와 독립적으로 LOW를 만들 수 있다. 정상 시 U15는 기존 U4의 Pi RST_B·PWR_EN·느린 전원 감시 조건을 전달하고, 슬롯 3.3 V 기준 HIGH를 내보낸다. R36은 두 드라이버의 전환이 겹칠 때 전류를 7.74 mA 이하로 제한한다. R21 3.3 kΩ은 두 드라이버가 고임피던스일 때 LOW를 유지한다. CEM 입력 및 U14 누설을 포함한 계산상 HIGH 하한은 **2.087 V**로, 규격 하한 2.0 V에 대해 약 87 mV 여유다. 접점에서 노이즈와 GND 전압차를 포함해 확인한다. [U14 오픈드레인](https://www.ti.com/lit/ds/symlink/sn74lvc1g07.pdf#page=6) · [U15 3상태 버퍼](https://www.ti.com/lit/ds/symlink/sn74lvc1g126.pdf#page=6) · [CEM 입력 레벨](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=35)
- U12 TPS3808G01DBVR은 호스트 5 V와 U11의 상태가 복구된 뒤 **180–420 ms** 동안 리셋 해제를 보류한다. R51 100 kΩ이 CT 설정을 선택한다. 호스트 저전압의 계산 범위는 하강 3.908–4.489 V, 상승 최악 4.624 V다. 이 지연의 시작점은 회로의 감지 문턱이므로, 천천히 켜지는 전원에서 CEM 유효 범위에 진입한 시점과 REFCLK 안정 시점을 별도로 측정해야 한다. [TPS3808 핀과 CT](https://www.ti.com/lit/ds/symlink/tps3808.pdf#page=4) · [TPS3808 타이밍](https://www.ti.com/lit/ds/symlink/tps3808.pdf#page=7)

| JC1 구성 | 실장 | 미실장 |
| --- | --- | --- |
| AUX를 쓰지 않는 카드 | R35, R46 | R33, R47 |
| AUX 필수 카드 | R33, R47 | R35, R46 |

AUX 구성은 전원을 분리한 뒤 JP2.4 공급과 함께 변경한다. R46·R47을 모두 열면 R48이 빠른 리셋을 유지한다. 한 쌍을 동시에 실장하면 전압 감시가 잘못 동작할 수 있으므로 표에 따라 실장한다.

## 전압과 시간

분압기 공칭값은 3.3 V와 AUX에서 1.30 kΩ/1.00 kΩ, 12 V에서 7.50 kΩ/1.00 kΩ이다. 스위치 ON 저항과 비교기 측 100 kΩ 풀다운을 분압비에 포함했다. 모델은 기준 전압·온도·보드 오차에 ±8 mV, 비교기 오프셋·히스테리시스에 ±10 mV, 입력 바이어스에 ±5 µA, 분압 저항의 초기 오차·25 ppm/K 온도 편차·조립 오차를 적용한다. 4.5 ns는 TI의 ±50 mV 오버드라이브 및 정해진 부하에서의 비교기 수치다. 표는 최악의 감지 문턱을 넘어 입력에 50 mV가 더 확보되는 시간에 후단 지연 예산 60 ns를 더했다. 이 예산은 배선·논리·출력 부하 확인을 위한 설계 가정이다. [비교기 전기 특성](https://www.ti.com/lit/ds/symlink/tlv3601.pdf#page=7) · [CEM Figure 10·11](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=27) · [CEM TFAIL·전원 및 클럭 지연](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=36)

| 레일 | 하강 문턱 범위 | 급락 | 3 V/µs | 2 V/µs | 1 V/µs | 0.5 V/µs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 3.3 V·AUX | 2.825–2.959 V | 88 ns | 174 ns | 222 ns | 367 ns | 658 ns |
| 12 V | 10.420–11.023 V | 124 ns | 435 ns | 609 ns | 1,131 ns | 2,175 ns |

표는 입력 부하 **30 pF** 조건이다. 급락은 3.6→2.50 V 및 12.96→9.70 V 스텝, 선형 하강은 접점이 각각 3.00 V 및 11.04 V를 지난 순간부터 계산했다. 12 V에서는 감지 문턱 상단과 11.04 V의 계산 여유도 약 17 mV여서 리플과 접지차를 측정해야 한다. 전압이 문턱에 못 미치는 얕은 하강, 짧은 펄스에서 타이머 재시작 여부, 호스트 5 V 동시 하강, 과전압은 이 표의 범위 밖이다. [10·20·30 pF 결과](../data/b1-fast-reset-timing.json) · [Python 계산](../../scripts/b1_fast_reset_timing.py)

같은 30 pF 모델에서 비교기 입력이 최악 코너의 하강 문턱에 닿는 시점만 따로 계산했다. 12 V가 2 V/µs로 떨어질 때 그 시점은 **337 ns**이며 출력까지 163 ns가 남는다. 이 조건의 609 ns는 50 mV 오버드라이브까지 기다리는 계산이므로 실제 실패를 뜻하는 파형은 아니다. 1 V/µs에서는 문턱 도달 자체가 **647 ns**로 추정된다. 이 최악 코너에서는 비교기 부품의 전파 지연만 줄여도 500 ns를 맞출 수 없다. 0 mV 결과와 50 mV 결과 사이의 실제 전환 및 리플 여유를 P1에서 확인한다.

### 12 V 감지 분압의 변경 한계

30 pF 입력 모델에서 R40을 1.00 kΩ으로 고정하고 R39를 1 Ω 간격으로 계산했다. 규격의 하강 문턱 창은 12 V에서 9.70–11.04 V다. 11.04 V에서 정상 운용할 수 있도록 상한을 넘지 않는 가장 큰 R39 계산값은 **7.512 kΩ**이다. 그 값의 최악 문턱 도달은 1 V/µs에서 **632 ns**, 입력 RC를 0으로 두어도 **605 ns**다. 따라서 이 조건에서 500 ns를 달성하려면 문턱 공차 자체를 줄여야 한다. [CEM 하강 문턱 창](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=27) · [CEM 500 ns](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=36) · [분압 스윕 데이터](../data/b1-fast-reset-timing.json)

| R39 분압 검토 | 최악 하강 문턱 범위 | 1 V/µs에서 문턱 도달 | 50 mV 오버드라이브 및 후단 60 ns 포함 |
| --- | ---: | ---: | ---: |
| 7.50 kΩ 실장값 | 10.420–11.023 V | 647 ns | 1,131 ns |
| 7.512 kΩ 계산상 정상 범위 상한 | 10.435–11.039 V | 632 ns | 1,117 ns |
| 7.620 kΩ 계산상 문턱 500 ns 경계 | 10.567–11.179 V | 500 ns | 990 ns |
| 8.037 kΩ 계산상 전체 지연 500 ns 경계 | 11.078–11.722 V | 규격 하한 도달 전 | 500 ns |

7.620 kΩ에서는 일부 부품 코너가 **정상 전압 범위에서** 리셋을 건다. 이 때문에 B1.6 기본 BOM은 7.50 kΩ으로 유지한다. 3.3 V·AUX는 0.5 V/µs에서 유사하게 분압만 조정하면 문턱 도달은 줄일 수 있지만, 허용 범위에서 50 mV와 60 ns를 포함한 최선 계산이 585 ns다. 실제 비교기 응답을 좁히려면 12 V는 1·2 V/µs, 3.3 V·AUX는 0.5·1 V/µs에서 **접점 전압·비교기 입력·JC1.A11**을 같은 시간축으로 잡는다. 느린 하강 외에도 정상 리플에서의 오차단을 기록한다.

## PCB와 실측

- 최종 KiCad에서 **ERC·DRC 위반·미연결·회로도 대조 각각 0건**이다. 새 선분은 상·하면의 0°·45°·90°로 작성했다. 전원·감지·리셋 배선에 추가한 선분은 0.18 mm 313개, 기존 3.3 V 경로를 접속점에서 분할·우회한 선분은 0.20 mm 4개, FFC 5 V 주 배선은 0.30 mm 9개다. B1.5의 PCIe 차동·REFCLK 선분 및 비아 178개와 반경 0.5 mm 이내의 양쪽 내층 GND 형상을 대조했다. 두 내부 GND는 각각 하나로 이어져 있다. 새 관통 비아는 105개다. [KiCad·넷리스트·레이어 검증](../data/b1-fast-reset-checks.json)
- X2 Gerber 11층과 절대 좌표 Excellon을 KiCad와 별개로 다시 읽었다. 외곽과 하면 마스크·페이스트를 B1.5와 대조했고 신규 부품과 DNP의 랜드 좌표 120개를 상면 동박·마스크·페이스트에서 확인했다. 신규 비아는 0.30 mm이며, PTH 460개·NPTH 10개, IPC-D-356 비아 285개다. 드릴 좌표의 비교 허용차는 Excellon 출력의 0.001 mm 자리수에 따른 ±0.00051 mm다. [거버·드릴 확대](../../review/b1-fast-reset/B1.6-registered-cam.png)
- 기본 BOM 96개와 상면 SMT 좌표 92개·관통홀 좌표 4개를 품번·값·풋프린트로 대조했다. 베어 동박 테스트패드와 체결홀은 구매 BOM에서 제외한다. R32·R33·R47은 기본 페이스트·실장 좌표에서 빠지고 선택 실장표에 포함한다. OpenCascade에서 기본 실장 STEP이 유효하며 B1.5에서 이어진 부품 60개의 모델 외형 위치와 기판 외형이 일치한다. 새 부품 C19와 H4의 Ø6 mm 체결 외형 사이 명목 간격은 **1.272 mm**다. [기구 검증 데이터](../data/b1-fast-reset-mechanical.json)
- 첫 실측은 DUT 없이 전류 제한 전원, [P1 접점 지그](b1-cem-power-probe.md), 저용량 프로브로 진행한다. 전원 접점, 비교기 감지점, U14 입력과 JC1.A11을 같은 시간축에 놓고 3.3 V·12 V·선택 실장 AUX를 각각 내린다. **레일 규격 하한→PERST# ≤0.8 V**와 감지 문턱→PERST#를 따로 기록한다. 접점의 급락·선형 하강·짧은 펄스와 Pi 5 V 동시 상실을 별도 파형으로 저장한다. 복구 시 레일 정상→해제 100 ms 이상, 실제 REFCLK 안정→해제 100 µs 이상, 리셋 펄스 폭 100 µs 이상과 접점 HIGH ≥2.0 V를 확인한다. [CEM Table 2](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=36)

## 초도 견적 예산

JLCPCB Standard 단면 조립을 예산 기준으로 잡았다. B1.5 계획액에 새 피더 15종 × $1.53, 신규 SMT 접합 114점 × $0.0016/장, 신규 부품 $21–30/장을 더했다. 비교기 두 개의 공개 소량 단가는 10개 기준 $15.78/장, 한 개 기준 $20.24/장이다. 나머지 부품·소량 수급 여유를 합산해 범위를 잡았다. [JLCPCB 조립 요율](https://jlcpcb.com/help/article/pcb-assembly-price) · [TLV3602DGKR 소량 단가](https://www.digikey.com/en/products/detail/texas-instruments/TLV3602DGKR/17748367) · [REF3112AIDBZR](https://www.digikey.com/en/products/detail/texas-instruments/REF3112AIDBZR/1573922) · [B1.5 기준 예산](b1-aux-monitor.md#제작비-계획)

| 수량 | B1.6 제작·조립 계획액 |
| ---: | ---: |
| 5장 | $511–568 |
| 10장 | $807–921 |
| 20장 | $1,390–1,618 |

기존 4층 기판 단가와 조립 조건을 적용한 계획액이다. 조립사 실제 견적, 부품 조달·공급 방식, 배송·세금, 호스트와 PSU 및 기구는 별도로 확인한다.
