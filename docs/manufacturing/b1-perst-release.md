# B1.10 소켓의 PERST# 해제와 REFCLK

## 회로와 변경

CEM에서 U5는 소켓 3.3 V·12 V와 선택형 AUX를 검사하고 160–240 ms 뒤 U4에 허가를 준다. U12는 Pi 5 V 분압과 U17의 합성 신호가 올라온 뒤 180–420 ms를 기다린다. U17은 JG1 전원 예고와 U11의 소켓 비교기 출력을 결합한다. 두 타이머가 끝나고 Pi RST_B·PWR_EN도 HIGH가 되면 U14가 A11을 놓고 U15가 슬롯 전압으로 HIGH를 구동한다. Mini의 U6는 C12 1,500 pF로 12–24 ms를 지연한다. 이 사양에 C12 ±5%를 선형 적용한 추정은 11.4–25.2 ms다. 기본 Mini는 3.3 V와 1.5 V 입력을 모두 감시하고 A3 전용 실장에서는 R30/R32로 1.5 V 감시를 우회한다. [B1.10 회로도 8쪽](../../review/b1-12v-monitor/B1.10-schematic.pdf#page=8) · [U5/U6 지연](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc2962-2963-2964.pdf#page=3) · [U12 지연과 CT 연결](https://www.ti.com/lit/ds/symlink/tps3808.pdf#page=11)

**U13에 TI SN74LVC1G57DBVR을 적용했다.** U12의 오픈드레인 RESET#은 R52 10 kΩ에서 상승한다. 합산 5–15 pF 가정에서 이전 U13의 0.7×VDD 지점에 33–100 ns/V가 계산되며, 이전 Nexperia 부품의 권장 한도는 10 ns/V다. 새 부품은 느린 입력을 허용한다. 3번 핀 IN0을 VCC에 묶어 AND 모드로 사용한다. 1번 핀은 빠른 전원 허가, 6번 핀은 U12의 복귀 허가, 4번 핀은 출력이다. TI의 6.1 ns 최대 전파 지연은 5 V ±0.5 V, 50 pF, 빠른 입력의 시험 조건이다. 초도품에서 U12.1/U13.6의 상승과 U13.1→A11 하강을 각각 기록한다. [이전 U13 전이 조건](https://assets.nexperia.com/documents/data-sheet/74LVC1G08.pdf#page=4) · [TI 느린 입력 설명](https://www.ti.com/lit/ds/symlink/sn74lvc1g57.pdf#page=8) · [AND 핀 구성과 기능표](https://www.ti.com/lit/ds/symlink/sn74lvc1g57.pdf#page=9) · [동특성](https://www.ti.com/lit/ds/symlink/sn74lvc1g57.pdf#page=6)

**U5·U6의 전원 정상 출력은 푸시풀로 구동한다.** 이전 47 kΩ 수동 풀업은 3.3 V에서 5–15 pF를 가정하면 2.0 V 근방에서 약 181–542 ns/V다. 이는 내부 약한 풀업을 제외한 RC 비교값이며, U3·U4의 10 ns/V 입력 한도와 차이가 크다. U5·U6의 DVCC를 각각 소켓 3.3 V에 연결해 출력을 능동 구동한다. R22·R27은 22 kΩ 풀다운이며 3.597 V와 저항 −2%에서 각각 약 167 µA를 부하로 건다. 초도품에서 U3.3과 U4.3의 상승·하강 에지, 현지 3.3 V와 각각 JM1.22/JC1.A11을 동시 계측한다. 동작 전압에서 수신기 입력 한도를 적용하고, 부분 전원 구간은 실제 소켓 리셋 유지와 함께 확인한다. [ADI DVCC 모드](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC2962-2963-2964.pdf#page=8) · [TI U3/U4 전이 조건](https://www.ti.com/lit/ds/symlink/sn74lvc1g11.pdf#page=5) · [B1.10 회로도 6–7쪽](../../review/b1-12v-monitor/B1.10-schematic.pdf#page=6)

## 전원과 클럭의 기준 시점

| 항목 | 기준 | 어디서 확인하는가 |
| --- | ---: | --- |
| CEM 전원 안정 → PERST# 해제 | 100 ms 이상 | 실제로 공급하는 레일 중 마지막 유효 시점부터 JC1.A11 |
| Mini 전원 유효 → PERST# 해제 | 1 ms 이상 | 실제로 공급하는 레일 중 마지막 유효 시점부터 JM1.22 |
| REFCLK 안정 → PERST# 해제 | 두 소켓 모두 100 µs 이상 | 해당 소켓의 차동 REFCLK 안정 시점부터 같은 PERST# 상승 |

CEM 감시 문턱은 소켓의 정상 범위 하한 아래에 있다. 예를 들어 U18의 낮은 상승 문턱 10.892 V부터 12 V가 1 V/s로 상승하면 11.04 V까지 약 148 ms 걸린다. 그동안 U5가 이미 허가 상태이고 JG1과 Pi 조건도 먼저 충족되면, U12의 최소 180 ms 지연을 사용하더라도 실제 소켓 전원 유효 이후는 약 **32 ms**만 남는다. 기본 운용에서는 DUT 전원을 먼저 안정화하고 JG1에는 부하 상태의 소켓 전원과 함께 검증한 공급원 PWR_OK를 사용한다. JG1 조기 허가, 느린 램프, Pi 동시 인가 및 전원 복귀의 결과는 가정 없이 소켓에서 잰다. [CEM 전원·클럭 해제 규격](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=36) · [Mini Card 표 3-2](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=44) · [B1.10 넷리스트와 계산 예](../data/b1-10-perst-release.json)

REFCLK 차동선은 JH1/JH2에서 각각 JM1/JC1로 연결된다. R5는 CEM에서 CLKREQ#를 LOW로 요청하지만 클럭이 안정되었다는 피드백은 없다. Pi RST_B가 클럭 안정 50 µs 뒤 풀리고 벤치의 전원 타이머가 이미 끝난 경우, 클럭 여유는 약 50 µs에 그친다. Linux 드라이버로 실행하는 벤치에서 이 경우가 보이면 호환 드라이버의 `dtparam=pciex1_tperst_clk_ms=1`을 초기 비교점으로 사용할 수 있다. 같은 OS, Pi EEPROM 버전, 구성을 기록하고 소켓 파형과 정상 Endpoint 링크로 재판정한다. Pi 부트로더 단계와 전원 복귀 직후의 동작은 각각 캡처한다. Linux에서 호스트 PERST# 이후 링크를 기다리는 구간은 전원 유효 이후의 요구 시간과 별개다. [Pi FFC 사양](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf#page=7) · [Pi 호스트 설정](https://github.com/raspberrypi/firmware/blob/master/boot/overlays/README) · [Linux 드라이버 해제 및 링크 대기](https://github.com/raspberrypi/linux/blob/rpi-6.12.y/drivers/pci/controller/pcie-brcmstb.c#L1644)

## Mini 소켓의 정상 전압 범위와 리셋 시험

U6의 PG1–PG4를 REF에 연결해 +ADJ 기준 0.500 V를 선택한다. R28을 4.87 kΩ, R30을 18.0 kΩ으로 변경했다. 0.4975–0.5025 V 문턱, ±15 nA 입력 전류, 저항 ±0.1%와 온도 변화 65 K에서 각각 ±25 ppm/K를 넣어 아래 값을 계산했다. A3만 시험할 때는 R30을 제거하고 R32에 10 kΩ을 실장한다. 일반 Mini 카드 시험은 R30과 1.5 V 공급을 복구하고 R32를 제거한다. [B1.10 회로도 7쪽](../../review/b1-12v-monitor/B1.10-schematic.pdf#page=7) · [ADI 전기 특성과 +ADJ 선택](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC2962-2963-2964.pdf#page=3) · [Mini Card 전원 표 3-9](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=55)

| 소켓 레일 | 이전 U6 감지 범위 | 수정 U6 감지 범위 | 소켓 하한 | 정상 하한에서 복귀 여유 |
| --- | ---: | ---: | ---: | ---: |
| 3.3 V | 3.086–3.144 V | 2.908–2.963 V | 3.003 V | 40.37 mV |
| 1.5 V | 1.442–1.468 V | 1.388–1.412 V | 1.425 V | 12.97 mV |

이 설정에서 U6 타이머는 소켓 전압이 규격 범위에 들어오기 전에 시작할 수 있다. 계산상 차이는 3.3 V에서 최대 95.43 mV, 1.5 V에서 최대 36.96 mV다. C12의 11.4 ms 하한 추정과 1 ms 전원 설정 시간을 사용하면, U6만 리셋 해제를 결정하는 선형 램프에서 각각 약 9.18 V/s와 3.55 V/s보다 느릴 때 규격 여유를 모두 쓸 수 있다. 저속 램프와 전원 무효 상태의 리셋 검증은 TP9·TP11·U6.5·JM1.22에서 시행한다. [문턱 계산과 넷리스트](../data/b1-10-perst-release.json)

| 시험 | B1.10 구성과 판정 |
| --- | --- |
| A3의 정상 기동 기준 | DUT 전원을 먼저 올린 뒤 Pi를 기동한다. 3.3 V, REFCLK, RST_B와 실제 JM1.22를 기록한다. C12는 표준 1.5 nF다. |
| 호스트 지연 민감도 | Pi의 Linux 드라이버가 링크를 시작하는 구성에서 `pciex1_tperst_clk_ms`를 바꿔 REFCLK에서 Pi RST_B까지의 지연을 만든다. 100 ms와 150 ms를 비교점으로 시작하고 JM1.22에서 실제 간격을 읽는다. Pi 부트로더, FFC의 RST_B, U6.5 중 실제 지배 조건을 파형으로 구분한다. |
| Mini 표의 1 ms 근접 조건 | 기본 조립 C12와 전원 선행 기동으로는 이 조건을 설정할 수 없다. X61에서 슬롯 타이밍을 직접 캡처한다. 정밀 재현에 쓰는 시험원은 REFCLK와 전원 유효가 확인된 상태에서 PERST#를 제어해야 한다. U6의 RT 개방은 약 250 µs라는 전형값만 있어 대체 방법으로 사용하지 않는다. |

Pi CM5 사용 사례에서는 스위치가 있는 장치의 열거 문제가 `pcie_tperst_clk_ms=250`을 적용한 뒤 해소됐다고 보고했다. Pi 커널은 해당 지연을 REFCLK가 동작하는 동안 출력 PERST#를 LOW로 잡는 데 쓴다. 전원 유효 기준과 A3의 endpoint Detect는 별도로 계측한다. [사용자 보고와 Raspberry Pi 답변](https://github.com/raspberrypi/linux/issues/7172) · [Pi 커널 리셋 순서](https://github.com/raspberrypi/linux/blob/rpi-6.12.y/drivers/pci/controller/pcie-brcmstb.c#L1644) · [U6 RT 개방 동작](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC2962-2963-2964.pdf#page=15)

## 캡처와 판정

1. CEM은 P2의 TP13–TP14(12 V), TP3–TP4(3.3 V), 사용 시 TP5–TP6(AUX), TP7(PERST#)과 TP10–TP11(REFCLK)을 사용한다. Mini는 TP9과 필요 시 TP11, TP2(PERST#) 및 상면의 M CLK에서 기록한다. Pi RST_B는 CEM U4.1 또는 Mini U3.1에서 읽는다.
2. 전원과 PERST#는 최대 10 µs 샘플 간격으로 기록하고, REFCLK는 진폭과 주기를 판독할 수 있는 차동 프로브 및 고속 기록을 사용한다. 장시간·고속 기록을 나눴다면 동일한 획득에서 공통 PERST# 에지 또는 동기 기준으로 정렬한다. 정렬과 채널 간 스큐의 합을 시간 오차로 남긴다. REFCLK가 중간에 끊기면 마지막으로 연속 안정 상태에 진입한 시점을 사용한다. 이 타이밍 판정과 규격 부하에서의 지터·진폭 시험은 각각 기록한다.
3. 전원이 먼저 안정된 기동, Pi와 DUT 동시 인가, JG1만 복귀, 소켓 레일만 늦게 복귀, REFCLK 지연을 각각 캡처한다. 한 번의 해제 이벤트 앞에서 PERST#가 LOW인 구간을 포함하고, 해당 레일 초기 상승 또는 이미 유효했던 충분한 관측 시간을 담는다. 정상 Endpoint의 실제 열거는 P2 전원 계측과 별도로 수행한다. [P2 계측점](b1-cem-power-probe-p2.md) · [Mini/CEM REFCLK 지도](../interface-bench.md#refclk-계측)

다음은 CEM 전원 우선 기동의 입력 예시다. 실제 CSV는 `time_ns,perst_V,v12_V,v33_V`를 포함해야 한다. 사용 중인 AUX는 `aux_V` 열과 `--aux-error-v`, Mini의 1.5 V는 `v15_V` 열과 `--v15-error-v`를 추가한다. 모든 시간은 같은 획득의 ns로 준다.

```sh
python3 scripts/check_b1_perst_release.py release.csv --profile cem \
  --v12-error-v 0.01 --v33-error-v 0.01 --perst-error-v 0.02 --deskew-ns 100 \
  --clk-stable-earliest-ns 549980000 --clk-stable-latest-ns 550000000 \
  --clk-observed-through-ns 551300000 --output release-result.json
```

분석기는 마지막 정상 전압 구간의 시작과 소켓 PERST#가 2.0 V 이상이 되는 에지를 샘플과 오차로 묶는다. REFCLK 안정 시점 범위는 원본 고속 파형에서 정해 같은 시간축의 값을 입력한다. 분석기는 각 레일의 정상 범위와 100 ms 또는 1 ms, REFCLK 100 µs를 개별 판정한다. 종료 코드는 통과 0, 위반 1, 경계가 불확도와 겹치거나 관측이 부족하면 2다. 전원 상실 시 500 ns 하강 판정에는 기존 분석기를 사용한다. [리셋 해제 분석기](../../scripts/check_b1_perst_release.py) · [전원 상실 분석기](../../scripts/check_b19_power_loss.py)
