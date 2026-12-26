# B1.11 Mini 냉간 기동 비교 조립

**교체할 부품은 지그 상면의 C12 한 개다.** A3 카드의 C12는 그대로 둔다. B1.11 통합 조립을 먼저 시험하고, U6가 리셋 해제 시점을 결정할 때만 긴 지연을 비교한다. 아직 실측한 지연이나 X61 열거 결과는 없다.

| B1.11 통합 실장 | C12 사양과 주문 품번 | U6 지연 비교값 | Pi RST_B와 U6 계시 시작이 같을 때 늦은 해제 후 남는 시간 |
| --- | --- | ---: | ---: |
| 기본 조립 | 1.5 nF 50 V C0G ±5% 0603, `C0603C152J5GACTU` | 11.4–25.2 ms | 174.8 ms |
| 이 시험 ZIP | 10 nF 25 V C0G ±1% 0603, `C0603C103F3GACTU` | 79.2–161.6 ms | 38.4 ms |
| 계산만 수행한 후보 | 12 nF ±1% | 95.04–193.92 ms | 6.08 ms |

U6 LTC2962의 RT 지연은 근사식 `C[pF] = 83 × t[ms]`로 선택한다. 1,500 pF에서 명시한 최소·전형·최대 12·18·24 ms에 용량비와 초기 허용오차를 곱했다. **10 nF의 양 끝값은 선형 추정치**다. 온도, 누설, 레일 상승, U6 기동과 전파 지연은 실측한다. Raspberry Pi의 rpi-6.12.y 드라이버가 자체 리셋 해제 후 기다리는 약 100 ms와 추가 폴링 최대 약 100 ms를 합쳐 200 ms로 비교했다. 이 시간에 실제 링크 훈련도 들어가므로 12 nF는 보류했다. 부트로더와 다른 커널의 동작은 별도 확인한다. [ADI 전기 특성](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc2962-2963-2964.pdf#page=3) · [RT 선정식](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc2962-2963-2964.pdf#page=15) · [KEMET 10 nF 규격](https://www.tme.eu/Document/bdcf8f99ecb5a09abb7e4a7a08a2b891/C0603C103F3GACTU.pdf) · [Pi 링크 대기 코드](https://github.com/raspberrypi/linux/blob/rpi-6.12.y/drivers/pci/controller/pcie-brcmstb.c#L1644-L1679)

## 작업 순서

1. 무전원 상태에서 지그의 R32·R33·R47 실장, R30·R35·R46 미실장을 확인한다. JH1에만 Pi 5 FFC를 꽂고 JC1과 JP2는 비운다. A3 USB-C는 분리한다. JP1.1은 GND, JP1.2는 전류 제한 외부 3.3 V, JP1.3은 개방이다. Pi 전원은 별도다. 전원이 들어간 상태에서 카드나 FFC를 바꾸지 않는다.
2. 3.3 V 전용 기준 Mini 카드로 먼저 확인한다. DUT 전원을 먼저 올릴 때 Pi 쪽 역급전이 없는지 확인한다. TP9·R18.1·TP1·R27.2·TP2와 M CLK를 공통 시간축에 기록한다. 신호가 계속 HIGH였으면 캡처를 앞당겨 유효해진 시점을 찾는다. 원본에서 알 수 없는 시각은 빈칸으로 둔다.
3. 같은 A3와 동일한 호스트 설정으로 DUT 전원 선행, 두 공급 동시 기동, 웜 재시작을 구분한다. A3 TP1은 PROGRAM_N, TP2는 INIT_N, TP3은 DONE, R4.2는 FPGA 측 PERST#다. Detect 진입과 Linux 첫 열거까지 각각 기록한다. 첫 스캔이 끝난 뒤 재검색으로 발견한 결과도 따로 남긴다.
4. R27.2가 마지막으로 올라오는 기동이 재현될 때 전원을 전부 끄고 방전을 확인한다. 지그 상면 U6 아래쪽 C12 중심은 KiCad 절대좌표 **X 109.750, Y 159.400 mm**다. 기존 부품을 제거하고 10 nF 하나를 실장한다. 병렬로 덧대지 않는다. 0603 MLCC는 외관으로 용량을 식별하기 어려워 작업표와 보드에 값을 표시한다. 실장 후 양단 단락과 납땜 상태를 검사하고 같은 순서로 재시험한다.
5. 전원과 클럭이 안정적이어도 R18.1 또는 TP1이 마지막인 경우 C12에 따른 변화가 없을 수 있다. TP2가 내려오지 않은 채 A3의 온도 보호만 동작했다면 호스트의 새 리셋 없이 카드가 다시 기동할 수 있다. 이 경우를 냉간 기동 성공으로 집계하지 않는다. 시험 후에는 1.5 nF로 복구한다.

## 리셋 원인 구분

| 지그 측 위치 | 연결과 읽는 값 |
| --- | --- |
| TP9 | R7 뒤 M_3V3. 3.003–3.597 V에 들어와 유지되기 시작한 시점 |
| R18.1 | JH1.16과 U3.1의 Pi RST_B |
| TP1 | JH1.13과 U3.6의 Pi PWR_EN |
| R27.2 | U6.5와 U3.3의 M_RAILS_OK. RT인 C12.1에는 프로브를 대지 않는다. |
| TP2 또는 R19.1 | U3.4에서 나온 실제 JM1.22 PERST# |
| 상면 M CLK | 차동 REFCLK의 안정 시각. 마이너스 X 68.5375, 플러스 X 68.8625, 공통 Y 143.400 mm |

U3의 세 입력이 계속 HIGH로 유지되는 경우 TP2 해제 시각은 마지막 입력 시각에 게이트와 부하의 지연을 더한 값이다. U6는 REFCLK를 감시하지 않는다. TP9 기준 1 ms 이상, REFCLK 안정 후 100 µs 이상을 각각 확인한다. Mini CLKREQ#는 전원 유효 후 100 µs 안에 LOW여야 한다. Gen1에서 Fundamental Reset 종료 후 Detect 진입 한도는 20 ms다. DONE·Detect·열거를 서로 구별한다. [TI 3입력 AND](https://www.ti.com/lit/ds/symlink/sn74lvc1g11.pdf) · [Mini Card 표 3-2](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=44) · [PCI-SIG Detect 조건](https://pcisig.com/PCI%20Express/ECN/Base/RelaxedDetectTiming)

U6의 PG1–4는 REF에 묶어 +ADJ를 사용한다. R28/R29는 4.87 kΩ/1 kΩ, R32/R31은 10 kΩ/10 kΩ이다. 기준 497.5–502.5 mV, 입력 ±15 nA, 저항 ±0.1%와 25 ppm/K × 65 K를 `Vth = Vref × (1 + R상/R하) + Iin × R상`에 대입하면 각각 2.907566–2.962630 V와 0.992245–1.007795 V다. 두 분압기 모두 3.3 V를 보므로 첫 문턱이 지배한다. 이는 상승 시 저전압 감시 문턱이며 규격 범위 전체를 감시하지 않는다. [ADI +ADJ 회로](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc2962-2963-2964.pdf#page=14)

## FPGA 구성과 비교

**전원 상승까지 직렬로 더한 예**에서는 아래 표보다 약 8.03 ms가 더 걸린다. C12 10 nF의 두 Pi 입력이 먼저 유효하고 지그 감시와 A3가 동시 시작하면 1 nF 카드는 −3.33 ms, 330 pF 카드는 +4.41 ms다. U6가 9.54 ms 선행하면 각각 −12.87 / −5.14 ms다. 지그에서 전원을 먼저 올린 뒤 Pi를 기동하는 경우와 별도 기록한다. [전류와 시간 계산](a3-ntc-inrush.md#pcie-시간-검토)

### 레일 상승을 제외한 타이머 비교

TP9 전원 유효와 U6 시작을 0 ms로 둔 비교다. 두 Pi 입력은 이미 HIGH라고 가정한다. A3의 아날로그 지연과 49.6 MHz Quad SPI 페이로드에 초기화 최대 33 ms를 전부 더한 예의 늦은 값은 1 nF에서 94.495 ms, 330 pF에서 86.756 ms다. 초기화가 다른 단계와 겹칠 수 있고 클럭 전환, FPGA 기동 완료 및 링크 준비 시간은 별도다. 아래 여유는 **가장 빠른 TP2 해제 + 20 ms − 이 예의 늦은 값**이다. 음수면 이 가정에서 이미 부족하고, 양수면 남은 시간 안에 추가 절차가 끝나는지 측정한다. [Lattice ECP5 초기화 시간](https://www.latticesemi.com/api/document/download?id=50461#page=85) · [구성 데이터량](https://www.latticesemi.com/api/document/download?id=50462#page=11)

| 상황 | 가장 빠른 PERST# 해제 | A3 1 nF 여유 | A3 330 pF 여유 |
| --- | ---: | ---: | ---: |
| Mini 규격의 이른 예 | 1.00 ms | −73.50 ms | −65.76 ms |
| 지그 1.5 nF | 11.40 ms | −63.10 ms | −55.36 ms |
| 지그 10 nF | 79.20 ms | +4.70 ms | +12.44 ms |
| 지그 10 nF, U6만 9.54 ms 먼저 시작 | 69.66 ms | −4.84 ms | +2.90 ms |

마지막 행은 3.003 V보다 최대 95.434 mV 낮은 문턱을 10 mV/ms로 통과하는 경우다. U6 시작만 옮겨 민감도를 봤다. 일반 10 nF 예에서도 1 nF 카드의 페이로드가 TP2 해제보다 15.30 ms 늦을 수 있다. 지그에서 성공해도 X61 CN10에는 이 지연 회로가 없으므로 X61의 실제 전원·클럭·PERST#·첫 열거를 측정한다. [X61 공개 06216-1 회로도 42쪽](https://www.informaticanapoli.it/download/SCHEMIELETTRICI/IBM-LENOVO/IBM_X61.pdf#page=42)

## 시험 ZIP 내용

KiCad 9에서 `hardware/b1-cem-release-timer/pcie_interface_bench.kicad_pro`를 연다. `Review/B1.11-schematic.pdf`의 1·2·7쪽에 시험값을 표시했다. 6쪽의 CEM 전원 구성은 통합 실장과 같다. `Review/B1.11-Mini-startup.png`는 상면 Gerber와 계산 비교다. `Assembly/`에는 실장 BOM, CPL, STEP이 있다. `CAM/`은 통합 조립과 동일한 4층 배선·스텐실·홀이다. IPC-D-356의 비아 마스크 필드는 PCB와 양면 Gerber에서 복원했다. `Verification/`에는 검증 JSON, 전체 BOM, 넷리스트와 빈 계측 양식이 있다. STEP의 1.4942 mm 유전체 모델과 완성 PCB의 명목 1.6 mm 두께를 구분한다. 이 조립은 원인 비교용으로만 사용한다.

<!-- online -->

[시험 ZIP](../../review/b1-cem-release-timer/B1.11-MINI-10NF-TRIAL.zip) · [기본 통합 조립](b1-11-populations.md) · [Gerber 측정 위치와 시간 비교](../../review/b1-cem-release-timer/B1.11-Mini-startup.png) · [계산과 핀 검증](../data/b1-11-mini-startup.json) · [파형 CSV 사용법](../a3-b1-bring-up.md#시간-기록과-판정) · [열 보호 시험](a3-ntc-thermal-first-article.md)

KiCad 9 Python에서 `scripts/build_b1_mini_startup.py --cli <kicad-cli> --step-python <Open-CASCADE용-Python>`을 실행하면 통합 실장과 두 A3 제조 ZIP에서 다시 생성한다. 새 KiCad 넷리스트와 BOM, 실제 패드, CAM, STEP을 대조한 뒤에만 결과를 저장한다.
