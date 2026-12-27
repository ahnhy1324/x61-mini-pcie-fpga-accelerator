# B1 인터페이스 벤치 기구 설계 M1

## 현재 조립 · B1.14-M + A3 R4.10-P2D

[B1.14-M 조립](manufacturing/b1-14-monitor.md)은 B1.14 기판에 R28·R29의 값과 품번만 변경했다. 거버·드릴과 133개 실장 위치, STEP 외형을 확인했다. 아래의 기구 도면과 받침은 그대로 사용한다. 카드 C134 측정선을 붙인 상태의 간섭과 소켓 접촉력은 실물에서 확인한다.

[화면에서 받침 높이와 두께 조합 선택](../review/index.html#b1-14) · [B1.14 설계와 검증](manufacturing/b1-14-mini-por.md) · [치수와 부품 간격](../review/b1-cem-release-timer/b1-14-assembly/mechanics.json) · [핑거별 좌표 및 30개 조합](../review/b1-cem-release-timer/b1-14-assembly/fit-check.json)

| JH1과 JM1 · P2D 장착 | JH2와 JC1 · CEM 외형 모형 |
|---|---|
| ![Mini 조립](../review/b1-cem-release-timer/b1-14-assembly/assembly-mini-oblique.png) | ![CEM 조립](../review/b1-cem-release-timer/b1-14-assembly/assembly-cem-oblique.png) |

지그 133개, 카드 296개의 실장 모델을 각 ZIP의 CPL과 대조했다. Pi 5와 받침대를 포함한 조립 STEP을 새로 생성하고 다시 읽어 [Mini 3,703개](../review/b1-cem-release-timer/b1-14-assembly/mini-check.json)와 [CEM 2,846개](../review/b1-cem-release-timer/b1-14-assembly/cem-check.json) 솔리드를 검사했다. 카드의 최저 부품부터 지그 기판까지 3.065 mm, R120과 JM1 사이 1.368 mm, Ø5 mm 머리·와셔와 U30 사이 0.9462 mm다. CEM 모형은 특정 시판 카드와의 적합성을 보증하지 않는다.

아래의 두께·높이 표를 이번 조립에서도 다시 계산했다. 30개 중 18개 조합에서 52개 겹침 조건을 충족했다. 두께 1.0188 mm와 지지 높이 4.40 mm는 이 조건을 충족했다. 1.10 mm는 다섯 높이에서 모두 실패했다. 강체 모델로 접점의 탄성과 압력을 알 수 없다. 카드를 구부려 체결하지 않는다. 실물 두께·자유 안착·접촉 흔적과 전기적 연결을 확인한다.

저장소에는 조립 미리보기와 검사 기록을 두고, 대용량 통합 STEP은 아래 명령으로 만든다. 기판별 STEP은 각 ZIP에 포함된다. 이전 B1.12 조립 STEP은 이전 조합에만 사용한다.

```powershell
python scripts/build_bench_mechanics.py --output build/b114-p2d --carrier-pcb hardware/b1-cem-release-timer/pcie_interface_bench.kicad_pcb --carrier-rfq review/b1-cem-release-timer/B1.14-MINI-POR.zip --card-rfq review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D.zip
if ($LASTEXITCODE) { throw "assembly" }
foreach ($task in 'mini','cem','fit','supports') {
    python scripts/check_b1_p2c_fit.py build/b114-p2d $task
    if ($LASTEXITCODE) { throw $task }
}
```

## 이전 조립 · B1.13 + A3 R4.10-P2C

[통합 검토](../review/index.html#p2-bench) · [Mini 조립 STEP](../review/b1-cem-release-timer/b1-12-assembly/assembly-mini.step.zip) · [CEM 조립 STEP](../review/b1-cem-release-timer/b1-12-assembly/assembly-cem.step.zip) · [명목 치수](../review/b1-cem-release-timer/b1-13-assembly/mechanics.json) · [핑거와 소켓 교차 검사](../review/b1-cem-release-timer/b1-13-assembly/fit-check.json)

| JH1 + JM1 · Mini | JH2 + JC1 · 일반 PCIe |
|---|---|
| ![P2C 장착](../review/b1-cem-release-timer/b1-13-assembly/assembly-mini-oblique.png) | ![Pi를 옮긴 CEM 위치](../review/b1-cem-release-timer/b1-13-assembly/assembly-cem-oblique.png) |
| [상면](../review/b1-cem-release-timer/b1-13-assembly/assembly-mini-top.png) · [3,702개 솔리드 재검사](../review/b1-cem-release-timer/b1-12-assembly/mini-check.json) | [상면](../review/b1-cem-release-timer/b1-13-assembly/assembly-cem-top.png) · [2,846개 솔리드 재검사](../review/b1-cem-release-timer/b1-12-assembly/cem-check.json) |

[B1.13 지그](manufacturing/b1-13-mini-por.md)에서 R69 배선과 U23 등 다섯 품번이 바뀌었다. 지그 STEP의 형상·배치 데이터와 조립 좌표, 기구 간섭 계산을 대조했다. B1.12와 동일해 전체 조립 STEP과 받침 도면은 공용으로 사용한다. 이 모델로 비아나 실크를 검사하지 않는다. 배선 검토에는 B1.13의 Gerber와 PCB를 사용한다.

지그 133개, P2C 295개의 실장 참조를 CPL과 대조했다. 조립 STEP 두 개를 압축에서 다시 풀고 Open CASCADE에서 형상 유효성과 베이스·지그·Pi·카드 위치를 확인했다. Mini 카드 XY 범위는 베이스 기준 27~57 × 148~198.95 mm다. CEM에서는 P2C를 뺀다. 반투명 카드는 공간 예시다. 파란 FFC 경로는 39.0183 mm에 삽입 여유 합계 8 mm를 더했다. 케이블과 CEM 예시 카드는 STEP에서 제외했다. [Pi 5 커넥터 규격](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf#page=6)에 맞춘 실제 FFC의 접점 방향·굽힘·삽입 깊이를 확인한다.

### JM1과 H1·H2 높이 맞춤

[TE 2041262-1 도면](https://www.te.com/en/product-2041262-1.html)의 소켓 모델은 접점과 하우징이 하나의 솔리드다. 기존 조립에서 PCB 하면을 지그 기준 4.35 mm로 놓으면 좌우 턱이 0.025 mm씩 기판과 겹치며 총 교차 체적은 2.2409 mm³다. **이번 시험 모델은 4.40 mm를 사용한다.** 이때 0.9488 mm 유전체 모델의 교차 체적은 0.8494 mm³다. 52개 교차부 각각의 외접 상자가 J1 양면 거버의 0.60 × 2.40 mm 핑거 안에 한 개씩 들어간다. 경계까지 최소 X 여유는 0.225 mm, Y 여유는 0.2276 mm다. 실제 접촉력은 이 수치에서 알 수 없다.

| 카드 외곽 돌출 두께 | 받침 4.350 | 4.375 | 4.390 | 4.400 | 4.410 mm |
|---|---:|---:|---:|---:|---:|
| 0.9000 mm | 26 | 52 | 52 | 52 | 52 |
| 0.9500 mm | 26 | 52 | 52 | 52 | 52 |
| 1.0000 mm | 26 | 26 | 52 | 52 | 52 |
| 1.0188 mm | 0 | 52 | 52 | 52 | 52 |
| 1.0400 mm | 26 | 52 | 52 | 52 | 26 |
| 1.1000 mm | 0 | 26 | 26 | 26 | 26 |

숫자는 분리된 교차부가 대응 핑거에 온전히 들어간 수다. 표에서는 카드 외곽을 동일 두께로 가정해 Z만 바꾸었다. 실제 금도금·마스크의 국소 형상, 베벨, 접점 탄성, 솔더 높이와 PCB 휨은 제외했다. 1.10 mm의 4.40 mm 조건에서는 위쪽에 넓은 겹침이 두 곳 생긴다. 따라서 **1.10 mm 상한에서 장착 호환성은 확인되지 않았다.** 0.95·1.00·1.0188·1.04 mm의 네 표본에서 모두 52개를 만족하는 받침 높이는 표의 4.39 mm와 4.40 mm다. 1.04 mm에서는 4.41 mm로 올리면 26개만 남는다. 이는 조립 전 선별용 계산이다. 업체 공차 보증에 쓰지 않는다.

1. 무전원에서 카드 접점부의 완성 두께를 재고 소켓에 넣는다. 곧게 내렸을 때 H1과 H2 위치에서 카드 하면과 지그 상면 사이 간격을 각각 측정한다. 손으로 누르거나 나사로 당기지 않는다.
2. [선택 부품 목록](../review/b1-cem-release-timer/b1-12-assembly/supports/options.csv)의 Ø4.5 / Ø2.7 mm PEEK 받침 2개와 접착제 없는 절연 필름을 사용한다. [환형 DXF](../review/b1-cem-release-timer/b1-12-assembly/supports/H1-H2-annulus.dxf) · [받침 STEP](../review/b1-cem-release-timer/b1-12-assembly/supports/insulator.step) · [25 µm](../review/b1-cem-release-timer/b1-12-assembly/supports/shim-25um.step) · [50 µm](../review/b1-cem-release-timer/b1-12-assembly/supports/shim-50um.step) · [75 µm](../review/b1-cem-release-timer/b1-12-assembly/supports/shim-75um.step). 50 µm는 명목 조립용이고 75 µm는 두께가 부족한 받침의 보정용이다. 실제 높이를 재서 좌우 각 최대 한 장만 선택한다. 조립 STEP에서는 합산 높이 한 몸체로 표시한다.
3. 받침이 맞지 않으면 선별하거나 높이를 다시 가공한다. 카드가 휘거나 걸리면 체결을 중단한다. 접촉 자국과 핑거 이탈, 키, 단락·도통을 확인한 후 전원을 연결한다. 이 지그의 받침은 X61 내부 장착 높이와 별개다.

명목 최소 간격은 R120과 JM1 사이 1.368 mm, 카드 하단 부품과 지그 기판 사이 3.065 mm, H2 머리·와셔와 U30 사이 0.9462 mm다. U23과 R70의 솔리드 거리는 1.4342 mm다. R69와 H5의 거리 계산은 잘못된 접촉점을 반환해 두 외접 상자의 분리 하한 **26.2 mm 이상**으로 기록했다.

재생성 시 저장소 루트에서 다음 명령을 실행한다. KiCad 9, Open CASCADE 및 VTK를 설치한 Python을 사용한다. 기존 ZIP과 카드 자체의 STEP을 입력으로 쓴다.

```powershell
python scripts/build_bench_mechanics.py --output build/p2c-m1 --carrier-pcb hardware/b1-cem-release-timer/pcie_interface_bench.kicad_pcb --carrier-rfq review/b1-cem-release-timer/B1.13-MINI-POR.zip --card-rfq review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2.zip
foreach ($task in 'mini','cem','fit','supports') {
    python scripts/check_b1_p2c_fit.py build/p2c-m1 $task
    if ($LASTEXITCODE) { throw $task }
}
```

## 이전 조립 이력과 공통 베이스

이전 B1.11 통합 실장과 B1.10 리셋 대조군의 Mini 조립에는 A3 NTC 초도판을 사용한다. 조립 모델의 부품 286개를 견적 ZIP의 실장 좌표 목록과 대조했다. [A3 NTC 카드 단독 STEP·실장 자료](../review/a3-ntc-push-pull/A3-NTC-FIRST-ARTICLE-RFQ.zip)

캐리어 PCB, Raspberry Pi 5 한 대, 짧은 PCIe FFC, Mini Card 지지대와 일반 PCIe 카드 브래킷 클램프를 하나의 베이스에 배치했다. Pi는 시험 경로에 따라 **MINI 또는 CEM 고정 위치로 옮긴다**. 두 위치는92mm 떨어져 있고 각각의 JH 입력에50mm 이하 케이블로 연결한다. 카드·FFC 교체는 Pi와 DUT 전원을 모두 끈 상태에서 한다.

실제 형상은 [기구 생성기](../scripts/build_bench_mechanics.py)가 만들며, KiCad 원본 PCB는 읽기만 한다. [베이스 도면](../review/3d/bench-mechanics/baseplate-drawing.svg), [기구 데이터](../review/3d/bench-mechanics/mechanics.json), [홀 좌표 CSV](../review/3d/bench-mechanics/baseplate-hole-table.csv)를 함께 제공한다.

B1.4에서는 캐리어의 새 Mini 감시 부품을 장착 A3, 체결 외형 및 FFC 공간과 대조했다. 커넥터 6개의 STEP 형상과 위치는 B1.3과 일치했다. 아래 베이스와 브래킷의 전체 조립 STEP은 B1.2 기준이며 B1.4 캐리어 STEP은 별도 ZIP에 수록했다. [B1.4 명목 간격](data/b1-mini-mechanical.json) · [B1.4 캐리어와 STEP](manufacturing/b1-mini-monitor.md)

B1.5의 기본 및 AUX 선택 실장에서 새 저항과 기존 부품·Ø6 mm 체결 외형의 명목 간격을 확인했다. [B1.5 STEP 검증](data/b1-aux-mechanical.json) · [B1.5 캐리어 및 조립 STEP](manufacturing/b1-aux-monitor.md)

## B1.11 통합 실장 전체 조립

통합 옵션의 캐리어 부품 **127개**와 A3 NTC의 부품 **286개**를 각각 배치 좌표 파일의 참조 번호와 대조했다. 두 소켓, 두 FFC 입력과 여섯 체결홀의 보드 기준 좌표는 B1.11 기본형과 일치했다. M1 베이스의 22개 구멍과 190 × 235 × 3 mm 외형도 기존 도면을 그대로 사용한다. 두 전체 STEP을 다시 불러와 베이스와 브래킷을 포함한 외형의 범위가 X 0–190 mm, Y 0–235 mm, Z −8–153 mm로 일치하는 것을 확인했다. [B1.11 통합 실장 제조 자료](manufacturing/b1-11-populations.md) · [조립 검토 화면](../review/index.html#b1-11-cem-release)

| 확인 위치 | 명목 STEP 최소 간격 |
| --- | ---: |
| 하면 R66과 베이스 상면 / H4 Ø6 mm 지지대 | 9.5708 / 5.0946 mm |
| 상면 C30과 H4 Ø6 mm·높이 2.4 mm 나사 머리 외형 | 1.0804 mm |
| 상면 U22와 H4의 Ø16 mm 수직 공구 외형 | 1.365 mm |
| U22와 R67 / 옵션 저항 R47과 U11 | 1.3500 / 1.2803 mm |
| A3 R120과 Mini 소켓 JM1 / A3 U30과 H2 Ø5 mm 머리 외형 | 1.2007 / 0.9462 mm |
| A3 U45 / TH1과 캐리어 PCB 상면 | 3.445 / 3.915 mm |

FFC는 두 Pi 고정 위치 모두 삽입분 8 mm를 포함해 **47.0183 mm**를 할당했다. 50 mm 길이에서 남는 명목 여유는 **2.9817 mm**다. 무전원 조립에서 케이블 두께·접점 방향·삽입 깊이와 래치 접근성을 확인한다. JM1의 단일 솔리드 모델은 A3 삽입부 라미네이트와 2.2478 mm³ 겹친다. 실제 소켓의 접점 자국과 착좌 상태를 확인한다. CEM 그림 속 반투명 카드는 짧은 카드의 공간 확인용이며, 실제 카드의 브래킷 체결과 하중은 시제품에서 확인한다. [Pi 5 FFC 규격](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf#page=8)

- Mini 조립 [STEP ZIP](../review/b1-cem-release-timer/mechanics/assembly-mini.step.zip) · [사시도](../review/b1-cem-release-timer/mechanics/assembly-mini-oblique.png) · [평면도](../review/b1-cem-release-timer/mechanics/assembly-mini-top.png)
- 일반 PCIe 조립 [STEP ZIP](../review/b1-cem-release-timer/mechanics/assembly-cem.step.zip) · [사시도](../review/b1-cem-release-timer/mechanics/assembly-cem-oblique.png) · [평면도](../review/b1-cem-release-timer/mechanics/assembly-cem-top.png)
- [부품 간격·체결·FFC 계산](../review/b1-cem-release-timer/mechanics/mechanics.json) · [캐리어 제작비 추정](manufacturing/b1-11-quote.md)

## B1.10 전체 조립

Mini 위치에 **A3 NTC 견적 ZIP의 286개 실장 STEP**과 **B1.10 공정 검토 ZIP의 캐리어 STEP**을 사용했다. A3의 Ø2.60 mm 체결홀과 B1.10 H1/H2 두 중심은 일치한다. JM1과 카드 부품의 최소 간격은 R120 쪽 **1.2007 mm**, H2에서 Ø5 mm 나사 머리·와셔 외형과 U30 간격은 **0.9462 mm**다. 새 열 보호 부품 16개 중 캐리어 기판 상면에 가장 가까운 것은 U45로 **3.445 mm**다. TH1은 같은 기준에서 **3.915 mm**이며 R173과 가장 가까운 캐리어 부품 JU1의 명목 거리는 **7.8387 mm**다. JM1 공급사 모델은 하나의 솔리드이며 삽입부에서 카드 기판과 2.2478 mm³가 겹친다. 접점 이동, 삽입 자국과 체결 후 휨은 실물에서 확인한다. [NTC 장착 STEP](../review/b1-12v-monitor/mechanics/assembly-mini.step.zip) · [Mini 간격 산출값](../review/b1-12v-monitor/mechanics/mechanics.json) · [검토 화면](../review/index.html#b1-12v-monitor)

CEM 조립에는 Pi 5, B1.10 캐리어, 베이스와 브래킷을 포함한다. 캐리어 하면 감지부와 베이스의 최소 간격은 U20 아래 **8.2708 mm**이고 Ø6 mm 스탠드오프까지는 U19–H4 사이 **27.0382 mm**다. FFC 경로의 명목 할당은 Mini와 CEM 모두 **47.0183 mm**다. 50 mm 이하의 90 Ω FFC 조건과 실제 커넥터 삽입 길이를 조립 때 확인한다. [CEM 전체 STEP](../review/b1-12v-monitor/mechanics/assembly-cem.step.zip) · [CEM과 베이스 간격](../review/b1-12v-monitor/mechanics/mechanics.json) · [Pi 5 FFC 사양](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf#page=8)

하면으로 옮긴 C27에서 베이스플레이트까지는 **9.5208 mm**, 인접 U18 STEP 형상까지는 **0.7614 mm**다. B1.10 Mini·CEM 조립에 새 C27 위치와 상면 U13의 SOT-23-6 모델을 반영했다. 실제 U13의 높이 상한은 1.45 mm다. [TI DBV 패키지 도면](https://www.ti.com/lit/ds/symlink/sn74lvc1g57.pdf#page=33)

## B1.9 전체 조립과 JG1 작업 공간

현행 B1.9 캐리어를 같은 베이스에 올려 저상형 A3와 Pi 5의 Mini 위치, Pi 5와 브래킷의 CEM 위치를 각각 조립했다. FFC의 명목 할당 길이는 양쪽 모두 **47.0181 mm**이며 50 mm 케이블의 삽입분을 포함한다. 일반 PCIe 렌더의 반투명 카드는 DUT 공간 확인에 쓰는 외형이다. STEP에는 실제 캐리어·브래킷·베이스·Pi가 들어 있으며 케이블은 이미지에서 경로로 표시했다. [Mini 전체 STEP](../review/b1-source-power-good/mechanics/assembly-mini.step.zip) · [CEM 전체 STEP](../review/b1-source-power-good/mechanics/assembly-cem.step.zip) · [검토 화면](../review/index.html#b1-source-power-good)

JG1의 XH 플러그 체결 높이는 보드 상면 기준 9.8 mm다. 상면에서 20 mm까지 위로 뽑는 작업 공간과 가까운 보드 바깥쪽으로 전선을 빼는 공간을 잡았다. 명목 STEP에서 두 공간의 가장 가까운 실장 부품은 JP2다. 두 공간과 JP2 사이의 최단 간격은 각각 **2.48 mm**와 **3.35 mm**다. 플러그를 잡는 손·공구, 실제 전선 굽힘과 적용할 커버 높이는 조립 시 확인한다. [기구 검사 수치](../review/b1-source-power-good/mechanics/mechanics.json) · [JST XH 조립 치수](https://www.jst.com/wp-content/uploads/2021/01/eXH-new.pdf#page=1)

Mini 조립에서 A3와 JM1 사이의 최근접 실장품은 R120이며 명목 간격은 1.20 mm다. H2의 나사 머리·와셔 외형과 U30 사이에는 0.946 mm가 있다. JM1 공급사 STEP을 하나의 솔리드로 읽으면 A3 삽입부와 2.248 mm³가 겹친다. 접점의 변형량과 카드를 눕히는 삽입 동작은 이 모델에서 측정할 수 없어, 카드 끝까지 삽입한 상태의 접점 자국·체결·휨을 실물에서 확인한다. [Mini 삽입 검사 항목](a3-b1-bring-up.md#1-전원-연결과-기준-dut-확인)

## 부품과 제조 도면

| 품목 | 설계 | 파일 |
|---|---|---|
| M1 베이스플레이트 | 6061-T6,190×235×3mm | [STEP](../review/3d/bench-mechanics/baseplate-M1.step), [DXF](../review/3d/bench-mechanics/baseplate-M1.dxf) |
| M2 브래킷 지지대 | 5052-H32, 폭30·높이150·발25mm, 판3mm·내측 bend R3 | [STEP](../review/3d/bench-mechanics/upright-M2.step), [도면](../review/3d/bench-mechanics/bracket-drawing.svg) |
| M3 슬라이딩 jaw | 6061-T6,40×15×30mm 소재,6mm 벽, M4 고정2개·M3 상부 slot | [STEP](../review/3d/bench-mechanics/jaw-M3.step) |
| 캐리어 지지 | M3 female/female spacer10mm, 외경 또는 대변6mm,4개 | H3…H6 |
| Pi 지지 | M2.5 spacer10mm, 외경5mm,4개를 선택 위치에 설치 | MINI-P1…P4 또는 CEM-P1…P4 |
| Full-Mini 지지 | PEEK 또는 절연 spacer, Ø4.5 / Ø2.7 mm 2개, P2C의 명목 조립 높이 4.40 mm, 실물 선별 | H1/H2, M2 관통 나사·절연 와셔·너트 |
| 바닥 받침 | M4 고정 rubber foot, 명목 높이8·외경12mm,4개 | F1…F4 |
| 케이블 고정 | M3로 고정하는 strain-relief anchor | T1…T4; FFC stiffener/latch에는 하중을 걸지 않음 |

베이스의 XY 기준은 좌측 아래이며 도면의 수치는 mm다. 홀 중심공차 ±0.10mm, 홀 지름 +0.10/0, 두께3.00±0.15mm, 평탄도0.3mm, 외곽 모서리는0.2–0.4mm deburr를 지정했다. Pi의 각 고정점은2.8×4.8mm 장공으로 x방향±1mm 조절된다. 와셔를 사용해 슬롯을 충분히 덮고, Pi PCB에 spacer가 평평하게 닿은 상태에서 체결한다.

M2는 **성형 후 STEP 형상**이 기준이다. K=0.40 및 Ri3로 계산한 전개 길이169.597mm는 reference이며, 실제 절곡 공구·springback에 맞는 전개 보정은 가공업체의 공정값을 사용한다. 조립물의 높은 수직판을 단지 소켓에 매달지 않고 베이스에 M4 두 점으로 체결한다. M3 jaw의 내부 가공 필렛은 체결면과 상부 slot을 침범하지 않는 범위에서 공구 반경으로 추가할 수 있다.

체결용 기본 BOM은 캐리어용 M3×6 나사 8개, Pi용 M2.5×6 나사 8개, Mini 고정용 M2 관통 나사·양면 절연 와셔·너트 2조, M2 베이스 고정용 M4×16 나사·너트 2조, jaw 고정용 M4×16 나사·너트 2조, DUT flange용 M3 나사·와셔·너트 1조다. Pi와 PCB에는 절연 와셔를 사용하고 제조사 허용 토크를 따른다. 실제 나사 길이는 선택한 와셔·너트 두께와 spacer의 유효 암나사 깊이를 확인해 최종 발주한다. 베이스를 신호 접지에 임의로 연결하지 않는다.

## 실제 PCB와 Pi 기준

캐리어의 현재 외곽은 KiCad 좌표(60,60)–(210,168),150×108mm다. M3 고정홀은(64,64),(206,64),(64,164),(206,164)다. JH1=(82,153), JH2=(174,153), JC1=(195,137), JM1=(82,132)이며 원본을 옮기지 않았다. 베이스 좌표 변환은 `X=x_KiCad−40`, `Y=280−y_KiCad`다. 베이스 상면 z=3, 캐리어 하면 z=13, 상면 z=14.6mm다. 부품 pin·solder tail은10mm spacer 아래 공간으로 빠진다.

Pi의 공식 기구 도면은85×56mm PCB와58×49mm 고정홀 간격을 제공한다. 홀 중심은 Pi 원점에서x=3.5/61.5, y=3.5/52.5mm다. 공식 STEP을 z축−90° 회전시켜 PCIe 포트가 캐리어를 바라보게 했다. 모델의 J20 접점군 중심 y=30.0mm, 측면 x≈3.0mm 및 실제 connector 상면 z=5.286mm를 배치 기준에 사용했다. 모델의 board 하면 z≈0.03mm를10mm spacer 상면에 맞췄다. [Pi 5 공식 기구 도면](https://datasheets.raspberrypi.com/rpi5/raspberry-pi-5-mechanical-drawing.pdf), [공식 모델 배포 페이지](https://pip.raspberrypi.com/categories/892-raspberry-pi-5).

Pi 원본은 [공식 STEP ZIP](../review/3d/bench-mechanics/vendor/pi5-official-step.zip)으로 보관하며, 제공된 [MIT 라이선스와 정확도 안내](../review/3d/bench-mechanics/vendor/PI5-LICENSE.txt)를 유지한다. 이 문서의 spacer 치수는 프로젝트의 설계값이다. Pi 제조사는 도면·모델을 참고 형상으로 제공하고 생산용 적합성 보증을 하지 않으므로, 고정 슬롯과 실제 보드의 시험 조립으로 그 편차를 흡수한다. 모델 원본을 정확한 치수 공차 보증서로 취급하지 않는다.

STEP의 PCB solid에서 반지름 1.35 mm 원통면을 추출해 네 고정홀을 직접 대조했다. 모두 공식 도면의 좌표와 일치한다. 명목 배치에서 Pi 최저 모델 형상과 베이스 상면 사이 여유는 8.52 mm, 캐리어 최저 모델 형상은 6.3002 mm다. KiCad 기본 STEP은 copper·solder mask를 생략하여 dielectric body가 캐리어 1.4942 mm, 카드 0.9488 mm로 나온다. 이는 완성 PCB 명목 두께 1.6 / 1.0 mm와 구분해야 하며, body 두께를 제조 지시값으로 사용하지 않는다.

## 50mm FFC 경로

[경로 단면 도면](../review/3d/bench-mechanics/ffc-route-drawing.svg)은 Pi의 수직 삽입과 FH12의 수평 삽입 사이에 R6mm 세 곳을 둔다. 현재 명목 모델에서 외부 중심선은 약39.02mm이고 양쪽 삽입용8mm를 합쳐 약47.02mm다.50mm 케이블에서 남는 약2.98mm는 명목 connector datum·슬롯 조절과 곡선 형상 여유다. 측정 없이 케이블을 잡아당겨 남는 길이를 없애지 않는다.

필요 케이블은16극0.5mm pitch, **양 끝 반대 면 접점**, ground plane을 포함한90Ω±10% 제어 임피던스, 길이50mm 이하의 PCIe용 FFC다. 동일 면 접점·카메라용 범용 FFC를 임의 대체하지 않는다. 정확한 삽입 깊이·stiffener 두께·접점 방향과 pin1 연속성은 선택 케이블 도면과 양쪽 커넥터로 확인한다. 경로의 R6는 이 베이스의 설계 목표이며 케이블 제조사의 최소 굽힘 반경 보증을 대신하지 않는다. [Raspberry Pi PCIe 커넥터·FFC 규격](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf), [Hirose FH12-16S-0.5SH(55)](https://www.hirose.com/ko/product/p/CL0586-0531-4-55).

조립 이미지의 파란 ribbon은 이 중심선을 따른 **배선 공간 모델**이며 선정 케이블의 제조사 CAD가 아니다. 두 경로의 cable 계산은 동일하며, 하나의 케이블과 Pi만 설치한다. JH latch 위쪽과 Pi J20 위에는 손가락·플라스틱 공구가 접근할 수 있는 공간을 남긴다. USB/Ethernet/HDMI 케이블은 남쪽·옆쪽으로 나가며 베이스 외곽으로 최소30mm의 추가 서비스 공간을 확보한다. Pi CPU/냉각기 위쪽은 덮지 않고, 높이30mm까지 FFC가 차지하는 좁은 통로에는 팬 케이블·probe를 걸치지 않는다.

첫 조립에 사용할 케이블 후보는 **Raspberry Pi M.2 HAT+ 표준형 SC1166에 동봉된 PCIe 리본**이다. 제조사 제품 정보에서 동봉을 확인했다. 국내 유통사 표시는 약 **1.7만원**으로 HAT 보드를 포함한다. 입고품에서 전체 길이와 JH 하접점의 0.30 mm 삽입부 호환성을 확인하고, 양쪽 래치 체결 후 두 Pi 위치 모두 케이블에 장력이 걸리지 않는지 확인한다. Pimoroni PCIe Pipe 50 mm는 판매처 도면의 16→18 접점이 B1의 16→16 연결과 달라 구매 대상에서 제외했다. [공식 M.2 HAT+](https://www.raspberrypi.com/products/m2-hat-plus/) · [국내 SC1166 유통](https://kr.element14.com/raspberry-pi/sc1166/raspberry-pi-m-2-hat-board/dp/4263070) · [Hirose JH 규격](https://www.hirose.com/ko/product/p/CL0586-0531-4-55) · [16→18 접점 제품 정보](https://www.pishop.us/product/pcie-flex-cable-for-nvme-base-and-raspberry-pi-5-pcie-pipe-50mm/)

## DUT 지지와 접근

Full-Mini 지지는 JM1 기준 x=±12.1 mm, y=−48.05 mm의 H1/H2를 사용한다. TE 2041262-1의 카드 중심면은 캐리어 상면에서 명목 4.85 mm다. 1.00 mm 카드의 절반을 빼면 지지면 4.35 mm가 된다. 실제 카드를 먼저 삽입한 후 두 받침에 평행하게 내려앉는지 본다. 4.35±0.05 mm 받침은 이전 판본 기준이다. P2C에서는 위의 높이 맞춤 절차를 사용한다., 소켓과 실장 높이 및 완성 카드 두께를 측정해 필요하면 받침 높이를 맞춘다. [TE 52극 소켓 치수표](https://static6.arrow.com/aropdfconversion/19ee360ad38c4606e8df1da0e81371830c05ff04/608253314291809608246538949622eng_ds_8-1773459-7_express_mini_card_qrg_0816.pdf#page=3) · [Mini Card 기구 규격 그림 2-3 및 2-6](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=15)

A3의 두 Ø2.60 ±0.10 mm 홀과 B1의 Ø2.70 mm 홀은 명목 중심이 일치한다. A3 홀 지름 하한 2.50 mm에서 M2.5 나사의 반경 여유는 0 mm이고, M2는 **0.25 mm**다. 이는 홀의 위치 오차를 적용하기 전 값이다. B1 CAD에서 `M2.5 SUPPORT`로 보이는 표기는 Ø2.70 mm 홀을 가진 풋프린트 이름에 따른다. 벤치에 장착할 때는 M2 체결부를 사용한다. 카드 상면의 머리·절연 와셔는 지름 5.0 mm, 합계 높이 2.4 mm 이내로 선정한다. 캐리어 하면의 너트·와셔·나사 끝은 지름 5.0 mm, 높이 3.0 mm 이내로 맞춘다. 카드를 누르거나 당겨 정렬하는 데 나사를 사용하지 않는다.

모델의 카드 끝은 JM1 입구 형상을 기준으로 4.50 mm 들어간다. 제조사 STEP에서 JM1 접점과 하우징을 하나의 solid로 제공한다. 이전 조립의 A3 라미네이트와 이 solid가 **2.2478 mm³** 겹치므로, 이 구간의 실제 접점 압축과 삽입 간섭 여부는 무전원 시험 조립으로 확인한다. 삽입 자국과 키의 맞물림을 조사하고, 두 받침을 체결하기 전후 카드가 휘지 않는지 확인한다. USB-C는 카드를 분리한 외부 시험에서만 연결한다. [TE 제품 도면](https://www.te.com/en/product-2041262-1.html) · [STEP 치수 대조](../review/3d/bench-mechanics/mechanics.json)

| 확인 위치 | STEP의 최소 간격 | 가장 가까운 부품 |
|---|---:|---|
| JM1과 A3 실장 부품 | 1.201 mm | R120 |
| H1 상면 머리·와셔 외형 | 1.144 mm | U9 |
| H2 상면 머리·와셔 외형 | 0.946 mm | U30 |
| H1/H2 받침과 A3 실장 부품 | 1.295 / 1.684 mm | R133 / C130 |

일반 PCIe 카드는 **자신의 원래 I/O 브래킷** 상단 flange를 M3 jaw에 고정한다. M4 볼트 두 개를12mm 간격으로 수직 슬롯에 조여 높이를 맞추고, jaw 상부3.5×19.5mm 장공으로 flange 위치를 조절한다. 비표준 카드의 나사·탭 위치를 소켓에 맞춰 힘으로 휘지 않는다. 지지대는 소켓 밖에 고정되어 소켓 납땜부에 브래킷 하중이 집중되는 것을 줄인다.

도면은 짧고 가벼운 DUT를 위한 초기 fixture다. 물리 x16 소켓이라는 이유로 full-length GPU나 무거운 방열판을 가진 카드까지 기구 정격을 부여하지 않는다. 실제 카드의 중심과 무게를 선정한 뒤 필요하면 별도 끝단 받침을 추가한다. 초기 검증은 카드 중심 방향으로1N 횡하중을 가하고 체결부 미끄러짐·영구변형·소켓 하중을 확인한다. 알루미늄 탄성계수70GPa, 폭30·두께3·길이150mm의 이상적인 고정단 beam 근사에서는 끝단 처짐 약0.24mm지만, 실제 bracket·bolt·base 결합의 합격 판정은 이 단순 계산만으로 하지 않는다.

CEM 이미지의 반투명 판은 높이111.15mm·두께1.6mm의 표준 높이 참고와 프로젝트가 선택한 길이160mm의 **공간 확인용 외형**이다. 실제 DUT나 카드 bracket을 선정했다고 표시하지 않으며, 물리 조립 STEP에서는 제외한다. PCI-SIG의 상단 고정 영역을 참고하여 지지 부품이 카드 부품면을 누르지 않게 한다. [PCI-SIG Board Design Guidelines, slide25](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/639/7851.PCIe_5F00_designGuides.pdf).

## 조립 산출물과 검증 범위

- [MINI 위치 조립 STEP ZIP](../review/3d/bench-mechanics/assembly-mini.step.zip), [앞사선 이미지](../review/3d/bench-mechanics/assembly-mini-oblique.png), [평면 이미지](../review/3d/bench-mechanics/assembly-mini-top.png)
- [CEM 위치 조립 STEP ZIP](../review/3d/bench-mechanics/assembly-cem.step.zip), [앞사선 이미지](../review/3d/bench-mechanics/assembly-cem-oblique.png), [평면 이미지](../review/3d/bench-mechanics/assembly-cem-top.png)

조립물은 공식 Pi STEP, 실제 KiCad 캐리어·가속카드 STEP 및 베이스·지지대 solid를 사용한다. 스페이서와 바닥 받침은 명목 형상이다. 나사 머리와 와셔는 체결부 간격 계산에 지정된 외형을 적용했다. 실제 체결·절연·하중, JM1 삽입, 냉각기와 외부 케이블 여유는 시험 조립에서 확인한다.

조립 순서는 베이스에 받침·10 mm spacer·브래킷 지지대를 체결하고, 캐리어와 선택 위치의 Pi를 얹은 뒤, 전원을 끈 상태에서 FFC를 연결하는 순서다. Mini 카드는 소켓에 먼저 삽입한 다음 두 지지점에 고정한다. 일반 PCIe 카드는 소켓에 수직 삽입한 상태를 유지하면서 jaw 높이를 맞추고 원래 브래킷 flange를 체결한다. 소켓 위치를 맞추기 위해 카드 PCB를 구부리지 않는다. 마지막으로 latch 접근성, 카드 분리 동작, 케이블 pin 1, 나사 끝과 PCB 사이 절연 및 외부 케이블 여유를 확인한다.

생성된 M1/M2/M3와 두 조립 compound는 OpenCascade solid 유효성 검사를 통과했다. 22개 베이스 홀의 외곽 여유, Pi 고정홀 좌표, FFC 길이와 네 조립 이미지의 배치를 검토했다. 전 부품의 공차 누적·자동 전체 간섭 검증이나 특정 DUT의 브래킷 체결 시험이 완료됐다는 뜻은 아니다.

재생성은 Python3.12, `cadquery-ocp==7.9.3.1.1`, `vtk==9.6.2`와 KiCad9를 사용한다. `scripts/build_bench_mechanics.py`는 원본 PCB를 수정하지 않고 그때의 STEP을 읽기 전용으로 내보낸다. 커다란 조립 STEP은 ZIP으로 제공해 원본을 추출해 CAD 도구에서 검토할 수 있게 했다.

저상형 A3와 B1.2 기준 캐리어의 MINI/CEM 전체 조립 STEP을 OpenCascade로 검증했다. 베이스 22개 홀, A3 지지점 2개, Pi 고정홀 4개, 양쪽 Pi 배치의 FFC 길이 47.018 mm를 대조했다. B1.9의 캐리어 실장 STEP과 JG1 위치는 현행 제조 검토 ZIP에 있으며 하네스 굽힘 공간은 조립 검증 항목이다. [B1.2 기구 측정 데이터](../review/3d/bench-mechanics/mechanics.json) · [B1.9 실장 STEP ZIP](../review/b1-source-power-good/B1.9-CEM-ENGINEERING.zip)
