# A3 NTC-RAMP R4.1과 B1.12 Mini 전원 시험

**제작 보류** · 8층 카드와 4층 지그의 설계 검토본이다. B1.12에서 빠른 기동 계산은 496.0 mA로 500 mA에 가깝다. 코어 부하가 300 mA에서 310 mA가 되면 한도를 넘는다. 500 mA는 지그의 초도 시험 한도다. X61의 공급 능력은 아직 확인되지 않았다.

저장소의 `review/index.html` 첫 부분에서 R4.1을 검토하고 [R4.1 설계 ZIP](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4.zip)을 연다. ZIP 전체를 풀고 `Hardware/Card/x61_accel.kicad_pro`를 사용한다. ZIP 내부의 `Drawings/RAMP.pdf` 2쪽은 U5와 R14, 5쪽은 U46, 15쪽은 U20과 감시 저항, 18쪽은 온도 감시다. `Drawings/R4.svg`는 상면 기준의 거버 확대다. `Drawings/Layers/`의 top·bottom은 KiCad와 거버 재임포트 비교, U1은 BGA 정합 검사, 나머지 17개는 상면 기준의 레이어별 거버·드릴이다. `Assembly/RAMP.step`의 U46은 TI 최대 외형 모델로 단자 형상은 생략했다.

## 기존 기판에서 조정할 수 있는 범위

- **온도 설정만 바꿀 때는 기존 기판을 쓴다.** 전원을 모두 분리한 뒤 하면 R173 하나를 교체한다. 기본 57.6 kΩ에서 TH1 기준 공칭 차단·복귀는 59.83/49.77°C다. 71.5 kΩ 시험값은 65.56/55.52°C다. 교체 후 계산 범위는 차단 62.51~67.28°C, 복귀 53.63~58.09°C다. 열원과 TH1의 온도차, 차단 후 온도 상승 및 X61의 냉각 조건을 먼저 측정한다. 75~85°C 사용은 검증하지 않았다. 냉각 부족이나 PCIe 동작 중 반복 차단은 부하와 방열부터 해결한다.
- `Rework/R173-location.svg`와 `R173-only.csv`는 이 한 부품에만 해당한다. 두 조립의 ERC·DRC·회로 일치 검사, 433개 넷과 294개 실장 위치, 15개 거버와 두 드릴의 가공 내용을 대조했다. 실장 파일은 기본값 한 벌이다. `Checks/RAMP-R173.json`에 양쪽 결과를 담았다.
- **R3에서 R4.1로 변경하려면 새 동박과 드릴이 필요하다.** R180만 교체하면 전원 강하와 접지에 대한 R4.1의 검증 결과를 적용할 수 없다. R3에서도 온도 조정만 할 때는 R173을 교체하면 된다.
- **R2에서 R4.1로 바꿀 때는 기판이 달라진다.** 두 스위치는 외형이 같아도 4·6·9번 핀 용도가 다르다. R2에 새 U46을 꽂으면 PG가 전원에 직결되고 CT가 접지된다. R4.1도 R2용 부품을 실장하지 않는다. R4.1에서 상승 시간을 미세 조정할 자리는 C173이다.

## R4.1에서 변경한 SerDes 감시 배선

[거버에서 복원한 R4와 R4.1 배선](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-sense.svg) · ZIP의 `Drawings/R4-sense.svg`, `Checks/R4-sense.json`과 `Checks/power-check.json`에서 비교할 수 있다. 파일 이름의 R4는 설계 계열이다. **PCB 표제란의 R4.1과 회로도 NTC-RAMP-R4.1을 확인하고 R4의 동박, 드릴, 스텐실, 실장 좌표를 섞지 않는다.** 회로 연결과 부품값은 유지했다.

