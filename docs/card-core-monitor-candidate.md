# A3 CORE·SERDES 저전압 감시 변경안

**회로 검토 완료, 제작 채택 보류.** U3 전압을 낮추고 네 채널의 저전압 감시기를 조정하면, 분석한 26 Ω 비드 조건에서 부하 해제 상한과 복귀 문턱을 함께 만족하는 범위가 생긴다. 비드 편차를 분기별로 적용했을 때 여유는 상한과 복귀 모두 1 mV 미만이다. 커패시터의 유효 용량이 더 낮은 조건에서 상한을 초과한다. [수치 원자료](data/card-core-monitor-candidate.json) · [기존 A3 필터 비교](card-serdes-filter-qualification.md)

| 검토 회로도 | 변경점 |
| --- | --- |
| [Sheet 14 · 3300 px](../review/assets/schematic/detail/candidate-power-sense-main.png) | CORE·SERDES 증폭기 U43, 1.2 V 기준전압 U45, 기준전압 기동 감시 U46 |
| [Sheet 15 · 3300 px](../review/assets/schematic/detail/candidate-power-sense-analog.png) | RX·TX 증폭기 U44, 기존 AUX·입력 감시 포함 |

## 회로와 보호 문턱

- U3에 R9 **8.66 kΩ**, R139 **64.9 Ω**, R10 **10 kΩ**을 적용한다. 출력 설정은 **1.123494 V**, DC 공차 범위는 **1.110127–1.136898 V**다. 전압 계산에 피크 리플 4 mV를 따로 차감했다. [TPS62825A 전압 조정](https://www.ti.com/lit/ds/symlink/tps62825a.pdf#page=6)
- 네 Kelvin 입력을 `OPA2387DSGR` 두 개로 받는다. 각 채널의 출력은 `5.53 × V(KELVIN) − 4.53 × VREF`다. R102/R104/R108/R110은 45.3 kΩ, R103/R105/R109/R111은 10 kΩ이다. U45 `REF35120QDBVR`에서 공유하는 1.2 V를 공급한다. U20/U21의 0.400 V 비교기와 저전압 복귀 지연은 그대로 사용한다. 레일에서 본 명목 하강 문턱은 **1.055335 V**, 하강 범위 **1.052013–1.058653 V**, 최악 상승 문턱 **1.060455 V**, 최대 히스테리시스 **1.815 mV**다. 리턴과 센스 오차에 6 mV를 할당하면 ECP5UM의 CORE/SERDES/TX 1.045 V 하한 위에 느린 저전압 검출 여유가 **1.013 mV** 남는다. RX는 보드의 1.1 V 감시 목표를 같이 적용했다. [OPA2387](https://www.ti.com/product/OPA2387) · [REF35](https://www.ti.com/lit/ds/symlink/ref35.pdf#page=22) · [TPS386000](https://www.ti.com/lit/ds/symlink/tps386000.pdf#page=7) · [Lattice 권장 동작 범위](https://www.latticesemi.com/api/document/download?id=50461#page=51)
- U46 `TPS3808G01DBVR`의 RESET_N 오픈 드레인을 `INPUT_OK`에 연결한다. R153/R154 17.4/10 kΩ에서 기준전압의 최대 상승 문턱은 **1.16948 V**이고 최소 정상 기준전압과의 정적 차이는 **27.99 mV**다. C157 130 pF의 복귀 지연은 **0.75/1.25/1.75 ms**로 기존 U21 입력 지연과 병렬로 시작한다. 기준전압의 최대 안정 시간과 전원 상승 조건이 없으므로 전체 부팅 시간은 여전히 계측해야 한다. 천천히 저하되는 기준전압이 U46 최소 하강 문턱까지 가면 CORE 검출점이 약 **0.960 V**까지 내려갈 수 있다. U46은 기동 및 기준전압 상실 시 장치 정지에 쓰이고, 완만한 기준전압 변동까지 정밀하게 감시하려면 검증된 창 감시 또는 별도 기준이 필요하다. [TPS3808 문턱과 지연](https://www.ti.com/lit/ds/symlink/tps3808.pdf#page=6) · [X61 기동 시간](power-startup-timing.md)

## 부하 해제와 하강 비교

CORE/SERDES/RX/TX의 부하 변화 최대치를 300/100/30/60 mA로 잡았다. 0.5/10 µs 에지와 분기별 인가·해제 응답을 중첩하고, 가장 불리한 조합을 비교했다. 이 표는 네 분기를 동시에 인가하면 최대 490 mA가 되는 스트레스 조건이다. 현행 정상 운전의 U3 합계 한도는 300 mA이며 후속 계산에서 그 범위를 적용했다. 기존 8층 전원 동박을 추출한 저항 행렬을 사용했다. 열별 값은 각 레일·조건 중 최소 여유다. 양수는 해당 모델 조건의 통과다. 단위는 mV다. [300 mA 운전 범위와 감쇠 비교](card-serdes-damper-review.md)

| FB3–FB5 구성 | 1.155 V 상한 | 저전압 하강 문턱 | 최악 부하 중 복귀 문턱 |
| --- | ---: | ---: | ---: |
| 120 Ω | −20.98 | −20.07 | −21.87 |
| 70 Ω | −7.75 | −6.84 | −8.64 |
| 70 Ω + 분기별 68 mΩ | −0.78 | −3.14 | −4.94 |
| 26 Ω · 분기 L 편차 동일 | +1.22 | +4.23 | +2.43 |
| 26 Ω · 분기 L 편차 다름 포함 | **+0.88** | **+2.69** | **+0.89** |
| 26 Ω + 분기별 22 mΩ · 분기 L 편차 동일 | +3.32 | +5.44 | +3.64 |
| 26 Ω · 유효 용량 12/5/5 µF 가정 | **−1.42** | +1.16 | **−0.64** |

기본 용량은 C25/C26/C27 **16.179/7.025/7.025 µF 유효**로 두었다. 제조사의 전형 특성에서 계산한 값이다. 26 Ω 후보 FB3–FB5 `BLM18SG260TN1D`의 25°C·0 A 모델에서 2.2 MHz 비드 임피던스는 **2.164 Ω**, 120 Ω 부품은 **12.696 Ω**이다. 비드 단독 임피던스 차이는 **15.37 dB**이며, 후보의 전체 필터 감쇠를 실측해야 한다. 시간영역은 비드를 R+L로, U3를 두 저항·저장용량 조건으로 근사했다. 벅 제어 루프, 패키지·PCB 리턴의 고주파 기생, 기준전압의 부하 과도응답과 실장 공차를 추가로 검증해야 한다. 분기 L 24개 추가 조합은 DCR 2/16 mΩ 공통 조건과 19.19 µF 상류 저장 용량에서 검사했다. [Murata 비드 모델](https://www.murata.com/tool/data/spicedata/netlist-ferritebead) · [용량·실장 랜드](card-serdes-filter-qualification.md#부품과-실장-대조)

## PCB·CAM 판정

KiCad 9.0.7에서 변경안 17개 시트의 **ERC 위반 0건**을 확인했다. A3의 422개 넷 중 **411개**는 핀 집합이 같고, **11개**의 핀 연결이 바뀌며 **8개**가 추가된다. 변경은 Kelvin·SENSE, 보호 입력, GND와 기준전압 회로에 한정된다. U46.1이 `INPUT_OK`에 추가되는 것을 포함해 네 Kelvin 입력의 증폭기 핀 및 U20/U21까지 연결을 개별 검사했다. [핀별 넷리스트 차이](data/card-core-monitor-connectivity.json)

기존 하단 B.Cu에서 R102–R105 또는 R108–R111을 비운 뒤의 좌우 안쪽 간격은 각 **2.270 mm**다. WSON 코트야드의 짧은 쪽이 **2.590 mm**이므로 증폭기 배치에도 인접 부품 이동이 필요하다. 인접 네 저항을 이동 대상으로 포함한 0.05 mm 격자 검사에서 U43 **(105.25, 100.05) mm**와 U44 **(122.55, 101.30) mm**의 후면 후보를 찾았다. 이 위치는 코트야드의 최소 간격 0.06 mm를 확인한 값이며, 패드·비아·배선 검사는 남아 있다. 기준전압 U45의 **4.190 × 3.490 mm** 코트야드는 후보 중심 **(112.30, 104.80) mm** 반경 7 mm와 중앙부 검색 영역의 교집합에서 전·후면 모두 확보하지 못했다. 전면 중심 위치는 U1 코트야드에 포함된다. 새로운 부품을 배치하려면 Kelvin 접점부터 증폭기까지의 리턴, 기준전압 부하 변화, 기존 디커플링과의 간섭을 함께 검토해야 한다.

현행 생산 검토판은 8층이며, 해당 PCB와 회로도를 맞춰 다시 실행한 DRC는 **위반 0건, 미연결 0건, 회로도 일치 오류 0건**이다. 별도 폴더로 새로 내보낸 Gerber 15개와 PTH/NPTH를 Gerbonara로 읽어 기판 외곽과 드릴·슬롯 **653개 전체**를 대조했다. Gerber RoundRect 매크로 인수와 두 Excellon 파일의 `G90` 위치에서 파서 메시지 3건이 있었고 형상 비교는 모두 통과했다. 저장소에 보관한 현행 Gerber/Drill 등 검토 패키지 25개 파일의 SHA-256은 매니페스트와 일치한다. 8층 소형 패키지 검토판에 감시 IC 네 개와 세 개의 켈빈 구간을 배치했다. 남은 연결과 CAM 검사 수치는 [배치 검토](card-core-monitor-placement.md)에 있다. [현행 P0/P1/P2 검증](a3-review-findings.md) · [현행 Gerber/Drill 검토 패키지](../review/a3-cam-rfq.zip) · [현행 BOM/CPL](../review/a3-assembly-review.zip)

## 재현

KiCad 9.0.7과 NumPy/SciPy, Murata의 BLM18 SPICE ZIP이 필요하다. 아래 명령은 후보 회로를 `build/`에 생성한다. `sch export svg`는 17개 시트를 벡터로 내보낸다.

```text
python scripts/stage_card_core_monitor_candidate.py --output build/a3-monitor/candidate
kicad-cli sch erc --format json --exit-code-violations -o build/a3-monitor/erc.json build/a3-monitor/candidate/x61_accel.kicad_sch
kicad-cli sch export netlist --format kicadxml -o build/a3-monitor/candidate.xml build/a3-monitor/candidate/x61_accel.kicad_sch
kicad-cli sch export svg -o build/a3-monitor/svg build/a3-monitor/candidate/x61_accel.kicad_sch
python scripts/check_card_core_monitor_connectivity.py --candidate build/a3-monitor/candidate --netlist build/a3-monitor/candidate.xml --erc build/a3-monitor/erc.json --output build/a3-monitor/connectivity.json
python scripts/check_card_core_monitor_candidate.py --bead-zip BLM18.zip --output build/a3-monitor/margins.json
```
