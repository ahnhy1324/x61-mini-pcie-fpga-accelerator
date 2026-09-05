# B1 벤치 EMI·열·사용 환경 검토

2026-09-05. 검사 대상은 `hardware/pcie_interface_bench/pcie_interface_bench.kicad_pcb`, SHA256 **`c052e161d1450efefd093163056535b0d9e39da75821e7f3c348db3ba2a30252`**다. 부품53개·track2019개·via107개·4층을 유지했다. 이번 읽기 전용 검사에서 KiCad의 모든 심각도 DRC·미연결·회로도 대조 결과는 각각0건이다. C1–C5 품번·정격·높이 메타데이터 반영 후 읽기 전용으로 다시 검사했다. 구리·zone fill·배치·stackup은 그대로다. [메타데이터 변경 증명](bench-capacitor-metadata-change.json)에 비메타데이터 CAD token 동일성을 기록했다.

[기하·계산 JSON](bench-environment-review.json)과 [재실행 코드](../scripts/audit_bench_environment.py)를 제공한다. 고속선과 커넥터 GND는 실제 구리에서 독립 측정했다. DC 전압 강하는 [배선 보고서](../hardware/pcie_interface_bench/routing-report.json)의 저항·GND mesh 계산을 명시적으로 재사용했다. 보고서의 `metadata_revision`은 이전 PCB에서 계산한 수치를 비메타데이터 token 동일성으로 현 SHA에 승계했음을 기록한다. 길이·저항 mesh 수치를 새로 계산한 것으로 표시하지 않았다. 열 분포·전자장·EMC 적합성 또는 실제 호스트 동작을 시뮬레이션하거나 측정한 결과는 아니다.

## 고속 채널과 GND 기준면

실제 In1.Cu와 In2.Cu GND fill은 각각 연결 영역1개, 면적15,252.139291mm²다. 내부에는 전원 분할이나 신호 배선이 없다. 외층→인접 GND 유전체는 PCB stackup에서 각각0.0994mm로 읽었다. F.Cu는 In1.Cu, B.Cu는 In2.Cu를 기준으로 검사한다. [B1 적층·임피던스 계산](bench-routing.md)과 최종 제조사 coupon 승인은 별도로 유지한다.

| 채널 | 극성당 명목 PCB 경로 mm | 극성당 via | PCB 목표 |
| --- | ---: | ---: | --- |
| Mini TX | 46.636287 | 0 | 100Ω |
| Mini RX | 47.584452 | 2 | 100Ω |
| Mini REFCLK | 40.636286 | 0 | 100Ω |
| CEM TX | 73.189191 | 1 | 90Ω |
| CEM RX | 49.378931 | 0 | 90Ω |
| CEM REFCLK | 42.932891 | 1 | 100Ω |
| Mini 선택 USB2 | 31.380826 | 0 | 90Ω |

이 길이는 FFC·소켓 내부·DUT 배선을 포함하지 않는다. 모든 P/N은 같은 via 개수이며, 기존 독립 graph 검사에서 분기 없는 두 끝점으로 확인됐다. 약간의 길이 보정으로 생긴 결합되지 않은 구간까지 실제 채널 검증에 포함한다.

원래 기준면 공극을 전부 JSON에 남기고, signal via 반경0.8mm와 같은 net 커넥터 pad 반경1.6mm를 접속부 비교 영역으로 별도 처리했다. 그 밖에서 남는 세 구간은 아래와 같다. 모두 **CEM PTH 접점열의 antipad 구간**이며 기존 B1 보고와 일치한다.

| 신호 / 구리층 | 인접 plane 없는 중심선 mm | 실제 PCB 좌표 mm |
| --- | ---: | --- |
| C_HOST_TX_N / B.Cu | 1.046448 | x179.000000, y133.103552–134.150000 |
| C_HOST_RX_N / F.Cu | 1.046447 | x177.000000, y139.850000–140.896447 |
| C_CLK_P / B.Cu | 1.046444 | x181.000000, y139.850000–140.896444 |

