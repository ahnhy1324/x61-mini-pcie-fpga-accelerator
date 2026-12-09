# A3 FPGA 전원·NC 볼 검토

U1은 **Lattice LFE5UM-25F-8BG381C**다. 정확한 기종 핀표의 caBGA381 열과 두 가지 패키지 이전표의 LFE5UM-25 열이 **381개 볼의 번호·기능·뱅크·대체 기능·차동 극성**에서 일치한다. 동일한 381개 볼을 KiCad XML과 PCB 랜드에서 대조했고, PCB 상면 0.80 mm 그리드와 Ø0.40 mm 무드릴 랜드를 확인했다. [기종 핀표 50490](https://www.latticesemi.com/api/document/download?id=50490) · [caBGA381 이전표 50488](https://www.latticesemi.com/api/document/download?id=50488) · [UM·UM5G 이전표 52309](https://www.latticesemi.com/api/document/download?id=52309)

[PCB 상면 381볼 지도](../review/a3-direct-monitor/a3-fpga-ball-map.svg) · [Sheet 4·7·8의 5구역 벡터 확대](../review/a3-direct-monitor/A3-FPGA-power-unused-detail.pdf) · [현행 저상형 A3의 볼별 검사](data/a3-low-profile-fpga-balls.json)

## 전원과 접지

| KiCad 넷 | U1 볼 | 확인한 공급원·기준점 | 전원–GND를 함께 확인한 바이패스 |
| --- | ---: | --- | --- |
| CORE_1V1 | 20 | L2.2 | C71 |
| IO_1V8 | 18 | L1.2 | C74 |
| AUX_2V5 | 4 | FB1.2 | C73 |
| SERDES_1V1 | 2 | FB3.2 | C81 |
| SERDES_2V5 | 2 | FB2.2 | C83 |
| RX_1V1 | 1 | FB4.2 | C79 |
| TX_1V1 | 2 | FB5.2 | C80 |
| GND | 87 | TP11.1, In1·In6 GND 포어 | 해당 없음 |

트랙, 비아, 패드와 저장된 포어를 포함한 전도 경로에서 **전원 49개와 접지 87개 볼**이 기준점에 연결된다. GND 87개는 전용 GND 85개와 미사용 SERDES 수신 입력 2개다. VCCIO 뱅크 **0·1·2·3·6·7·8**의 전원 볼 수는 각각 **2·2·3·3·3·3·2개**이며 18개가 모두 IO_1V8에 연결된다. 뱅크 8의 구성 및 JTAG 경로를 포함해 활성 신호는 23개다. 공급원 검사는 PCB 연결과 대표 바이패스 경로를 확인한다. 보드 실물의 전원 시퀀스·과도응답은 브링업 항목이다. [Lattice 하드웨어 체크리스트 §3.6–4](https://www.latticesemi.com/api/document/download?id=50482#page=12) · [전원·열 계측](a3-b1-bring-up.md)

## NC와 미사용 SERDES

| 처리 | 볼 수 | 검사 결과 |
| --- | ---: | --- |
| 미사용 사용자 I/O | 191 | KiCad NC 표시와 고립 랜드 |
| 제조사 전용 NC | 26 | KiCad NC 형식과 고립 랜드 |
| RESERVED | 2 | W10·W11 고립 랜드 |
| 미사용 SERDES 출력과 RX 전원 | 3 | W8·W9 TX 출력 및 T9 RX 전원 개방 |

의도적으로 개방한 **222개**는 각 볼 전용 미연결 넷이며, PCB에서 해당 넷의 트랙·비아·포어 할당과 랜드에 맞닿는 다른 상면 동박·드릴이 없다. DCU0의 사용 채널 0은 T8에 RX_1V1을 받는다. 같은 DCU의 미사용 채널 1은 Y7·Y8 입력을 GND에 두고 T10의 TX 전원은 연결한다. DCU 공용 T6·U6에는 SERDES_1V1, V10·V11에는 SERDES_2V5를 공급한다. caBGA381의 이 기종 핀표에는 DCU1 전원 볼이 없다. [Lattice 하드웨어 체크리스트 §3.8](https://www.latticesemi.com/api/document/download?id=50482#page=12)

계열 데이터시트 §4.3.1의 LFE5UM/LFE5UM5G-25 공용 표는 caBGA381의 NC 수를 8개로 표기한다. 볼 단위 판정에는 이 부품의 핀표와 두 이전표가 모두 일치한 **NC 26개**를 적용했다. NC와 RESERVED 처리 규정은 데이터시트 §4.1을 적용했다. [계열 핀 수 요약](https://www.latticesemi.com/api/document/download?id=50461#page=97) · [NC·RESERVED 규정](https://www.latticesemi.com/api/document/download?id=50461#page=93)

## 검증 재현

현행 저상형 A3의 **425개 넷**을 담은 KiCad XML과 편집 원본 PCB에서 검사를 재실행했다. 이전 시험판과 현행판에서 U1 381개 볼의 기능·핀 연결 및 랜드 중심이 일치한다. 17개 시트의 ERC, PCB DRC, 미연결, 회로도–PCB 차이는 각각 0건이다. 독립 Gerber 파서에서 U1의 F.Cu 랜드와 F.Mask 개구가 각 381개이며, 동일 위치에서 Ø0.40 mm 동박·Ø0.55 mm 마스크 개구를 대조했다. 확대 PDF는 원본 벡터 회로도에서 Sheet 4의 GND·전원, Sheet 7의 미사용 뱅크, Sheet 8의 미사용 뱅크·NC를 잘라 만든 5페이지다. 현행 검토 ZIP의 `Evidence/P2-sheets-4-7-8-14-17.pdf`에서 제목란이 있는 원본 벡터 시트 7장을 열 수 있다. [현행 KiCad·회로도·Gerber 검토 ZIP](../review/a3-direct-monitor/A3-TMP303C-TPS3898-ENGINEERING.zip)

KiCad Python과 기존 PCB 감사 도구의 Shapely 의존성으로 감사 스크립트를 실행한다. --netlist에는 검토 ZIP의 XML이나 KiCad에서 내보낸 XML을 지정하고 세 Lattice CSV 경로를 함께 전달한다. --help에서 전체 인수를 확인할 수 있다. [볼 검사 도구](../scripts/check_a3_fpga_balls.py)