[TI TPS386000 데이터시트 11.1절](https://www.ti.com/lit/ds/symlink/tps386000.pdf#page=30)에 따라 U20.8과 분압기 사이를 짧게 하고, 긴 구간은 전압을 따오는 NT7.2 쪽에 두었다. U1.V11에서 전압을 감지한다. R112 10 kΩ, R113 2 kΩ, R182 332 kΩ의 분압점에서 본 저항은 약 1.66 kΩ이다. 원래 분압점 배선은 카드 오른쪽부터 FPGA 아래를 돌아 U20까지 이어졌다. 지금은 전면 저항 3개에서 비아 하나를 거쳐 바로 하면 U20으로 내려간다.

| 실배선 또는 계산한 값 | R4 | R4.1 |
|---|---:|---:|
| SENSE 트랙 길이와 비아 | 55.641 mm, 4개 | 3.510 mm, 1개 |
| KELVIN 트랙 길이와 비아 | 12.866 mm, 1개 | 32.883 mm, 2개 |
| 감시 배선 전압 강하 상한 추정 | 0.0214 mV | 0.0560 mV |
| 복귀 시 접지 오차 예산 | 1.350 mV | 0.145 mV |
| SerDes 2.5 V 복귀 여유 | 5.747 mV | 6.918 mV |
| 완만한 하강 시 검출 여유 | 5.565 mV | 5.203 mV |
| 전체 검사 중 접지 동박 투영 공백이 있는 조합 | 12 / 61 | 7 / 60 |
| 인출부 밖의 공백 합계 | 17.844 mm | 7.836 mm |

- 길이는 패드 안과 분기까지 포함한 트랙 합계이며 홀 깊이는 제외했다. KiCad와 Gerber X2에서 각각 측정했다. 강하 계산은 85°C, 도체 폭 95%, 두께 24.9 µm, 비아당 3 mΩ을 적용한다. R4.1의 배선 저항 254.48 mΩ × 220 µA에 감시 입력 28.69 mΩ × 25 nA × 6.2를 더했다. 접지의 복귀 오차는 감소했으나 하강 오차는 2.541 → 2.903 mV로 커졌다. 기동 때와 전원 하강 때 U1.V11 인근 C24와 U20 감시 출력을 함께 기록한다. 노이즈와 오검출 개선 폭은 실측 전이다.
- KiCad 상면 좌표(mm)는 R182 (103.85, 96.10), R113 (103.85, 96.94), R112 (103.85, 98.055)다. TP31은 (104.37, 94.68)로 옮기고 UFL을 옆에 표시했다. TP5의 ALL도 실크에 넣었다. R113과 R182의 STEP 외형 간격은 0.44 mm다. CAM에서 세 저항의 마스크 및 페이스트 각 6개, TP31의 1 mm 마스크 개구와 페이스트 없음, 반대 면의 기존 개구 제거를 대조했다. R113.2의 전면 패드는 기존 접지 비아와 겹친다. 해당 좌표 (103.330, 97.304) mm를 충전·평탄화·도금 목록에 포함했다. 이 공정 없이 실장하지 않는다. R182의 페이스트 중심은 패드 중심보다 양쪽으로 각 0.025 mm 더 벌어진다.
- INPUT_OK의 서쪽 구간을 In2로 옮기고 In6에서 U44와 동쪽 분기를 다시 그렸다. 배선 전체는 84.70 → 87.81 mm다. In6의 긴 절개가 줄면서 SENSE_VIN_PROTECTED, SENSE_IO_1V8과 KELVIN_IO_1V8의 각 해당 구간(B, B, In4)에서 공백이 사라졌다. 고속선 188개는 바꾸지 않았다.
- 검사 단위는 넷·신호층·접지층 조합이다. SENSE의 In4·In5 배선을 제거하고 In4에 KELVIN을 배치해 조합이 하나 줄었다. 같은 In4 경로의 공백 합계는 5.852 → 1.947 mm다. In4와 In6 사이에는 In5가 있다. 이 투영 길이만으로 신호 품질이나 귀환 전류를 판단할 수 없다. 남은 7개 조합은 모두 KELVIN이다. SENSE_SERDES_1V1의 19.70 mm 경로는 이번에 변경하지 않았다.

## 회로 변경과 부품 선정

| 부위 | R4.1의 실제 결선과 실장 | 확인할 사항 |
|---|---|---|
| U46, TPS22997RYZR | 1 VBIAS와 2·3 VIN은 RAW_2V5, 4 PG는 NC, 5 GND, 6 QOD와 7·8 VOUT은 RAMP_2V5 | 6번은 방전용이다. 전원 저항 모델은 2·3번 입력과 7·8번 출력만 사용했다. |
| U46.9 CT | C173 8.2 nF ±2% 50 V C0G 0402, GRM1555C1H822GE01D | CT는 최대 15 V다. 권장 내압 30 V 이상을 적용했다. 잔류 전압이 있는 재시동을 따로 시험한다. |
| U46.10 ON | IO_1V8에서 R14 10 kΩ으로 U5 PG를 풀업하고 R183 33 kΩ을 경유한다. ON에서 R184 68 kΩ과 C172 6.8 nF를 병렬로 접지한다. | U5의 PG 출력 LOW 최대 0.4 V와 U46의 LOW 입력 상한 0.35 V 사이를 분압한다. |
| 전원부 실장 | R180 348 kΩ, C17·18 각 10 µF, C23 10 µF, C24 15 µF, C147 1 nF | 바이어스와 온도를 적용한 실효용량은 C17+18 ≥10 µF, C23 ≥4 µF, C24 ≥3 µF를 실측한다. |

근거는 [TI TPS22997 핀맵 및 전기적 특성](https://www.ti.com/lit/ds/symlink/tps22997.pdf#page=3), [CT와 QOD](https://www.ti.com/lit/ds/symlink/tps22997.pdf#page=14), [U5 PG 규격](https://www.ti.com/lit/ds/symlink/tps62825a.pdf#page=5), [C173 품번](https://www.digikey.com/en/products/detail/murata-electronics/GRM1555C1H822GE01D/16033819)이다. [R14](https://www.digikey.com/en/products/detail/yageo/RC0402FR-0710KL/726523), [R183](https://www.digikey.com/en/products/detail/yageo/RC0201FR-0733KL/3202403), [R184](https://www.digikey.com/en/products/detail/yageo/RC0201FR-0768KL/5280632)는 1%다.

ON 전압은 풀업·직렬 저항과 접지측 병렬 등가 저항의 분압으로 계산했다. LOW에서는 PG를 0.4 V로 놓고 R14를 분압에서 뺐다. 저항 ±2.3%, C0G ±2.195%, PG ±0.1 µA, ON ±1 µA 가정 및 내부 풀다운 250·500·700 kΩ과 개방을 조합한 512건에서 LOW 최대 0.295 V, HIGH 최소 0.966 V, PG 흡수 전류 상한 0.231 mA다. 내부 풀다운 하한은 규정되지 않았다. 이 모델에서 HIGH를 보장하려면 약 79 kΩ 이상이 필요하다. 바이어스 유효 전 구간은 계산에서 제외했다.

양면 3D 확대도는 `Drawings/sense-top.png`와 `Drawings/sense-bottom.png`다. 하면 U20 왼쪽의 빈 패드 두 개는 미실장 C166이다.

## R3에서 바뀐 전원 동박과 접지

[두 버전의 In2 전원 경로와 BGA 접지 배선](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-copper.svg) · ZIP에서 열 때는 `Drawings/R4-copper.svg`를 사용한다.

- U46 출력부터 서쪽 전원 비아까지 In2.Cu의 RAMP_2V5 트랙 47개와 영역 4개를 45° 외곽선의 단일 구리 영역으로 바꿨다. 영역 설정은 이격 0.16 mm, 최소 폭 0.26 mm다. 자동배선과 일괄 확폭을 쓰지 않았다. USB-C 외곽과 비아 사이에는 좁은 부분이 남는다.
- 설정값과 별도로, Gerber X2에서 같은 넷의 실제 도형을 합치고 경로 중간의 홀을 뺐다. (128.985, 84.335)와 (102.825, 88.575) mm의 양 끝 비아 랜드 사이를 잇는 도형이 남을 때까지 양쪽 가장자리를 같은 거리씩 안으로 옮겼다. 지름 1 µm 단위로 계산한 통과 폭은 R3 약 0.249 mm, R4.1 약 0.270 mm다. 두 단자 자체의 홀은 이 계산에서 빼고 링은 따로 검사한다. 이 수치는 에칭 공차와 드릴 편심을 반영한 보증값이 아니다.
- U1 D4와 G4는 폭 0.20 mm의 짧은 대각선으로 각각 접지 비아에 연결했다. G4 비아는 (110.2, 96.8) mm의 C44.2에 겹쳐 IPC-4761 Type VII 목록에 넣었다. 이 비아 옆 JTAG_TCK를 45°로 옮겼다. K6에서 기존 비아까지는 폭 0.15 mm를 유지하고 옆 K7로 0.30 mm 접지를 추가했다. L9와 V5·W6 접지는 0.30 mm다.
- R180은 316 kΩ에서 348 kΩ으로 바꿨다. U5의 공칭 출력은 2.560735 V에서 2.558989 V로 낮아졌다. [U5 기준 전압과 FB 바이어스](https://www.ti.com/lit/ds/symlink/tps62825a.pdf#page=5) 및 저항 오차를 적용한 DC 범위는 2.529173~2.588887 V다. R181·182는 각 332 kΩ을 유지했다. [U20 감시기](https://www.ti.com/lit/ds/symlink/tps386000.pdf#page=7)의 최저 하강 검출값 2.383606 V와 최고 복귀값 2.500987 V는 동일하다.

| 계산 항목 | R3 | R4.1 |
|---|---:|---:|
| U46 출력 → FB1 입력 동박 저항 | 75.14 mΩ | 49.75 mΩ |
| U46 출력 → FB2 입력 동박 저항 | 77.80 mΩ | 52.41 mΩ |
| G4 → J1 공통 접지 저항 | 12.37 mΩ | 3.60 mΩ |
| U5 피드백 기준점 → FB1 전압 강하 | 10.00 mV | 6.95 mV |
| AUX 복귀 여유 | 2.12 mV | 3.55 mV |
| AUX 완만한 하강에서 검출 여유 | 1.15 mV | 3.18 mV |
| AUX 100 ns 부하 제거 시 상한 여유 | 2.05 mV | 3.01 mV |
| 같은 부하 제거, 동박 저항 50% 가정 | −0.48 mV | 1.04 mV |

동박 계산 조건은 85°C, 외층 28 µm, 내층 24.9 µm, 홀 도금 16 µm다. AUX 80 mA와 SerDes 40 mA에 분압기 전류를 더했다. 비드별 저항은 포트 단독 구동값이다. 두 분기가 공통 동박을 쓰므로 전압 강하는 상호 저항도 포함한다. 복귀 여유에는 스위치 7 mΩ과 비드 65 mΩ, 부하 제거에는 스위치 0 mΩ과 비드 15 mΩ·390 nH, 각 벌크 3 µF·4 mΩ을 적용했다. 리플 피크 8 mV, 별도 여유 0.5 mV를 포함한다. [FB1·2 품번](https://product.tdk.com/en/search/emc/emc/beads/info?part_no=MPZ1608S121ATDH5)의 실제 주파수·전류 특성, 스위칭 제어 루프, 패키지 기생 성분은 별도 검증 대상이다.

### C23의 실효용량이 작을 때

저항이 작아지면 비드와 커패시터의 공진 감쇠도 약해진다. 동박 저항 행렬을 접지까지 50%로 낮추고 리플 피크를 10 mV로 늘려 100 ns 부하 제거를 추가 계산했다. DC 상한 예산의 접지 오차는 고온값으로 유지했다. 이 배율은 특정 온도를 뜻하지 않는다. C24는 3·3.356·4·5·9 µF, 양쪽 비드는 각각 15·65 mΩ 및 180·390 nH, 벌크 ESR은 각각 4·25 mΩ으로 놓았다.

| C23 실효용량 | 조합 수 | 두 레일 중 가장 작은 상한 여유 |
|---|---:|---:|
| 3 µF | 320 | **−0.96 mV** |
| 4 µF | 320 | +2.75 mV |
| 5 µF | 320 | +5.37 mV |

따라서 초도품은 **C23 실효용량 4 µF 이상**을 목표로 확인한다. 4 µF가 모든 조건에서 성능을 보장하는 한계값은 아니다. C23은 견적용 열에만 있던 GRM188Z71A106KA73D를 회로도·PCB·실장 BOM에 명시했다. [Murata SimSurfing](https://ds.murata.com/simsurfing/mlcc.html?lcid=en-us) 25°C, AC 1 Vrms 곡선을 DC 2.625 V에서 보간하면 7.082 µF다. 공차·온도·노화 가정 0.90 × 0.85 × 0.95를 적용하면 5.147 µF다. [DC 바이어스에 따른 용량 변화](https://www.murata.com/en-us/support/faqs/capacitor/ceramiccapacitor/char/0005)를 고려해 실제 소신호, 온도, 조립 후 경과 시간 조건에서 C23과 C24를 각각 확인한다. 별도로 C76.1 및 C24.1에서 짧은 접지로 부하 계단과 리플을 측정해 측정 오차 및 볼까지의 전압차를 포함하고도 2.375~2.625 V 안에 드는지 본다. 기동 CSV의 1 µs 간격으로는 100 ns 과도 현상을 판정할 수 없다. 한도를 벗어나면 해당 조립의 시험을 중단한다.

ZIP의 `Drawings/R4-copper.svg`와 `Checks/R4-copper.json`에 두 판의 도형과 수치가 있다. R3의 원본은 Git 이력에 보관한다. 재현할 때는 R3 및 R4 원본 커밋을 포함하는 저장소에서 실행한다.

## 전류와 리셋 시간

B1.12의 JP1 3.3165 V, 기타 강하 40 mV, 접점당 75 mΩ, 지그 부하 6 mA, 카드 고정 손실 150 mW, 코어 300 mA, IO 100 mA, AUX와 SerDes 합계 120 mA를 적용했다. 후단 정전용량은 25.6 µF에 20%를 더했다. 충전 전류는 C × 0.8 × V / t10–90이고, 입력 전류는 실배선 저항과 변환 효율을 반영해 반복 계산했다. 이 값은 선형 상승 구간의 추정치다. 실제 순간 피크는 전류 파형을 측정한다.

| B1.12 조건 | R7 전류 계산 | 500 mA까지 여유 |
|---|---:|---:|
| 비교용 R2, 빠른 상승 0.954 ms, 효율 70% | 522.4 mA | −22.4 mA |
| R4.1, 빠른 상승 1.392 ms, 효율 75% | 465.3 mA | 34.7 mA |
| R4.1, 빠른 상승 1.392 ms, 효율 70% | 496.0 mA | 4.0 mA |
| 같은 조건에 코어 310 mA | 501.4 mA | −1.4 mA |
| 70%에서 U5와 U46 충전 중첩 | 595.2 mA | −95.2 mA |

### 같은 PCB에서 C173을 교체할 때

R4.1의 기본 BOM은 8.2 nF 한 종류다. 아래는 상승을 빠르게 잡은 전류 예와 별도로, 느린 조건을 적용한 시간 예를 나란히 놓은 것이다. 공차에 65 K × 30 ppm/K를 더했다. 두 비교 부품은 실장 승인 전이며 두께, DC 바이어스, 저온 기동과 빠른 재인가도 확인한다.

| C173 후보 | 빠른 상승 10~90% | 70%, 코어 300 mA | 70%, 코어 310 mA | 느린 상승 ×2 | 시작 지연도 ×2 |
|---|---:|---:|---:|---:|---:|
| [6.8 nF ±2%](https://www.digikey.com/en/products/detail/murata-electronics/GRM1555C1H682GE01D/16033407) | 1.163 ms | 507.2 mA | 512.7 mA | 97.95 ms | 100.76 ms |
| **8.2 nF ±2% 기본** | 1.392 ms | 496.0 mA | 501.4 mA | 99.76 ms | 103.15 ms |
| [10 nF ±5%](https://www.digikey.com/en/products/detail/murata-electronics/GRM1555C1H103JE01D/26265161) | 1.636 ms | 487.5 mA | 492.9 mA | 102.47 ms | 106.72 ms |

6.8 nF는 전류 한도를 넘는다. 10 nF는 B1.12에서 기동 전류를 추가로 낮추는 시험 후보지만 100 ms를 넘을 수 있다. X61 기동에 채택하려면 실제 허용 시간과 측정한 최대 전류를 함께 확인해야 한다. C173 증량만으로 두 단계가 겹치는 문제를 해결할 수 없다.

별도 X61 CN10 예시는 3.003 V, 50 mΩ으로 계산해 효율 75%에서 501.7 mA, 70%에서 534.7 mA다. WWAN 슬롯의 PCIe 레인과 REFCLK, PERST#, 펌웨어 호환성, 연속·과도 전원 한도, 기구 간섭은 실제 기기에서 확인해야 한다. USB-C는 외부 단독 시험에만 사용한다.

TI 식 (1)의 tR[µs] = (0.1302 VIN + 0.0063) × CT[pF] + 27.797 VIN + 30.54를 사용했다. **식의 조건은 VBIAS 5 V이고 표의 최대 CT는 4.7 nF다.** 실제 VBIAS = VIN ≈2.56 V, CT 8.2 nF는 외삽이다. 공칭 2.885 ms, 낮은 입력과 C 공차에서 2.784 ms, 그 절반을 빠른 조건으로 썼다. tD도 1 nF 예시 0.365~0.404 ms를 용량에 비례시킨 가정이다. U5의 PG가 94%에서 올라오면 잔여 상승 예는 98.7 µs다. 분압만으로는 10.8 µs 뒤부터 ON이 가능하므로 PG 지연과 스위치 응답의 합이 최소 87.9 µs인지 확인한다. PG의 100 µs는 전형값이다.

전원 유효부터 TP1 28.195 ms, [5.42 Mbit](https://www.latticesemi.com/api/document/download?id=50462#page=11) 전송 27.319 ms(49.6 MHz ×4), [초기화 예산](https://www.latticesemi.com/api/document/download?id=50461#page=85) 33 ms를 합한 88.514 ms에 PG 0.100 ms, ON 0.293 ms, tD 및 tR/0.8을 더했다. 공칭 상승 예는 95.507 ms, 상승을 느린 쪽 두 배로 놓으면 99.765 ms, tD도 두 배면 **103.150 ms**다. 100 ms는 비교선이다. B1.12에서 시간 기준을 맞추고 Pi 입력이 모두 HIGH일 때 리셋 해제 계산은 115.992~136.918 ms다. X61에는 이 지연 회로가 없다. 실제 비트스트림과 링크 훈련을 확인하기 전 PCIe 열거를 보장하지 않는다.

### C144로 기동 시간을 조정하는 시험

U43.7의 RT와 GND 사이 C144는 코어·SerDes·RX·TX 전압이 정상으로 돌아온 뒤 U43.5가 TP37을 해제하기까지의 대기 시간을 정한다. U22가 이 신호를 받아 U5에 AUX 기동을 허가한다. **실장은 470 pF를 유지한다.** [Murata GRM1555C1H221FA01D](https://www.digikey.com/en/products/detail/murata-electronics/GRM1555C1H221FA01D/2543940)는 220 pF ±1%, 50 V, C0G 0402 시험 후보다. C144만 바꾼 임시 KiCad 사본으로 ERC·DRC·회로 대조·미연결 0건, 433개 넷과 294개 실장 위치 일치, 거버 15개·드릴 2개의 가공 명령 일치를 확인했다. 위치는 하면, CAD 상면 기준 (127.200, 98.515) mm다. 배포한 BOM과 CPL에는 470 pF만 있다.

[ADI LTC2962 데이터시트 15쪽](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC2962-2963-2964.pdf#page=15)의 공칭식 C[pF]/83을 적용하면 5.66 → 2.65 ms다. [3쪽의 1.5 nF 시험 조건](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC2962-2963-2964.pdf#page=3)에서 12~24 ms를 용량에 비례시킨 뒤 ±1%와 60 K × 30 ppm/K를 적용하고 상단을 0.01 ms 단위로 올렸다. 470 pF에서 3.716~7.61 ms, 220 pF에서 1.739~3.57 ms로 추정한다. 이 범위는 두 부품의 보증 규격이 아니다.

| C144 / C173 | 70% 효율, 코어 300 / 310 mA일 때 R7 | 느린 상승 ×2 | 시작 지연도 ×2 |
|---|---:|---:|---:|
| 470 pF / 8.2 nF 기본 | 496.0 / 501.4 mA | 99.76 ms | 103.15 ms |
| 220 pF / 8.2 nF | 496.0 / 501.4 mA | 95.72 ms | 99.11 ms |
| 220 pF / 10 nF | 487.5 / 492.9 mA | 98.43 ms | 102.68 ms |

저장소의 `review/index.html#r4-rt`에서 여섯 조합을 비교한다. ZIP의 `Checks/R4-C144.json`에 계산과 조립 대조 결과가 있다. 전류 계산은 전원 충전이 겹치지 않는다고 가정하므로 C144 변경만으로 전류가 개선되지는 않는다. 코어 310 mA와 지연 두 배를 각각 가정하면 시험한 6개 조합 모두 500 mA 또는 100 ms를 넘는다. 300 mA의 220 pF / 8.2 nF도 계산 여유가 4.04 mA, 0.89 ms뿐이다.

기본 부품으로 먼저 TP37, C25, U5 출력 C18, TP10, TP1과 R7을 동시 계측한다. U43 네 입력 레일이 실제로 안정되기까지 걸리는 시간과 전원 재인가 때의 재차단을 확인한다. 220 pF는 정상 판정 후 이르면 약 1.74 ms 만에 AUX가 켜질 수 있으므로 지그에서만 분리 시험한다. 조기 해제, 레일 재하강, 충전 중첩과 반복 리셋이 있으면 시험을 중단한다. R173 교체 시험과 동시에 진행하지 않는다.

## 출력 검증과 계측

- 18장 ERC, 8층 DRC, 미연결, 회로도·PCB 불일치 각 0건이다. R1·R2·C166은 DNP다. 52개 카드 접점을 지그와 대조했다. 고속 배선 188개는 그대로다. 4,780개 선분의 45° 계열 방향, 서로 겹치는 선분, 급각 연결, 지지점 없는 끝을 검사했다. 0.1 mm 미만 245개가 남아 있어 전체 아트웍을 단순화했다고 판단하지 않는다.
- Gerber X2와 Excellon에서 도체 426개와 IPC 접점 2,011개를 복원했다. 단락, 단선, 미검사 섬은 각 0건이다. U1 및 U46의 동박·마스크·페이스트, 외형, 665개 홀을 대조했다. 비아 659개 중 193개는 충전·평탄화·도금이 필요하다. 공구 지름 +32 µm, 반경 손실 20 µm 가정의 최소 잔여 링은 80.825 µm다. +50 µm에서는 71.825 µm로 3 mil에 미달한다. 업체의 실제 공구와 적층을 확인한다.
- Gerbonara에서 Excellon 헤더 뒤의 G90 위치와 RoundRect 매크로의 미사용 인자에 대한 경고가 나왔다. 원본은 KiCad 9.0.7의 절대좌표 mm 출력 그대로 유지했다. 재임포트한 모든 홀을 드릴 중심과 외형 기준으로 대조하고, U1과 U46의 동박·마스크·페이스트를 확인했다. 제작사 CAM에서 장공과 둥근 사각 패드도 확인한다.
- 스위치 저항 0·7 mΩ에서 각 576개 조건을 계산했다. 리플 피크 8 mV 기준 AUX 복귀 여유 3.55 mV, 100 ns 부하 제거 시 상한 여유 3.01 mV다. In1·In6 접지면은 각각 한 영역이다. PCIe·REFCLK 기준면 검사 18개 구간에서 패드 인출부를 제외한 중심선 공백은 0 mm다. 전압 감시선의 투영 공백은 위 표에 정리했다. 켈빈 배선의 기준면 공백, 인덕터 근접 피드백, 비드 공진은 실측 대상이다. R4.1 ZIP의 `Checks/RAMP-checks.json`, `RAMP-artwork.json`, `power-check.json`, `R4-B1.12.json`을 참조한다.
- R7의 TP8−TP9 차동 전압을 교정하고 C18.1, U5 PG(R14.2), C172.1, TP10, C25.1, C24.1을 같은 시간축에서 측정한다. 실제 전류와 측정 불확도를 포함한 상한 모두 500 mA 미만이어야 한다. R4.1 전용 `Checks/R4-capture.csv`에 JP1 인가 전 100 µs부터 PROGRAM_N 90% 이후 1 ms 이상, 최대 간격 1 µs로 기록한다. 시간은 µs, R7은 mV, 나머지는 V다. Checks에서 `python check_a3_ntc_r4_capture.py capture.csv --r-mohm R --r-error-mohm dR --mv-error dV`를 실행한다. R은 교정값, dR과 dV는 절대 오차다.
- 두 메시의 70% 조건에서 필요한 TP10 10~90% 시간 중 큰 값은 1.30047 ms다. 검사기는 1,301 µs 미만, 충전 중첩 징후 또는 불확도 초과를 REVIEW로 표시한다. 500 mA 초과 표본은 HOLD다. WITHIN_SAMPLED_BUDGET은 표본 한정이다. TP1·DONE·PERST#와 REFCLK는 별도로 동시 계측한다. 램프 중 차단과 짧은 재인가를 시험한다. QOD로 10%까지 방전되는 7.07 ms 계산은 바이어스가 유지될 때만 적용된다. CT 잔류가 크면 TI 표 9-1의 방전 저항을 재검토한다.

## 재현 순서

KiCad 9 Python에 scripts, build/routing-deps, build/fabrication-deps를 추가한다. STEP은 OpenCascade가 있는 Python 3.12로 검사한다. 기존 R2 산출물은 보존하고 별도 작업 폴더를 쓴다.

```text
python scripts/stage_a3_ntc_ramp.py build/ntc-aux11/local --r4 --cli kicad-cli
python scripts/stage_a3_ntc_ramp.py build/ntc-aux11/local --r4 --mesh
python scripts/check_a3_ntc_ramp.py build/ntc-aux11/local
python3.12 scripts/check_a3_ntc_ramp_step.py build/ntc-aux11 --cli kicad-cli
python scripts/package_a3_ntc_ramp.py build/ntc-aux11
python scripts/check_a3_ntc_aux_rework.py build/ntc-aux11 --ramp --cli kicad-cli --step-python python3.12
python scripts/package_a3_ntc_ramp.py build/ntc-aux11 --publish --cli kicad-cli
python scripts/build_review.py --refresh-index
```