나머지 배선된 고속 net은 명시한 접속부 밖에서 중심선 공극0mm다. 추가로 구리 폭 양옆에 유전체 두께의3배를 더한 창의 공극을 GeoJSON으로 기록했다. 이3h 창·공극 길이는 비교용 기하이며 합격 비율이나 허용 방사량이 아니다. 세 구간을 삭제하거나 전역 GND plane을 분할해서 결과를 좋게 만들지 않았다. 해당 PTH barrel·미사용 stub·소켓 접속부와 FFC를 포함한 채널 모델 또는 실물 eye/jitter 검토가 남는다. [PCI-SIG 배치 지침](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/639/7851.PCIe_5F00_designGuides.pdf).

## FFC와 커넥터 귀환

커넥터의 GND 접점100개를 검사했다. JH1/JH2 각각6개, JM1 16개, JC1 69개, JU1·JP1·JP2 각각1개다. MP가 여러 물리 pad이면 각각 센 수량이며 signal pin 수와 구분한다. SMT GND는 실제 배선 graph를 따라 인접 GND plane에 접촉하는 via까지 추적했고, PTH GND는 구멍을 뺀 pad ring과 두 plane의 구리 접촉을 확인했다. **미해결0개**다.

| 위치 | GND 배선 길이·최소 폭 | 비고 |
| --- | --- | --- |
| JH1 pin3/6/9/12 | 각1.10mm / 0.25mm | 각 로컬 via로 직접 연결 |
| JH2 pin3/6/9 | 각1.10mm / 0.25mm | 각 로컬 via로 직접 연결 |
| JH2 pin12 | 1.40mm / 0.20mm | pad(175.75,151.15)→via(175.919238,149.919238) |
| JH1/JH2 MP | 각1.50mm / 0.25mm | GND에 연결된 캐리어 측 기계 pad |
| JM1 signal GND | 최대1.50mm | MP 포함 시 최대2.00mm |
| JC1 69개 GND | PTH ring에서 두 plane 직접 접촉 | 길이0은 소켓 내부 길이0을 뜻하지 않음 |

모든 고속 signal via의 최근접 귀환 via가 두 GND plane에 실제 접촉하는지 추가로 확인했다. 최대 거리는 Mini RX+ via(81.10,153.30)→GND via(79.25,152.25)의 **2.127205mm**다. 거리와 DC 접촉만으로 귀환 인덕턴스나 common-mode 변환량이 결정되지는 않는다.

실제 케이블은 **16극·0.5mm pitch·반대 면 접점·연속 GND 면을 갖는90Ω±10%·길이50mm 이하**의 PCIe용 FFC를 사용한다. Pi 측 SH1–SH3은 전기 접점이 아닌 기계 고정 핀이라는 공식 설명을 따르며, 금속 고정부를 케이블 signal GND의 대체 경로로 세지 않는다. 캐리어의 pin3/6/9/12와 선정 케이블의 실제 ground-plane 종단·연속성을 확인한다. [Raspberry Pi PCIe 규격 §2–3](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf).

두 입력은 독립 경로다. [M1 기구 도면](bench-mechanical-design.md)은 Pi를92mm 이동해 선택 포트에 고정하며, 계산된 케이블 길이 약47.02mm는 삽입부를 포함한 명목 공간 계획이다. 정확한 케이블·굽힘·stiffener를 시험한 결과는 아니다. FFC나 카드를 바꿀 때는 DUT PSU와 Pi5의 실제5V 입력을 제거한다. Linux 종료·소프트 전원 버튼만으로 Pi의 모든 rail이 꺼졌다고 가정하지 않는다. [공식 전원 상태 §1.1](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf).

## 외부 전원, 1A 경로와 shunt 발열

B1에는 buck, 전류 제한 IC, fuse, 자동 열 차단기가 없다. 이미 조정되고 전류 제한된 외부 DC를 JP별 핀에 공급한다. JP1은 pin1 GND/pin2 Mini3.3V/pin3 Mini1.5V, JP2는 pin1 GND/pin2 CEM3.3V/pin3 CEM12V/pin4 AUX다. 모든 PSU return은 공통 GND이며 **12V를3.3V 또는1.5V 입력으로 변환하지 않는다**. JP에서 검증한 전압·극성·전류 제한 조건을 기록한다.

