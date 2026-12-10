# B1.8 일반 PCIe 전원 감지와 리셋

B1.8은 Raspberry Pi 5 기반 4층 저전력 PCIe 시험 벤치의 초도 제작 검토판이다. Mini PCIe와 일반 PCIe 카드를 각각 lane 0으로 시험한다. 일반 PCIe 소켓의 12 V 및 3.3 V 고속 비교기를 교체하고, 작은 오버드라이브에서의 하강 응답을 검토했다. [KiCad 프로젝트](../../hardware/b1-cem-low-overdrive/pcie_interface_bench.kicad_pro) · [통합 검토](../../review/index.html#b1-cem-low-overdrive) · [제조 검토 ZIP](../../review/b1-cem-low-overdrive/B1.8-CEM-ENGINEERING.zip)

## 회로와 전원 조건

| 항목 | B1.8 실장 |
| --- | --- |
| U8 | LT1715IMS#TRPBF, MSOP-10. 3.3 V·12 V 감지 입력은 각각 1·4번 핀, 공통 2.5 V 기준은 2·3번 핀이다. 출력은 8·7번 핀, 전원은 9·10번과 5·6번 핀을 각각 PI5V_C와 GND에 연결한다. |
| C16·C14 | C16 10 nF X7R을 U8 쪽 5 V에, C14 4.7 µF X7S를 같은 전원의 벌크로 사용한다. 제조사 예시의 2.2 µF 탄탈럼 위치에 세라믹을 사용하므로 5 V DC 바이어스에서 유효 용량과 스위칭 중 PI5V_C 파형을 확인한다. |
| R39/R40·R37/R38 | 12 V는 1.54 kΩ/464 Ω, 3.3 V는 88.7 Ω/499 Ω이다. 12 V의 12.96 V 상한에서 분압기 합산 손실은 84.0 mW다. |
| U9·U10·R54 | AUX 감지 TLV3602, 2.5 V REF3425, 기준 입력 270 Ω 직렬 저항. 기준 2.506 V와 R54의 온도 포함 −3%를 적용하면 저항을 통과하는 합산 전류의 상한은 9.57 mA다. |
| U5·U12 | U5는 정상 전원 확인, U12는 180–420 ms 연속 정상 및 Pi 호스트 요청 확인 후 복구 허용. |

기본 Mini 소켓 시험에는 JP1에 3.3 V와 1.5 V를 공급한다. A3 3.3 V 전용 시험에는 전원을 끄고 R30을 제거한 뒤 R32 10 kΩ를 실장한다. AUX가 필요한 일반 PCIe 카드에는 같은 절차로 R35·R46을 제거하고 R33·R47을 실장한 뒤 JP2.4에 3.3 Vaux를 공급한다. Pi 5에는 독립 USB-C 전원을 사용한다. [LT1715 핀·입력·디커플링](https://www.analog.com/media/en/technical-documentation/data-sheets/1715fa.pdf#page=11) · [DUT와 Pi 연결 절차](../a3-b1-bring-up.md#1-전원-연결과-기준-dut-확인)

## 타이밍 모델과 실측

12 V 하강 문턱 범위는 **10.655–11.019 V**다. 정상 하한 11.04 V와 최악 감지 상한의 간격은 **20.6 mV**다. 문턱 범위에는 기준 전압, 비교기 입력 문턱, 공통 모드·전원 변화, R54 전압 강하와 감지 입력 바이어스를 반영했다. 3.3 V와 AUX의 문턱 및 모든 가정은 계산 데이터에 기록했다. [타이밍 계산과 공차](../data/b1-cem-low-overdrive-timing.json) · [CEM 전원 감시 창](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=27)

| 12 V 접점 하강 | 입력 30 pF·5 mV 오버드라이브 모델 |
| --- | ---: |
| 급락 | 78.5 ns |
| 2 V/µs | 279.3 ns |
| 1 V/µs | 482.8 ns |
| 0.5 V/µs | 889.7 ns |
| 0.1 V/µs | 4,145.2 ns |

LT1715의 12 ns 최대값은 100 mV 계단 입력, 5 mV 오버드라이브와 10 pF 출력 부하 조건이다. 표는 분압 네트워크가 해당 오버드라이브에 도달하는 시간과 비교기부터 접점까지 배정한 65 ns를 합산한다. 1 V/µs 행의 계산 여유는 17.2 ns다. 같은 하강에서 10 mV에 도달하는 시간으로 계산하면 504.3 ns다. 0.5 V/µs 이하에서는 이 모델이 500 ns를 넘는다. 11.04 V 아래에서 실제 하강 문턱 위에 머무는 얕은 저전압은 U8이 검출하지 못할 수 있다. 정상 리플과 두 레일 동시 하강에서의 동작도 실측한다. [ADI 전파 지연과 시험 조건](https://www.analog.com/media/en/technical-documentation/data-sheets/1715fa.pdf#page=3)

[P1 접점 지그](b1-cem-power-probe.md)로 DUT 없이 12 V·3.3 V·선택형 AUX를 떨어뜨리고 JC1.A11과 전원을 같은 시간축에 기록한다. 규격 하한에서 A11이 0.8 V 이하가 되는 시간을 500 ns 조건과 대조한다. 12 V는 급락과 0.5·1·2 V/µs, 3.3 V 및 AUX는 급락과 0.5·1 V/µs, 추가로 11.04 V 부근 리플, 얕은 하강, Pi 5 V 동시 하강을 측정한다. TP5와 A11을 함께 캡처하고, U8 입력에는 부하 용량이 작은 프로브를 사용한다. 전원이 되돌아오면 정상 전원부터 100 ms 이상, REFCLK 안정부터 100 µs 이상, A11 HIGH 2.0 V 이상을 확인한다. [CEM 전원과 리셋 시간](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=36)

## 제조 검증과 초도 예산

- KiCad 9.0.7에서 8장 ERC, 4층 DRC, 미연결 및 회로도 대조 각각 0건이다. B1.7의 171개 넷과 비교한 결과 U8 교체에 따른 출력·전원·접지 4개 넷이 바뀌었다.
- 캐리어의 45.1° 초과 두 선분 접합을 수정 직전 132곳에서 0곳으로 줄였다. 검사는 패드·비아와 3개 이상 선분이 접속하는 분기를 제외한다. 규칙상 수평·수직·45°에서 2 µm 넘게 벗어나는 기존 선분은 55개다. 이 수에는 차동쌍 커넥터 인출 등이 포함된다. PCIe·REFCLK 선분·비아 178개와 USB 차동쌍, 이 경로들의 0.5 mm 이내 내층 GND 동박을 대조했다.
- CEM 장착 감지 `C_PRSNT_N`은 0.20 mm 주선과 B17·B31·B48·B81 분기로 정리했다. 전체 감지선은 139개에서 30개 선분으로 줄었다. 상면 감지선과 다른 넷의 패드 사이 최단 간격은 0.200446 mm다. 독립 Gerber에서 네 접점 좌표와 양면 감지선의 좌표를 확인했다. R7–R11의 Kelvin 계측 분기 10곳은 각 션트 랜드 바깥에서 부하 측 동박과 겹치지 않는다. [소켓 감지선 Gerber 전후](../../review/b1-cem-low-overdrive/B1.8-presence-cam.svg)
- X2 Gerber 11개, PTH 461개와 NPTH 10개를 독립 파서로 다시 읽었다. U8·C14·C16 및 옵션 패드 20개를 좌표로 대조했다. U8의 동박·마스크·페이스트에서 인접 개구 사이 간격은 전부 0.15 mm다. 방열과 전력의 실측 조건은 기존 초도 절차를 적용한다. Excellon의 G90 위치에 관한 파서 알림이 있었으며 변경된 홀의 절대 좌표를 CAD의 비아 변경분과 대조했다. [거버 레이어 중첩](../../review/b1-cem-low-overdrive/B1.8-registered-cam.svg) · [검증 기록](../data/b1-cem-low-overdrive-checks.json) · [JLCPCB 제조 공차](https://jlcpcb.com/capabilities/Capabilities)
- 기본 구매 BOM 97개, SMT 93개, 관통홀 4개와 PCB 좌표를 대조했다. STEP은 실장 참조번호 97개와 유효 솔리드 104개를 포함한다. 캐리어 외형은 150 × 108 mm이며 STEP 어셈블리 높이는 19.185 mm다. [8장 벡터 회로도](../../review/b1-cem-low-overdrive/B1.8-schematic.pdf) · [상면·하면과 STEP](../../review/index.html#b1-cem-low-overdrive)

JLCPCB 4층 1 oz PCB와 단면 조립을 기준으로 5장 **$570–720**, 10장 **$910–1,190**, 20장 **$1,590–2,130**을 잠정 예산으로 잡았다. B1.7 조립 추정에 소량 U8 가격 차와 C14·C16 조달 및 피더 여유를 반영했다. Mouser 미국 소량 단가를 대조하면 U8 교체분은 1개 기준 약 $4.44, 10개 기준 약 $3.59 차이가 난다. 실제 업체 견적, 외부 자재 반입, 배송, 세금은 미확정이다. [기존 조립 예산](b1-rail-reset.md#제조-출력과-초도-예산) · [Mouser LT1715](https://www.mouser.com/en/ProductDetail/Analog-Devices/LT1715IMSTRPBF?qs=ytflclh7QUVebH00vWASLg%3D%3D) · [Mouser TLV3602](https://www.mouser.com/en/ProductDetail/Texas-Instruments/TLV3602DGKR?qs=IPgv5n7u5QZ693tOyGXgLw%3D%3D)
