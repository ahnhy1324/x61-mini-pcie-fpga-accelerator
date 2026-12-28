# E.1f 기동 시간과 보호 여유

**초도 실장은 C144 100 pF, C147 1 nF를 유지한다.** 타이밍 변경은 전류 제한이 있는 외부 지그의 분리 시험용이다. X61의 실제 D6 감지 시각, 양쪽 PERST# 해제 시각과 U46 상승 파형은 아직 없다. 이 비교로 제작·장착이나 열거를 승인하지 않는다. 온도 차단점을 바꿀 때는 이 두 커패시터를 건드리지 않는다.

[거버 기반 교체 위치](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-P2E-timers.svg) · [교체표](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2e-timers.csv) · [모든 계산과 KiCad 결과](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/data/a3-p2e-timers.json) · [기동 실측 절차](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2e-start.md)

## 기본값을 유지한 이유

냉기동에서 슬롯 3.3 V가 유효한 순간을 0 ms로 잡았다. D6.3 감지는 그 뒤 3.5 ms, 구성 데이터는 예시 163,840 B, CT2 잔류는 0.10 V다. 시간과 전류는 설계 검토용 가정치다. 보호 여유 두 열은 **빠른** 인가 시점으로 계산했다. TP1과 DONE은 **느린** 기동을 가정했다. 두 경우가 한 파형에서 동시에 나온다는 뜻은 아니다.

| 실장 | C144 / C147 (pF) | TP1 (ms) | DONE (ms) | 100 ms 전 여유 | 마지막 1.1 V 안정 후 U5까지 | 열 보호 준비 후 IO까지 | 100 ms 미만 최대 바이트 |
|---|---:|---:|---:|---:|---:|---:|---:|
| default | 100 / 1000 | 45.023 | 100.241 | −0.241 ms | 643 µs | 583 µs | 161,969 |
| rt68 | 68 / 1000 | 44.513 | 99.731 | +0.269 ms | 390 µs | 583 µs | 165,927 |
| ct910 | 100 / 910 | 44.649 | 99.868 | +0.132 ms | 643 µs | 250 µs | 164,867 |
| rt68_ct910 | 68 / 910 | 44.139 | 99.358 | +0.642 ms | 390 µs | 250 µs | 168,825 |

