# B1.11 CEM 리셋 해제 타이머

B1.11은 Pi 5가 첫 링크를 확인하기 전에 일반 PCIe 카드의 리셋이 풀릴 여유를 확보한 4층 비교판이다. 기본형의 CEM 전원 구성을 사용한다. Mini PCIe와 일반 PCIe의 데이터·REFCLK 경로, 소켓 전원과 PWR_OK 접점은 B1.10 위치를 사용한다. JH1 또는 JH2에 FFC를 하나만 연결한다. [B1.10 기구와 소켓 구성](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/interface-bench.md)

## 회로와 시간 예산

| 경로 | 기능 | 계산 또는 사양 |
| --- | --- | ---: |
| U12 TPS3808G01DBVR | R51을 제거하고 CT를 개방한다. 기존 Pi 5 V 감시와 U17 출력에 따른 리셋 해제 | 12–28 ms |
| U22 LTC6994IS6-1#TRMPBF | U12가 정상 HIGH가 된 뒤 상승 에지를 지연한다. R66 191 kΩ, R67 1 MΩ, R68 523 kΩ로 DIV 코드 5를 선택한다. | 119.17–131.32 ms |
| U12 → U22 | 두 타이머가 정상 동작 중인 상태에서 순차 해제 | **131.17–159.32 ms** |
| U5 LTC2962 | 소켓 전원의 기존 독립 감시와 해제 허가. U12·U22 경로와 병렬로 진행한다. | 160–240 ms |
| U17 → U13 → U14/U15 | JG1 또는 빠른 소켓 감시가 LOW가 되면 U22를 거치지 않고 직접 리셋을 당긴다. | 전원 상실 파형에서 판정 |

U22의 공칭 지연은 `32768 × 191 kΩ / 50 kΩ × 1 µs = 125.17 ms`다. −40~85°C에서 R66의 초기·온도·조립/노화 예산 ±1.85%와 타이머 ±3%를 곱해 범위를 잡았다. DIV의 공차와 최대 입력 누설을 포함한 분압은 **0.34059–0.34622 × V+**로, 코드 5의 **0.32875–0.35875 × V+** 안에 든다. C30은 U22 근처의 100 nF 바이패스다. [U22 정확도·입력과 DIV 표](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc6994-1-6994-2.pdf#page=3) · [DIV 코드와 에지 동작](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc6994-1-6994-2.pdf#page=13) · [U12 CT 개방 시간](https://www.ti.com/lit/ds/symlink/tps3808.pdf#page=7)

U5가 이미 허가 상태이고 U12의 타이머가 Pi RST_B 상승과 동시에 시작하며 PWR_EN이 HIGH라면, 가장 늦게 해제될 때에도 Pi 드라이버의 **명목 200 ms 중 약 40.7 ms**가 링크에 남는다. U12 시작이 더 늦거나 U5가 다시 타이머를 시작하면 이 계산을 적용할 수 없다. 예를 들어 U5가 Pi RST_B와 함께 시작하고 허가에 240 ms가 걸리면, U22를 적용해도 Pi의 첫 탐색을 놓칠 수 있다. [Pi 호스트 드라이버의 링크 시간](https://github.com/raspberrypi/linux/blob/rpi-6.12.y/drivers/pci/controller/pcie-brcmstb.c#L1626-L1685) · [U5 지연 표](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc2962-2963-2964.pdf#page=3)

소켓 전원 유효보다 U12가 먼저 시작하면 그 차이만큼 100 ms 여유를 소모한다. U5가 이미 허가한 경우 허용되는 선행 시간은 계산상 **31.17 ms 이하**다. 12 V 감시가 10.892 V에서 허가되고 1 V/s로 올라가면 11.04 V까지 약 148 ms 걸린다. 이 경우에는 JG1이 충분히 늦게 허가되도록 하고 12 V·3.3 V·사용 중인 AUX를 소켓에서 확인해야 한다. REFCLK의 최소 100 µs도 따로 확인한다. U22가 전원 투입 시 초기화되는 동안 입력을 읽지 않고, 초기화 끝에 입력이 이미 HIGH면 지연 없이 출력이 HIGH가 될 수 있다. 안정적인 전원에서 U22의 전형 초기화 시간은 약 **1.91 ms**이고 U12 CT 개방 지연은 최소 12 ms다. 실제 느린 램프와 얕은 Pi 재인가에서는 U22가 준비된 뒤 U12가 해제되는지 측정한다. [CEM 전원·리셋 시간](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=36) · [U22 초기화 동작](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc6994-1-6994-2.pdf#page=16)

## 초도 시험

1. 전원을 끄고 CEM은 JH2에만 FFC를 연결한다. 계측 보드 P2를 사용해 전류 제한을 적용한 DUT 3.3 V와 12 V를 먼저 올린다. 부하를 건 상태에서 JG1 PWR_OK가 두 전원의 유효 상태를 나타내는지 확인한다.
2. Pi 5 microSD·Gen1에서 B1.10의 500 ms 대조군과 B1.11을 비교한다. B1.11에서는 500 ms에서 시작해 **200 ms → 100 ms**로 줄여 본다. 호스트 지연을 0으로 시험하려면 먼저 소켓 REFCLK가 해제 전에 100 µs 연속 안정되는지 확인한다. Pi 부트로더 단계와 Linux 링크 탐색을 각각 관측한다.
3. 오실로스코프에서 U12.1, U22.1, U22.6, U13.1, Pi RST_B(U4.1), 소켓 PERST#(P2 TP7), JG1과 소켓 레일을 본다. 타이머와 소켓 전원·REFCLK 기록의 획득 속도가 다르면 공통 기준 에지로 정렬한다. ZIP의 `scripts/check_b1_perst_release.py`로 전원·클럭 설정 시간과 Pi–소켓 리셋 간격을 계산한다.
4. 동시 시작, JG1 짧은 LOW, Pi 5 V 부분 단절, 12 V·3.3 V만 복귀, 느린 램프에서 U12·U22가 다시 시간을 확보하는지 본다. 소켓 500 ns 차단 시험도 반복한다. 그 뒤 P2를 빼고 알려진 x1 기준 카드를 장착해 실제 첫 열거와 전원 복귀 후 재열거를 Linux 로그와 `lspci -Dvv`로 확인한다. [Pi 설정과 파형 판정](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/b1-perst-release.md#pi-5의-첫-링크-탐색)

## 제조 및 조립 자료

엔지니어링 ZIP에는 B1.11 KiCad, 10장 회로도, Gerber와 PTH/NPTH, IPC-D-356, BOM/CPL, 3D STEP, 양면 렌더링, 리셋 영역의 외층·내층 Gerber 확대와 검사 결과를 넣었다. R51을 제거하고 U22·R66–R68·C30을 실장한다. U22·R67·R68·C30은 상면, R66은 하면이다. B1.11의 Mini 3.3 V 단독, CEM AUX, 두 옵션을 함께 적용한 조합은 각자의 BOM·CPL·상면 스텐실을 사용한다. 소켓 리셋·전원 상실·링크와 조립 간섭은 초도품에서 검증한다. [조립 옵션 안내](b1-11-populations.md)

[B1.11 통합 검토](../../review/index.html#b1-11-cem-release) · [B1.11 검사 데이터](../data/b1-11-cem-release-timer.json) · [U22 소량 부품 페이지](https://www.digikey.com/en/products/detail/analog-devices-inc/LTC6994IS6-1-TRMPBF/2399242)
