# 카드 USB-C / Mini PCIe 전원 선택 회로

현행 카드 전원 회로의 부품·핀·넷은 [KiCad 전원 선택 회로도](../hardware/x61_accel_a3/source_selection.kicad_sch)와 [회로도 PDF 10쪽](schematics/history/x61-accelerator-A3-TPS2553.pdf#page=10)에 있다. FPGA 애플리케이션을 실행하지 않아도 USB 브리지가 열거되고 전원 허가를 처리한다. USB-C 케이블은 X61에서 **분리한 카드의 외부 시험**에 사용한다.

| 조건 | USB 브리지 | USB 경유 FPGA 전원 |
|---|---|---|
| USB 없음, 슬롯 전원 있음 | 꺼짐 | 슬롯 전원 사용 |
| USB 기본 전류 / A-to-C | 열거 가능 | 꺼짐 |
| CC 1.5 A 또는 3 A, 미설정 / suspend | 열거 / 절전 | 꺼짐 |
| CC 1.5 A 또는 3 A, USB configured | 동작 | 켜짐 |
| 브리지 EEPROM 미설정 | 기본 장치로 열거 가능 | PWREN pull-up으로 꺼짐 |

U30 `SN74LVC1G98DCKR`의 In0=High, In1=`USB_CC_HIGH_N`, In2=`USB_PWREN_N`으로 NOR를 구성한다. Schmitt 입력으로 느린 pull-up 에지를 받는다. USB 전용 보조 3.3 V에서 급전하고, 출력 4.7 kΩ pull-down으로 전원 차단 시 main enable을 Low로 유지한다. [TI 핀표·진리표](https://www.ti.com/lit/ds/symlink/sn74lvc1g98.pdf).

허가 후 U31 `TPS2553DRVT`가 USB 주 분기에 전원을 공급한다. R131 30.1 kΩ ±1%에서 전류 제한은 0.786–0.945 A, 공칭 0.860 A다. 브리지는 스위치 앞에서 전원을 받아 FPGA 주전원이 켜지기 전에 열거할 수 있다. 스위치 뒤에는 C132·C137·C139 각 22 µF가 있다. [TI 전류 제한 계산식](https://www.ti.com/lit/ds/symlink/tps2553.pdf) · [USB 전압과 돌입 조건](usb-c-hardware-design.md#전원-허용-조건과-전류)

U32 `TPS62162DSGR`는 3.3 V 고정 출력이다. EN은 자기 VIN에 연결하고 FB와 노출 패드는 GND에 연결한다. VOS는 L4 출력 쪽의 전압을 감지한다. L4 2.2 µH와 출력의 C133·C138 각 22 µF, C135 2.2 µF를 사용한다. 10 kΩ 출력 bleeder는 무부하 잔류 전하를 줄인다. L4 `DFE201610P-2R2M=P2`는 높이 1 mm, DCR 최대 168 mΩ이다. [TI 회로·LC 표](https://www.ti.com/lit/ds/symlink/tps62160.pdf) · [Murata 도면·정격](https://www.murata.com/~/media/webrenewal/products/inductor/chip/tokoproducts/wirewoundmetalalloychiptype/m_dfe201610p.ashx)

U33은 손실을 줄인 **TPS2117DRLR**로 적용했다. VIN1=슬롯, VIN2=USB3.3V, MODE=슬롯, PR1=150kΩ/100kΩ 분압과 DRL8핀 land는 유지한다. 우선순위 기준은 공칭2.5V이며 레일 정밀UV 감시를 대신하지 않는다. VOUT는 기존U2 입력과 PWR LED를 공급한다. 역류 차단에는 유한 문턱과 응답이 있고 break-before-make 전환은 출력 dip을 허용하므로, 무중단 전환을 보장 기능으로 두지 않는다. [TI priority mode·역류 차단](https://www.ti.com/lit/ds/symlink/tps2117.pdf), [적용값·입력/기동/전환 운전 범위](card-input-operating-envelope.md).

입력 감시 분압은 R114=57.6kΩ를 유지하고 R115를 **Stackpole RNCF0402TKY10K0, 10kΩ 0.01%/5ppm/K**로 선정했다. 명목 분압과 0402 land는 그대로이며 최대 높이는0.35mm다. 기존9개와 같은 품번으로, 카드당10개를 구매 수량에 합산한다. [Stackpole 공식 규격](https://stackpole-europe.com/specs/SEI-RNCF.pdf), [선정·회로 적용 증거](data/card-r115-selection.json).

20→85°C의65K와 각 제조사의 납땜열 변화 한도를 합산한다. R114 YAGEO는 ±(0.5%+0.05Ω), R115 Stackpole은 ±0.05%를 별도로 더해 전체 저항 오차가 각각0.7625868%와0.0925%다. 감시기의 계산상 하강 문턱은2.656023–2.752408V, 최대 복귀 문턱은2.820501V다. 동결8층 입력 `e8879f14…`의 보수 부하 사례에서는 복귀 여유11.215mV, AUX dropout 여유10.400mV이며, 실제 전원 공통선·접점·GND/ripple·소자 저항의 명시된 가정에 조건부다. 이 값은 수명·전환 과도응답 또는 조립 완료 보증이 아니다. [현재 입력 검토](card-input-eight-review.md), [운전 범위](card-input-operating-envelope.md).

회로 정의를 실제 CAD에 반영한 뒤 USB 총 attach capacitance, MLCC DC bias, TPS62162 피크 전류와 열, 무전원 누설, 전원 차단 시 잔류 전압을 검증한다. 전류 제한기는 USB 전류 협상을 대신하지 않는다. 실제 시제품의 열거·전류·역류·파형 시험은 제작 후 시험 기록으로 별도 남긴다.
