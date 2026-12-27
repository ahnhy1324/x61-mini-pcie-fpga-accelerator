# P2D Artwork D.2 · 구성 플래시와 B1.14-M 냉기동

**실측 전, 제작 보류.** 기본 조립은 X7R, R173 57.6 kΩ과 R16 33 Ω이다. 기존 기판에서 열 차단점만 조정할 때는 R173만 교체한다. D.2는 D.1의 IO0 패턴을 유지하고 표시 신호 배선을 수정했다. 기존 보드에서 부품을 교체해 이 패턴을 얻을 수는 없다.

[카드 ZIP](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/raw/refs/heads/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D.zip) · [비교 도면](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-P2D-IO0.svg) · [좌표와 계산](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/data/a3-p2d-spi.json) · [전원·온도 시험](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/b1-14-monitor.md)

## 배선 결정

클럭의 직렬 저항 R16, MCLK 풀업 R24 1 kΩ, CS# 풀업 R23 4.7 kΩ, IO0~3 풀업 10 kΩ과 U6 W25Q32JWUUIQ는 유지했다. U6.8과 U1의 VCCIO8 두 볼 P9·P10은 IO_1V8이다. CFG2·0은 R17·R19 470 Ω으로 접지하고 CFG1은 R18 4.7 kΩ으로 올려 MSPI 010을 선택한다. [sysCONFIG 표 4.6](https://www.latticesemi.com/api/document/download?id=50462#page=15) 구성 회로의 핀과 넷 이름은 양쪽 CAD 및 X2로 대조했다. IO0를 수정하기 전의 P2C를 비교 기준으로 쓴다. IO0의 U1.W2 비아 (108.2,106.8)에서 (107.75,107.25)를 거쳐 (106.7,107.25)까지 0.125 mm 폭으로 그렸다. 8층, 패드, 비아와 드릴은 이 구역에서 유지했다.

| 확인 대상 | 기존 | D.2 |
|---|---:|---:|
| 변경 구간 | In4 7선분 3.001 mm | In5 2선분 1.686 mm |
| IO0 전체 트랙과 비아 | 13.442 mm · 3개 | 12.127 mm · 3개 |
| In2 USB_MAIN_3V3 연결부 통과 폭 | 298 µm | 298 µm |
| IO0 동박 용량 | 2.848 pF | 2.730 pF |
| IO0와 R16 후단 클럭의 결합 | 126.70 fF | 96.84 fF |
| IO0와 CS#의 결합 | 32.76 fF | 2.85 fF |
| IO0와 IO3의 결합 | 30.59 fF | 34.94 fF |
| IO0와 ALL_RAILS_OK의 결합 | 62.96 fF | 45.23 fF |

In2 직행은 USB 전원면을 끊어 폐기했다. 비아 이동안은 IO0와 IO3 사이 결합이 약 67 fF까지 증가하고 두 접지층이 달라져 채택하지 않았다. D.2에서는 클럭과 IO0가 서로 다른 층에서 교차한다. 인접 In6에서 접지가 없는 중심선 구간은 양 끝 비아 주변 0.396 mm와 0.401 mm다. 중앙에는 추가 절개가 없다. X105.5~110 Y104.8~109.5 mm에서 드릴 22개가 일치한다. 이 창의 북쪽에서 PG_BUF 랜드를 제거하고 ALL_RAILS_OK를 수정했다. In1·In6 접지 동박이 회복됐고 In4 전원면의 국부 경계 변화는 2 nm 이내의 후퇴와 0.845 mm²의 추가 동박으로 확인했다. X104~116 Y101~117 mm에서 In4의 IO_1V8 동박 면적은 1.143 mm² 늘었다. U7의 국부 공급·접지 전압 재계산에서 최저 1.82641 V, 격자 간 최대 차이 0.0056 mV다. 전원 리플과 접점 편차는 별도 측정한다.

결합 수치는 IO0에 1 V, 다른 모든 구리에 0 V를 가한 정전계 계산이다. 25 µm 격자, 0.5 mm 주변 경계, 동박 35 µm, 홀 도금벽 20 µm, 마스크 15.2 µm와 가정한 유전율 3.8을 사용했다. 유전체 7개는 KiCad 지정값이다. 40 µm 격자, 개방 경계, 유전율 10% 증가를 각각 적용해도 IO0와 클럭의 결합은 감소했다. IO3의 증가는 세 조건에서도 유지된다. 핀의 실제 잡음 전압이나 방사량은 이 계산으로 확정할 수 없다.

## 기동 시간과 읽기 여유

