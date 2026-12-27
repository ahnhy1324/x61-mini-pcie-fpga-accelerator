# A3 하드웨어·PCB 검토 결과

**현재 검토 대상은 [P2D](manufacturing/a3-reset-p2d.md)와 [B1.14-M](manufacturing/b1-14-monitor.md)이다.** P2D는 P2C에 U46 방전 저항 R184를 추가해 435개 넷과 296개 실장 위치를 쓴다. [동일 PCB 전원부 시험](manufacturing/a3-p2d-x5r.md)은 10개 부품을 교체한다. 기본 X7R과 시험용 X5R의 기동 한도는 구분한다. [회로도와 ZIP 선택표](schematic-review.md) · [검토 화면](../review/index.html#p2d-x5r)

## 이전 리비전의 검토 근거

**[R4.10-P2C 리셋 시험판](manufacturing/a3-reset-p2.md)**은 U7, R4, R5, C5를 변경하고 R183을 리셋 입력에 사용한다. P2의 R183은 R4.5 전원부에 쓰였던 같은 번호와 용도가 다르다. P2에서 R4·R5·R183을 U7 옆으로 모아 감지망을 3.561 mm로 줄였다. TP14는 U30 옆으로 옮겼다. [P2B 변경](manufacturing/a3-reset-p2.md#p2b-조립-변경과-부품-선택)에서 입력 용량과 상승 시간, C24의 실효 용량을 함께 검토했다. [P2C 기동 지연과 TP39](../review/index.html#p2-gate)에서 PG 이후 충전 분리와 부팅 여유를 비교한다. P2 설계 묶음은 435넷, 실장 295개다. TH1과 R173은 그대로이며 두 임계값에 대한 CAM 재검사를 마쳤다. 실측 전이라 제작을 보류한다.

**기준판은 [A3 NTC-RAMP R4.10](manufacturing/a3-ntc-r4.md)이다.** R4.5와 비교해 R183·R184 대신 U47과 C174를 넣고 C172를 100 pF로 바꿨다. R4.7에서 R22·R120과 도금홀 한 곳, R4.8에서 R171·R25와 도금홀 두 곳을 옮겼다. R4.9에서 [R3을 Q1으로 교체하고 접지 비아를 추가](manufacturing/a3-ntc-r4.md#j17-클럭-요청과-전원-차단)했다. [삽입부 전후 비교](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-edge.svg)와 [기구 검토](a3-x61-fit.md)를 확인한다. C144 220 pF와 C173 10 nF는 그대로다. 294개 실장, 434개 넷과 [시작 전류·기준면·열 보호 검증](validation-results.md)을 확인한다. 아래의 초도 견적은 U46이 없는 286개 실장판에만 적용한다.

## R4.10 배포본 재검사

[현재 ZIP](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4.zip)의 `Checks/R4-U1.json`과 `Checks/RAMP-checks.json`은 이 조립에 대한 결과다. 아래 견적판의 429개 넷과 구별한다.

| 검토 항목 | R4.10 결과 |
|---|---|
| P0 JTAG·USB | U16 전후 분리와 R59 경유, R45 양쪽의 VBUS 분리를 다시 확인했다. [TI 표 3](https://www.ti.com/lit/ds/symlink/tusb320lai.pdf#page=12)에 따라 1.5 A와 3 A 모두 LOW인 OUT1을 유지했다. |
| J1.22 PERST# | [U7·R5 변경과 R4의 실장 위치](manufacturing/a3-ntc-r4.md#j122-리셋과-입력-한계)를 확인했다. 입력 7 pF, 누설, 전압 양 끝, 리셋 해제 시각은 실측 전이다. |
| P0 제조 도형 | 동박·마스크·페이스트의 U1 볼 381개씩과 652개 도금 홀·슬롯 및 2개 비도금 홀을 대조했다. 거버 복원 단선·단락은 0건이다. [폭·각도 검토](a3-track-angle-review.md)와 [패드 비교](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-lands.svg)를 참조한다. |
| P1 발열·전원 | R173 기본값은 57.6 kΩ이다. R15는 선택된 3.3 V에 풀업했다. U2는 TPS259470A, R13 3.92 kΩ, C152 130 pF를 유지한다. C6·10은 1.2 nF, C15는 3.9 nF다. C144 220 pF와 C173 10 nF의 조기 해제·충전 중첩은 [파형 검증 대상](manufacturing/a3-ntc-r4.md)이다. |
| P1 기준 클럭·레벨 변환 | R1·R2는 DNP다. U43.3의 접지는 오픈드레인 설정이다. U15의 별도 전원과 U11 VCCIO 사이 과도 전류는 실측 전이다. USB 비드 후단 추가 패드는 별도 시험판에만 있다. |
| P1 기구·실장 | STEP에 실장 294개를 대조했다. U46은 최대 외형이다. 소켓 입구, 장착 나사, 하부 셸 높이는 X61 실물에서 확인한다. |
| P2 볼·감시 | 전원 49개와 접지 87개의 공급원 도달, 미사용·예약 랜드 222개의 격리, Kelvin 넷타이 7곳과 C71 감지점을 확인했다. 18장 벡터 도면의 4·7·8·14·15쪽과 [시간 계산](power-startup-timing.md)을 참조한다. |

## 이전 286개 실장 견적 기록

**이전 A3 NTC 견적판의 슬롯 전원**은 X61의 2·24·52번을 기준으로 계산했다. 상류 3.003 V, 접점당 50 mΩ에서 카드 445.2 mA, NT8.1 복귀 여유 +47.2 mV다. 접점당 100 mΩ과 상류 100 mΩ을 함께 적용하면 −7.4 mV다. B1.11은 JP1 3.3165 V, 각 55 mΩ에서 R7 약 410.7 mA다. 실측 전까지 초도 시험은 R7 0.50 A 이하로 제한한다. [A3 NTC 슬롯 입력과 저전압 복귀](a3-ntc-slot-input.md) · [조건별 전압과 전류](../review/index.html#ntc-slot)

당시 견적 기준은 **8층 A3 NTC 초도 견적 ZIP**이다. U2 TPS259470A와 U6 W25Q32JWUUIQ를 사용하며 TH1·U45·U44가 열 보호를 맡는다. ZIP에는 18장 벡터 회로도, 15개 Gerber, PTH/NPTH, 286개 실장 BOM·CPL·STEP 및 IPC-D-356이 들어 있다. [A3 NTC 초도 ZIP](../review/a3-ntc-push-pull/A3-NTC-FIRST-ARTICLE-RFQ.zip) · [회로도·아트웍·3D 통합 검토](../review/index.html#a3-ntc-window)

### A3 NTC 견적판 검증

[PCIe·접지와 전원 동박](manufacturing/a3-ntc-returns.md)을 수정하고 [일반 비아 162곳을 수정한 뒤](manufacturing/a3-ntc-via-finish.md) [USB 전원과 내층 간격을 보완](manufacturing/a3-ntc-usb-feed.md)했다. 4,854개 직선, 657개 비아, 381개 FPGA 볼을 검토했다. [제조 도형으로 복원한 422개 도체](data/a3-ntc-cam-connectivity.json)에서 JTAG 세 경로와 USB 데이터·VBUS 분리를 확인했다. [RAMP R2·기존 조립과 B1.11의 8개 조합](data/a3-ntc-b1-11-pairs.json)은 핀과 실장 구성을 대조한 결과다. 링크 훈련과 X61 실슬롯 동작은 남아 있다.

| 항목 | 견적판 결과와 실물 확인 범위 |
| --- | --- |
| P0-1 JTAG MUX | J2.3–6의 전용 넷은 각각 U16의 A측으로 이어진다. FPGA 쪽은 D측이고 TDO에 R59가 직렬로 들어간다. U16.13은 `JTAG_ISOLATE_N`이다. [U16 중복 배선과 직각 수정](a3-track-angle-review.md) · [견적판 핀별 연결 검사](data/a3-ntc-fpga-balls.json) |
| P0-2 USB D− | R45의 포트쪽은 J3.A7·B7과 D4, 브리지쪽은 U11.6에 연결된다. 양쪽 모두 VBUS에서 분리됐다. [시트 11](../review/a3-ntc-push-pull/A3-NTC-schematics.pdf#page=11) |
| P0-3 USB 1.5 A | TI 표 3에서 1.5 A는 OUT1/OUT2=L/H, 3 A는 L/L이다. U30은 OUT1(U12.7)과 `USB_PWREN_N`이 모두 LOW일 때 U31을 켠다. 외부 USB 단독에서 광고별 허가와 suspend를 계측한다. [TI GPIO 진리표](https://www.ti.com/lit/ds/symlink/tusb320lai.pdf#page=12) · [외부 USB 전원 시험](manufacturing/a3-usb-first-article.md) |
| P0-4 CAM | U1의 F.Cu·F.Mask·F.Paste에서 381개씩의 위치와 원형 개구를 KiCad와 대조했다. 15개 Gerber와 도금 홀·슬롯 661개, 비도금 홀 2개를 확인했다. [공정과 출력 대조](manufacturing/a3-ntc-first-article.md) |
| P0-5 내층 폭 | 보호 입력, 슬롯 전원, 코어 및 SERDES의 넓은 구간은 일정 폭 트랙 또는 포어를 사용한다. [USB 전원과 C25 수정 후](manufacturing/a3-ntc-usb-feed.md) In5 동쪽 동박 통과 폭은 0.1800 → 0.4283 mm다. 공구 지름 +32 µm, 반경 손실 20 µm 조건의 3 mil 미달은 일반·충전 비아 모두 0곳이다. 충전 비아의 최소 여유는 0.3 µm다. 판정에는 제작사의 실제 공구·등록 공차와 동일 패널 단면이 필요하다. [선폭과 좁은 구간](pcb-trace-width-review.md) · [견적판 공정 수치](manufacturing/a3-ntc-first-article.md) |
| P1-6 열 보호 | 기본 센서 설정의 명목 차단·복귀는 59.8/49.8°C다. 실측 여유가 있으면 R173을 바꿔 같은 PCB에서 65.6/55.5°C를 시험할 수 있다. 닫힌 X61의 접합 온도와 과도 상승을 확인한다. [NTC 설정과 공차](a3-ntc-push-pull.md#같은-pcb에서-교체-가능한-열-보호-저항) |
| P1-7 입력 제한 | 슬롯 입력 U2는 Active-High TPS259470ARPWR, R13은 3.92 kΩ, 계산 명목 한계는 0.850 A다. 1.2–1.5 A로 바꾸려면 X61 슬롯의 공급 여유 근거가 필요하다. USB 입력은 U31 TPS2553DRVT가 제한한다. [입력 전류·기동 모델](a3-u2-low-profile.md#입력-복귀와-pcie) |
| P1-8 보상·CT·FAULT | C6/C10 1.2 nF와 C15 3.3 nF는 실물에서 부하 스텝으로 평가한다. C152는 130 pF ±1%로 TI가 지연을 특성화한 130 pF 조건을 사용한다. R15는 `SELECTED_3V3`에 있으며 TP6 `INPUT_FAULT_N`을 읽을 수 있다. [실물 파형 판정](a3-b1-bring-up.md#시간-기록과-판정) |
| P1-9 클럭·브리지 | R1/R2는 DNP다. 수신단 종단은 X61 클럭 파형과 함께 확인한다. FT232H VPHY·VPLL에는 100 nF씩, VCCD에는 4.7 µF가 있다. NTC 바이패스 시험판에는 비드 후단 4.7 µF 두 자리를 DNP로 추가했다. 시험판의 독립 CAM 세트를 사용해 외부 USB 연결·전송 중 전압 강하와 링잉을 비교한다. [종단 검증](a3-pcie-signal-review.md#x61-wwan-클럭과-종단) · [NTC 바이패스 시험판](manufacturing/a3-ntc-ftdi-options.md) |
| P1-10 기구·실크 | 조립 STEP의 286개 실장점 및 접점·홀을 대조했다. D1–D3는 모두 실장하고 R1/R2/C166은 DNP다. Ø5.80 mm 체결 원과 USB-C 셸에 대한 CAD 치수 검토를 완료했다. 실제 소켓 입구, 섀시 및 절연판 간격은 장착 시험이 필요하다. [X61 간격 지도](a3-x61-fit.md#a3-ntc-초도판-장착-검사) · [양면 실크 결과](manufacturing/first-article-silkscreen.md) |
| P2 시트 4·7·8 | 기본형·소량형 모두 전원 49볼과 접지 도달 87볼, 분리된 활성 신호 23볼, 고립 랜드 222볼이다. 모든 7개 VCCIO 뱅크는 1.8 V다. RESERVED W10/W11은 개방이다. [볼별 전수 대조](a3-fpga-ball-review.md) · [견적판 P2 벡터 시트](../review/a3-ntc-push-pull/A3-NTC-P2-sheets.pdf) |
| P2 시트 14·15 | U20 0.400 V, U43 0.500 V 기준을 적용한다. 명목 하강은 입력 2.732 V, IO 1.744 V, CORE 1.065 V, 기본 SERDES/RX/TX 1.058–1.059 V, 소량 SERDES/TX 1.0625 V, 2.5 V 분기 두 곳 2.420 V다. 7개 Kelvin 넷타이 및 C71.1의 CORE 직접 감지를 대조했다. 별도의 과전압 차단은 없다. 전원 상승을 제외한 1 nF 조립의 아날로그·SPI 페이로드 예는 56.61–61.50 ms이며 FPGA 초기화 최대 33 ms를 더한 사례는 89.61–94.50 ms다. [전원 상승을 직렬로 더한 경우](manufacturing/a3-ntc-inrush.md)는 97.64–102.53 ms다. X61 슬롯의 PERST#·REFCLK·DONE·Detect 동시 측정이 남아 있다. [P2 확대 4–5쪽](../review/a3-ntc-push-pull/A3-NTC-P2-sheets.pdf#page=4) · [문턱과 타이머 계산](data/a3-ntc-pcie-startup-audit.json) · [호스트별 시간 기준](power-startup-timing.md#a3-ntc-초도판) |

U43.3 DVCC는 ADI의 오픈드레인 설정에 따라 GND에 있고, U43.4는 `VIN_PROTECTED`에서 공급한다. U15.13은 `USB_AUX3V3`에 있으며 FT232H의 VCCIO는 `USB_FT3V3`에 있다. TI는 AXC4T774의 두 전원이 어느 순서로 들어와도 동작하고 한쪽이 100 mV 미만이면 출력이 고임피던스가 된다고 명시한다. FTDI 내부 VCCD에 U15 부하를 더하는 변경은 여유 확인이 필요하므로 현행 회로는 별도 공급을 사용하고 외부 USB 연결·차단 과도를 계측한다. [ADI DVCC 핀 동작](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc2962-2963-2964.pdf#page=8) · [TI AXC4T774](https://www.ti.com/lit/ds/symlink/sn74axc4t774.pdf) · [FTDI 5 V 버스 전원 구성](https://ftdichip.cn/Support/Documents/DataSheets/ICs/DS_FT232H.pdf#page=45)

## 이전 TMP303C SPI판의 P0–P2 판정

| 항목 | 현행 확인 결과 | 증빙과 실물 확인 |
| --- | --- | --- |
| P0-1 JTAG MUX | J2.3–6은 U16.16/3/9/12의 전용 넷으로 이어진다. FPGA 쪽 JTAG 넷과 분리되며 TDO 복귀는 R59를 경유한다. U16.13은 `JTAG_ISOLATE_N`이다. 새로 출력한 XML에 이 네 경로와 격리 제어가 일치한다. | [Sheet 3](../review/a3-spi-bias/A3-SPI-bias-schematic.pdf#page=3) · [Sheet 13](../review/a3-spi-bias/A3-SPI-bias-schematic.pdf#page=13) · [외부 JTAG 경로 시험](a3-b1-bring-up.md#3-외부-usb-c와-jtag) |
| P0-2 USB D− 및 VBUS | R45.1은 `USB_DM_PORT`, R45.2는 `USB_DM`이다. 두 D− 넷은 J3 A7/B7과 U11.6을 연결하며 VBUS와 분리된다. | [Sheet 11](../review/a3-spi-bias/A3-SPI-bias-schematic.pdf#page=11) · [ZIP의 Checks/net.xml 및 ERC](../review/a3-spi-bias/A3-SPI-FIRST-ARTICLE-RFQ.zip) |
| P0-3 USB 1.5 A | TUSB320LAI GPIO 싱크 모드에서 1.5 A 광고는 OUT1/OUT2=L/H, 3 A는 L/L, 기본 전류는 H/L이다. U30에는 OUT1과 FT232H의 `USB_PWREN_N`이 들어가며 두 입력이 LOW일 때 주전원을 허용한다. | [TI 표 3](https://www.ti.com/lit/ds/symlink/tusb320lai.pdf#page=12) · [현행 넷리스트·전류 광고 판정](data/a3-usb-startup.json) · [광고 하향·돌입·suspend 초도 시험](manufacturing/a3-usb-first-article.md) |
| P0-4 CAM | 독립 Gerber 판독에서 8개 동박층과 Gerber 15개를 대조했다. U1의 상면 Cu·마스크·페이스트에 각 381개 플래시가 정합한다. U1 동박은 Ø0.40 mm, 마스크·페이스트 개구는 각각 Ø0.30 mm다. PTH·NPTH에는 드릴·슬롯 656개가 있으며 J3 도금 슬롯 네 개와 체결용 NPTH 두 개를 포함한다. 업체의 마스크 정합·동도금 보정 판정이 남아 있다. | [최신 상면 중첩](../review/assets/artwork/card-spi/A3-SPI-BG381-registration.png) · [레이어별 아트웍](../review/index.html#current-artwork) · [Gerber와 Checks/A3-native-rfq-checks.json](../review/a3-spi-bias/A3-SPI-FIRST-ARTICLE-RFQ.zip) |
| P0-5 내층 배선 | `VIN_PROTECTED`, `SLOT_3V3`, CORE·SERDES·IO 전원 분기를 일정 폭과 구리 포어로 정리했다. 전체 DRC·미연결 0건이다. 수평·수직·45°에서 2 µm를 넘게 벗어난 선분 406개는 모두 1 mm 미만이다. 공구 +32 µm 및 반경 손실 20 µm 가정의 3 mil 링 검토에서 기준 미만 비아는 407개이며 Type VII가 87개다. 이 숫자는 공정 조건 협의에 사용한다. | [전원 선폭과 목 구간](pcb-trace-width-review.md) · [각도 및 포어 전후 비교](a3-track-angle-review.md) · [공정 여유 실측 계획](manufacturing/a3-spi-via-rings.md) |
| P1-6 열 보호 | U42 센서의 초도 설정은 60°C 차단과 50°C 냉각 복귀다. 설계 검토 차단 범위는 58–62°C, U1 접합 검증 목표는 75°C, 부품의 접합 동작 상한은 85°C다. U42 전원 상한 3.600 V와 Mini Card 입력 상한 3.597 V 사이의 정적 차이는 3 mV다. 센서 온도와 전원 과도를 폐쇄 섀시 실측 항목으로 남겼다. | [열 설정과 X61 사용자 관찰](thermal-environment-design.md) · [센서 전원·대안](a3-thermal-rail-trial.md) · [65°C 후보와 배치 간섭](thermal-environment-design.md#65c-연속-감시-회로-검토) · [장착 계측](a3-b1-bring-up.md#2-a3-전원과도온도-측정) |
| P1-7 U2와 전류 한계 | 회로도·BOM의 U2는 Active-High `TPS259470ARPWR`이며, R13은 3.92 kΩ이다. 계산의 명목 한계는 0.850 A다. 전류 한계 상향 판단에는 X61 슬롯의 전력 여유와 돌입 파형이 필요하다. USB 외부 입력의 TPS2553은 U31이다. | [저상형 입력 강하와 돌입 계산](a3-u2-low-profile.md#입력-복귀와-pcie) · [Sheet 2](../review/a3-spi-bias/A3-SPI-bias-schematic.pdf#page=2) |
| P1-8 Cff, CT, FAULT | C6/C10은 1.2 nF, C15는 3.3 nF다. C152는 TPS3808의 직접 특성 시험점인 130 pF C0G ±1%이며 지연 0.75–1.75 ms다. R15는 `SELECTED_3V3`에 풀업되고 U2 폴트 및 TP6에 이어진다. | [Cff와 전압·과도 검토](card-pdn-transient.md) · [CT와 계측 지점](a3-power-monitor-review.md#전원과-perst의-시간-기준) · [TP6 및 부하 스텝 시험](a3-b1-bring-up.md#2-a3-전원과도온도-측정) |
| P1-9 REFCLK·FT232H | R1/R2는 DNP이고 C3/C4 뒤는 U1.Y11/Y12다. C4 옆 REFCLK 선간격은 0.200 mm다. FT232H VPHY/VPLL의 C100/C101은 각각 100 nF, VCCD의 C96은 4.7 µF다. 세 커패시터 양단의 프로브 접근점을 최신 Gerber·STEP에서 확인했다. | [REFCLK 소스·바이어스·종단 측정](a3-pcie-signal-review.md#x61-wwan-클럭과-종단) · [필터 근거와 전압 확인 범위](usb-c-hardware-design.md) · [PHY·PLL 초도 시험](manufacturing/a3-usb-first-article.md) |
| P1-10 장착·실크·실장 | 접촉단에서 5.60 mm를 가정하면 R22·R120·U22의 조립 외곽을 실물 소켓과 대조해야 한다. 가장 가까운 STEP 몸체는 R120으로 5.70 mm다. Ø5.80 mm 기준 가장 가까운 노출 동박은 하면 R133 쪽으로 여유 0.143 mm다. J3 셸은 기판 아래로 0.351 mm 돌출한다. D1–D3·D5·U30은 실장, R1/R2/C166은 DNP다. | [SPI 초도판 실측 지점과 3D](a3-spi-bias-review.md) · [275개 BOM·CPL·STEP과 Checks/A3-first-article-fit.json](../review/a3-spi-bias/A3-SPI-FIRST-ARTICLE-RFQ.zip) |
| P2 Sheet 4·7–8 | 381개 볼·랜드를 대조했다. 전원 49개, GND 87개, 고립 랜드 222개다. 모든 패키지 VCCIO 뱅크는 1.8 V이고 RESERVED W10/W11은 개방이다. | [현행 PCB의 볼별 결과](data/a3-spi-fpga-balls.json) · [P2 벡터 발췌](../review/a3-spi-bias/A3-SPI-P2-sheets.pdf) |
| P2 Sheet 14–15 | U20 0.400 V와 U43 0.500 V 분압 기준, 7개 넷타이와 CORE 부하 감지점을 검증했다. 명목 하강 문턱은 입력 2.732 V, IO 1.744 V, CORE 1.065 V, SERDES/RX/TX 1.058–1.059 V, AUX 및 SERDES 2.5 V 레일 2.420 V다. U20의 고전압 채널과 U2 OVLO는 접지되어 있다. 아날로그 지연과 SPI 전송 모델은 79.18–84.07 ms이며, Lattice 내부 초기화를 모두 더하는 민감도 사례는 112.18–117.07 ms다. X61 WWAN의 첫 Detect와 구성 완료는 실측 항목이다. | [분압·Kelvin 감지점](a3-power-monitor-review.md) · [기동 시간 계산과 기준](power-startup-timing.md) · [P2 벡터 발췌 4–5쪽](../review/a3-spi-bias/A3-SPI-P2-sheets.pdf#page=4) |

현행 A3의 ERC·DRC·회로도 대조·미연결은 각각 0건이다. 시제품 장착과 과도응답·열·EMC, X61 PCIe 열거 및 공급사 CAM을 확인해야 제조 출도할 수 있다. [현행 KiCad·CAM·BOM/CPL·STEP과 Checks/](../review/a3-spi-bias/A3-SPI-FIRST-ARTICLE-RFQ.zip)

## TMP303C SPI판의 조건부 승인 의견 재검토

SPI 초도 견적의 KiCad 원본에서 XML 넷리스트를 새로 내보내 ZIP의 넷리스트 및 PCB 패드와 대조했다. ERC, DRC, 미연결, 회로도–PCB 대조는 각각 0건이다. 조립 BOM·CPL은 각각 275개 위치다. `Checks/Raw-F_Paste.gbr`에는 R1·R2 개구 네 개가 있고, 업체 제출용 `CAM/x61_accel-F_Paste.gbr`에는 해당 개구가 빠져 있다. [현행 초도 ZIP](../review/a3-spi-bias/A3-SPI-FIRST-ARTICLE-RFQ.zip)

| 항목 | 초도 판정과 근거 |
| --- | --- |
| U43 DVCC | **접지 유지.** LTC2962의 DVCC(3번)를 GND에 두면 RST가 오픈드레인으로 동작한다. 주전원 VCC(4번)는 `VIN_PROTECTED`다. RST(5번)는 `CORE_GROUP_OK`이며 R118 100 kΩ으로 `VIN_PROTECTED`에 풀업된다. RST 해제 시 상승과 레일 고장 시 LOW를 TP37에서 확인한다. [ADI 핀 기능과 RST 동작](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc2962-2963-2964.pdf#page=8) · [저전압과 복귀 계측](manufacturing/a3-rail-first-article.md) |
| REFCLK R1/R2 | **기본 DNP 반영 확인.** C3/C4 앞의 49.9 Ω 두 자리는 호스트 출력의 DC 귀환 후보이고, C3/C4 뒤의 내부 100 Ω은 수신 종단 설정이다. 대상 X61 U67 실장품과 SRC0 구동 방식을 확인하고, 양쪽 파형의 차동 진폭·공통모드·링잉을 대조해 조합을 결정한다. [X61 회로 추적 및 측정 위치](a3-pcie-signal-review.md#x61-wwan-클럭과-종단) · [Renesas HCSL 가이드](https://www.renesas.com/en/document/apn/879-low-power-hcsl-vs-traditional-hcsl?r=118646#page=3) · [Lattice EXTREF 설정](https://www.latticesemi.com/api/document/download?id=50463#page=90) |
| U15 VCCB | **전원 전환 과도 검증.** U15.13과 C110.1은 U13이 공급하는 `USB_AUX3V3`이고, U11 VCCIO(12·24·46번)는 내부 LDO 출력 U11.39의 `USB_FT3V3`다. U15는 두 전원 중 하나가 100 mV 미만이면 양쪽 I/O를 고임피던스로 두고, R60·U18은 USB 선택 및 FPGA 전원 정상에 따라 OE#를 제어한다. U15의 VCCA/VCCB 시퀀싱 특성과 FT232H I/O의 유효 시점은 각각 확인한다. 슬롯 밖 USB 단독 시험에서 VCCD, U15 VCCB·OE#, FT_TDO와 TCK를 USB 인가·차단·서스펜드 및 카드 주전원 투입 시 함께 관측한다. 동기 전원안은 U15의 최대 추가 부하·바이패스 돌입을 VCCD가 감당하고 VCCIO와 VPHY/VPLL의 동작 범위를 유지할 수 있을 때 채택한다. `USB_AUX3V3`와 `USB_FT3V3`는 각각 레귤레이터 출력이다. [TI 전원 격리 및 OE#](https://www.ti.com/lit/ds/symlink/sn74axc4t774.pdf) · [FTDI VCCD 동작](https://ftdichip.com/wp-content/uploads/2024/09/DS_FT232H.pdf#page=45) · [A3 JTAG 허가 회로](usb-c-hardware-design.md#jtag-격리와-시험) |
| 온도 | **60°C 차단 / 50°C 복귀는 초도 센서 설정.** U1의 상업용 접합 온도 상한은 85°C다. X61 WWAN 슬롯의 H.264 카드와 WLAN/WWAN 사용자들이 우측 팜레스트 발열을 보고했다. 해당 관찰로는 A3 센서 온도를 산정할 수 없다. 덮개를 닫고 연속 부하에서 센서·FPGA 온도차, 차단 후 최고 접합 온도, 보조 팬 및 팜레스트를 계측한 뒤 차단값을 조정한다. 75–85°C로 센서를 설정하면 85°C 접합 상한까지 확보할 수 있는 공칭 여유는 10–0°C다. 여기에서 센서 공차·온도차·응답 지연·측정 오차가 차감된다. [열 계측 조건](thermal-environment-design.md) · [Lattice 표 3.2](https://www.latticesemi.com/api/document/download?id=50461#page=51) · [H.264 카드 장착 후기](https://www.reddit.com/r/thinkpad/comments/1nkboz6/been_daily_driving_an_x61_for_six_months_now/) · [WLAN/WWAN 사용자 후기](https://forum.thinkpads.com/viewtopic.php?f=30&t=99086) |
| 정밀 저항 | **값과 품번별 검증.** 앞선 60 Ω 검토에서 U43 TX 분압의 25 ppm/°C 후보 두 조합은 느린 저전압 검출 여유가 각각 −1.557/−6.626 mV였다. 0.1%·10 ppm/°C 후보를 적용한 옵션 D의 초기 정상 부하 감시 여유는 +1.580 mV이며 8,000시간 민감도는 −0.079 mV다. 대체품은 초기 공차·온도·리플로·노화와 보호 문턱을 수치로 대조해 고른다. [대체 품번과 코너 계산](manufacturing/a3-precision-resistor-options.md#60-ω-초도-소량-조립-옵션-d) |
| FT232H 바이패스 | **FB20/FB21 후단 4.7 µF 실장 옵션이 적절하다.** 현행 C96 4.7 µF는 VCCD에 있고 FB20/FB21 후단에는 C100/C101 100 nF만 있다. 후단마다 4.7 µF 선택 랜드를 핀과 로컬 GND 가까이에 추가할 수 있다. FTDI 예제의 실장 조건을 참고해 두 구성의 유효 용량, 480 Mb/s 전송 중 리플, 재열거, 인가 돌입 및 suspend를 비교한다. [FTDI 그림 6.1·6.2](https://ftdichip.com/wp-content/uploads/2024/09/DS_FT232H.pdf#page=45) · [현행 USB 계측점](manufacturing/a3-usb-first-article.md) |

PCIe의 `DONE`은 TP3, `PROGRAM_N`은 TP1, 호스트 PERST#는 U7.2, FPGA 쪽 해제는 R4.2에서 읽는다. 슬롯 전원, REFCLK, TP2 `INIT_N` 및 SPI 명령·클럭을 함께 확인한다. `DONE` 선행은 구성 여유 지표이고 Gen1의 합격 판정에는 Fundamental Reset 종료 후 20 ms 안의 Endpoint Detect와 실제 냉간 열거가 필요하다. Mini Card의 전원 유효→PERST# 해제 최소값은 1 ms다. SPI 초도 계산은 79.18–84.07 ms이며 FPGA 내부 초기화와 링크 준비는 별도다. [Mini Card 표 3-2](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=44) · [PCI-SIG Detect 판정](https://pcisig.com/PCI%20Express/ECN/Base/RelaxedDetectTiming) · [기동 시간과 측정점](power-startup-timing.md)

현행 U3의 명목값은 1.123494 V다. 초도품에서 경부하와 부하 해제의 상한, 부하 인가의 하한, FB3–FB5 뒤 리플과 감쇠를 계측한다. CORE·VCCA·VCCHTX의 권장 동작 범위는 1.045–1.155 V다. VCCHRX의 데이터시트 하한은 0.30 V이며 현행 설계는 RX 분기도 1.045–1.155 V로 시험한다. C12, C81, C79, C80, C161을 각각 로컬 GND에 대고 TP37을 함께 캡처한다. [전원 설정과 측정 위치](a3-current-pdn.md) · [Lattice 표 3.2](https://www.latticesemi.com/api/document/download?id=50461#page=51) · [부하 스텝 판정](a3-b1-bring-up.md#11-v-부하-스텝-판정)

현행 ZIP은 초도 견적과 제조 DFM 검토에 사용한다. 제조 발주 전에는 공급사의 비아 공정 판정과 실제 X61 소켓의 장착 치수가 필요하다. 폐쇄 섀시의 동작 온도 및 X61의 냉간 열거는 초도 조립품의 승인 조건이다. [견적 및 공정 조건](manufacturing/a3-spi-first-article.md)

## X61 장착 기구 검증

TPS2553 기준판의 하면 U2는 도면 최대 1.45 mm로 Mini Card 하면 한도 1.35 mm를 넘었다. 현행 TPS259470ARPWR의 조립 STEP 높이는 1.00 mm로 명목 여유 0.35 mm다. U8·U31은 WSON, U14는 상면 TDFN, U40은 SC-70을 사용한다. 실제 X61 소켓·섀시·절연 시트 여유를 확인해야 장착을 승인할 수 있다. [현행 STEP과 U2 검증](a3-u2-low-profile.md) [장착 검토와 수정 경로](a3-x61-fit.md) · [실장 위치·높이 비교](../review/a3-direct-monitor/a3-x61-fit.svg)

## 이전 A3 JTAG·상태 신호 인출

고정된 패드와 비아 사이에서 `JTAG_TDO_MUX`, `JTAG_ISOLATE_N`, `FT_TCK`, `IO_OK`, `/debug/DONE_BUF`의 다섯 구간을 0.100 mm 폭의 수평·수직·45° 경로로 다시 그렸다. DONE LED 버퍼의 U10.6 랜드 위 중복 배선을 제거했다. 전체 비정형 선분은 478 → 471개이고 모두 1 mm 미만이다. 패드·비아·분기를 제외한 두 트랙 접합의 45.1° 초과 굽힘은 0곳이다. [같은 좌표의 수정 전후](../review/a3-direct-monitor/a3-debug-entries-comparison.png) · [당시 8층 잔여 위치](../review/a3-direct-monitor/a3-debug-entries-remaining.png)

수정 구리의 다른 넷 동박·드릴 최소 이격은 **0.150 / 0.250 mm**다. In3 `DONE`은 기존 비아 사이에서 각도를 맞추면 굽힘이 늘어 기존 통로를 유지했다. 새 Gerber는 F.Cu와 B.Cu에서만 형상이 달라졌다. 네 전원의 공급원 연결, 24개 PCIe·REFCLK·USB 기준면 창, 418개 넷, BGA의 동박·마스크 각 381곳, 홀·슬롯 657개를 대조했다. ERC·DRC·회로도 대조·미연결은 각각 0건이다. [좌표·이격·CAM 검증](data/a3-debug-entry-review.json)

TPS2553을 사용한 당시 A3 8층판에서 1 mm 이상의 비정형 배선을 정리하고 제조 출력을 재검증했다. 해당 판의 ERC·DRC·회로도 대조·미연결은 각각 0건이다. [TPS2553 판본 KiCad·CAM·BOM/CPL·STEP](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip) · [당시 검증 원자료](data/a3-routed-review.json)

## USB-C 외부 전원 여유

조립품에서 사용할 상면 테스트패드 12개와 하면 커패시터 13쌍을 현행 RFQ의 동박·마스크 Gerber, 넷리스트 및 STEP과 대조했다. C96/C100/C101에서 USB 브리지 전원과 PHY·PLL을, C131/C139에서 U31 앞뒤를, C132/C133에서 벅 입력·출력을 측정한다. C135/C151로 USB 3.3 V가 MUX와 eFuse를 지나는 구간을 확인한다. [상·하면 프로브 지도](../review/assets/manufacturing/a3-usb-probe-map.svg) · [위치와 물리적 여유](data/a3-usb-probe-map.json) · [초도 계측 절차](manufacturing/a3-usb-first-article.md)

U12 OUT1이 1.5 A 광고에서 LOW인 것을 TI 진리표와 현행 넷리스트에서 대조했다. `USB_MAIN_3V3`의 전면·내층 동박을 넓혀 0.70 A의 U32.VOS–U33.6 강하를 95.35 → 88.51 mV로 줄였다. 75% 효율 가정에서 포트 전류는 커넥터 전압 4.75 V일 때 0.793 A이며, 4.40–4.50 V에서는 U32의 PWM 출력 정확도 조건과 돌입을 실물에서 확인한다. [수정 전후와 계측 항목](usb-c-hardware-design.md#전원-허용-조건과-전류) · [검증 기록](data/a3-usb-envelope-review.json)

## SERDES 1.1 V 전원의 내층 형상

In5.Cu `SERDES_1V1` 가변 폭 트랙 35개를 45° 계열 트랙 15개와 구리 포어 두 곳으로 교체했다. 상단 목은 0.125 → 0.220 mm다. 85°C에서 FB3.2–U1.U6의 계산상 동박 저항은 15.312 → 15.404 mΩ이며, SERDES의 64조건 최저 감시 여유는 3.994 mV다. [전후 확대](../review/a3-direct-monitor/a3-serdes-fins-comparison.png) · [검증 데이터](data/a3-serdes-fins-review.json)

## 보호 입력 전원의 내층 형상

In3.Cu 상단·남동쪽 가변 폭 트랙 57개를 45° 계열 트랙 29개와 실제 구리 포어 두 곳으로 교체했다. 최소 동박·홀 이격은 0.132/0.232 mm다. 0.70 A 입력 모델에서 감지점–U5 강하는 30.594 → 31.037 mV, 입력 하강 여유는 20.271 mV다. ERC·DRC·회로도 대조·미연결은 각각 0건이다. [전후 확대와 잔여 위치](a3-track-angle-review.md#현행-a3-보호-입력-전원) · [검증 데이터](data/a3-vin-capsule-review.json)

## FPGA 전면 접지 형상

U1 중앙 접지는 겹친 트랙 59개를 포어 3개와 트랙 4개로 교체했다. M14에 남쪽 기존 비아로 연결되는 귀환 경로를 추가했다. 전면 동박에서 볼별 최대 DC 전압강하는 서쪽 0.311 → 0.266 mV, 동쪽 0.657 → 0.273 mV다. ERC·DRC·회로도 대조·미연결은 각각 0건이고, 비정형 선분은 549 → 528개다. [수정 전후](../review/a3-direct-monitor/a3-ground-mid-comparison.png) · [전기·거버 검증](data/a3-ground-mid-review.json)

U1 F7·F8과 G6–G10의 겹친 트랙 32개를 구리 포어와 45° 계열 트랙 5개로 정리했다. 8층의 전체 검토에서 1 mm 미만 비정형 선분은 563 → 549개다. 검증한 제조 출력에서 F.Cu에만 변경이 있고 657개 드릴·슬롯과 381개 BGA 볼 위치를 대조했다. [전후 확대](../review/a3-direct-monitor/a3-ground-fanout-comparison.png) · [검증 기록](data/a3-ground-fanout-review.json)

## 회로도 가독성 재검토

저상형 편집 기준판과 60 Ω 초도 조립본의 회로도 11·14–17쪽을 다시 배치했다. 전류 모드, 감시 IC의 입력 핀과 분압값, 복귀 타이머, 오픈드레인 차단 경로, 부하측 감지점이 각 시트에서 읽힌다. 각 판본에서 수정 전후 313개 부품과 425개 핀·넷 연결을 대조했다. 274개 NC와 모든 핀 기능·전기 유형이 일치하며, 17쪽 중 수정한 5쪽에서만 렌더 차이가 확인됐다. 새로 내보낸 Gerber 15개와 PTH·NPTH를 Gerbonara에서 재해석해 도형, 레이어 속성 및 홀·슬롯 656개를 대조했다. 실장 BOM과 좌표는 각 273곳이 일치한다. [회로도 페이지별 확인](schematic-review.md#usb전원-감시-시트-읽는-순서) · [넷·CAM 대조 결과](data/a3-late-schematic-review.json) · [초도 견적과 검사 결과](../review/a3-60r-first-article-rfq.zip)

### 초기 회로 흐름 정리 내역

현행 17장 벡터 PDF를 다시 출력했다. Sheet 1에는 후반 시트의 회로 역할과 출력 신호를 적었다. Sheet 5에는 비드와 출력 커패시터의 연결 및 I/O 병렬 바이패스를, Sheet 10에는 USB 전원 허가에서 전류 제한·벅 출력까지를, Sheet 16에는 U22의 단계별 AND 게이트와 TP35–38을 도선으로 표시했다. 수정 전후 418개 넷의 핀 집합과 308개 부품 기록, BOM 301행이 일치한다. ERC·DRC·회로도–PCB 불일치·미연결은 각각 0건이다. 검토 ZIP에서 Gerber·Drill 17개와 BOM/CPL 해시를 대조했다. [현행 시트별 검토](../review/index.html#current-schematic) · [수정 전후](../review/a3-direct-monitor/a3-schematic-flow-comparison.png) · [검증 기록](data/a3-schematic-flow-review.json)

## 배선 각도 추가 검토

드릴 보정 시 0.250 mm 간격을 위반하던 일곱 쌍에서 비아를 한 개씩 옮겼다. Ø0.182 / Ø0.232 mm 공구 조건에서 최소 간격 0.26800 mm와 0건을 Excellon 및 KiCad 시험판으로 확인했다. PTH·IPC-D-356과 C133.1 충전 비아 좌표를 갱신했다. [수정 전후](../review/a3-direct-monitor/a3-hole-spacing-comparison.png) · [CAM·전원·배선 검증](data/a3-hole-spacing-review.json)

상단 In2 `RAW_2V5`에서 폭이 반복해서 바뀌던 중첩 선분 60개를 트랙 16개와 구리 포어 하나로 교체했다. 트랙 최소폭은 0.180 → 0.270 mm다. ERC·DRC·회로도 대조·미연결은 각각 0건이고, 독립 Gerber 재확인에서 In2.Cu의 동박 변경과 드릴 좌표의 일치를 확인했다. [수정 전후](../review/a3-direct-monitor/a3-raw-feed-comparison.png) · [전원 강하·넷리스트·CAM 원자료](data/a3-raw-feed-review.json)

서쪽 In3 `VIN_PROTECTED`의 폭 0.125–0.600 mm 선분 11개를 5개로 다시 그렸다. 비아 사이 좁은 통로는 0.180 mm 일정 폭의 수직·45°이고, 최소 동박·홀 이격은 0.147 / 0.247 mm다. 새 Gerber에서 In3.Cu 변경을 확인했으며 PTH/NPTH 및 IPC-D-356의 연결 좌표가 일치한다. 1 mm 미만 비정형 선분이 571개 남아 있다. [수정 전후](../review/a3-direct-monitor/a3-west-input-comparison.png) · [검증 원자료](data/a3-west-input-review.json)

접지, 두 FPGA 전원 분기, FT232H와 JTAG의 긴 비정형 선분 다섯 곳을 정리했다. JTAG_TDI 비아의 0.100 mm 이동은 PTH와 IPC-D-356에서 확인했다. PCIe·REFCLK·USB 2.0 기준면 비교 창 24곳과 0.70 A 입력 하강 여유 20.713 mV가 유지됐다. [수정 전후](../review/a3-direct-monitor/a3-five-spans-comparison.png) · [배선·전원·제조 출력 검증](data/a3-five-spans-review.json)

### 이전 PCIe 수신과 REFCLK 차동 배선

PCIe 수신과 REFCLK의 10개 구간을 0.125 mm 일정 폭으로 정리했다. 두 쌍의 P/N 평면 중심선 길이 차는 각각 0.001 mm 미만이며 1 mm 이상 비정형 선분은 12개에서 5개로 줄었다. 독립 CAM 대조에서 F.Cu·B.Cu의 트랙 변경 외에 제조 도형 차이는 없었다. [수정 전후](../review/a3-direct-monitor/a3-pair-approaches-comparison.png) · [잔여 위치](../review/a3-direct-monitor/a3-pair-approaches-remaining.png) · [차동쌍과 CAM 검증 기록](data/a3-pair-approaches-review.json)

### 이전 USB 전원과 FPGA 전원·접지 배선

USB 전원과 FPGA 전원·접지를 포함한 19개 구간을 정리했다. 1 mm 이상 비정형 선분은 31개에서 12개로 줄었고, 45.1° 초과 두 트랙 접합은 0곳이다. 0.70 A 입력 하강 여유는 20.713 mV다. [대표 구간 수정 전후](../review/a3-direct-monitor/a3-power-return-comparison.png) · [잔여 위치](../review/a3-direct-monitor/a3-power-return-remaining.png) · [검증 기록](data/a3-power-return-review.json)

### 이전 전원·접지·피드백 배선

전원·접지·피드백 등 25개 구간을 기존 선폭으로 정리했다. 1 mm 이상 비정형 선분은 55개에서 31개로 줄었고, 45.1° 초과 두 트랙 접합은 0곳이다. 세 벅 피드백의 기준면 투영 창 커버리지를 개선했으며, 0.70 A 입력 하강 여유는 20.617 mV다. [대표 구간 수정 전후](../review/a3-direct-monitor/a3-straight-runs-comparison.png) · [잔여 위치](../review/a3-direct-monitor/a3-straight-runs-remaining.png) · [검증 기록](data/a3-straight-runs-review.json)

### 이전 In3 JTAG 선택선

In3의 USB_JTAG_SELECT를 0.100 mm 일정 폭으로 다시 그리고 C114의 공급 비아를 0.064 mm 옮겼다. 수정 구간의 최소 동박 이격은 0.160 mm다. 두 트랙 사이의 45.1° 초과 접합은 0곳이며, 비정형 선분 636개는 잔여 지도에 표시했다. 이동한 홀을 PTH와 IPC-D-356에서 대조했다. [수정 전후](../review/a3-direct-monitor/a3-jtag-neck-comparison.png) · [잔여 위치](../review/a3-direct-monitor/a3-jtag-neck-remaining.png) · [검증 기록](data/a3-jtag-neck-review.json)

### 이전 REFCLK와 FPGA 클록 차동 쌍

REFCLK 계열의 굽힘 세 곳을 정리했다. 슬롯 쪽 REFCLK P/N은 각각 20.854 mm, FPGA 쪽 CLK_AC P/N은 각각 2.901 mm다. 수정한 차동 구간의 최소 동박 간격은 0.200 mm다. CLK_AC_N의 기준면 투영 창 커버리지는 88.7%에서 93.4%로 높아졌다. [수정 전후](../review/a3-direct-monitor/a3-refclk-finish-comparison.png) · [잔여 위치](../review/a3-direct-monitor/a3-refclk-finish-remaining.png) · [검증 기록](data/a3-refclk-finish-review.json)

### 이전 JTAG·SPI 제어선

JTAG의 TCK·TMS·선택선 및 SPI_CS_N을 0.100 mm 일정 폭으로 수정했다. 45.1° 초과 접합은 8곳에서 4곳으로 줄었으며 최소 동박·드릴 이격은 0.130/0.230 mm다. 독립 CAM 재확인에서 F.Cu·B.Cu·In2.Cu·In5.Cu와 드릴·슬롯 657개를 대조했다. [수정 전후](../review/a3-direct-monitor/a3-jtag-spi-comparison.png) · [잔여 위치](../review/a3-direct-monitor/a3-jtag-spi-remaining.png) · [검증 기록](data/a3-jtag-spi-review.json)

### 이전 VIN_PROTECTED 전원 경로

VIN_PROTECTED의 세 굽힘을 정리해 45.1° 초과 접합을 11곳에서 8곳으로 줄였다. 세 구간의 선분은 19개에서 9개로 줄었고 최소 동박 이격은 0.150 mm다. 85°C 동박 모델의 0.70 A 조건에서 감지점과 U5 전압차는 30.737 → 30.690 mV다. 독립 CAM 재확인에서 In3.Cu 동박 형상 변경과 657개 드릴·슬롯의 일치를 확인했다. [수정 전후](../review/a3-direct-monitor/a3-vin-corners-comparison.png) · [잔여 위치](../review/a3-direct-monitor/a3-vin-corners-remaining.png) · [검증 기록](data/a3-vin-corners-review.json)

### 이전 USB 전원 허가선과 인접 비아

USB_PWREN_N의 79.34° 굽힘을 없앴다. USB_FT3V3 비아 1개를 0.050 mm 옮겨 해당 신호선의 최소 동박 이격을 0.138 mm로 확보했다. 8층과 드릴·슬롯 657개를 유지했다. 이동한 홀 좌표는 PTH와 IPC-D-356에서 대조했다. 45.1° 초과 접합은 12곳에서 11곳으로 줄었다. [수정 전후](../review/a3-direct-monitor/a3-in4-pwren-comparison.png) · [잔여 위치](../review/a3-direct-monitor/a3-in4-pwren-remaining.png) · [검증 기록](data/a3-in4-pwren-review.json)

### 이전 FT 전원 허가선과 EEPROM 클록

In3.Cu의 FT_PWREN_N과 USB_EECLK를 0.100 mm 일정 폭으로 다시 그렸다. 선분은 총 16개에서 8개로, 45.1° 초과 접합은 13곳에서 12곳으로 줄었다. 새 Gerber·Drill의 형상을 비교해 In3.Cu 변경과 657개 홀·슬롯 일치를 확인했다. [수정 전후](../review/a3-direct-monitor/a3-compact-controls-comparison.png) · [잔여 위치](../review/a3-direct-monitor/a3-compact-controls-remaining.png) · [검증 기록](data/a3-compact-controls-review.json)

### 이전 상태 신호와 전원 분기

상태 신호와 전원 분기 6개 구간을 수정해 45.1° 초과 접합이 19곳에서 13곳으로 줄었다. [수정 전후](../review/a3-direct-monitor/a3-status-routes-comparison.png) · [잔여 위치](../review/a3-direct-monitor/a3-status-routes-remaining.png) · [검증 기록](data/a3-status-routes-review.json)

### 이전 직각 접합 세 곳 정리

CORE_1V1, RAW_2V5, USB_TDI_1V8의 직각 접합을 정리했다. 현행 두 트랙 접합 검사에서 직각은 0곳, 45.1° 초과 접합은 19곳이다. [수정 전후](../review/a3-direct-monitor/a3-three-corners-comparison.png) · [잔여 위치](../review/a3-direct-monitor/a3-three-corners-remaining.png) · [검증 기록](data/a3-three-corners-review.json)

### 이전 J1 접지와 전원 분기 정리

J1 접지 스트랩과 전원 분기 수정으로 직각 접합이 9곳에서 3곳으로 줄었다. 외곽과 Mini PCIe 접점 구역의 동박 형상을 대조했다. [수정 전후](../review/a3-direct-monitor/a3-miter-nine-comparison.png) · [잔여 위치](../review/a3-direct-monitor/a3-miter-nine-remaining.png) · [검증 기록](data/a3-miter-nine-review.json)

### 이전 C7 및 FPGA 전원 정리

C7 접지와 FPGA 1.8 V 경로를 기존 층과 일정 폭으로 다시 그렸다. 비정형 선분은 679개, 45.1° 초과 접합은 29곳이다. 제조 출력에서 F.Cu와 In3.Cu의 동박 형상을 비교했다. [수정 전후](../review/a3-direct-monitor/a3-longest-power-comparison.png) · [잔여 위치](../review/a3-direct-monitor/a3-longest-power-remaining.png) · [검증 기록](data/a3-longest-power-review.json)

### 이전 DONE·USB_MAIN_EN 정리

In5.Cu의 DONE 및 USB_MAIN_EN을 0.100 mm 일정 폭으로 다시 그렸다. 비정형 선분은 682개, 45.1° 초과 접합은 29곳이다. 독립 CAM 비교에서 In5.Cu의 두 경로만 달라졌다. [수정 전후](../review/a3-direct-monitor/a3-fixed-corridors-comparison.png) · [잔여 위치](../review/a3-direct-monitor/a3-fixed-corridors-remaining.png)

### 이전 8개 구간 정리

FT232H 전원, 1.8 V 공급, PG 버퍼와 USB 제어 등 8개 구간을 기존 접점 사이에서 수평·수직·45°로 다시 그렸다. 비정형 직선은 **692 → 684개**, 45.1° 초과 굽힘은 **32 → 29곳**이다. 수정 동박과 다른 넷의 최소 이격은 **0.145 mm**, 드릴까지는 **0.250 mm**다. 독립 파서에서 새 Gerber·Drill 17개를 대조했다. 형상 변화는 F.Cu, In2, In3, In4, B.Cu 동박에서 확인됐다. [수정 전후](../review/a3-direct-monitor/a3-angle-priority-comparison.png) · [잔여 위치](../review/a3-direct-monitor/a3-angle-priority-remaining.png) · [검증 기록](data/a3-angle-priority-review.json)

B.Cu의 U32 USB 전원 스위칭 배선과 VOS를 짧게 다시 그렸다. SW 트랙은 4.625 → 3.999 mm, VOS는 7.017 → 6.609 mm다. 패드 출구를 벗어난 뒤 VOS에서 SW 동박까지의 최소 이격은 0.314 → 0.354 mm다. [환경 기하 검토](emi-noise-layout.md#현행-u32-스위칭-노드와-vos-배선) · [U32 배선 전후](../review/a3-direct-monitor/a3-u32-switch-sense-comparison.png)

R114를 58.3 kΩ으로 바꾼 뒤 면저항 모델의 하강 여유는 **+20.57 mV**, X61 조건의 부하 재기동 여유는 **+5.52 mV**다. F.Cu에서 U3·U4·U5 입력의 비정형 직선 여섯 개를 제거했다. [전원 계산과 CAM 대조](data/a3-buck-input-review.json) · [벅 입력 배선 전후](../review/a3-direct-monitor/a3-buck-input-comparison.png)

## 후반 회로도 가독성

Sheet 10–13에서는 외부 USB-C 전원 허가, 전류 제한, 벅 출력과 슬롯 우선 전원 선택을 단계 순서로 배치했다. Sheet 11에서 R44와 R45를 가로로 배치해 D+/D−와 VBUS 회로를 구분했다. Sheet 12는 FT232H의 USB·클럭 입력, MPSSE·EEPROM 신호와 전원 핀을 기능별로 정리했다. Sheet 13은 U15에서 U16까지 TCK·TMS·TDI 및 TDO 복귀 경로를 이어 그렸다. R56–R58은 해당 USB 채널에, R59는 FPGA TDO 쪽에 표시했다. J2는 기본 입력이고 외부 프로그래머의 기준 전압은 1.8 V다. [Sheet 10–13 벡터 PDF](../review/a3-direct-monitor/A3-USB-sheets-10-13.pdf) · [수정 전후](../review/a3-direct-monitor/a3-usb-schematic-comparison.png) · [검증 파일 해시](data/a3-usb-schematic-layout-review.json)

Sheet 14–17의 제목, 넷 라벨 방향과 본문 글자 크기를 통일했다. U20의 감지 입력을 왼쪽, 출력과 타이머를 오른쪽에 배치했다. U22의 입력 쌍과 해당 출력은 같은 높이에서 읽히며, 네 감시 출력과 TP35–TP38 사이를 선으로 연결했다. U43의 REF·PG 묶음과 CT2의 C147/C166 병렬은 실제 연결선과 접속점으로 표현했다. Sheet 17에서 일곱 넷타이의 픽업 핀과 각각의 분압기 입력을 확인할 수 있다. CORE의 같은 넷 분기는 C71.1, 전용 비아 위치와 R102.1을 표시했다. KiCad XML에서 기존 418개 넷과 308개 부품 기록을 전수 대조했으며 ERC, DRC, 미연결, 회로도 대조는 각 0건이다. [4장 벡터 PDF](../review/a3-direct-monitor/A3-power-sheets-14-17.pdf) · [수정 전후](../review/a3-direct-monitor/a3-power-schematic-comparison.png) · [검증 파일 해시](data/a3-power-schematic-layout-review.json)

## TPS2553 기준판의 항목별 판정 이력

[확대 도면과 양면 3D 검토 화면](../review/index.html#current-a3) · [현행 넷리스트와 CAM 검증](data/a3-routed-review.json) · [PCBWay 견적용 CAM](../review/a3-routed-cam-rfq.zip)

| 요청 | 수정·판정 | 검증 |
|---|---|---|
| P0-1 JTAG | Sheet 3에서 J2와 U1의 라벨 분리를 다시 확인하고 U16 경유를 주석에 명시했다. FPGA TDO 쪽에는 R59가 직렬이다. | J2.3/4/5/6 → U16.16/3/9/12, 격리 입력 U16.13까지 넷리스트 대조. [구성 시트 3](schematics/history/x61-accelerator-A3-TPS2553.pdf#page=3) · [JTAG MUX 시트 13](schematics/history/x61-accelerator-A3-TPS2553.pdf#page=13) |
| P0-2 USB D− | Sheet 11에서 R45 주위의 VBUS 중복 라벨이 제거된 상태를 확인했다. VBUS 전원 라벨은 C90의 전원 쪽에 있다. | R45.1–J3.A7/B7는 `USB_DM_PORT`, R45.2–U11.6은 `USB_DM`. 양쪽 모두 VBUS 핀과 분리. |
| P0-3 USB 1.5 A | U12.7 OUT1을 유지했다. 1.5 A에서 OUT1/OUT2는 **L/H**, 3.0 A에서 **L/L**, 기본 전류에서 **H/L**, 분리 상태에서 **H/H**다. | Sheet 11에 기본 전류에서도 OUT2가 LOW임을 명시했다. U30.1은 U12.7 OUT1, U30.6은 USB_PWREN_N, U30.3은 USB_AUX3V3에 연결된다. 두 LOW 조건은 OUT1과 USB_PWREN_N에 적용된다. 기본 전류와 USB suspend에서는 주 전원 허가가 꺼지는 설계다. [TUSB320LAI 표 3](https://www.ti.com/lit/ds/symlink/tusb320lai.pdf#page=12) · [SN74LVC1G98 표 7-1](https://www.ti.com/lit/ds/symlink/sn74lvc1g98.pdf#page=10) |
| P0-4 CAM | 최신 PCB에서 Gerber 15개와 PTH/NPTH 두 파일을 다시 출력했다. | 독립 파서에서 8층, U1 381개 구리 플래시와 마스크, 전면 X2 패드 플래시 654개, 홀·슬롯 651개를 대조했다. 동박 Ø0.40 mm와 마스크 개구 Ø0.55 mm가 공통 좌표에 맞는다. Gerbonara는 드릴의 G90 위치 두 곳과 RoundRect 아퍼처 매크로 인수에 경고를 냈다. 홀·슬롯 좌표와 U1 개구는 일치했다. [동일 좌표의 전면 오버레이](../review/a3-direct-monitor/a3-routed-cam-registration.png) · [CAM과 검사 원본](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip) |
| P0-5 내층 | In3 `VIN_PROTECTED` 두 구간의 가변 폭을 0.80 mm로 정리하고 `USB_AUX3V3`를 0.20 mm로 다시 그렸다. 이전 `SLOT_3V3`·`CORE_1V1`·`SERDES_1V1` 동박 수정과 함께 추적한다. | 다른 넷 동박 0.15050 mm, 홀 0.25237 mm 이상. KiCad 이격·최소폭·슬리버 위반 0건. 이번 수정의 Gerber/Drill 17개 중 In3.Cu에서만 형상 차이를 확인했다. [전후 동박 확대](../review/a3-direct-monitor/a3-feed-corridor-comparison.png) · [측정·넷 연결](data/a3-feed-corridor-review.json) |
| P1-6 U42 | 60°C 차단 / 50°C 명목 복귀를 유지했다. 현행 센서 차단 범위는 58–62°C다. 85°C 설정의 늦은 차단점 87°C가 U1의 85°C 접합 한계를 넘는다. | U1·U42 반대면 정렬과 U20 CT2 경로를 CAD·넷리스트에서 확인했다. 덮개를 닫은 X61에서 U42 국부 온도, U1 접합 온도 추정, 차단·복귀 파형을 측정해야 한다. [설정별 여유와 검증 방법](thermal-environment-design.md) · [온도·전원 측정점](../review/a3-direct-monitor/a3-thermal-probe-map.svg) |
| P1-7 U2/R13 | U2 활성 HIGH `TPS2553DBVR`와 R13 `RC0402FR-0730K1L`을 회로도와 BOM에서 확인했다. | 30.1 kΩ에서 한계 **0.786–0.945 A**. X61 3개 주전원 접점의 최종 동박 모델에서는 부하 **0.450 A**, 면저항 모델의 부하 복귀 여유 **+5.480 mV**다. 슬롯 용량과 돌입 파형은 실물 확인 전이므로 30.1 kΩ를 유지한다. [최종 계산](card-input-operating-envelope.md#배선-완료판의-입력-여유) · [TI 식](https://www.ti.com/lit/ds/symlink/tps2553.pdf#page=16) |
| P1-8 Cff·CT·FAULT | C6/C10 1.2 nF, C15 3.3 nF의 주문품번을 KiCad에서 확인했다. C152는 Rev. N의 시험점인 **130 pF C0G ±1%**를 채택했다. | C152 시험점 지연 0.75/1.25/1.75 ms. `R15.1=SELECTED_3V3`, `R15.2=U2.4=TP6.1` 확인. Cff 로드 스텝·시동 파형 계측은 남아 있다. [TI TPS3808 Rev. N](https://www.ti.com/lit/ds/symlink/tps3808.pdf#page=7) |
| P1-9 REFCLK·FT232H | R1/R2 DNP, C3/C4 후단 U1.Y11/Y12를 확인했다. Sheet 12에 비드 후단 100 nF, 4.7 µF N.F. 및 USB 고속 열거 시 전원 계측을 명시했다. | 내부 REFCLK 종단·DC 바이어스 및 수신 파형을 브링업에서 확인한다. FTDI의 5 V 버스 전원 예에서 두 4.7 µF가 N.F.로 표시된 도면을 확인했다. [FTDI Figure 6.1](https://ftdichip.com/wp-content/uploads/2024/09/DS_FT232H.pdf#page=45) |
| P1-10 기구·실크 | R133을 이동해 왼쪽 체결홀의 Ø5.80 mm 기준 방사 여유를 0.046→0.143 mm, R22의 끝단 이격을 5.395→5.455 mm로 확보했다. Full-Mini 전면 3.20 mm, 키 4.20 mm, 하면 5.10 mm 구역의 부품 간섭은 0건이다. | 최신 STEP에서 5.60 mm 가정의 최인접 몸체는 R120이며 여유는 0.100 mm다. 하면 U2 하나의 도면 최대 높이 1.45 mm가 1.35 mm 한도를 초과한다. J3는 라미네이트 하면에서 0.3512 mm 돌출된다. [기준판 측정과 저상형 판정](a3-x61-fit.md) 양쪽 5.80 mm 사각 체결 구역에서 실장 외곽과 8층 동박의 침범은 0건이다. VBUS 표기 부근 TP12는 노출 측정점이고 D5(2핀)와 U30(6핀)은 실장한다. D1/D2(PG)/D3도 실장하며 R1/R2는 DNP다. 조립 견적용 CPL은 J1·J2 동박 구조를 제외한 269개다. [조립 견적 자료](../review/a3-routed-assembly-quote.zip) [여유 전후 확대](../review/a3-direct-monitor/mechanical-clearance.png) · [전면 3D](../review/a3-direct-monitor/a3-routed-assembly-top.png) · [하면 3D](../review/a3-direct-monitor/a3-routed-assembly-bottom.png) |
| P2 Sheet 4·7–8 | U1 381개 볼을 Lattice 기종 핀표와 이전표 2종, 최신 XML 넷리스트, KiCad 실장 랜드까지 전수 대조했다. 모든 VCCIO 뱅크를 1.8 V에 연결했고 전원·접지 136개 볼이 공급원 또는 기준 접지까지 이어진다. 222개 의도적 미연결 랜드에는 동박 연결이 없다. | [FPGA 볼 지도와 공급원 확인](a3-fpga-ball-review.md) · [전원 시트 4](schematics/history/x61-accelerator-A3-TPS2553.pdf#page=4) · [미사용 핀 시트 7](schematics/history/x61-accelerator-A3-TPS2553.pdf#page=7) · [미사용 핀 시트 8](schematics/history/x61-accelerator-A3-TPS2553.pdf#page=8) · [볼별 검증 JSON](data/a3-fpga-balls.json) |
| P2 Sheet 14–15 | U20의 0.400 V 및 U43의 0.500 V 문턱과 7개 Kelvin 넷타이와 CORE 전용 감지선을 확인했다. 과전압 한계는 각 레귤레이터의 출력 예산에 반영돼 있으며 독립 OV 비교기는 없다. | 현행 A3와 B1의 넷리스트로 전원·구성·리셋 경로를 대조했다. 아날로그 지연 소계 **90.788 ms**, TI 식 고정항에 대한 민감도 **92.288 ms**다. 실물 파형으로 SPI 플래시와 호스트별 Detect 시한을 확인한다. [감시 시트 14](schematics/history/x61-accelerator-A3-TPS2553.pdf#page=14) · [감시 시트 15](schematics/history/x61-accelerator-A3-TPS2553.pdf#page=15) · [지연 및 넷리스트 증빙](power-startup-timing.md) · [계측·판정 입력](a3-b1-bring-up.md#시간-기록과-판정) |

8층 NTC 시험 PCB의 후속 배선은 센서 바이어스와 필터·바이패스·문턱 저항의 접지를 연결했다. 형상 DRC와 회로도 대조는 0건이며 미연결은 22 → 16건이다. [고정 폭 배선과 독립 CAM 검증](power-startup-timing.md#ntc-시험-pcb의-센서기준-저항-배선)

오픈드레인 비교기 한 개를 쓰는 후속 8층 시험은 모든 부품 배치와 U44 출력·접지 일부 배선을 완료했다. ERC·형상 DRC·회로도 대조는 각각 0건이고 미연결 22건이 있다. [시험 회로와 배치·넷별 검증](power-startup-timing.md#오픈드레인-비교기-한-개를-쓰는-ntc-배치배선-시험)

P1-6과 P2의 후속 NTC 시험 회로는 ERC 0건이다. FPGA 하면에서 기존 센서와 0.56 mm 거리의 TH1 배치를 검증했다. 입력 검증 지연을 줄인 외부 소계는 33.177 ms이고, 온도 모델의 차단은 57.30–62.96°C다. 비교기·게이트가 사용할 실장 공간과 실제 brownout 검증이 남아 있다. [NTC 시험 회로·BOM·넷리스트·국부 DRC](power-startup-timing.md#ntc-센서의-과열단선단락-검출-시험)

P1-6과 P2 기동 여유를 함께 개선하는 LM57 시험 회로의 외부 지연 추정치는 **33.177 ms**, 회로도 ERC는 **0건**이다. 기존 센서에서 1.41 mm 떨어진 후보는 C47·C70을 유지할 수 있었으나 C37의 새 랜드가 1.1 V 및 INPUT_OK 비아와 직접 겹쳤고 C38·C151의 국부 공간과 설정 저항 경로의 이격도 확보하지 못했다. 이 배치의 DRC 57건과 미연결 5건을 기록하고 현행판은 TMP302를 유지했다. [회로·계산·배치 근거](power-startup-timing.md#lm57-열-차단-및-입력-지연-시험-회로)

### 추가 선폭 수정과 CAM 대조

이전 판본에서 잔여 병목을 찾았다. 위치를 옮기지 않고 1.00 mm를 적용한 시도에서는 PERST_N 비아와 단락됐고 HOST_RX_N 비아의 동박 이격이 0.050 mm까지 줄었다. 구간을 옆으로 옮겨 1.00 mm 폭을 확보했다. 변경된 SLOT_3V3의 9개 패드와 CORE_1V1의 51개 패드, 보호 입력과 FPGA의 고속 기준면 검사 구간 24개를 대조했다. 다른 전원 인출부의 폭은 주변 패드·드릴·기준면 이격으로 제한된다. 예를 들어 In3 VIN_PROTECTED의 0.125 mm 구간을 0.150 mm로 넓히면 인접 CORE 동박면과 0.138 mm로 줄어 해당 동박면의 0.150 mm 이격에 못 미친다. [좌표·선폭·검사 JSON](data/a3-p0-p2-reverification.json) · [동일 배율의 수정 전후](../review/a3-direct-monitor/a3-power-width-recheck.png)

64개 수동소자 과도 모델을 다시 계산했다. CORE의 최악 저전압 감시 여유는 3.508 mV, TX는 0.593 mV다. TX에서 상한까지 남는 가장 작은 전압 여유는 0.699 mV다. 레귤레이터와 부하, 감시기 및 온도 응답의 실측이 필요하다. [과도 모델](data/a3-routed-pdn-transient.json)

### C70–C47 코어 전원 분기 · 이전 판본

하면 B.Cu의 C70.1–C47.1 코어 분기에 남아 있던 0.18·0.30·0.60 mm의 9개 트랙을 0.50 mm 일정 폭의 5개 트랙으로 다시 그렸다. C70.2 GND 랜드까지 0.140 mm, 다른 넷의 드릴까지 0.357 mm를 확보했다. 해당 트랙만의 저항 추정은 85°C와 35 µm 동박에서 4.818→3.202 mΩ이다. 기존 패드와 비아를 유지했고, 전원 넷의 51개 패드 연결을 모두 확인했다. 64개 수동소자 모델의 최악 코어 저전압 여유가 3.482→3.542 mV로 바뀌었고, 최악 TX 감시 여유는 0.597 mV다. 실측값에는 해당하지 않는다. [배선 확대](../review/a3-direct-monitor/core-bottom-width.png) · [좌표·이격·과도응답](data/a3-core-bottom-width.json)

독립 Gerber 파서에서 하면 동박의 트랙 9개 삭제·5개 추가만 검출됐다. 나머지 Gerber와 PTH·NPTH 드릴의 형상은 일치했다. 381개 BGA 랜드와 마스크, 드릴·슬롯 657개, 고속 기준면 검토 구간 24개, 넷 418개, BOM 301행과 CPL 271행을 대조했다.

### 실물 확인이 필요한 항목

- **열 보호.** 센서 85°C 명목 설정에서는 센서 자체 오차만 적용해도 차단점이 87°C에 이를 수 있다. U1의 접합 상한은 85°C이다. X61 장착 상태에서 연속 부하의 접합 온도 추정, U42 국부 온도, 차단까지의 과도 상승을 함께 재기 전에는 60/50°C를 적용한다. [열 측정 조건](thermal-environment-design.md)
- **입력 전류와 Cff.** R13 = 20 kΩ이면 제한은 1.190–1.388 A, 16.9 kΩ이면 1.413–1.626 A다. 슬롯의 3.3 V 공급과 케이블을 뺀 상태의 전원 투입에서 돌입 및 U2 제한을 계측한다. C6/C10/C15는 데이터시트 식에 근거한 초기 실장값이다. 각 레일의 부하 인가·해제와 전원 상승에서 오버슈트·링잉을 확인하고, 같은 패드에서 용량 변경 및 DNP 결과를 비교할 수 있다. [입력 돌입과 테스트 포인트](card-input-operating-envelope.md#배선-완료판의-입력-여유) · [TI TPS62825A](https://www.ti.com/lit/ds/symlink/tps62825a.pdf)
- **장착.** X61 WWAN 추정 슬롯의 FRU, 실장 옵션, 스탠드오프 높이, 소켓 몸체, 나사 머리와 와셔를 확인한다. 현행 STEP의 J3 쉘 돌출 0.3512 mm와 하면 5.60 mm 삽입 여유 가정이 실물 검사 대상이다. USB-C 시험은 카드를 X61에서 분리해 수행한다. [X61 슬롯 근거](host-validation.md) · [장착 및 브링업 계측](a3-b1-bring-up.md)

### TPS2553 기준판 Sheet 14–15의 저전압 설정과 PCB 연결

명목 문턱은 `Vref × (1 + R상단/R하단)`이다. CORE는 C71.1 분기 비아에서 직접 감지하고 나머지 레일은 넷타이로 분리한 부하 감지점을 사용한다.

| Kelvin | 레일 | 비교기 입력 | R상단 / R하단 | 명목 문턱 | PCB |
|---|---|---|---|---:|---|
| NT1 | IO 1.8 V | U20.10 | 33.6 kΩ / 10 kΩ | 1.744 V | 연결 |
| C71.1 분기 | CORE 1.1 V | U43.14 | 1.13 kΩ / 1 kΩ | 1.065 V | 연결 |
| NT3 | SERDES 1.1 V | U43.15 | 2.40 kΩ / 2.15 kΩ | 1.058 V | 연결 |
| NT4 | AUX 2.5 V | U20.7 | 10 kΩ / 1.98 kΩ | 2.420 V | 연결 |
| NT5 | RX 1.1 V | U43.16 | 1 kΩ + 118 Ω / 1 kΩ | 1.059 V | 연결 |
| NT6 | TX 1.1 V | U43.13 | 2.40 kΩ / 2.15 kΩ | 1.058 V | 연결 |
| NT7 | SERDES AUX 2.5 V | U20.8 | 10 kΩ / 1.98 kΩ | 2.420 V | 연결 |
| NT8 | 보호 입력 | U20.9 | 58.3 kΩ / 10 kΩ | 2.732 V | 연결 |

감지선은 부하측 양전원에 연결되며 감시 기준은 보드 접지다. 계산에는 감지점과 감시기 사이의 접지 전위차, 비교기·저항 공차와 과도 전압을 반영한다. Mini Card의 전원 유효→PERST# **1 ms**, REFCLK 안정→PERST# **100 µs**, CEM 전원 유효→PERST# **100 ms**는 서로 다른 구간이다. Gen1/Gen2 LTSSM Detect는 Fundamental Reset 종료부터 **20 ms**를 적용한다. 90.788 ms는 아날로그 지연 소계다. A3의 `PROGRAM_N`과 커넥터의 `PERST#`는 별도 경로이며, X61과 B1의 시간 조건은 각 호스트에서 실측한다. [PCIe Detect 조건](https://pcisig.com/PCI%20Express/ECN/Base/RelaxedDetectTiming) · [Mini Card 표 3-2](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=44) · [지연 모델과 수신단 기준](power-startup-timing.md)

초기 SERDES AUX 시험판은 3곳이 미연결이었다. 이 경로는 In4 IO 전원 구리를 29.166 mm² 줄이고 `DONE` 및 `USB_EEDO`와 가까이 지났다. 최신 통합판에서는 양쪽 접속부의 충돌을 해결했고, 같은 구간의 전원면 손실을 다시 계산했다. [시험 배선과 남은 검증](card-direct-monitor.md#serdes-aux-25-v-연결-시험) · [시험용 KiCad·CAM·BOM/CPL·STEP](../review/a3-direct-monitor/A3-SERDES-AUX-routing-trial-REVIEW-ONLY.zip)

왼쪽 홀의 5.80 mm 사각 체결 검토 영역에서 R133의 조립 외곽이 걸치던 0.040 mm²를 제거했다. 사각형과의 명목 간격은 0.060 mm다. R22와 R120의 조립 외곽은 접점 끝에서 각각 5.455 mm, U22는 5.580 mm에 있다. Full-Mini 하면 5.10 mm에 대한 최소 여유는 0.355 mm다. 실제 X61 나사·와셔와 소켓의 공차는 별도로 확인해야 한다. PCB에서 R22/R133의 하면 랜드 네 곳을 옮겼으며 각각 0.125 mm 또는 0.100 mm의 일정 폭으로 접속했다. 비교 결과 동박·마스크·페이스트·실크 네 개의 하면 Gerber에서만 도형이 달라졌다. 독립 파서로 이 네 랜드와 PTH/NPTH의 홀·슬롯 649개, In1/In6 기준면과 PCIe·REFCLK·USB의 24개 리턴 경로를 대조했다. [치수·CAM·BOM/CPL 검증](data/a3-mechanical-clearance.json)

후속 8층 시험판에서 **보호 입력과 CORE 1.1 V를 연결**했다. 시험판의 ERC·형상 DRC·회로도 대조는 0건이며 SERDES 1.1 V와 SERDES AUX 2.5 V가 미연결이다. 서로 다른 두 감지점의 열간 강하와 검출 문턱을 계산했고, 동일 PCB에서 제조 출력을 새로 생성했다. 이 판본은 통합판의 직전 상태이며 두 전압 감지점의 배선 비교에 보관한다. [후속판 전원 감시 검증](card-direct-monitor.md#보호-입력과-core를-연결한-8층-시험판)

직전 통합판에서는 SERDES AUX를 연결했다. In4 IO 1.8 V의 29.166 mm² 감소에 따른 저항 모델 변화는 NT1–FPGA 볼 최악점에서 1.250 → 1.338 mV다. 감지선 길이 54.806 mm와 `HOST_TX_N`의 기준면 변화는 계측 항목에 포함했다. [통합판 상세](card-direct-monitor.md#보호-입력coreserdes-aux-통합판) · [원자료](data/a3-vin-core-serdes-aux.json) 마지막 SERDES 1.1 V 배선은 In1 18.380 mm와 하면 접속으로 완료했다. [현재 배선과 귀환 경로](card-direct-monitor.md#a3-8층-배선-완료판)

## 8층 기준판과 수정 이력

아래 기록의 기준판은 트랙 5,789개, 비아 647개이며 해당 판본의 ERC, DRC, 미연결 및 회로도–PCB 불일치는 각 0건이다. [기준판 통합 검토](../review/routing.html#a3-review) · [기준판 Gerber·PTH/NPTH·IPC-D-356](archive/a3-baseline/a3-cam-rfq.zip) · [기준판 BOM·CPL](archive/a3-baseline/a3-assembly-review.zip)

| 요청 | 8층 기준판의 판정과 증빙 |
|---|---|
| P0-1 JTAG | 4개 J2 넷과 4개 FPGA 넷을 별개로 검사했다. TDO에는 R59가 직렬이며 U16의 active-low EN에 격리 신호가 들어간다. Sheet 3에 U16 경유를 명시했다. |
| P0-2 D− | R45 양쪽이 VBUS와 분리됐다. 기존에 옮긴 VBUS 전원 라벨 위치와 USB 전원 넷을 재확인했다. |
| P0-3 USB 1.5 A | U12.7 OUT1 유지. TI Table 3에서 1.5 A는 **L/H**, 3 A는 **L/L**이다. 기본 전류 또는 미접속은 OUT1이 H다. U30에는 브리지의 PWREN_N도 들어간다. |
| P0-4 CAM | 이전 작업본은 다른 Gerber 15개와 657개의 드릴·슬롯을 포함했다. 기준판을 다시 출력해 U1 동박·마스크 각 381개, 전면 X2 패드 위치 647개, 드릴·슬롯 653개를 독립 파서로 대조했다. |
| P0-5 내층 배선 | `In2.Cu`의 `USB_MAIN_3V3` 3구간을 0.30 mm 균일 폭으로 재작성했다. 선분은 **54→18개**, 각 구간의 인접 동박 최소 간격은 **0.1350 / 0.1485 / 0.1310 mm**다. In2를 수정했을 때 Gerber/Drill 17개 가운데 형상이 바뀐 파일은 In2 한 장이었다. 기준판 재출력의 17개 형상을 해당 수정판과 대조했다. [전후 확대](../review/assets/artwork/card/coordinate-overlays/usb-inner-cleanup.png) |
| P1-6 열 | 60/50°C 명목을 유지했다. 85°C 센서 상한과 FPGA 접합 한계가 겹쳐 X61 장착 계측 전에는 상향 근거가 부족하다. |
| P1-7 전류 | TPS2553DBVR, R13 30.1 kΩ을 유지하고 R13 주문 품번을 BOM에 지정했다. 부품과 저항 공차를 포함한 계산은 **0.786–0.945 A**다. |
| P1-8 Cff·CT·FAULT | C6/C10의 주문 품번을 지정했다. C152는 130 pF C0G 1%를 유지한다. 보증 시험점으로 사용할 수 있고 최솟값 128.7 pF는 TI의 명목 100 pF 기준 위다. R15의 SELECTED_3V3 풀업은 TP6·U2.4까지 대조했다. 필터 커패시터 교체로 모델의 부하 인가 여유가 개선됐지만 해제 시 상한 초과가 남았다. U3 전압과 감시기를 바꾸는 후속 회로도는 ERC 0건이며, 용량·배치·실물 측정이 남아 제작 채택은 보류했다. [과도응답](card-pdn-transient.md) · [필터 후보](card-serdes-filter-qualification.md) · [8층 120 Ω 시험판과 TX 바이패스](card-serdes-compact-filter.md) · [감시 회로 후보](card-core-monitor-candidate.md) · [8층 배치·켈빈 배선 시험](card-core-monitor-placement.md) |
| P1-9 REFCLK·FT232H | R1/R2는 기본 DNP이며 둘 다 AC 커플링 앞이다. 뒤쪽에는 수신기 내부 DC 바이어스와 100 Ω 종단의 설정 및 파형 확인이 필요하다. FTDI의 5 V 버스 전원 회로도에 따라 VPHY/VPLL에 100 nF를 각각 실장한다. |
| P1-10 기구·실크 | Full-Mini 맞물림 구역과 체결 영역은 아래 수치를 참조한다. U1/J3가 누락되던 3D 경로를 수정해 STEP·렌더를 새로 생성했다. VBUS 옆 U30과 D5 및 D1–D3는 실장 대상이며 R1/R2는 DNP다. [기준판 조립 사시도](../review/assets/3d/card-oblique.png) |
| P2 전원·NC·감시 | 원래 4·7·8·14·15번 시트를 벡터 PDF와 240 dpi PNG로 내보냈다. 381볼 매핑, 8개 Kelvin 입력과 저전압 문턱을 대조했다. 아날로그 지연 소계는 86.309 ms이며 X61 cold boot의 시간 검증은 열려 있다. [5장 확대 PDF](schematics/history/x61-accelerator-A3-baseline-power-and-io.pdf) |

이 8층 기준판의 ERC 오류·경고와 DRC 오류·경고·미연결·회로도 불일치는 각각 0건이다. 새 Gerber 15개와 PTH/NPTH Drill을 독립 파서로 읽어 동박 8층과 드릴·슬롯 653개를 대조했다. [기준판 치수·넷 노드·볼별 결과](data/a3-review-findings.json)

기준판 검사 원본은 [KiCad ERC JSON](../review/fabrication/card-review-erc.json), [KiCad DRC JSON](../review/fabrication/card/REVIEW_ONLY_drc.json), [KiCad XML 넷리스트](../review/fabrication/card-review-netlist.xml)에서 확인할 수 있다. [검토 BOM](../hardware/x61_accel/bom-a2.csv)과 [SMT 실장 좌표](../review/fabrication/card-review-cpl.csv)는 269개 SMT 실장 대상을 대조한 자료다. 이 검토 단계에서는 422개 넷, 번호 있는 패드 1,277개, 지정 품번 62개를 대조했다.

## 배선 중간판 재검증 이력

8층 후속판에서 U20 보호 입력 지연을 배선했다. CORE·SERDES·TX의 분압기를 각각 두 저항으로 구성했다. ERC, 회로도–PCB 불일치, DRC 형상 오류·경고는 각 0건이며 배선 미연결은 4건이다. 새 2.40/2.15 kΩ 분압기와 85°C 동박을 적용한 계산에서 TX의 느린 저전압 검출 여유는 +0.673 mV, 기존 부하 스텝과 조합한 복귀 여유는 +0.727 mV다. 실제 직렬·병렬 연결에 따른 아날로그 지연의 모델 합계는 90.788 ms다. 현재 거버와 BOM은 검토용이다. [독립 감시 설계·문턱·기동 검증](card-direct-monitor.md) · [후속판 5장 벡터 PDF](../review/a3-direct-monitor/A3-direct-monitor-sheets.pdf)

같은 후속판의 넷리스트에서 J2–U16–FPGA 네 신호와 R59, USB D−/VBUS 분리, U12 OUT1·USB_PWREN_N의 U30 연결, R15의 SELECTED_3V3 풀업을 다시 확인했다. 후속판에는 419개 넷이 있고 FPGA 핀 노드 381개는 출발판과 일치한다. [후속판 핀별 검사 JSON](data/card-direct-monitor.json) · [KiCad 검토 패키지](../review/a3-direct-monitor/A3-direct-monitor-REVIEW-ONLY.zip)

후속판의 NT8을 C11 입력 접점을 중심으로 회전했다. `KELVIN_VIN_PROTECTED`와 `SW_U3` 사이의 전면 동박 이격은 **0.197 → 0.509 mm**다. PCIe·REFCLK·USB의 24개 넷·층 조합에서 접점 진입부와 비아 주위를 제외한 인접 접지면 중심선 공백은 모두 0 mm다. [전후 동박 확대](../review/a3-direct-monitor/input-kelvin-clearance.png) · [접지면 검사와 계측 범위](card-direct-monitor.md#입력-감지선과-고속-리턴-경로)

후속판 `VIN_PROTECTED`의 In5 구간을 일정한 0.50 mm로 다시 그렸다. 기존 0.35 mm 목을 없애고 인접 동박과 드릴 이격 0.140/0.240 mm를 유지했다. 85°C 저항 모델의 U2.6–C11.1 강하는 20.307 → 20.139 mV다. [In5 전원선 확대](../review/a3-direct-monitor/input-feed-width.png) · [좌표와 전원 계산](card-direct-monitor.md#in5-보호-입력-전원선)

In3에서는 동일 전원 비아 양쪽의 0.30–1.00 mm 일곱 구간을 0.45 mm 네 구간으로 정리했다. 가장 가까운 접지 비아까지 동박 0.159 mm와 드릴 0.258 mm가 확보됐으며 85°C 입력 전압 계산값은 20.139 mV 강하다. 새 Gerber 15개와 Drill 두 개의 독립 비교에서 바뀐 형상은 In3 한 장에 있다. [In3 전원 비아 확대](../review/a3-direct-monitor/in3-input-feed.png) · [도형과 CAM 대조](data/card-direct-monitor.json)

후속판의 RX 1.1 V 감지 입력에서 중복되던 0.480 mm 구간을 없애고, U43.14·R164.2·R109.1을 0.125 mm의 단일 분기로 연결했다. 독립 거버 검사에서 하면의 RX 감지선은 10→9개이며 모두 0.125 mm다. 두 드릴 파일의 홀·슬롯과 외곽·솔더마스크·실크 형상을 이전판과 대조했다. [분기 전후 확대](../review/a3-direct-monitor/rx-sense-junction.png) · [배선과 제조 출력 검사](data/card-direct-monitor.json)

Sheet 1의 배선 상태와 REFCLK 시험 조건을 바로잡았다. Sheet 14·15의 각 분압기를 연속 와이어와 접점으로 다시 그려, 켈빈 입력에서 아래쪽 GND와 SENSE 분기까지 따라갈 수 있게 했다. 422개 넷의 연결은 모두 일치한다. BOM에는 U1 주문 품번과 R15의 연결 목적을 명시하고, 최신 KiCad 실장 좌표 269개를 대조했다. 8층 PCB에서 Gerber 15개와 PTH/NPTH 드릴을 다시 생성했고, 이전에 검증한 출력과 형상 및 X2 속성을 모두 대조했다. [최신 검사 요약 및 해시](data/a3-review-recheck.json) · [기준판 5장 상세 PDF와 240 dpi 페이지](#기준판-p2-상세)

## 기준판 P0 상세

1. **JTAG MUX.** J2.3/4/5/6은 별개 J2_TCK/TMS/TDI/TDO 넷이며, 접점 이외의 노드는 각각 U16.16/3/9/12다. U1.T5/U5/R5는 U16.2/5/7에서 신호를 받는다. U16.10에서 U1.V4까지의 TDO에는 R59가 직렬로 있다. U16.13의 EN_N은 U19.4와 R61.2에 연결한다. 기준판 Sheet 3의 와이어는 라벨 끝에서 서로 분리된다. [Sheet 3](schematics/history/x61-accelerator-A3-baseline.pdf#page=3) · [Sheet 13](schematics/history/x61-accelerator-A3-baseline.pdf#page=13)
2. **R45 인접 VBUS.** ERC 전원 선언용 PWR_FLAG를 C90의 VBUS 접점으로 옮기고 R45 근처 중복 라벨을 제거했다. R45.1/J3.A7/J3.B7의 USB_DM_PORT와 R45.2/U11.6의 USB_DM은 VBUS와 분리된다. 이동 전후 전체 넷의 이름과 핀 노드가 일치한다. C90의 실제 2.2 µF 값도 주석에 반영했다. [수정 Sheet 11](schematics/history/x61-accelerator-A3-baseline.pdf#page=11)
3. **USB 1.5 A/3.0 A.** TUSB320LAI Table 3의 OUT1/OUT2는 미접속 H/H, 기본 H/L, 1.5 A L/H, 3.0 A L/L이다. U12.7 OUT1을 U30.1에 연결하고 OUT2는 관측용으로 유지했다. U30.3 IN0는 HIGH이며 U30.6은 PWREN_N이다. OUT1과 PWREN_N이 둘 다 LOW일 때 USB_MAIN_EN이 HIGH가 된다. 기본 광고·분리·suspend 조건은 실물에서 관측한다. [TI TUSB320LAI 표 3](https://www.ti.com/lit/ds/symlink/tusb320lai.pdf#page=12) · [TI SN74LVC1G98](https://www.ti.com/lit/ds/symlink/sn74lvc1g98.pdf)
4. **BGA와 CAM.** 이전 작업본이 검토 ZIP에 혼입되던 문제를 수정했다. F.Cu의 U1 플래시 381개는 이름·중심과 0.40 mm 원형 직경이 KiCad와 일치한다. 자체 드릴이 없는 SMD 플래시다. F.Mask 원형 개구 381개는 동일 중심에서 대조했고, 타 부품을 포함해 전면 X2 패드 플래시 647개 위치를 검사했다. F.Silkscreen·Edge.Cuts·PTH/NPTH를 겹쳐 VBUS, USB-C 및 장착홀을 확인했다. 분홍색은 실제 드릴 위치다. SMT 랜드를 침범하는 관통 비아 169개는 충전·평탄화·동 캡 대상이다. [BGA 및 장착홀 오버레이](../review/routing.html#a3-review) · [기준판 A3 CAM·견적 ZIP](archive/a3-baseline/a3-cam-rfq.zip)
5. **내층 선폭과 형상.** In2 CORE 0.8/1.0/1.2 mm 트랙 9개를 일정 폭 0.80 mm의 연속 3구간으로 다시 그렸다. 추가로 VIN_PROTECTED In3의 0.80→1.00 mm, RAW_2V5 In2 및 CORE_1V1 In2의 0.60→0.80 mm 구간을 정리했다. 추가 변경은 트랙 18개, 중심선 길이 합계 3.746 mm다. KiCad의 Clearance, Track Width, Copper Sliver 오류·경고는 0건이다. SLOT_3V3를 1.00 mm로 넓힌 시험본은 키 홈까지 0.403 mm로 0.500 mm 요구를 위반해 0.80 mm를 유지했다. VIN의 0.125→0.150 mm 후보도 CORE 영역과 0.138 mm까지 가까워져 0.150 mm 이격을 확보할 때까지 보류했다. 후속 검토에서 6개 전원 넷의 **47개 구간**을 고쳤다. In2 CORE의 한 묶음은 0.80 mm 12개 조각에서 1.00 mm 2개 직선·45° 구간으로 정리했다. In4 SERDES의 2.986 mm 목은 0.30→0.45 mm, In2 RAW_2V5의 2.705 mm 목은 0.18→0.30 mm로 넓혔다. 변경 구간 합계는 111→118개 선분, 54.574→58.216 mm다. 구리 모서리 이격을 위반한 SLOT 후보 1개는 제외했다. 이 판본에서 내층 전원 목은 **155개**이며 그중에는 넓어진 구간 양끝의 국부 전환이 포함된다. 85°C 최소 동박·35 mΩ 비드의 정적 재계산에서 TX 복귀 여유 +1.258 mV와 X61 세 접점 입력 복귀 여유 +9.971 mV를 얻었다. PCIe·REFCLK·USB 배선, 접지 구리 형상, 기판 외곽, 패드 및 홀 좌표가 일치한다. 후속 전류 경로 검토에서 3개 전원 넷의 13개 트랙을 넓히고, 겹친 선분 3개를 제거했다. 기존 비아 두 개를 연결하는 0.30 mm CORE 병렬 경로를 In2에 추가했다. 새 비아를 쓰지 않았다. FB5 앞 강하는 같은 모델에서 5.626→5.124 mV다. FB5 배선 수정 후 감시 저항의 납땜 편차까지 적용한 TX 정적 복귀 여유는 비드 35 mΩ에서 +1.394 mV, 45 mΩ에서 +0.794 mV, 55 mΩ에서 +0.194 mV다. 55 mΩ 조건에서 SERDES_1V1은 −0.167 mV다. 세 접점 입력 복귀 여유는 +11.325 mV다. 규칙으로 분류되는 내층 목은 156개다. [슬롯·CORE 전원 경로 확대](../review/assets/artwork/card/coordinate-overlays/power-feed-detail.png) [내층 배선 전후 비교](../review/assets/artwork/card/coordinate-overlays/inner-power-before-after.png) · [수정 좌표·잔여 구간·전원 모델](data/a3-review-findings.json) · [기존 선폭 조사](pcb-trace-width-review.md)

## 기준판 P1 상세

6. **U42 온도.** 현행 60°C 차단/50°C 명목 해제는 센서의 국부 PCB 온도다. TMP302B에 현행 strap을 쓰면 80/70°C가 되고, 85/75°C는 TRIPSET0도 VS로 바꿔야 한다. 85°C trip의 센서 오차 상한 87°C는 FPGA 상업용 접합 한계 85°C를 넘는다. 80°C와 75°C 후보는 접합–센서 온도차와 과도 오버슈트에 각각 3°C와 8°C만 남긴다. 장착 온도 상관을 확보하기 전까지 현행 설정을 적용한다. [TMP302 표 1](https://www.ti.com/lit/ds/symlink/tmp302.pdf#page=7) · [Lattice 데이터시트](https://www.latticesemi.com/view_document?document_id=50461) · [열 실측 방법](thermal-environment-design.md)
7. **U2/R13.** PCB와 회로도의 U2는 active-high TPS2553DBVR이다. BOM의 제조사·주문 품번란에도 Texas Instruments TPS2553DBVR를 명시했다. TI 식과 ±1% 저항을 적용한 30.1 kΩ의 최소/명목/최대는 약 **0.786/0.860/0.945 A**다. 20 kΩ은 1.190/1.283/1.388 A, 16.9 kΩ은 1.413/1.512/1.626 A다. X61 CN10 세 접점 정적 부하 추정치는 0.452 A다. WWAN 스위치와 슬롯 공급 한계, 돌입·재기동 파형을 확인하기 전까지 30.1 kΩ을 사용한다. [TPS2553 §8.5.1](https://www.ti.com/lit/ds/symlink/tps2553.pdf#page=16) · [X61 WWAN 검증](host-validation.md)
8. **Cff, C152, R15.** 전압 감시 상단 R100·R102·R104·R108·R110의 KOA 품번과 FB1–5의 Murata 품번을 회로도·PCB·BOM에 명시했다. 85°C 조립 확인 기준은 비드 45 mΩ 이하, U33 실효 RON 50 mΩ 이하다. C6/C10은 1.2 nF이며 TI의 12 µs/Rbottom 값은 각각 1.223/1.200 nF다. C15 3.3 nF는 3.061 nF 계산치보다 7.8% 크다. 시동과 부하 인가·해제 시 각 rail의 overshoot와 ringing을 계측한다. C152는 **130 pF C0G 1%**로, TI의 시험점 0.75/1.25/1.75 ms에 대응한다. **R15.1을 SELECTED_3V3로 옮겼다.** U2.4는 오픈 드레인이며 10 kΩ에서 명목 싱크 전류는 0.33 mA다. 3.3 V 입력이 남아 있으면 1.8 V가 사라진 뒤에도 TP6는 고장 여부를 나타낸다. GND에 대한 TP6와 SELECTED_3V3를 동시에 관측한다. 넷리스트의 유일한 핀 이동은 R15.1이며, 0.15 mm 관통 비아 한 개 추가와 기존 R15 랜드의 드릴 겹침 제거를 확인했다. [TPS62825A](https://www.ti.com/lit/ds/symlink/tps62825a.pdf) · [TPS3808](https://www.ti.com/lit/gpn/tps3808) · [TPS2553 FAULT 특성](https://www.ti.com/lit/ds/symlink/tps2553.pdf#page=7) · [R15 경로와 검증](data/a3-review-findings.json) · [열간 전원 검증 기준](card-rail-drop-budget.md#페라이트-비드와-입력-스위치-열간-검증)
9. **REFCLK와 FT232H.** R1/R2는 DNP이며 C3/C4 뒤의 CLK_AC_P/N은 U1.Y11/Y12다. 호스트 클록과 실제 수신단 종단을 확인한다. AC 커플링 뒤 내부 DC 바이어스는 `REFCK_DCBIAS_EN`, 100 Ω 차동 종단은 `REFCK_RTERM`으로 각각 확인한다. 두 레지스터 항목과 파형 모두 브링업에서 확인한다. [Lattice SERDES 가이드, REFCK 제어](https://www.latticesemi.com/api/document/download?id=50463#page=90) A3와 같은 5 V 버스 전원 예제인 FTDI Figure 6.1은 VPHY와 VPLL의 4.7 µF 각각에 **N.F.**를 표시하며 두 100 nF를 실장한다. A3는 FB20/FB21 뒤에 C100/C101 100 nF를, 페라이트 앞 VCCD와 VREGIN에는 C96/C94 4.7 µF를 각각 실장하므로 현행 값을 유지했다. 외부 시험에서 VPHY/VPLL 리플과 USB 고속 열거 안정성을 확인한다. [FTDI Figure 6.1](https://ftdichip.com/wp-content/uploads/2024/09/DS_FT232H.pdf#page=45)
10. **기구·실크·실장.** Mini Card Rev. 1.2 Figure 2-7의 Full-Mini 무부품 구역은 접점 끝 기준 전면 3.20 mm, 키 주변 국부 4.20 mm, 하면 5.10 mm다. 전면 R5·R3·R26은 4.655/4.705/5.295 mm에 있어 이 도면의 전면 구역을 벗어난다. 하면 R22를 접점에서 1.00 mm 더 멀리 옮겨 **5.395 mm**를 확보했다. R118을 후면 내부로, R121과 C150을 전면으로 옮겼다. 접점 끝부터 새 조립 외곽까지 각각 13.255, 9.530, 5.615 mm다. **Full-Mini 규격의 전면·키·하면 맞물림 구역에 들어오는 부품은 0개다.** 하면을 5.60 mm까지 가정하면 R22·R120·U22는 실물 소켓과 대조가 필요하다. C150의 U22.14 공급 평면 경로는 1.507→1.427 mm, 커패시터의 접지 비아까지 0.600→0.528 mm다. 공급에 기존 관통 비아 한 번을 거친다. U22 전원 과도응답은 브링업에서 확인한다. 체결부 좌우 5.80 mm 사각형에서 외층·내층 구리 침범은 0건이다. 초기 R133의 하면 조립 외곽 겹침은 이동 후 0건이며, 명목 여유는 0.060 mm다. J3 STEP은 보드 하면에서 명목 0.385 mm 돌출되며, 실제 X61 소켓·스탠드오프·와셔와 삽입 각도의 확인이 남아 있다. F.Silkscreen과 합성 Gerber를 확대해 C9/R9, CC1, R2/FLT/R5, D3을 확인했다. CC1과 FLT는 세로 표기이며 C9와 R9는 각각 읽힌다. PWR/PG/DONE의 D1/D2/D3와 VBUS 옆 D5·U30은 현행 BOM과 실장 좌표에 있다. PWR/PG/DONE 표기는 각각 D1/D2/D3에 대응하고, PG 부품 D2의 참조번호는 숨겨져 있다. [C150 주변 Gerber](../review/assets/artwork/card/coordinate-overlays/c150-bypass.png) · [양면 장착 구역 오버레이](../review/assets/artwork/card/coordinate-overlays/mini-keepout.png) · [Full-Mini 도면 Figure 2-7](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=19) · [J3 공식 모델 검사](3d-review.md#j3-usb-c--hirose-공식-모델)

## 기준판 P2 상세

- **Sheet 4.** Lattice caBGA381 표, 프로젝트 볼 맵, KiCad 넷에서 381개 볼 명칭과 번호가 일치한다. 전원·접지 볼 매핑을 JSON에 수록했다. 미사용 수신 채널 T9(VCCHRX1)는 NC이며 T10은 TX 전원이다. [Sheet 4 240 dpi](../review/assets/schematic/detail/sheet-4.png) · [Lattice 핀아웃](https://www.latticesemi.com/view_document?document_id=50490) · [하드웨어 체크리스트](https://www.latticesemi.com/api/document/download?id=50482#page=12)
- **Sheet 7–8.** NC 26개와 RESERVED W10/W11은 개별 NC다. 패키지에 존재하는 VCCIO0/1/2/3/6/7/8은 미사용 뱅크를 포함해 1.8 V에 연결했다. [Sheet 7 240 dpi](../review/assets/schematic/detail/sheet-7.png) · [Sheet 8 240 dpi](../review/assets/schematic/detail/sheet-8.png)
- **Sheet 14–15.** 0.4 V 기준 명목 하강 문턱은 IO **1.744 V**, CORE/SERDES/RX/TX **1.068 V**, AUX·SERDES AUX **2.420 V**, 보호 입력 **2.704 V**다. 실제 저항 8쌍과 NT1–NT8에서 각 SENSE 핀까지 넷리스트를 대조했다. 여덟 채널은 저전압을 감시하며, 과전압 쪽은 레귤레이터 공차와 리플의 전압 예산으로 검토한다. 최신 2.5 V 모델에서 AUX와 SERDES AUX의 열간 35 mΩ 비드 조건 복귀 여유는 각각 +2.616/+4.419 mV이고, 2.625 V 상한 여유는 각각 +5.104 mV다. 외부 지연 상한 소계 **86.309 ms**에는 레일 상승, FPGA 데이터 전송과 SERDES 기동이 포함되지 않는다. 호스트 PERST#와 PROGRAM_N을 비롯한 REFCLK, INIT_N, DONE의 실물 시간 관계가 필요하며 100 ms 합격은 미검증이다. [Sheet 14 240 dpi](../review/assets/schematic/detail/sheet-14.png) · [Sheet 15 240 dpi](../review/assets/schematic/detail/sheet-15.png) · [공차·문턱](card-power-design.md#조정-전압과-저전압-문턱) · [기동 계산](power-startup-timing.md)

## 기준판 P2 FPGA 전원과 기동 수치

85개 GND 볼, 20개 CORE 볼, 18개 VCCIO 볼, 4개 AUX 볼, SERDES 아날로그 2개와 SERDES AUX 2개를 확인했다. TX 전원 T7/T10, RX 전원 T8까지 연결되며 미사용 RX 전원 T9는 NC다. 미사용 채널의 RX 입력 Y7/Y8은 GND, TX 출력 W8/W9는 NC다. 미사용 뱅크 VCCIO 역시 1.8 V에 연결되어 있다. 전원 볼과 NC/RESERVED 목록은 핀별 JSON을 참조한다. [Lattice 핀아웃](https://www.latticesemi.com/view_document?document_id=50490) · [Lattice 하드웨어 체크리스트 §3.6–3.8](https://www.latticesemi.com/api/document/download?id=50482#page=12) · [볼별 데이터](data/a3-review-findings.json)

명목 저전압 문턱은 `0.400 V × (1 + R상단/R하단)`으로 계산했다. NT1–NT8에서 저항 상단까지 별도 감지선이 이어지고, 각 분압기 가운데가 감시기 SENSE로 간다.

| 감시점 | 상단 / 하단 | 비교기 핀 | 명목 하강 |
|---|---:|---|---:|
| NT1 IO | 33.6 kΩ / 10 kΩ | U20.10 | 1.744 V |
| NT2 CORE | 16.7 kΩ / 10 kΩ | U20.9 | 1.068 V |
| NT3 SERDES | 16.7 kΩ / 10 kΩ | U20.8 | 1.068 V |
| NT4 AUX | 10 kΩ / 1.98 kΩ | U20.7 | 2.420 V |
| NT5 RX | 16.7 kΩ / 10 kΩ | U21.10 | 1.068 V |
| NT6 TX | 16.7 kΩ / 10 kΩ | U21.9 | 1.068 V |
| NT7 SERDES AUX | 10 kΩ / 1.98 kΩ | U21.8 | 2.420 V |
| NT8 보호 입력 | 57.6 kΩ / 10 kΩ | U21.7 | 2.704 V |

8개 비교기 회로가 제공하는 것은 저전압 감시다. 과전압에는 독립 감시 문턱이 없으며, FPGA 권장 상한 1.155 V(1.1 V 계열), 1.890 V(IO 1.8 V), 2.625 V(2.5 V 계열)에 대해 리플을 포함한 최대 전압을 확인한다. 외부 지연 상한 소계는 67.116 + 17.443 + 1.750 = **86.309 ms**다. 여기에 전원 상승과 FPGA 구성·SERDES 기동의 실제 시점 관계를 더해야 한다. 데스크톱 CEM의 전원 유효→PERST# 100 ms와 Mini Card 표 3-2의 1 ms 및 REFCLK 안정→PERST# 100 µs는 각각 해당 신호 관계에 적용한다. X61과 벤치에서 `PERST_N`, REFCLK, `PROGRAM_N`, INIT_N, DONE, 링크 Detect를 동일 시간축에서 관측해야 한다. [전압 공차](card-power-design.md) · [타이밍 계산](power-startup-timing.md) · [Mini Card 원문 표 3-2](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=44)

현행 U3와 U43의 1.1 V 과도 모형을 TX T7·T10 분산 부하로 다시 계산했다. 45 mΩ에서 기본판의 T10 감시 여유는 동기 +7.62 mV, 분기별 최악 시점 상계 −7.86 mV다. C80·C170·C171이 배선된 시험판에서 FB4·FB5를 60 Ω으로 두면 같은 상계의 T10이 +0.45 mV, CORE는 +0.006 mV다. 300 mA와 TX 60 mA를 지킨 후속 시차 계산에서는 기본판 RX 감시 −4.22 mV와 SERDES 상한 −4.98 mV가 나온다. 시제품에서 C79·C81·C80·C161, 실제 부하, TP37 및 PCIe를 계측한다. [시차 부하 모델과 파형](a3-current-pdn.md#전류-제한을-유지한-시차-부하) 별도 폴리머 감쇠는 외부 시험 PCB로 비교할 수 있다. [분산 부하 계산과 실제 배치](a3-current-pdn.md#t7t10-분산-부하와-감시-판정) · [외부 감쇠 시험 PCB](../hardware/a3_damper_fixture/README.md)

## 제작 승인 전 남은 확인

- 열간 저항과 빠른 부하 스텝, 과열 차단 및 복귀, USB 전류 광고·suspend, 정상 X61 cold boot를 계측한다. 60°C 보호 설정의 변경에는 FPGA 접합 온도와 센서 온도의 상관이 필요하다.
- 최신판의 Ø5.8 mm 체결 검토에서 왼쪽 R133 조립 외곽의 명목 방사 여유는 0.143 mm다. 오른쪽 D5의 명목 방사 여유는 0.178 mm다. 두 홀 중심에서 J3의 가장 가까운 실드 탭 동박까지 각각 6.175 mm이며, 같은 Ø5.8 mm 원을 기준으로 탭까지 3.275 mm가 남는다. J3의 하면 돌출은 현행 조립 STEP에서 라미네이트 하면보다 0.3512 mm 낮다. X61의 실제 나사·와셔와 삽입 자세, 기판 아래 높이를 계측해 공차를 적용한다. USB 케이블은 카드 분리 상태에서 사용한다.
- PCB 공급사와 적층·임피던스·비아 충전·골드핑거 사양을 확정한다. 저상형 A3의 **168개** 대상은 [60 Ω 초도 견적 패키지](../review/a3-60r-first-article-rfq.zip), U46의 **167개** 대상은 [U46 검토 패키지](../review/a3-direct-monitor/A3-thermal-window-routed-review.zip)의 좌표 목록에 있다. Ø0.15 mm U43.15 비아의 평탄화와 동 캡을 지정했다.