Pi FFC의5V net은 JH1.1/.2/R2.1 또는 JH2.1/.2/R4.1에만 연결됨을 실제 pin partition으로 재확인했다. 각5V 검출 분압기의 명목 전류는0.48077mA, 총저항 발열은2.40385mW다. DUT 동작 전력을 FFC에서 공급하지 않으며 PWR_EN은 관찰 신호다. JU1 pin1 VBUS도 실제 NC다.

| Rail / shunt | 전류 프로파일 A | shunt 명목 전압 mV | shunt 최대 배정 발열 mW,60°C | PCB 왕복 강하 mV |
| --- | ---: | ---: | ---: | ---: |
| Mini3.3V / R7 | 1.000 | 10.00 | 10.1303 | 88.9450 |
| Mini1.5V / R8 | 0.375 | 3.75 | 1.4246 | 40.2989 |
| CEM3.3V / R9 | 1.000 | 10.00 | 10.1303 | 95.9677 |
| CEM12V / R10 | 0.500 | 5.00 | 2.5326 | 29.3494 |
| CEM3.3Vaux / R11 | 0.075 | 0.75 | 0.0570 | 12.7859 |

WSLP1206R0100FEA는10mΩ·1%·1W(P70°C)이며 이 값 범위의 component TCR은±75ppm/K다. `Rmax=0.01×1.01×(1+75ppm×40K)=0.0101303Ω`, `P=I²R`를 사용했다. 1A의 shunt 발열 배정은 약10mW로1W 명목보다 작지만, 이를 보드의 온도 상승 계산이나 전체 커넥터 전류 정격으로 바꾸지 않는다. 제조사 derating과 실제 단자 온도를 함께 확인한다. [Vishay30122 p1–2](https://www.vishay.com/docs/30122/wslp.pdf).

PCB 강하는60°C 구리, 외층30µm/선폭−5%, via도금20µm, 보수적 최악 소켓 핀 전류 배정과 두 실제 GND plane의 return mesh를 사용한 기존 모델이다. 공통 귀환 전류 Mini1.375A/CEM1.575A를 포함하며 소켓 접촉·전원 케이블·순간 과도는 제외한다. 이 강하에 각 rail 전류를 곱한 캐리어 손실 상한 배정 합계는 Mini약0.10406W, CEM약0.11160W다. DUT·Pi의 발열이나 모든 소자 손실을 포함한 총 조립물 전력은 아니다.

| JP에서의 프로젝트 설정 조건 | PCB 강하 적용 후 DUT pad 하한 V | JP 무부하 상한 V |
| --- | ---: | ---: |
| Mini3.3V: 3.35V±1% | 3.22756 | 3.38350 |
| Mini1.5V: 1.50V±1% | 1.44470 | 1.51500 |
| CEM3.3V: 3.35V±1% | 3.22053 | 3.38350 |
| CEM12V: 12.00V±1% | 11.85065 | 12.12000 |
| CEM3.3Vaux: 3.35V±1% | 3.30371 | 3.38350 |

3.3V 설정은 기존 운용 조건을 유지한다. 1.5V·12V에도 ±1%를 프로젝트의 **JP 측 공급 설정 요구**로 적용했으며 모든 DUT의 표준 허용범위라고 주장하지 않는다. Mini1.5V의 규격±5% 하한1.425V와 비교하면 위 계산에서 남는 접촉·과도 예산은 약19.7mV다. 충분하다고 가정하지 말고 실제 JM1 카드 측 부하 전압을 확인한다. 12V와 AUX는 선택한 DUT의 실제 요구·전원 순서·허용 ripple에 대조한다. 물리 x16 소켓의75W 운용을 승인한 것이 아니다. [Mini CEM Rev1.2 §3.4.3 / Table3-9](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf).

## 측정 잡음과 과도 조건

TP8–17의10개 Kelvin 분기는 shunt pad에서만 부하 구리와 합쳐지는 기존 검사를 유지했고 이번에도 각 TP까지 실제 경로를 추적했다. 전류는 차동 TP 전압을10mΩ으로 나눈다. GND clip으로 shunt 한쪽을 단락하는 측정 방식을 사용하지 않는다. 전류 신호0.75–10mV 범위이므로 계측기 offset·열기전력·대역폭·리드 loop를 기록한다.

Vishay의 thermal EMF 지표<3µV/K를 사용한 **예시**로, 두 단자 사이 온도차5K가 있으면 최대 배정15µV는 전류1.5mA에 해당한다. AUX75mA에서2% 크기다. 실제 온도차나 계측 오차를 측정한 값은 아니다. 무전류 offset, shunt 실저항과 온도 변화, 양극성 측정값을 함께 기록하고 정밀 전류 측정 정확도를 임의 부여하지 않는다.

C1–C5는 TDK `C2012X7R1H105K125AB`, 각각1µF50V X7R(±10%, −55…125°C, 높이최대1.45mm)의 rail bypass로 선정·반영했다. [정확 품번·DC-bias 검토](bench-capacitor-selection.md)에서 C4의12.12V 참고 곡선 잔존 용량은 약82%, 15V 비교점·공차·X7R 온도 계수를 곱한 스크리닝 값은0.5355µF다. 이 값은 제조사 보증 최소가 아니며 결합 조건·aging·실제 ripple 검증을 남긴다. 기존 명목1µF·0805 구리·paste를 유지했으며 land가 TDK 권장 최대보다 길이0.10mm/폭0.25mm 커서 조립 stencil·fillet 확인이 필요하다. 전원 변환기 안정성용 출력 네트워크가 아니며 선택 DUT의 bulk나 긴 PSU 케이블의 과도를 대체하지 않는다. 추가 bulk는 PSU loop·inrush·방전 조건을 측정해 정한다.

## Pi 5와 DUT의 열 역할

Pi와 시험 카드의 열원은 캐리어의 약0.1W 도체 손실보다 별도로 다뤄야 한다. 긴 부하 시험에서는 공식 Active Cooler 또는 동등하게 검증된 냉각을 사용하고, FFC·fan cable·계측 리드로 흡기와 배출을 막지 않는다. Pi 제품의 operating range0–70°C와 SoC의80–85°C throttling 설명은 서로 다른 조건이다. Pi의 내부 throttling은 DUT 과열을 막지 않는다. [Pi5 제품 요약](https://pip-assets.raspberrypi.com/categories/892-raspberry-pi-5/documents/RP-008348-DS-4-raspberry-pi-5-product-brief.pdf), [공식 냉각·throttling 설명](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#frequency-management-and-thermal-control).

M1의 Pi CPU 위 공간과 FFC 접근 공간을 보존한다. 기구 파일은 현재 B1 hash와 일치하지만 Active Cooler 세부 모델·fan 케이블은 포함하지 않았으므로 냉각기와 ribbon의 실제 간섭을 시험 조립한다. Mini/CEM 두 배치에서 Pi SoC, PSU 단자, shunt, DUT hotspot과 DUT 주변 공기 온도를 각각 기록한다. IR 영상의 표면 온도만으로 FPGA 접합온도를 확정하지 않는다.

A3의 U42 TMP302는 로컬 센서60°C에서 `INPUT_OK`를 낮춰 그 카드의 FPGA 전원 시퀀스를 억제하고, 명목50°C에서 자동 재시작하는 설계다. **Pi·다른 DUT·외부 PSU·별도 USB 브리지의 전원을 차단하는 벤치 보호기가 아니다.** 센서–접합 온도차와 dynamic overshoot는 검증 전이다. 열로 링크가 사라지는 상태와 signal-integrity 실패를 구분해 시험 로그를 남긴다. [카드 열 조건·현재 계산](thermal-environment-design.md).

초기 환경 기록은 주변35°C의 기준 부하,50°C에서 목표 부하 유지 가능성,60/70°C에서 A3의 차단·뜨거운 상태 기동 억제를 나눈다. 60/70°C에서 A3의 연속 연산을 요구하지 않는다. 모든 조립 부품의 허용 환경과 결로 조건을 확인한 뒤 시험 범위를 정하며, Pi의70°C 표기를 전체 벤치의 승인 주변 온도로 사용하지 않는다. 시험 장비·부하·시간·fan 상태·호스트 throttling·DUT rail·복귀 동작을 기록한다.

## 노출 커넥터의 ESD 시험 조건

B1에는 전용 TVS가 없으며 D1/D2는 전압 존재 LED다. Pi/DUT에 내장된 보호 소자의 존재·HBM/CDM 값을 전체 벤치의 ESD 내성으로 사용하지 않는다. 현재 운용 경계는 접지된 작업대에서 cold-connect하는 실험용 fixture이며, 외부 사람이 접속된 상태로 임의 접점을 만지는 동작을 검증하지 않았다.

노출 지점은 JH1 중심(82,153), JH2(174,153), JM1(82,132), JC1(195,137), JP1(115,75), JP2(160,75)와 JU1이다. JU1 pin2 USB−는(105,112.54), pin3 USB+는(105,115.08), pin4 GND는(105,117.62)다. 특히 JU1은 노출된0.1인치 pin header이므로 외부 USB 케이블 사용 시 접근 방지·고정·절연을 우선 검토한다. 고속선에 임의 TVS나 snubber를 병렬 추가하는 PCB 변경은 하지 않았다.

조립물 ESD 시험은 다음 조건을 시험소와 정한 뒤 시행한다. **IEC61000-4-2:2025는 공통 시험 방법이며 이 벤치의 적용 레벨·성능 기준을 자동 지정하지 않는다.** 공개 개요만 검토했고 유료 표준 전체 절차를 확보·수행했다고 표시하지 않는다. [IEC 제3판 공식 범위](https://webstore.iec.ch/en/publication/68954).

- 실제 사용 형상: MINI 또는 CEM 하나, 선택 FFC·PSU 리드·USB 옵션·냉각기·금속 베이스의 접지 상태·케이블 방향을 고정한다. 임의 chassis–signal GND 연결을 추가하지 않는다.
- DUT 상태: 무전원/전원 켜짐·idle/정한 PCIe 부하와 선택 USB 동작을 구분하고, 온도·상대습도·공급 전압·전류 제한·DUT 모델·firmware/OS revision을 기록한다.
- 시험 계획: 접근 가능한 금속·절연 표면의 contact/air 방식, 극성·kV·횟수·간격·간접 coupling plane·접지 귀환 배치를 명시한다. connector signal pin 직접 방전은 별도의 취급/노출 조건으로 분류하며 조립물 표면 시험과 혼동하지 않는다.
- 성능 기준: link/error counter·rail/reset·전류·로그·영구 손상과 복귀에 필요한 조작을 기록한다. 잠시 중단 후 자동 복귀를 허용할지, 전원 재기동을 허용할지 시험 전에 정한다. IEC 레벨·Class 합격을 아직 부여하지 않는다.

## 변경 판단과 재실행

이번 실제 기하 검사에서 새 미연결 GND나 필수 구리 수정 사유는 발견되지 않았다. **CEM 위 세 좌표의 PTH 접속부**, 최대2.127mm의 signal transition 귀환 거리, JU1 노출 조건은 실제 채널·ESD 검증 대상으로 남는다. 사람의 반복 접속까지 내성이 필요하면 connector guard/기구 보호와 각 인터페이스의 저용량 보호소자 설계를 별도 확정하고 임피던스·패드·귀환을 재검토한다. 승인되지 않은 시험 레벨을 목표로 현재 고속선을 변경하지 않는다.

```powershell
& 'C:/Program Files/KiCad/9.0/bin/python.exe' scripts/audit_bench_environment.py
```

다른 후보는 `--candidate`, 해당 DC 보고서는 `--routing-report`, 출력은 `--output`으로 지정한다. 입력 PCB와 DC 보고서의 SHA가 다르면 중단한다. 스크립트는 새 native DRC 결과를 `build/bench-environment/drc.json`에만 내보내고 입력 파일이 검사 동안 바뀌지 않았는지 끝에 확인한다.
