# 카드 접점 제조 요구와 6층 적층 이력

6층 단계에서는 **내층 nominal 1 oz, 중앙 2116 절연재 0.109 mm의 PCBWay custom stackup**을 설계 요구로 채택했다. 아래 6층 수치와 견적은 그 이력이다. 현재 배선 전환 중인 **8층 요청 단면은 [별도 문서](card-eight-layer-stack.md)**를 따른다. 8층의 Cu+유전체 1.0188 mm, mask 포함 모델 1.0492 mm와 접점 완성 1.00±0.10 mm는 서로 다른 값이다. 접점·베벨·도금 조건은 두 설계에 공통 적용한다. 어느 단면도 공장 승인 또는 제조 release를 뜻하지 않는다. [6층 선택 근거와 최소 Cu](card-stackup-selection.md)

[단면·접점 요구 도면](../review/assets/manufacturing/card-stackup-and-edge.svg)은 그 도면의 [수치·원본 해시 기록](data/card-fabrication-requirements.json)과 함께 확인한다. 도면 SHA-256은 `9a165a19f012840084189a5a37da9e236108fee9d2e6a729bb8e690998b4b01b`이다. 현재 연결된 도면은 8층 배선 후보의 실제 저장 단면이다. 도면 원본은 manifest의 stack_source와 SHA로 식별하며, 아래 6층 단면 표는 과거 이력이다. 이 도면 갱신은 배선 완료나 제조 승인을 의미하지 않는다. 생성기 `scripts/render_card_fabrication.py`는 이제 `--pcb`로 지정한 실제 PCB의 stackup과 `card_stack_profiles` 역할을 읽는다. 과거 PCB를 현재 생성기 상수로 덮어 해석하지 않는다. `--update-document`로 이 문서의 해시 갱신을 명시할 수 있다. 벤치의 4층 적층은 변경하지 않는다.

## 지정 단면

아래 두께는 mm, Cu는 생성기에 적용한 공칭 단면이다. 실제 압착 후 절연 간격, 동박의 최소·최대, 외층 도금 및 etch 단면을 제조사가 회신해야 한다. 내층 nominal 1 oz를 minimum 35 µm로 해석하지 않으며, **PI 공정 최소 계산에는 내층 24.9 µm**를 사용한다. 이 최소값의 주문별 검사/수락은 제조 계약 조건에 명시한다.

| 순서 | 재료·기능 | 두께 mm | 설계 Dk |
|---|---|---:|---:|
| F.Mask | Solder mask | 0.0152 | 3.8 |
| F.Cu | 외층 Cu, nominal 1oz | 0.0350 | — |
| Dielectric 1 | 3313 prepreg | 0.0994 | 4.10 |
| In1.Cu | GND, nominal 1 oz | 0.0350 | — |
| Dielectric 2 | FR4 core, **동박 제외** | 0.2500 | 4.23 |
| In2.Cu | 전원·신호, nominal 1 oz | 0.0350 | — |
| Dielectric 3 | **2116 RC58% prepreg** | **0.1090** | **4.45** |
| In3.Cu | 전원·신호, nominal 1 oz | 0.0350 | — |
| Dielectric 4 | FR4 core, **동박 제외** | 0.2500 | 4.23 |
| In4.Cu | GND, nominal 1 oz | 0.0350 | — |
| Dielectric 5 | 3313 prepreg | 0.0994 | 4.10 |
| B.Cu | 외층 Cu, nominal 1oz | 0.0350 | — |
| B.Mask | Solder mask | 0.0152 | 3.8 |