[Lattice 표 3.42](https://www.latticesemi.com/api/document/download?id=50461#page=85)와 [sysCONFIG 표 4.7 및 §5~6](https://www.latticesemi.com/api/document/download?id=50462#page=18)의 MCLK 설정을 사용했다. tICFG 33 ms의 기점은 VCC, VCCAUX, VCCIO8 중 가장 늦은 전원이다. PROGRAM_N의 LOW 유지가 초기화 종료를 지연시킬 수 있다. 기존과 비교하기 위해 TP1 이후에 33 ms 전부를 더한 경우를 계속 표시한다. 실제 지연은 TP1과 TP2에서 분리 측정한다. 초기화 중 PROGRAM_N 재하강이나 반복 구성은 즉시 중지한다.

[Winbond Rev H §9.4~9.8](https://datasheet.lcsc.com/datasheet/pdf/1694c0ef0ff93b54918399f1cf2182bc.pdf?productCode=C2760370#page=61)에서 U6 입력 용량 6 pF, 출력 유효 최대 6 ns, 유지 최소 1.5 ns를 확인했다. 6 ns는 부하 30 pF와 출력 50% 기준이며 U1 문턱까지의 추가 지연은 미확정이다. 클럭은 R16 양쪽에 동박 용량을 두고 [Lattice 표 3.7](https://www.latticesemi.com/api/document/download?id=50461#page=54)의 I/O 8 pF를 U1 쪽에 가정했다. 실제 MCLK 출력 모델은 미확보다. R16 33.33 Ω, R24 990 Ω, 구동 저항 15·40·80 Ω과 U6 프로브 0·1·10 pF에서 계단 응답을 계산했다. 80 Ω과 1 pF 가정에서 U6의 30% 하강까지 2.216 ns, 10 pF면 3.568 ns다. 수동 프로브로 측정한 수치를 그대로 대입하지 않는다.

아래는 40% 주기 안에 읽는 가정이다. 빠른 클럭 1.2배에서 400/(1.2 × MHz) ns에 U6 6 ns, U1 설정 5 ns, 전파 0.202 ns, RC 응답 2.216 ns를 차감했다. 전파 계산은 전체 트랙과 비아당 0.95 mm에 7 ps/mm를 적용했다. RC와 전파는 일부 중복 가능하며 패키지·지터·반사·수신 문턱·내부 샘플 위상은 미포함이다. 클럭의 40%가 실제 캡처 창으로 보장되는 것은 아니다.

| MCLK 설정 | 계산상 설정 여유 | X7R 100 ms 미만 전송량 | X7R 비압축 소계 도달 |
|---|---:|---:|---:|
| 19.4 MHz | +3.764 ns | 170,176 B | 169.833 ms |
| 38.8 MHz | −4.828 ns | 340,352 B | 123.952 ms |
| 62 MHz | −8.042 ns | 543,861 B | 106.783 ms |

**첫 측정 후보는 19.4 MHz다.** 38.8 MHz와 62 MHz는 50% 주기 가정에서도 음수다. R16을 줄여도 40%에서 U6 6 ns와 U1 5 ns를 합한 시간부터 부족하다. 100 ms는 비교 목표다. TP1 + 33 + 0.105 + 1 ms와 실제 전송 바이트 × 2 / (0.8 × MHz × 1000) ms를 합한다. 기본 X7R에서 163,840 B라면 99.183 ms이며 여유가 6,336 B다. X5R의 동일 충전 전류 가정은 168,911 B가 상한이다. 비압축 712,082 B는 제어어 일부가 빠진 소계다. 실제 전송량·완료 시각·PERST# 해제·열거는 미확인이다. 이 작업에서 FPGA 이미지나 소프트웨어를 생성하거나 수정하지 않았다.

## 같은 냉기동에서 확인할 항목

1. 지그 전원, R7과 열 보호 시험부터 통과한다. Pi 연결 후 Mini 단독, USB-C 분리 상태에서 한 번의 냉기동마다 고유한 scope_record를 쓴다. 기본판은 지그의 B1.14-M-cold.csv, X5R은 카드의 Assembly/X5R/Checks/P2D-X5R-cold.csv를 사용한다. 장착 부품을 확인하고 이 폴더의 P2D-SPI.csv에 artwork=D.2, population=X7R 또는 P2D-X5R, 같은 R173_kohm과 기록명을 쓴다.
2. 카드 TP1 PROGRAM_N, TP2 INIT_N, TP3 DONE과 U6.8, U6.1 CS#, U6.6 CLK, U6.5·2·3·7 IO0~3을 공통 시간축으로 대조한다. R16.1은 U1 쪽이다. BGA 핀에서의 시각은 보정된 수신 모델 식별자를 U1_model에 적고 근거 파형을 보존한다. 핀 대용 측정점만 있으면 REVIEW로 남긴다. 나노초 측정에 기동 저속 CSV를 보간하지 않는다. 에지마다 지연 보정·분해능·전압 오차를 edge_error_ns에 포함한다.
3. 첫 CS#는 INIT_N 상승 후 100~200 ns, 첫 MCLK는 150 ns 이내다. U6가 1.7 V에 도달해 유지된 뒤 첫 선택까지 최소 20 µs다. 최초 2.4 MHz ±20% 구간은 03h까지 고려해 각 펄스 9 ns 이상, CS# 설정 3 ns 이상, 읽기 사이 CS# HIGH 10 ns 이상을 확인한다. 첫 읽기 뒤 한 번의 EBh, Fxh 모드, 더미 4클럭을 가정한다. quad_clocks는 헤더를 뺀 데이터 클럭 수이며 첫 데이터와 마지막 데이터의 같은 극성 에지를 기록한다. 여러 버스트를 합산하지 않는다.
4. U1의 EBh 데이터 구간에 대해 주기와 HIGH·LOW 최솟값, 듀티 최저·최고를 기록한다. duty_error_pct는 퍼센트포인트다. 각 IO에서 U1 설정 5 ns·유지 1 ns, U6 명령 설정 1 ns·유지 2 ns, CS# 설정·유지 3 ns를 대조한다. U6 펄스 폭은 최대 주파수 기준 450/104 ns와 대조한다. 상승·하강 중 느린 쪽의 최소 변화율을 V/ns로 기록한다. 관측된 추가 클럭과 CS# 전이는 각각 extra_clock_edges, extra_CS_edges에 정수로 적는다.
5. Checks/SPI에서 `python measure_p2d_spi.py 냉기동.csv P2D-SPI.csv`를 실행한다. 종료값 0은 입력된 기록이 검사 범위 안이라는 의미다. 1은 미확정·재검토, 2는 중지 또는 입력 오류다. 누락이나 다른 기록을 합쳐 통과시킬 수 없다. 수신 모델의 유효성, 계측 품질과 실제 전송 명령은 파형을 직접 확인한다. X61 WWAN 슬롯에서 전원·열·기구·BIOS 호환성은 별도 확인한다.
