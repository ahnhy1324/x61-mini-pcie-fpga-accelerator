# X61 Rev A3 R4.10-P2D · U46 기동 중 전원 차단 시험

**제작 보류 · 실측 전**  P2D는 2.5 V 출력이 올라가는 도중 전원이 끊기는 조건을 검토하는 8층 기판이다. 비교 기준은 [P2C](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-reset-p2.md) 기본 실장이다. 온도 임계값만 조정하려면 기존 NTC 기판을 사용한다. P2C에는 R184 패드가 없으므로 아래의 전용 방전 저항 설계를 그대로 제작할 때만 P2D 패턴을 사용한다.

[카드 ZIP](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/raw/refs/heads/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D.zip) · [상면 거버 비교](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D.svg) · [검사와 RC 계산](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/data/a3-reset-p2d.json)

## P2D Artwork D.2

[CORE 기동 시험 조립](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2d-core.md)은 ZIP의 `Assembly/CORE`에 있다. C25와 R139 두 곳만 바꾸고 원본 회로도·거버·기본 실장표는 유지한다. U46에서 정해지는 순차 기동 최대 전류는 그대로다. 시험용 실장표를 기본 BOM과 합치지 않는다.

[IO0 수정 전후와 SPI 판정 기준](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2d-spi.md) · [내층 확대도](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-P2D-IO0.svg)

D.2 표기는 PCB와 거버의 리비전, 18개 회로도 표제란에서 확인한다. D.1에서 변경한 IO0의 In5 경로를 유지하고, D.2에서는 표시·감시 신호 등의 우회를 정리했다. [배선 변경과 거버 비교](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2d-routing.md)를 참조한다. 배선 수정으로 부품이나 R173 조정법은 달라지지 않는다. B1.14-M에서 수행할 냉기동 및 SPI 계측 절차는 ZIP의 `Checks/SPI/README.md`에 있다.

## 외부 지그에서 첫 전원 인가

카드 ZIP의 `Checks/Charge`에 [측정 위치와 판정 방법](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2d-charge.md), 투명판 STEP·DXF와 구간별 CSV가 있다. Pi FFC와 USB-C를 분리하고 전류 제한 상태를 기록한다. R7의 지시 오차 방향까지 포함한 순차 기동 예상 상한은 490.92 mA다. 500 mA에 닿으면 중지한다. P2D 냉기동 사전 시험에서 TP10의 10~90% 하한은 1,362 µs다. 별도의 중단·재기동 및 열시험도 필요하다. 이 가이드는 열시험과 노트북 장착 전 제거한다.

## 전원부 실장 선택

**기본은 X7R과 R173 57.6 kΩ이다.** [X5R 10개 부품 교체와 측정 기준](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2d-x5r.md)은 같은 8층 기판을 사용하는 B1.14-M 외부 시험안이다. ZIP의 `Assembly/X5R/` 안에 교체 위치, 전용 BOM과 CPL, 변경된 2·5·15쪽과 냉기동·재기동·충전 중첩 판정기가 있다. 아래의 기본판 판정기와 섞지 않는다. 온도 조정만 필요할 때는 전원부를 교체하지 않는다.

C24의 회로도에 남은 구형 0402 높이 0.65 mm를 삭제하고 기본 0603 높이 1.00 mm를 PCB와 대조했다. 기구 검토 여유는 그대로 유지한다.

## 먼저 볼 자료

ZIP을 한 디렉터리에 풀고 `Hardware/Card/x61_accel.kicad_pro`를 연다. 3D 모델 경로가 유지되도록 `review/3d`도 함께 푼다. 회로도 표제란 18곳, PCB와 15개 거버의 리비전은 R4.10-P2D다. `Drawings/P2D.pdf` 5쪽 하단과 `Drawings/P2D.svg`에서 변경 사항을 확인한다. `Drawings/top.png`와 `bottom.png`는 실장도이며 `Drawings/Layers`에는 CAM 단층 17장, 양면 CAD 대조와 U1 정합도가 있다.

