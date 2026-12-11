# A3 냉간 부팅 330 pF 실장 시험

이 시험은 저상형 8층 A3 SPI 초도판의 C140·C143·C146만 1 nF에서 **Murata GRM0335C1E331GA01D, 330 pF ±2%, 25 V, C0G, 0201**로 바꾼다. 초도 RFQ의 1 nF 실장을 대조군으로 사용한다. 전압 감시 분압기, U42의 60°C 차단·50°C 복귀, U44의 온도 허가, 입력 CT2·CORE RT·U8 지연은 기존 설계값을 적용한다. 시험에는 동일 기판을 사용하며 330 pF 대상 세 곳을 함께 바꾼다. [부품 규격과 유통 정보](https://www.digikey.com/en/products/detail/murata-electronics/GRM0335C1E331GA01D/7363116)

| 변경 부품 | 역할 | 1 nF 대조군 | 330 pF 시험군 |
| --- | --- | ---: | ---: |
| C140 | U20 CT1, IO 유효 후 CORE 허가 | 5.58 ms | 1.79 ms |
| C143·C146 | U20 CT4·CT3, AUX와 SERDES AUX 정상 확인 | 5.81 ms | 1.86 ms |
| 두 단계 총합 | 충전 전류·문턱·용량 코너 | 11.39 ms | 3.65 ms |

330 pF의 초기 공차와 60 K 온도 변화를 적용하면 322.81–337.19 pF다. 하한은 TPS386000의 CT 선택 기준인 220 pF보다 102.81 pF 높다. 데이터시트 CT 충전 전류와 문턱으로 계산한 최소 충전 시간은 CT1 1.07 ms, CT3/4 1.04 ms다. 식 8의 별도 명목 시간은 각 1.86 ms다. 표의 상한 모델과 별도로 후속 두 단계의 고정항을 각 0.5 ms로 놓으면 전체 아날로그 지연은 **56.75 → 49.01 ms**다. 전압이 감시 문턱을 넘기는 시간, 부하에 따른 레일 안정화, 온도 허가 신호 전파, FPGA 구성 전체와 SERDES 준비 시간은 파형으로 따로 본다. [TI TPS386000 §6.5·§9.1.4](https://www.ti.com/lit/ds/symlink/tps386000.pdf#page=27)

U20은 전압이 감시 문턱을 넘은 뒤부터 계시한다. TPS62825A의 1.25 ms 소프트 스타트는 EN부터 VOUT 95%까지의 대표값이다. 실제 부하에서 감시 문턱 도달부터 최종 전압 안정까지의 시간이 1.04–1.07 ms 이내인지 데이터시트만으로 확정할 수 없다. 시험의 핵심은 시간을 줄였을 때 IO→CORE·SERDES→AUX 순서와 구성 중 전압 여유가 함께 충족되는지 확인하는 것이다. [TI TPS62825A 전기 특성과 기동](https://www.ti.com/lit/ds/symlink/tps62825a.pdf#page=5)

## KiCad와 생산 파일

- 키트의 `Hardware/Card/x61_accel.kicad_pro`가 시험 조립용 편집 프로젝트다. `Review/`의 두 쪽은 변경된 Sheet 14와 15다. `Assembly/`의 BOM과 CPL을 한 쌍으로 사용한다.
- KiCad ERC·DRC·회로도 대조·미연결은 모두 0이다. 425개 넷의 핀 연결, 모든 DNP, 275개 실장 위치, 275개 명목 STEP 외곽을 대조했다. BOM·CPL의 값이 바뀐 곳은 C140·C143·C146 세 곳이다.
- KiCad에서 15개 Gerber와 PTH·NPTH를 다시 뽑고 독립 파서로 레이어별 도형과 656개 홀·슬롯을 대조했다. 키트는 기존 PCB 및 IPC와 스텐실 보정이 반영된 초도판 페이스트를 사용한다. 공정 사양, 비아 충전 좌표 및 검사 쿠폰은 초도 RFQ를 사용한다.

## 실물 검증

1. B1.10 Mini에서 먼저 1 nF 대조군을 기록한다. 전원을 차단·방전한 뒤 세 부품을 교체하고 같은 기판, 공급원, 부하와 온도에서 시험군을 기록한다. 커패시터 교체 전후의 식별자와 조립 상태를 남긴다.
2. 슬롯 3.3 V는 A3 C134.1–.2에서 관측한다. TP35 INPUT_OK, TP36 IO_OK, TP37 CORE_GROUP_OK, TP38 AUX_GROUP_OK, TP5 ALL_RAILS_OK와 TP1 PROGRAM_N을 본다. U4·U3·U5 출력과 부하측 C74·C71·C73/C83을 각 단계의 허가 신호와 겹쳐 비교한다. 감시가 채터링하거나 앞 레일이 불안정한 상태에서 다음 레일을 인가하면 1 nF로 복귀한다. 각 CT 랜드에는 일반 프로브를 연결하지 않는다.
3. 저전압·짧은 전원 강하·열 차단 및 냉각 복귀에서 재기동 반복과 과전압을 확인한다. X61에서 검증할 때는 커버를 닫은 동작 온도와 실제 WWAN 슬롯 부하 조건을 재현한다.
4. X61의 실제 연결에서는 C134.1–.2, REFCLK, CN10.22의 PERST#, R4.2, INIT_N·DONE, Endpoint Detect와 첫 열거 결과를 같은 트리거로 기록한다. TP85·TP87은 메인보드 REFCLK 계측점이다. 최초 열거와 시간 판정에는 기존 기동 CSV 양식을 사용한다. B1의 표준 Mini 리셋 지연은 X61과 별도로 기록한다.

1 ms에 PERST#가 해제되는 Mini Card와 Gen1 Detect 20 ms를 조합하면 전원 유효 시점부터 21 ms가 된다. ECP5의 `tICFG` 사양 상한은 33 ms다. 계산상 이번 RC 조정은 7.74 ms를 줄이지만, 가장 이른 Mini Card 해제 조건에서의 링크 동작을 보증하기에는 부족하다. X61 장착 승인에는 실제 WWAN 슬롯의 전압·리셋 관계와 첫 Detect 계측이 필요하다. [Mini Card 표 3-2](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=44) · [PCI-SIG Detect 시한](https://pcisig.com/PCI%20Express/ECN/Base/RelaxedDetectTiming) · [Lattice 표 3.42](https://www.latticesemi.com/api/document/download?id=50461#page=85)
