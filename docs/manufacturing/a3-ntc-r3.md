# A3 NTC-RAMP R3와 B1.12 Mini 전원 시험

**제작 보류** · 8층 카드와 4층 지그의 설계 검토본이다. B1.12에서 빠른 기동 계산은 496.0 mA로 500 mA에 가깝다. 코어 부하가 300 mA에서 310 mA가 되면 한도를 넘는다. 500 mA는 지그의 초도 시험 한도다. X61의 공급 능력은 아직 확인되지 않았다.

저장소에서 [통합 검토 화면](../../review/index.html#ntc-r3)과 [R3 설계 ZIP](../../review/a3-ntc-push-pull/A3-NTC-RAMP-R3.zip)을 연다. ZIP 전체를 풀고 `Hardware/Card/x61_accel.kicad_pro`를 사용한다. ZIP 내부의 `Drawings/RAMP.pdf` 2쪽은 U5와 R14, 5쪽은 U46, 18쪽은 온도 감시다. `Drawings/R3.svg`는 상면 기준의 거버 확대다. `Assembly/RAMP.step`의 U46은 TI 최대 외형 모델로 단자 형상은 생략했다.

## 보드를 다시 제작해야 하는 경우

- **온도 설정만 바꿀 때는 기존 기판을 쓴다.** 전원을 모두 분리한 뒤 하면 R173 하나를 교체한다. 기본 57.6 kΩ에서 TH1 기준 공칭 차단·복귀는 59.83/49.77°C다. 71.5 kΩ 시험값은 65.56/55.52°C다. 교체 후 계산 범위는 차단 62.51~67.28°C, 복귀 53.63~58.09°C다. 열원과 TH1의 온도차, 차단 후 온도 상승 및 X61의 냉각 조건을 먼저 측정한다. 75~85°C 사용은 검증하지 않았다. 냉각 부족이나 PCIe 동작 중 반복 차단은 부하와 방열부터 해결한다.
- `Rework/R173-location.svg`와 `R173-only.csv`는 이 한 부품에만 해당한다. 두 조립의 ERC·DRC·회로 일치 검사, 433개 넷과 294개 실장 위치, 15개 거버와 두 드릴의 가공 내용을 대조했다. 실장 파일은 기본값 한 벌이다. `Checks/RAMP-R173.json`에 양쪽 결과를 담았다.
- **R2에서 R3로 바꿀 때는 기판이 달라진다.** 두 스위치는 외형이 같아도 4·6·9번 핀 용도가 다르다. R2에 새 U46을 꽂으면 PG가 전원에 직결되고 CT가 접지된다. R3도 R2용 부품을 실장하지 않는다. R3에서 상승 시간을 미세 조정할 자리는 C173이다.

## 회로 변경과 부품 선정

| 부위 | R3의 실제 결선과 실장 | 확인할 사항 |
|---|---|---|
| U46, TPS22997RYZR | 1 VBIAS와 2·3 VIN은 RAW_2V5, 4 PG는 NC, 5 GND, 6 QOD와 7·8 VOUT은 RAMP_2V5 | 6번은 방전용이다. 전원 저항 모델은 2·3번 입력과 7·8번 출력만 사용했다. |
| U46.9 CT | C173 8.2 nF ±2% 50 V C0G 0402, GRM1555C1H822GE01D | CT는 최대 15 V다. 권장 내압 30 V 이상을 적용했다. 잔류 전압이 있는 재시동을 따로 시험한다. |
| U46.10 ON | IO_1V8에서 R14 10 kΩ으로 U5 PG를 풀업하고 R183 33 kΩ을 경유한다. ON에서 R184 68 kΩ과 C172 6.8 nF를 병렬로 접지한다. | U5의 PG 출력 LOW 최대 0.4 V와 U46의 LOW 입력 상한 0.35 V 사이를 분압한다. |
| 유지한 전원부 | R180 316 kΩ, C17·18 각 10 µF, C23 10 µF, C24 15 µF, C147 1 nF | 바이어스와 온도를 적용한 실효용량은 C17+18 ≥10 µF, 각 비드 후단 ≥3 µF를 실측한다. |

근거는 [TI TPS22997 핀맵 및 전기적 특성](https://www.ti.com/lit/ds/symlink/tps22997.pdf#page=3), [CT와 QOD](https://www.ti.com/lit/ds/symlink/tps22997.pdf#page=14), [U5 PG 규격](https://www.ti.com/lit/ds/symlink/tps62825a.pdf#page=5), [C173 품번](https://www.digikey.com/en/products/detail/murata-electronics/GRM1555C1H822GE01D/16033819)이다. [R14](https://www.digikey.com/en/products/detail/yageo/RC0402FR-0710KL/726523), [R183](https://www.digikey.com/en/products/detail/yageo/RC0201FR-0733KL/3202403), [R184](https://www.digikey.com/en/products/detail/yageo/RC0201FR-0768KL/5280632)는 1%다.

ON 전압은 풀업·직렬 저항과 접지측 병렬 등가 저항의 분압으로 계산했다. LOW에서는 PG를 0.4 V로 놓고 R14를 분압에서 뺐다. 저항 ±2.3%, C0G ±2.195%, PG ±0.1 µA, ON ±1 µA 가정 및 내부 풀다운 250·500·700 kΩ과 개방을 조합한 512건에서 LOW 최대 0.295 V, HIGH 최소 0.966 V, PG 흡수 전류 상한 0.231 mA다. 내부 풀다운 하한은 규정되지 않았다. 이 모델에서 HIGH를 보장하려면 약 79 kΩ 이상이 필요하다. 바이어스 유효 전 구간은 계산에서 제외했다.

## 전류와 리셋 시간

B1.12의 JP1 3.3165 V, 기타 강하 40 mV, 접점당 75 mΩ, 지그 부하 6 mA, 카드 고정 손실 150 mW, 코어 300 mA, IO 100 mA, AUX와 SerDes 합계 120 mA를 적용했다. 후단 정전용량은 25.6 µF에 20%를 더했다. 충전 전류는 C × 0.8 × V / t10–90이고, 입력 전류는 실배선 저항과 변환 효율을 반영해 반복 계산했다. 이 값은 선형 상승 구간의 추정치다. 실제 순간 피크는 전류 파형을 측정한다.

| B1.12 조건 | R7 전류 계산 | 500 mA까지 여유 |
|---|---:|---:|
| 비교용 R2, 빠른 상승 0.954 ms, 효율 70% | 522.4 mA | −22.4 mA |
| R3, 빠른 상승 1.393 ms, 효율 75% | 465.3 mA | 34.7 mA |
| R3, 빠른 상승 1.393 ms, 효율 70% | 496.0 mA | 4.0 mA |
| 같은 조건에 코어 310 mA | 501.5 mA | −1.5 mA |
| 70%에서 U5와 U46 충전 중첩 | 595.4 mA | −95.4 mA |

### 같은 PCB에서 C173을 교체할 때

R3의 기본 BOM은 8.2 nF 한 종류다. 아래는 상승을 빠르게 잡은 전류 예와 별도로, 느린 조건을 적용한 시간 예를 나란히 놓은 것이다. 공차에 65 K × 30 ppm/K를 더했다. 두 비교 부품은 실장 승인 전이며 두께, DC 바이어스, 저온 기동과 빠른 재인가도 확인한다.

| C173 후보 | 빠른 상승 10~90% | 70%, 코어 300 mA | 70%, 코어 310 mA | 느린 상승 ×2 | 시작 지연도 ×2 |
|---|---:|---:|---:|---:|---:|
| [6.8 nF ±2%](https://www.digikey.com/en/products/detail/murata-electronics/GRM1555C1H682GE01D/16033407) | 1.164 ms | 507.3 mA | 512.8 mA | 97.96 ms | 100.77 ms |
| **8.2 nF ±2% 기본** | 1.393 ms | 496.0 mA | 501.5 mA | 99.77 ms | 103.16 ms |
| [10 nF ±5%](https://www.digikey.com/en/products/detail/murata-electronics/GRM1555C1H103JE01D/26265161) | 1.637 ms | 487.5 mA | 493.0 mA | 102.48 ms | 106.73 ms |

6.8 nF는 전류 한도를 넘는다. 10 nF는 B1.12에서 기동 전류를 추가로 낮추는 시험 후보지만 100 ms를 넘을 수 있다. X61 기동에 채택하려면 실제 허용 시간과 측정한 최대 전류를 함께 확인해야 한다. C173 증량만으로 두 단계가 겹치는 문제를 해결할 수 없다.

별도 X61 CN10 예시는 3.003 V, 50 mΩ으로 계산해 효율 75%에서 501.7 mA, 70%에서 534.8 mA다. WWAN 슬롯의 PCIe 레인과 REFCLK, PERST#, 펌웨어 호환성, 연속·과도 전원 한도, 기구 간섭은 실제 기기에서 확인해야 한다. USB-C는 외부 단독 시험에만 사용한다.

TI 식 (1)의 tR[µs] = (0.1302 VIN + 0.0063) × CT[pF] + 27.797 VIN + 30.54를 사용했다. **식의 조건은 VBIAS 5 V이고 표의 최대 CT는 4.7 nF다.** 실제 VBIAS = VIN ≈2.56 V, CT 8.2 nF는 외삽이다. 공칭 2.887 ms, 낮은 입력과 C 공차에서 2.786 ms, 그 절반을 빠른 조건으로 썼다. tD도 1 nF 예시 0.365~0.404 ms를 용량에 비례시킨 가정이다. U5의 PG가 94%에서 올라오면 잔여 상승 예는 98.7 µs다. 분압만으로는 10.8 µs 뒤부터 ON이 가능하므로 PG 지연과 스위치 응답의 합이 최소 87.9 µs인지 확인한다. PG의 100 µs는 전형값이다.

전원 유효부터 TP1 28.195 ms, [5.42 Mbit](https://www.latticesemi.com/api/document/download?id=50462#page=11) 전송 27.319 ms(49.6 MHz ×4), [초기화 예산](https://www.latticesemi.com/api/document/download?id=50461#page=85) 33 ms를 합한 88.514 ms에 PG 0.100 ms, ON 0.293 ms, tD 및 tR/0.8을 더했다. 공칭 상승 예는 95.509 ms, 상승을 느린 쪽 두 배로 놓으면 99.770 ms, tD도 두 배면 **103.155 ms**다. 100 ms는 비교선이다. B1.12에서 시간 기준을 맞추고 Pi 입력이 모두 HIGH일 때 리셋 해제 계산은 115.992~136.918 ms다. X61에는 이 지연 회로가 없다. 실제 비트스트림과 링크 훈련을 확인하기 전 PCIe 열거를 보장하지 않는다.

## 출력 검증과 계측

- 18장 ERC, 8층 DRC, 미연결, 회로도·PCB 불일치 각 0건이다. R1·R2·C166은 DNP다. 52개 카드 접점을 지그와 대조했다. 고속 배선 188개는 그대로다. 4,851개 선분의 45° 계열 방향, 서로 겹치는 선분, 급각 연결, 지지점 없는 끝을 검사했다. 0.1 mm 미만 249개가 남아 있어 전체 아트웍을 단순화했다고 판단하지 않는다.
- Gerber X2와 Excellon에서 도체 426개와 IPC 접점 2,011개를 복원했다. 단락, 단선, 미검사 섬은 각 0건이다. U1 및 U46의 동박·마스크·페이스트, 외형, 665개 홀을 대조했다. 비아 659개 중 193개는 충전·평탄화·도금이 필요하다. 공구 지름 +32 µm, 반경 손실 20 µm 가정의 최소 잔여 링은 80.825 µm다. +50 µm에서는 71.825 µm로 3 mil에 미달한다. 업체의 실제 공구와 적층을 확인한다.
- 스위치 저항 0·7 mΩ에서 각 576개 조건을 계산했다. AUX 복귀 여유 2.12 mV, 100 ns 부하 제거 시 상한 여유 2.05 mV다. 켈빈 배선의 기준면 공백, 인덕터 근접 피드백, 비드 공진은 실측 대상이다. R3 ZIP의 `Checks/RAMP-checks.json`, `RAMP-artwork.json`, `power-check.json`, `R3-B1.12.json`을 참조한다.
- R7의 TP8−TP9 차동 전압을 교정하고 C18.1, U5 PG(R14.2), C172.1, TP10, C25.1, C24.1을 같은 시간축에서 측정한다. 실제 전류와 측정 불확도를 포함한 상한 모두 500 mA 미만이어야 한다. R3 전용 `Checks/R3-capture.csv`에 JP1 인가 전 100 µs부터 PROGRAM_N 90% 이후 1 ms 이상, 최대 간격 1 µs로 기록한다. 시간은 µs, R7은 mV, 나머지는 V다. Checks에서 `python check_a3_ntc_r3_capture.py capture.csv --r-mohm R --r-error-mohm dR --mv-error dV`를 실행한다. R은 교정값, dR과 dV는 절대 오차다.
- 두 메시의 70% 조건에서 필요한 TP10 10~90% 시간 중 큰 값은 1.30311 ms다. 검사기는 1,304 µs 미만, 충전 중첩 징후 또는 불확도 초과를 REVIEW로 표시한다. 500 mA 초과 표본은 HOLD다. WITHIN_SAMPLED_BUDGET은 표본 한정이다. TP1·DONE·PERST#와 REFCLK는 별도로 동시 계측한다. 램프 중 차단과 짧은 재인가를 시험한다. QOD로 10%까지 방전되는 7.07 ms 계산은 바이어스가 유지될 때만 적용된다. CT 잔류가 크면 TI 표 9-1의 방전 저항을 재검토한다.

## 재현 순서

KiCad 9 Python에 scripts, build/routing-deps, build/fabrication-deps를 추가한다. STEP은 OpenCascade가 있는 Python 3.12로 검사한다. 기존 R2 산출물은 보존하고 별도 작업 폴더를 쓴다.

```text
python scripts/stage_a3_ntc_ramp.py build/ntc-aux9/local --r3 --cli kicad-cli
python scripts/stage_a3_ntc_ramp.py build/ntc-aux9/local --r3 --mesh
python scripts/check_a3_ntc_ramp.py build/ntc-aux9/local
python3.12 scripts/check_a3_ntc_ramp_step.py build/ntc-aux9 --cli kicad-cli
python scripts/package_a3_ntc_ramp.py build/ntc-aux9
python scripts/check_a3_ntc_aux_rework.py build/ntc-aux9 --ramp --cli kicad-cli --step-python python3.12
python scripts/package_a3_ntc_ramp.py build/ntc-aux9 --publish --cli kicad-cli
python scripts/build_review.py --refresh-index
```