| 대상 | P2C → P2D | 검사 근거 |
|---|---|---|
| U46.9 CT | C173 10 nF 50 V C0G ±5% 유지, R184 15 MΩ ±5% 병렬 실장 | `Checks/net.xml`에서 CT는 U46.9, C173.1, R184.1 세 핀. 두 부품의 2번은 GND |
| U47.5 CT | C172 220 pF 유지. ON 지연은 별도 회로 | R14.2 PG_AUX → U47.3, U47.4 → TP39와 U46.10 |
| C144·R173·종단 | 100 pF, 57.6 kΩ, R1·R2 미실장 유지 | P2C의 기존 295개 실장 항목과 좌표 그대로. C166도 DNP. U4·U5 출력은 기본 X7R 조합 |
| TP15 | USB_CC_OUT2 노출 지름 1.00 → 0.50 mm | 상면 X128.18 Y87.13 mm, PCB 원점 기준. 미세 프로브 사용. 페이스트 없음. 인접 마스크 간격 0.471 mm, 실크까지 0.373 mm |
| R184 | 상면 X128.51 Y86.09 mm, 180° | C173과 CT 쪽 패드 중심선 정렬. 마스크 간격 0.40 mm, 우측 외곽까지 동박 0.71 mm, STEP 몸체 사이 0.53 mm |

### 온도가 높을 때의 변경 범위

U1 아래 TH1이 읽는 보드 온도와 FPGA 접합 온도는 다르다. 같은 PCB에서 하면 R173 한 개를 바꿔 아래 두 조건을 시험한다. 고정형 U42를 쓰는 구형 보드에는 적용하지 않는다. `Rework/R173-location.svg`와 `Rework/R173-only.csv`는 무전원 상태에서 실시할 수리 작업용이다.

| R173 | TH1 공칭 차단 / 복귀 | 정상 TH1 상한 조건 | 접합 75°C 설계 목표까지 남길 여유 |
|---|---|---|---|
| 기본 RT0402BRD0757K6L | 59.83 / 49.77°C | 57.05°C 미만 | 13.65°C |
| 시험 RT0402BRD0771K5L | 65.56 / 55.52°C | 62.50°C 미만 | 7.70°C |

각 값으로 회로도와 PCB를 다시 열어 ERC, DRC와 넷리스트, 실장 좌표, 가공 명령을 비교했다. `Checks/thermal.json`에서 435개 넷, 296개 실장 위치, 17개 CAM 파일 일치를 확인할 수 있다. 71.5 kΩ에서 계산한 최고 차단 온도는 67.28°C다. 이를 67.30°C로 올림해 여유를 정했다. **센서보다 접합이 뜨거운 정도, 차단 후 추가 상승, 측정·모델 불확도의 합**이 7.70°C 이내임을 부하별로 확인해야 한다. 초과 시 전력을 줄이고 방열을 개선한다. 차단점을 올려도 발열 자체가 줄지 않는다. 기본값에서 외부 지그 시험 후 닫힌 X61에서 USB-C를 분리하고 온도 포화, 전원 차단, PCIe 링크 상태를 기록한다.

## R184를 추가한 근거