외층 간격과 core 유전체의 설계 기원은 [JLC 선택 적층 원본](../hardware/x61_accel/jlc-primary-sources/card-stackup-selected.json)이다. 원본의 core는 `plateContainCopper: false`이므로 0.25 mm는 절연재만이다. 새 nominal 35 µm 두 면을 포함한 core 총량은 **0.320 mm**이며 맞춤 재료/공차 확인 대상이다. 중앙 2116 RC58% / Dk4.45 / 압착 0.109 mm는 [현재 PCBWay 6층 표](https://www.pcbway.com/multi-layer-laminated-structure.html)의 내층 1 oz·잔동 70% 사례(6층 표 3/7/14)에 있다. 그 사례의 다른 core·외층 조건까지 이 설계와 같다는 뜻은 아니다.

절연재 합계 **0.8078 mm**, Cu 합계 **0.2100 mm**, metal-to-metal 합계 **1.0178 mm**다. 양면 mask 0.0152 mm를 더한 모델 합계는 **1.0482 mm**다. 접점부에는 mask가 없으며, 실제 접점 두께에는 Au/Ni 등 금속 마감을 포함한다. 공칭 보드 선택 `1.0 mm`, 단면 합계, body의 mask 포함 두께, 접점의 도금 포함 두께는 구분한다. **1.0178 또는 1.0482에 단순 ±10%를 붙여** 아래 접점의 0.90–1.10 mm 보증으로 대신하지 않는다. 최종 공정 공차를 포함해 1.00±0.10 mm가 되도록 CAM 단면을 맞춰야 한다.

Cu 중심 z(F/In1/In2/In3/In4/B)는 **0.0175 / 0.1519 / 0.4369 / 0.5809 / 0.8659 / 1.0003 mm**다. 비아 barrel의 층별 branch 길이와 IR에는 이 새 값을 적용한다. 외층 h와 가장 가까운 GND 표면의 상대 간격은 종전과 같으며, 내부 In2–In3 사이의 좁아진 간격에 대해서는 broadside 신호 중첩을 별도로 확인한다.

제조사에는 이 layer stack을 기준으로 재료명·주파수별 설계 Dk·압착 두께·Cu 단면·mask 프로파일 및 공차를 제출하도록 요청한다. 공정상 변경이 필요하면 변경 단면과 임피던스·IR·층간 길이 계산을 검토한 후 반영한다. 공개 표준으로의 임의 치환은 허용하지 않는다.

## 임피던스 및 가공

| 신호 | 설계 목표 | 현재 폭 / 간격 mm | 기준면 |
|---|---|---|---|
| PCIe Gen1 / REFCLK | 100Ω ±10% differential | 0.125 / 0.200 | 외층 아래 인접 GND |
| USB 2.0 | 90Ω ±10% differential | 0.143 / 0.150 | 외층 아래 인접 GND |

기존 JLC 계산은 공칭 35µm Cu 표기와 별도로 **도금 후 trace 1.6mil = 40.64µm**, 상부 폭 감소 0.5mil, mask above trace 0.6mil, substrate/between-trace coating 1mil, Dk 3.8인 공정 모델을 사용했다. 이 조건에서 각각 **99.570Ω / 89.584Ω**다. 이 수치는 PCBWay의 다른 도금·etch·mask 단면에서 자동으로 성립하지 않는다. 실제 단면을 넣은 제조사 계산과 coupon 검사로 위 허용 범위를 확인한다. [원본 계산 자료](../hardware/x61_accel/jlc-primary-sources), [JLC 계산기](https://jlcpcb.com/pcb-impedance-calculator)

완성 윤곽은 최종 Edge.Cuts를 따르는 full Mini Card 30×50.95mm 형상이며 USB-C notch·체결부·key 위치를 보존한다. 현재 through via의 공칭 pad/drill은 **0.4/0.2mm**, 공칭 annular ring은 0.1mm다. Drill 출력의 공칭 홀을 공구 지름으로 임의 해석하지 말고 도금 후 홀 공차와 최소 링을 회신받는다. 패드 아래·낮은 부품 아래의 지정 via는 **수지 충전, 평탄화, 동 cap**이 필요하며 단순 tenting으로 대체하지 않는다. 최종 VIP 목록은 배선 고정 시 출력한다. Blind/buried via나 backdrill을 요구하는 설계는 아니다.

## Mini Card 접점 가공

프로젝트 요구는 다음과 같다.

- 접점 tab 전체의 **완성 두께 1.00±0.10mm**, 즉 **0.90–1.10mm**. 양면 도금 및 금속화를 모두 포함하며 최대·최소 측정값을 납품 검사에 기록한다.
- 양면 **45°±7° bevel**, PCB 및 접점 금속의 절삭 버가 없어야 한다. Fig2-6의 접점 끝에서 카드 끝까지의 **0.25mm MAX** 제한을 따른다. 이 값을 끝의 평평한 부분 폭으로 바꾸어 읽지 않는다.
- 반복 탈착을 위한 프로젝트 선택으로 접점 **hard Au 최소 30µin(0.762µm) / Ni 최소 120µin(3.048µm)**. 도금의 상한도 완성 두께 1.10mm를 넘지 않아야 한다. 실장부는 ENIG, 접점은 selective hard gold로 구분하고 mask·silk가 접촉면에 침범하지 않아야 한다.
- 기판 표면 위 부품 높이 한도는 top 2.4mm / bottom 1.35mm이며, 실제 접합·실장 높이와 각 keepout은 별도 조립 검사 대상이다.

치수 근거는 PCI-SIG **PCI Express Mini Card Electromechanical Specification Rev1.2, Fig2-6, 인쇄 p18**이다. 원본 그림을 시각 확인했다. PDF의 p22–23에 있는 Au30µin/Ni50µin 조건은 **커넥터 환경시험용 카드**에 대한 조건이므로 이를 모든 생산 카드의 보편적 도금 요구라고 쓰지 않는다. 위 Au30/Ni120은 이 프로젝트의 제조 선택이다. [PCI-SIG 원본 PDF, TI 보관본](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf)

현재 KiCad의 평판 STEP 내보내기 및 Gerber outline만으로 45° bevel·도금 단면을 형상화하거나 검증한 것은 아니다. 이 요구 도면과 제조사 가공 도면을 함께 사용한다.

## 표준 구조와 견적의 차이

2026-09-06 PCBWay 공개 페이지의 1.0 mm 6층 표는 inner 1 oz이며, 이번 Cu 선택은 계산기의 inner 1 oz 조건과 일치한다. 그러나 **외층 0.0994 mm / core 유전체 0.2500 mm / 중앙 0.1090 mm의 전체 조합은 맞춤 요구**다. 공개 페이지의 custom stackup 절차는 이 단면의 제조 승인이나 가격 확정이 아니다. [PCBWay 현재 적층 안내](https://www.pcbway.com/multi-layer-laminated-structure.html)

현재 저장 fill 기준 모든 내층 잔동률은 60%를 넘는다. 표준을 비교한다면 70% 분류 16번이 해당하며, 단지 외층 간격이 비슷하다는 이유로 저잔동 74번을 선택하지 않는다. 동일 JLC 공정 모델에서 H/Dk만 바꾼 민감도 비교는 아래와 같다. PCBWay 공정의 승인된 임피던스 값은 아니다.

| 단면 | 외층 절연 간격 / Dk | PCIe 기존 폭 Ω | USB 기존 폭 Ω |
|---|---|---:|---:|
| 현재 custom 기준 | 0.0994 / 4.10 | 99.570 | 89.584 |
| PCBWay 표준16의 H/Dk만 대입 | 0.1195 / 4.45 | 103.604 | 92.914 |
| PCBWay 표준74의 H/Dk만 대입 | 0.1055 / 4.45 | 98.978 | 88.976 |

[현재 재견적](manufacturing-estimate.md)의 5/10/20장 **$810.12/$815.33/$825.75**는 계산기 **inner 1 oz / bevel 45°** 관측치다. 이전 30° 관측은 별도 이력으로 보존한다. 새 Cu·bevel은 계산기와 맞지만, 정확한 외층/core/중앙 단면과 완성 접점 공차가 같은 가격으로 수락된 것은 아니다. 이 가격은 **preliminary**이며, 최종 CAM 구조와 검사 조건의 견적 확인이 필요하다.

검토 과정에서 업체 계정 가입·메시지 발송·CAD 업로드·장바구니·발주를 하지 않았다. 새 제조 요구를 승인받기 전의 검토 자료와 최종 출고 검사 결과는 구분한다.