- D6.3이 2.6625 ms 안에 유효하면 기본판은 99.4035 ms다. 기본판의 100 ms 경계는 D6.3 지연 3.2590 ms다. 단독 C144, 단독 C147, 동시 변경은 각각 3.7690, 3.6324, 4.1424 ms다. D6.3이 5 ms 늦으면 네 조합 모두 목표를 넘는다.
- U46에 배정된 16.883 ms가 5% 늘면 0.844 ms가 추가된다. 두 부품을 바꿔도 100.202 ms다. 먼저 TP39와 TP10 및 부하단을 측정한다. [TPS22997 표와 식](https://www.ti.com/lit/ds/symlink/tps22997.pdf#page=14)은 VBIAS 5 V, 표의 최대 CT 4.7 nF 조건이다. 이 보드의 10 nF와 RAW_2V5 바이어스는 기존 직선 근사에 여유를 둔 외삽이다. 5%는 민감도 예시이며 오차 상한으로 쓰지 않는다.
- 지연 제어가 필요하고 1.1 V가 먼저 안정됐다는 증거가 있을 때 C144 단독부터 검토한다. C147은 TP35 열 보호 순서에 영향을 주므로 독립 시험한다. 빠른 기동에 따라 충전 전류 중첩이 달라질 수 있다. B1.14-ME R7 전류에 계측 오차를 더해 500 mA에 이르면 시험을 중지한다. [전류와 접점 한계](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2e-limits.md)를 함께 확인한다.

## 시간 계산과 한계

1. 이전 [냉기동 모델](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2e-cycle.md)의 전원부 조건을 유지했다. 느린 TP1 시각은 `max(2.6625, D6 지연) + 0.50 + 0.22 + 나머지 단계 합` ms다. 0.50은 U2, 0.22는 U48 예산이다. JSON의 `late_ms.U33_and_U2_wait`는 U2를 이미 포함하므로 중복 합산하지 않는다.
2. [LTC2962 전기 특성](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc2962-2963-2964.pdf#page=3)과 [RT 식](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc2962-2963-2964.pdf#page=15)은 1500 pF에서 12/18/24 ms 및 대표 83 pF/ms다. 빠른 RT를 `12 × C × 0.98805 / 1500`으로, 느린 RT를 `24 × C × 1.01195 / 1500`을 0.01 ms 단위로 올림한 뒤 0.410 ms 가산해 계산했다. 각각 100 pF에서 0.79044와 2.03 ms, 68 pF에서 0.53750과 1.52 ms다. 작은 C에서 비례식의 정확도, 오염·기생용량·누설 영향은 실측해야 한다.
3. [TPS386000 전기 특성](https://www.ti.com/lit/ds/symlink/tps386000.pdf#page=7)과 [CT 연결](https://www.ti.com/lit/ds/symlink/tps386000.pdf#page=27)에 따라 220 pF를 넘는 외부 C를 쓴다. CT2의 0.5 V 시험점 전류 235~365 nA, 문턱 1.18~1.299 V에 양방향 10 nA, 늦은 쪽 10 pF, 온도 0.195%를 별도로 배정했다. C는 pF, 허용차 t는 비율, 시간은 ms다.
   - 빠른 지연은 `C × (1 − t − 0.00195) × (1.18 − 잔류 V) / 375`로 놓고 고정 지연의 이득을 제외했다. 열 보호 준비에 2.15416 ms, 추가 여유에 0.080 ms를 차감했다.
   - 느린 지연은 `0.5 + [C × (1 + t + 0.00195) + 10] × 1.299 / 225`다. 1000 pF ±2%에서 6.458 ms, 910 pF ±5%에서 6.084 ms다.
4. DONE 예시는 `TP1 + 33 + 0.105 + 1 + 바이트 수 / 7760` ms다. 2.4 MHz에서 20% 느린 192 주기와 5 µs, 추가 1 ms, 19.4 MHz에서 20% 느린 x4 전송을 가정했다. [ECP5 표 3.42](https://www.latticesemi.com/api/document/download?id=50461#page=85)의 33 ms는 마지막 VCC·VCCAUX·VCCIO8 인가부터 INITN 상승까지의 값이다. 여기서는 기존 계산과 비교하기 위해 TP1 뒤에 전부 배정했다. **TP1부터 33 ms를 보장하는 사양은 없다.** [sysCONFIG 기동 조건](https://www.latticesemi.com/api/document/download?id=50462#page=23)을 고려해 TP1→TP2, TP2→TP3을 따로 측정한다. 실 이미지 크기, SPI 파형과 타이밍, PCIe 링크 훈련은 확인 전이다.
5. 프로젝트 목표는 100 ms **미만**이다. 목표와 별도로 오차를 반영한 TP3가 R5.1과 U7.5의 해제보다 모두 앞서야 한다. 화면의 리셋 입력은 같은 기준 시각에서 계산한 예시다. 실제 CLKREQ#, REFCLK, PERST#와 OS 열거를 각기 확인한다.

## 잔류 전압과 열 차단

잔류 전압은 기동 직전 C147.1의 가정값이다. 마이너스는 U20의 대기 시간만으로 열 보호 준비 순서를 입증할 수 없다는 뜻이다. U44.4와 U20.16은 TP35에서 U4.1을 함께 제어한다. TP35 관측만으로 어느 출력이 늦었는지는 구분할 수 없다. 고온·저온·센서 단선·단락에서 TP35와 TP9가 실제로 억제되는지도 별도 검사한다.

| C147 | 0.10 V | 0.15 V | 0.20 V | 0.25 V | 여유 0인 잔류 전압 |
|---|---:|---:|---:|---:|---:|
| 1000 pF ±2% | 583 µs | 452 µs | 322 µs | 191 µs | 323 mV |
| 910 pF ±5% | 250 µs | 135 µs | 20 µs | −95 µs | 209 mV |
| 820 pF ±1% 계산만 | 99 µs | −9 µs | −117 µs | −225 µs | 146 mV |

820 pF는 0.15 V에서 이미 여유가 사라져 교체 목록에서 제외했다. 측정 오차를 더한 잔류가 0.10 V를 초과하면 재검토한다. 고임피던스 타이머에 일반 프로브를 연결하면 지연이 변한다. 계측 용량과 누설을 확인할 수 없으면 미확인으로 남긴다.

## 실장 및 검증

- USB-C, 슬롯, 지그 전원을 모두 분리하고 방전을 확인한다. R173 57.6 kΩ, R174 10 kΩ, U1 상업 등급 기본 조립에서 시작한다. 서로 다른 온도·방전 시험과 섞지 않는다. 각 시험 후 원복하고 현미경으로 인접 접합부를 검사한다.
- C144는 U43.7에서 GND로 연결되는 0402다. GRM1555C1H101FA01D를 [GRM1555C1H680FA01D](https://www.digikey.com/en/products/detail/murata-electronics/GRM1555C1H680FA01D/3694012)로 교체한다. 바로 위 U45와 아래 R174를 보호한다.
- C147은 U20.4에서 GND로 연결되는 0402다. GRM1555C1H102GA01D를 [GRM1555C1H911JA01D](https://www.digikey.com/en/products/detail/murata-electronics/GRM1555C1H911JA01D/702508)로 교체한다. **C166은 계속 미실장**이다. C147과 같은 넷으로 중심이 0.94 mm 아래다. 하면도는 USB-C가 위이고 좌우를 반전했다. CPL의 Y는 음수, 그림의 KiCad Y는 양수다.
- 세 경우 각각 임시 KiCad 회로도·PCB의 값과 품번, 부품 링크를 바꾸고 ERC·DRC·확장 DRC·미연결·회로도 대조 오류가 모두 0임을 검사했다. 438개 넷, 실장 위치 300개, U1 볼 381개와 거버 15개·드릴 2개 명령을 대조했다. 생성 시각만 제외했다. C166은 양면 실장 목록에서 제외됐고 해당 하면 페이스트 개구가 없다. 편집 원본과 기본 BOM은 한 벌만 유지했다.
- 저장소 루트의 기존 KiCad Python 검사 환경에서 `scripts/check_p2e_timers.py <kicad-cli 경로>`로 재출력해 대조할 수 있다. 이 검사는 제조성·계측·열거를 보증하지 않는다.

## 측정 순서

먼저 `P2E-start.csv`로 실제 전원, 구성, 리셋 순서를 확인한다. 세부 측정이 가능하면 E.1f ZIP의 `Checks`에서 `python measure_p2e_start.py P2E-stages.csv`를 실행한다. 기존 열에 profile, C147_residual_V와 아래 시각(ms)이 붙는다. 같은 기동에서 동기화한 자료만 쓴다. 마커 사이 간격에는 양쪽 에지 오차를 모두 적용한다. 장비 채널이 부족하면 기본 양식으로 기록하고 세부 검증은 보류한다.

| 시점 | 측정 방법 |
|---|---|
| TP35와 TP36 | 입력 허가, IO 전원 양호 신호의 상승 후 유지 시점 |
| TP8, FB3.2, FB4.2, FB5.2 | CORE, SERDES, RX, TX 각 1.1 V가 동작 범위에 들어와 유지되기 시작한 시점. 가장 늦은 값과 TP37을 비교 |
| TP37, C18.1, TP39 | CORE_GROUP_OK, RAW 2.5 V 안정, U46 게이트 허가 순서 |
| TP10 10%와 90% | 같은 파형의 최종 평탄값 기준으로 판독. TP39부터 10%까지, 10%부터 90%까지 분리 |
| C23.1과 FB2.2 | AUX와 SERDES AUX의 안정 시점. FB2.2는 상승 시작도 별도로 기록. 측정 잡음과 오차를 넘는 최초 상승부터 관찰 |
| TP38, TP5, TP1, TP2, TP3 | AUX 전원 양호, 전체 전원 양호, PROGRAM_N, INIT_N, DONE 순서와 두 리셋의 해제 시점 |

[ECP5 전원 순서 §3.5](https://www.latticesemi.com/api/document/download?id=50461#page=52)에 따라 FB3.2의 VCCA 안정부터 FB2.2의 VCCAUXA 상승 시작까지 오차를 포함해 양의 간격을 요구한다. VCCIO8이 외부 플래시 VIH에 도달하는 순서와 PROGRAM_N 유지도 원본 파형에서 확인한다. 자동 판정은 기입한 마커만 검사한다. 진동, 순간 이탈, 잔류, 상승 시작점의 검출 한계와 레일 허용 오차는 파형에서 확인한다.