[TI TPS22997 14·16쪽, 표 9-1](https://www.ti.com/lit/ds/symlink/tps22997.pdf#page=16)은 상승 도중 비활성화될 때 CT 방전용으로 10 MΩ 초과 저항을 선택할 수 있게 한다. U46.6 QOD는 TP10과 VOUT에 묶여 있다. QOD의 방전 경로는 출력 쪽이다. VBIAS도 RAW_2V5와 함께 사라지므로 TP10이 0 V여도 CT 전하는 별도로 확인해야 한다. CT는 최대 15 V가 가능해 TI가 요구하는 커패시터 최저 정격은 30 V다. 기존 50 V 부품을 유지한다.

[RC0402JR-0715ML 사양](https://canada.newark.com/yageo/rc0402jr-0715ml/chip-res-smd-15m-5-63mw/dp/49AK1738) 기준 0402, 50 V, ±200 ppm/°C다. 25°C에서 최대 65°C 차이, 저항 공차 ±5%, C0G ±30 ppm/°C와 ±5%, 추가 용량 10 pF를 가정했다. R 범위 14.065~15.955 MΩ, C 상한 10.5305 nF, 시정수 상한 168.01 ms다. 15 V에서 추가 부하는 최대 1.067 µA, 16.0 µW다. **일반 10 MΩ 프로브를 CT에 대면 합성 저항이 약 6 MΩ이 되어 시험 조건이 바뀐다.** CT에 프로브를 대지 않는다.

초기 15 V, 내부 방전 효과 0, CT로 유입되는 일정한 전류 I를 가정한다. V∞ = I × Rmax, V(t) = V∞ + (15 − V∞) × exp(−t / τ)다. 100 mV는 검토용 잔류 전압 목표다. TI의 재기동 보증값이나 U47 CT의 잔류 전압과 동일시하지 않는다.

| 가정한 유입 누설 | 100 mV까지 | 1.2초 뒤 |
|---|---|---|
| 0 nA | 842 ms | 11.9 mV |
| 1 nA | 871 ms | 27.8 mV |
| 5 nA | 1,109 ms | 91.6 mV |
| 10 nA | 도달 불가 | 171.3 mV |

누설 상한은 확인되지 않았다. 1.2초는 시험 시작 조건이며 짧은 정전이나 고온 복귀를 보증하지 않는다. 세척 잔류물, 습기, 플럭스와 계측기 입력이 고저항 노드에 영향을 준다. 조립 후 표면 절연과 건조 상태를 확인한다. U47의 C172도 독립적으로 재설정되어야 한다. [TPS3895A 지연 회로](https://www.ti.com/lit/ds/symlink/tps3895.pdf#page=6)를 참고한다.

세부 격자 25 µm, 외곽 0.50 mm 접지 경계의 정전계 추정에서 CT 배선과 패드의 용량은 0.413 → 0.637 pF다. 유전체를 10% 올린 P2D 계산값은 0.696 pF다. 모델은 부품 내부와 실제 보드 오염을 포함하지 않는다. R184는 CT 충전 중에도 전류를 빼며 U46 바이어스는 약 2.56 V다. 5 V 조건의 표를 그대로 대입해 상승 시간이나 DONE을 보증할 수 없다. P2C의 기동 전류와 시간 계산은 비교용으로만 쓴다.

## 지그에서 기록할 파형

1. P2D 기본 BOM으로 냉기동을 먼저 확인한다. 전원을 끄고 완전히 방전한 뒤 B1.13의 JM1에만 카드를 장착한다. Pi FFC, JH1·JH2, CEM, JP2, JP1.3, USB-C를 모두 비운다. 지그 TP2에서 PERST# LOW를 별도 확인한다. 슬롯 활선 탈착과 X61 장착 상태에서의 전원 중단 시험은 금지한다.
2. 전류 제한 및 파형 기록이 가능한 전원으로 JP1.1 GND, JP1.2 부하 시 3.37 V ±0.25% 조건을 사용한다. 지그 TP8 − TP9로 R7 전압을 차동 측정한다. 고측 션트에 일반 접지 클립을 대지 않는다. JP1.2는 지그 GND, 카드 C18.1·R14.2·TP39·TP10은 카드 TP11 기준으로 기록한다. 로컬 접지차와 시간 정렬 오차를 계측 오차에 포함한다.
3. 전원 장비로 첫 상승 중에 입력을 차단한다. TP10 정점 0.25~2.10 V 구간의 기록을 확보한다. ON과 RAW 유효 여부를 확인한다. 첫 기동이 정상인지 별도 냉기동 파형과 비교한다. 오차 포함 500 mA 도달, 역전류, 반복 재시작 또는 과전압이면 즉시 중지한다.
4. 모든 기록 전압이 오차 포함 ±50 mV 이내이고 R7이 측정 오차 이내인 구간을 1.2초 이상 확보한 뒤 한 번만 다시 인가한다. 6채널을 동일 시간축에 기록한다. 사전 정지 100 µs 이상, 최대 표본 간격 1 µs, 마지막 안정 구간 1 ms 이상을 담는다. 독립 취득 기록을 이어 붙이지 않는다. `Checks/P2D-restart.csv`의 헤더를 유지한다.
5. ZIP 루트에서 다음과 같이 실행한다. 숫자는 명령 형식의 예시이므로 교정한 션트와 계측 오차로 바꾼다. 공칭 1% 저항에 별도 교정 없이 ±0.05 mΩ를 적용하면 안 된다.

```sh
python Checks/check_a3_p2d_restart.py run.csv --shunt-mohm 10 --shunt-error-mohm 0.05 --diff-error-mv 0.02 --rail-error-mv 1 --edge-error-us 0.1
```

- 재인가 구간에서 PG_AUX 0.505 V → ON 0.35 V 지연 628.067 µs 초과, C18 98% 정착 → ON 순서, ON 0.80 V → TP10 50 mV 순서와 R7 전류 상한을 검사한다. C18에서 ON까지 489.51 µs 미만이면 재검토한다.
- JP1, C18, TP10의 10~90% 시간 하한은 각각 500, 311, 1,238 µs다. 50 µs 구간에서 TP10 국부 상승률 1.696 V/ms 및 C18·TP10의 합산 충전 전류 추정 41.93 mA와 대조한다. U4·U5 X6S 변경안에는 적용하지 않는다.
- HOLD는 중단, REVIEW는 검토가 필요한 기록이다. WITHIN_SAMPLED_RESTART는 그 재인가 기록에만 해당한다. 이 도구는 최초 상승 전체의 순서, CT 실제 전압, 차단 시 열 거동, 1 µs 미만 피크, PCIe 열거를 인증하지 않는다. 저온·고온과 부하별 파형, 짧은 중단의 재현성, PROGRAM_N·DONE·PERST# 동시 측정과 닫힌 X61의 열 여유가 남아 있다.

## 설계와 제조 출력 확인

| 확인 항목 | 결과와 파일 |
|---|---|
| KiCad 9.0.7 | 18장 ERC, 일반 DRC와 무시 항목을 켠 추가 DRC, 미연결, 회로도 대조 각각 0건. `Checks/erc.json`, `drc.json`, `extra-drc.json` |
| 배선 | 4,426개 선분. 수평·수직·45°를 1.01 nm 허용오차로 검사. 급각·겹침·지지되지 않는 끝 0. 길이 0.10 mm 미만 213 → 180개. 고속 배선·비아 188개 동일. `Checks/CAM.json` |
| 외곽과 내층 | 외곽 일치, P2C 기준 비아 5개 이동, 4개 제거. 642개 비아와 4개 도금 슬롯, 2개 비도금홀. D.1 대비 변경은 Checks/Routing에 기록했다. 면 채움은 다시 계산했다. `Checks/restart.json` |
| 거버 독립 판독 | Gerbonara로 8층 동박과 드릴, IPC 접점 2,004개를 재구성. 단선·단락·미검사 동박 섬 0, PTH 646개, NPTH 2개. RoundRect 잉여 인자와 Excellon G90 위치에 대한 판독기 경고가 있었다. 홀 중심·형상과 도금 여부를 CAD와 개별 대조했다. |
| U1과 스텐실 | U1 동박 Ø0.40, 마스크·페이스트 Ø0.30 mm의 381개 중심 각각 일치. `Checks/U1.json`. 80 µm 검토용 스텐실 상면 616개, 하면 670개 개구부. 미실장 패드를 제외한 `Assembly/Stencil-Review` 사용. 원본 CAM 페이스트를 주문에 사용하지 않는다. |
| 제작 협의 | `CAM/A3-via-in-pad.csv`의 Type VII 후보 186개는 제조사와 충전·캡 도금, 드릴 보정, 적층·임피던스와 함께 확인해야 한다. `Checks/RAMP-vias.csv`와 `Checks/RAMP-mask.csv` 참조. |
| 실장 및 기구 | `Assembly/P2D-BOM.csv`, `P2D-CPL.csv`, `Excluded.csv`, `P2D.step`과 `Checks/step.json` 대조. 296개 실장 모델. 간략화된 모델도 있어 소켓과 하우징의 실물 공차 확인이 필요하다. |

같은 저장소의 `scripts/package_a3_p2d.py`가 P2C 기본본에서 회로도와 PCB를 변경하고 출력을 다시 만든다. KiCad 9 Python에 scripts, build/routing-deps, build/fabrication-deps 경로를 추가하고 별도 OCCT Python과 원본 Lattice 볼 표 3개를 준비한다. 빌드 예시는 `python scripts/package_a3_p2d.py build/p2d-new --cli kicad-cli --ocp-python python`이다. 첫 python은 KiCad Python이다. 출력 폴더는 비어 있어야 한다.
