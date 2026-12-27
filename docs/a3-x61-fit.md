# A3 X61 WWAN 장착 검토

## P2E E.1 장착 검사

[양면 도면](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2E-fit.svg) · [검사 STEP](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2E-clearance.step) · [301곳 실측표](manufacturing/a3-p2e-clearance.csv) · [모델·공차와 판정 근거](data/a3-p2e-fit.json) · [계측 절차](manufacturing/a3-p2e-start.md)

E.1 조립품 300개를 대조했다. 새 D6·R185·U48·C175는 각각 STEP과 데이터시트 외형의 합집합을 사용했다. 접점 끝단에서 가장 가까운 새 부품은 R185로 12.185 mm 떨어져 있다. 검사 공간은 U48 위 0.915 mm, USB-C 아래 0.5512 mm다. 하단 R120의 마스크와 5.60 mm 가정선 사이는 0.195 mm다. 실측값은 아직 없다.

## P2D D.2 장착 검사

[양면 도면](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D-fit.svg) · [검사 STEP](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D-clearance.step) · [실측 양식](manufacturing/a3-p2d-clearance.csv) · [CN10 전원과 기구 검토](manufacturing/a3-p2d-cn10.md)

D.2 조립품 296개를 양면 297곳에서 검사했다. 접점, 키와 체결홀은 M1.2와 일치한다. 상면 Q1 몸체는 접점 끝에서 5.265 mm, 하면 R120은 5.840 mm다. 0.20 mm 여유를 포함한 하면 U22 필요 공간은 1.485 mm, J3은 0.5512 mm다. 실제 X61의 하우징과 나사 간격은 미측정이다.

## R4.10-P2C 리셋 시험판

P2 조립 STEP의 실장품 295개를 PCB와 BOM·CPL에 대조했다. J3이 양면에 걸쳐 검사 위치는 296곳이다. M1.2의 접점 52개, 삽입부 외곽 13개와 비도금 체결홀 두 곳을 P2 거버·드릴에 대조했다. 접점 외 가장 가까운 마스크·페이스트는 상면 Q1 5.290 mm, 하면 R120 5.795 mm다. 부품 몸체의 첫 위치는 Q1 5.260 mm, R120 5.840 mm다. P2의 부품 배치 검사 기준인 상면 4.20 mm, 하면 5.60 mm를 모두 만족한다. 수치는 카드 접점 끝단 기준이다.

[양면 장착 검사 도면](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2-fit.svg) · [공간 확인용 STEP](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2-clearance.step) · [측정표](manufacturing/a3-reset-p2-clearance.csv) · [계산과 형상 근거](data/a3-reset-p2-fit.json)

| 위치 | 모델 돌출 높이 | 검사 여유 0.20 mm 포함 |
|---|---:|---:|
| 상면 FPGA U1 | 1.8454 mm | 2.0454 mm |
| 상면 비교기 U7 | 1.535 mm | 1.735 mm |
| 상면 USB-C J3 | 1.665 mm | 1.865 mm |
| 하면 USB-C J3 | 0.3512 mm | 0.5512 mm |
| 하면 U22 | 1.285 mm | 1.485 mm |
| 상면 C7·C8·C9·C11·C16·C17·C18 및 하면 C20·C23·C24·C25·C34 | 1.085 mm | 1.285 mm |
| 상면 C12·C13 | 1.035 mm | 1.235 mm |
| 하면 C96 | 0.985 mm | 1.185 mm |

0603 커패시터 15개는 STEP의 공칭 몸체와 제조사 최대 외형을 겹쳐 더 넓은 쪽을 채택했다. [Murata 10 µF](https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM188Z71A106KA73-01A.pdf#page=2)와 [47 µF](https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM188R60J476ME15-01A.pdf#page=2)는 1.80 × 1.00 × 1.00 mm, [삼성 22 µF](https://product.samsungsem.com/mlcc/CL10A226MPCNUB.do)는 1.85 × 1.05 × 0.95 mm, [4.7 µF](https://product.samsungsem.com/mlcc/CL10A475KP8NNN.do)는 1.70 × 0.90 × 0.90 mm다. 각 부품의 회전 방향과 STEP의 실장면 오프셋 0.085 mm를 적용했다. 같은 면 몸체 사이의 XY 간격은 C8과 C9가 0.600 mm, C17과 C18이 0.520 mm, 15개 중 가장 가까운 C24와 C82가 0.455 mm다. 실장 오차, 필렛, PCB 휨은 별도다.

- [오른쪽 체결부 변경 전후](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2-interfaces.svg)에서 TP14와 TP12, O1과 V5를 옮겼다. 오른쪽 상면 실크에서 Ø5.80 mm 원까지의 최소 간격은 0.350 mm, 5.80 mm 사각형까지는 0.330 mm다. TP14의 노출 패드는 사각형에서 0.550 mm 떨어져 있다. 양면 모두 접점과 체결부에 부품 배치 검사를 적용했다. 나사 중심이 최대 0.20 mm 편심된다는 가정에서 보드 외곽까지 원형 지지면 한도는 지름 5.40 mm다. 실제 나사와 와셔의 지름과 편심은 실측한다.
- 상면과 하면 모두 상면에서 내려다본 좌표다. 간섭 검사용 STEP은 여유 공간을 직육면체로 나타낸다. 실제 조립은 설계 ZIP의 `Assembly/P2.step`에서 확인한다. J3 셸과 기판 자체의 교차 체적은 0 mm³다. 하부 절연재·섀시와의 여유와 삽입 중 간섭은 실물 X61에서 확인해야 한다. X61에 장착한 상태로 USB-C 케이블을 연결하지 않는다.
- 저장소 루트에서 Open Cascade와 Gerbonara가 있는 Python으로 `python scripts/check_a3_reset_fit.py --kicad-python <KiCad의_python.exe>`를 실행한다. R4.10에서 보완한 여섯 부품 중 네 개는 품번과 실장 위치·방향·면을 확인한 뒤 최대 외형을 유지했다. C144는 같은 0402 계열의 동일한 외형을 적용하고 C24는 새 0603 몸체로 검사했다. 다른 부품은 모델과 보유 도면을 기준으로 하며 납 필렛과 실장 편차는 별도다.

## R4.10과 M1.2 실장 검사

**판정은 도면상 F1 삽입부 통과, X61 실물 장착 미확인이다.** R4.10의 조립 STEP과 BOM·CPL·PCB에서 실장품 294개를 대조했다. USB-C J3은 양면을 따로 검사한다. M1.2와 A3의 금도금 접점 52개, 삽입부 외곽 13개, 체결홀 두 곳이 Gerber와 드릴에서 일치한다. M1.2는 무부하 접점 확인용이며 부품 높이나 부하 전류는 확인할 수 없다.

[양면 검사 도면](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-fit.svg) · [간섭 검사 STEP](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-clearance.step) · [부품별 실측 기록표](manufacturing/a3-ntc-r4-clearance.csv) · [좌표·각도·근거 데이터](data/a3-ntc-r4-fit.json) · [M1.2 계측 절차](manufacturing/x61-cn10-probe.md)

![저항 이동과 In5.Cu의 전후 거버](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-edge.svg)

### 소켓에서 가장 가까운 위치

치수는 삽입 끝단에서 카드 안쪽으로 잰 mm다. [Mini Card Rev 1.2 그림 2-7](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=19)의 F1은 하면 5.10, 상면 3.20 및 키 주변 4.20이다. **하면 5.60은 소켓이 0.50 더 깊을 경우를 따져 본 가정**이다. 해당 FRU의 소켓 치수는 측정 전이다.

| 면과 부품 | R4.6 마스크 | R4.10 동박 패드·마스크·페이스트 | 본체 검사 외곽 | KiCad 풋프린트 전체 외곽 | 5.60 가정 시 개구 여유 |
|---|---:|---:|---:|---:|---:|
| 상면 최단 | R5 4.830 | Q1 5.290 | 5.265 | 5.065 | 상면 기준 적용 |
| 하면 R120 | 5.630 | 5.795 | 5.840 | 5.620 | 0.195 |
| 하면 R22 | 5.630 | 6.035 | 6.290 | 5.860 | 0.435 |
| 하면 U22 | 6.370 | 6.370 | 5.970 | 5.580 | 0.770 |

- 하면에서 접점 외에 가장 가까운 마스크·페이스트 개구는 R120이다. 5.10 대비 여유는 **0.695 mm**다. 상면은 Q1이 가장 가깝다. 옮긴 R5는 마스크 5.430 mm, 최대 몸체 5.710 mm, 조립 외곽 5.255 mm다. Q1의 마스크는 끝단에서 5.290 mm, 최대 본체는 5.265 mm 떨어졌다. 본체 상단은 기판 표면 기준 계산상 0.485 mm이며 조립 검사 여유 0.20 mm를 더해 0.685 mm가 필요하다. 동박 수치는 부품 단자의 패드이며 연결 트랙은 제외했다.
- U22의 풋프린트 전체 외곽은 5.60 가정선과 0.020 mm 겹친다. 조립·실크를 포함한 범위다. 본체 한계와 개구는 각각 0.370 mm, 0.770 mm 떨어진다. 납 필렛, 보드 모따기, 위치 공차와 삽입 중의 하우징 간섭은 실물에서 확인한다.
- 소켓 입구에서는 R22와 R120을 옮기고 USB_JTAG_OE_N의 Ø0.15 mm 도금홀을 (104.64, 114.15)로 옮겼다. 별도로 R171은 상면으로 옮겨 접점 끝에서 본체까지 8.390 mm를 확보했다. R25와 SPI 도금홀 두 곳도 이동했다. 이전 드릴이나 CPL을 섞지 않는다. [Git의 R4.6과 대조한 변경량](data/a3-ntc-r4-edge.json)
- 0·2·5·10·15·20·25·30°에서 하부 턱 윗면이 라미네이트 하면에 닿는 예를 계산했다. JSON의 null은 그 각도에서 본체가 가정한 턱 높이 위에 있는 경우다. 실제 회전축과 턱 높이, 키·몸체·납의 이동 궤적은 FRU의 단면으로 따로 본다.

### 체결과 높이

1. 전원을 분리하고 M1.2의 키와 양쪽 체결홀로 기준을 잡는다. X61 슬롯의 체결축, 부품 공간, 소켓 깊이와 높이를 기록한다. 옵션 37·39·41·43번을 확인하기 전에는 A3를 장착하지 않는다.
2. [R4.10 ZIP](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4.zip)의 조립 원본은 `Assembly/RAMP.step`이다. 위의 별도 검사 STEP은 상·하면에 0.20 mm씩의 검사 여유를 더한 직육면체 295개를 담고 있다. 두 파일의 좌표계는 같다. Open CASCADE로 검사 STEP을 다시 열어 295개 형상의 위치와 크기를 대조했다. 도면은 양면 모두 위에서 본 방향이다.
3. 각 라미네이트 면부터 상면 U1은 2.0454 mm, 하면 U22는 1.485 mm, USB-C 셸은 위 1.865 mm와 아래 0.5512 mm의 빈 깊이를 우선 확인한다. J3 모델과 기판의 교차 부피는 0 mm³다. X61에서는 USB-C 케이블을 꽂지 않는다. 기존 패키지 도면, 실장 모델 및 6개 커패시터 최대 외형을 반영했다. 0805는 BOM의 저상형 도면을 적용했다. 도면이 없는 부품은 공칭 STEP이므로 실물로 확인한다. [U47 DRY 패키지 도면](https://www.ti.com/lit/ds/symlink/tps3895.pdf#page=33)의 높이 0.60 mm와 STEP 0.63 mm 중 큰 쪽을 적용했다.
4. Ø5.80 mm 원형 체결부에서 왼쪽 하면 R133까지 0.143 mm, 오른쪽 상면 D5까지 0.178 mm가 남는다. 실크는 최소 0.179 mm, 5.80 mm 정사각형 안의 8층 동박 면적은 0이다. 축이 0.20 mm 치우치고 받침이 기판 밖으로 나오지 않는 예의 받침 외경 한계는 Ø5.40 mm다. 나사 머리와 와셔 실측 외경을 각각 확인한다.

---

## A3 NTC 초도판 장착 검사

이전 286개 부품 NTC 견적 ZIP에서 조립 STEP, KiCad PCB와 BOM·CPL의 **286개 실장 참조**를 대조했다. M1과 NTC판의 도금 접점 52개, 삽입부 외곽 13개, Ø2.60 mm 체결홀 2개를 실제 Gerber·드릴에서 확인했다. 간격 검사 STEP은 J3의 양면을 따로 포함한 **287개 공간 형상**으로 구성하며, STEP을 다시 열어 287개의 좌표와 치수를 대조했다. [A3 NTC 견적 ZIP](../review/a3-ntc-push-pull/A3-NTC-FIRST-ARTICLE-RFQ.zip) · [실장·Gerber 대조 데이터](data/a3-ntc-first-article-fit.json)

| 검사 위치 | 라미네이트 밖 돌출 | 초도 검사 시 확보할 빈 깊이 |
| --- | ---: | ---: |
| 상면 FPGA U1 | 1.8454 mm | 2.0454 mm |
| J3 USB-C 셸 상면 / 하면 | 1.665 / 0.3512 mm | 1.865 / 0.5512 mm |
| 하면 U22 TSSOP | 1.285 mm | 1.485 mm |
| 하면 U45 비교기 | 0.885 mm | 1.085 mm |
| 하면 U44 감시기 | 0.685 mm | 0.885 mm |
| 하면 TH1 서미스터 | 0.635 mm | 0.835 mm |

표의 빈 깊이는 같은 면의 라미네이트를 기준으로 계산한 돌출량에 **0.20 mm**를 더한 초도 검사 목표다. 제조사 치수를 확보한 부품은 패키지 최대 치수를 STEP의 착좌면에 적용했다. TH1 범용 STEP의 몸체 높이 0.35 mm는 Murata 도면 상한 **0.55 mm**로 보정했다. 완성품의 납땜 높이, 휨과 절연 시트를 포함해 실제 간격을 기록한다. J3 아래의 0.3512 mm는 제조사 셸 STEP의 명목값이다. [Murata NCU15 도면](https://www.murata.com/-/media/webrenewal/products/thermistor/ntc/ncu/ncu15-s.ashx?cvid=20240402040000000000&la=en#page=6) · [TI U45 DSG 도면](https://www.ti.com/lit/ds/symlink/tlv1812.pdf#page=48) · [TI U44 DRY 도면](https://www.ti.com/lit/ds/symlink/tps3897.pdf#page=32)

하면 R22·R120 조립 외곽은 접점 끝에서 **5.455 mm**부터 시작한다. Mini Card F1의 5.10 mm 구역에는 0.355 mm가 남는다. X61 소켓의 하단 하우징 깊이를 5.60 mm로 가정하면 R22·R120의 조립 외곽과 **0.145 mm**, U22와 **0.020 mm**가 겹친다. 하우징의 높이를 함께 재고 기울인 상태와 착좌 직전 두 구간의 간섭을 본다. 체결홀 주위 Ø5.80 mm 원에 대한 양면 실크의 최소 여유는 **0.179 mm**이며, 같은 중심의 5.80 mm 사각형에서 8층 동박 침범은 0이다. 홀 중심부터 카드 외곽까지 2.90 mm이므로 나사 축이 0.20 mm 이동하는 예의 원형 받침 외경 상한은 **Ø5.40 mm**다. [Mini Card Figure 2-7](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=19) · [삽입 및 체결 도면](../review/a3-ntc-push-pull/A3-NTC-X61-fit.svg)

X61의 AC와 배터리를 분리한 뒤 M1로 삽입 끝과 스탠드오프 기준면을 잡는다. M1으로 확인한 실물 FRU·하우징 깊이·높이·체결축 위치를 기록하고, NTC판의 양면 위치도에 따라 U22·TH1·U45·J3와 상면 U1의 공간을 덮개를 닫은 조건에서 대조한다. 동일 위치에서 잔여 간격은 `측정 빈 깊이 − 실장품 측정 돌출`로 기록한다. USB-C 케이블은 카드를 X61에서 꺼낸 뒤 연결한다. X61 실측은 아직 비어 있다. [양면 검사 위치도](../review/a3-ntc-push-pull/A3-NTC-X61-inspection.svg) · [간격 STEP](../review/a3-ntc-push-pull/A3-NTC-X61-inspection.step) · [실측 CSV](manufacturing/a3-ntc-x61-inspection.csv) · [각도별 계산](data/a3-ntc-x61-inspection.json) · [M1 검사 절차](manufacturing/x61-cn10-probe.md)

## 이전 저상형 판본

현행 저상형 A3의 하면 U2는 TPS259470ARPWR이다. 조립 STEP 높이 1.00 mm로 PCI Express Mini Card 하면 한도 1.35 mm까지 명목 여유 0.35 mm가 있다. 장착 검증은 X61 소켓·섀시·절연 시트를 실측한 뒤 마친다. [현행 저상형 변경과 검증](a3-u2-low-profile.md) Lenovo의 HMM 제1100절 계열 도면은 WWAN/Turbo Memory 슬롯과 X61/X61s의 M2 × 2.5 mm 웨이퍼헤드 나사 두 개 및 0.157 N·m 권장 토크를 명시한다. 실제 소켓과 PCB 하부 구조물의 높이는 별도로 측정한다. [Mini Card Figure 2-6](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=18) · [Lenovo HMM](https://thinkpads.com/support/hmm/hmm_pdf/42x3550_04.pdf#page=83)

## 60 Ω 초도판 장착 및 실크

60 Ω 초도 견적 ZIP의 조립 STEP·실장 좌표·KiCad 원본을 대조해 273개 실장 참조번호와 4개 J3 슬롯을 확인했다. R1·R2·C166은 미실장이며, TP12는 표면 계측 패드다. D1·D2·D3·D5와 U30은 실장한다. [양면 장착 도면](../review/assets/manufacturing/a3-first-article-fit.svg) · [부품별 STEP·조립 외곽과 Gerber 측정](data/a3-first-article-fit.json)

| 기준 | 현행 초도판 |
| --- | --- |
| 상면 삽입부 | 가장 가까운 조립 외곽은 R5의 4.655 mm다. 전폭 3.20 mm와 키 주변 4.20 mm 무부품 구역에 실장 부품 침범이 없다. |
| 하면 삽입부 | R22·R120의 조립 외곽은 삽입 끝에서 5.455 mm, 최근접 STEP 몸체는 R120의 5.700 mm다. 표준 F1의 5.10 mm에 조립 외곽 여유 0.355 mm가 있다. 하우징 깊이를 5.60 mm로 가정하면 R22·R120 외곽이 각각 0.145 mm, U22 외곽이 0.020 mm 들어온다. 해당 소켓의 하우징 아래 공간도 함께 확인한다. |
| 체결 사각 구역 | 양쪽 Ø2.60 mm 홀의 5.80 mm 사각형에서 8층 동박 침범은 0이다. 조립 외곽 최소 여유는 좌측 하면 R133 0.060 mm, 우측 상면 C130 0.085 mm다. |
| 체결부 실크 | 좌측·우측 홀의 Ø5.80 mm 원을 기준으로 Gerber의 실제 잉크 가장자리를 검사했다. 우측 상면의 TP12 표기를 나사 밖으로 내려 `V5`로 표기했다. 우측 하면의 U40도 옮겼다. 두 지점의 명목 여유가 각각 −0.874 → +0.350 mm, +0.020 → +0.179 mm다. |
| J3와 하면 높이 | Hirose STEP과 라미네이트의 명목 공통 체적은 0 mm³이다. 셸은 라미네이트 하면에서 0.351 mm 돌출한다. 세 60 Ω 비드는 최대 몸체 STEP 기준 각각 1.035 mm 돌출한다. 0805 C94·C132·C133·C137–C139의 공용 모델은 1.335 mm 돌출하고, 발주 품번의 몸체 상한은 0.95 mm다. |

양쪽 실크의 Gerber와 CAD 비교를 갱신했다. 120 Ω 편집 기준판과 60 Ω 초도판의 DRC·미연결·회로도 대조는 모두 0건이다. 동박 8층, 마스크 2층, 페이스트 2층, 외곽 및 PTH/NPTH는 같은 가공 명령을 사용한다. [검토 화면](../review/index.html#current-x61-fit)

장착 실측은 AC와 배터리를 분리하고 진행한다. 양쪽 스탠드오프 안착면을 기준으로 CN10 플라스틱 하우징의 깊이와 높이, 나사 머리의 실제 외경, J3 셸과 하부 섀시·절연 시트의 최소 거리 및 PCB 휨을 기록한다. 처음에는 체결하지 않은 기판으로 삽입 궤적을 확인하고, 두 나사를 끼운 뒤 같은 지점의 여유를 다시 본다. TP12는 보드 밖 USB-C 시험에 사용한다. [X61 실물 확인](host-validation.md) · [Hirose 접합 및 스텐실 지침 §4.3–4.4](https://www.hirose.com/product/document?clcode=CL0480-0513-0-00&productname=CX90M-16P&series=CX&documenttype=Guideline&lang=en&documentid=CX90M-16P_4800513000_Design%20Guide_En) · [Mini Card Figure 2-7](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=19)

## 삽입부 배치 변경 시험

현행 60 Ω 초도판의 하면 조립 외곽은 5.455 mm부터 시작하며, Mini Card F1의 5.10 mm 구역을 만족한다. 하우징 깊이 5.60 mm 가정을 대상으로 R22를 0.305 mm, R120을 0.290 mm 안쪽으로 옮긴 시험에서는 각각 SPI_IO3, USB_JTAG_OE_N 관통 비아에서 패드·홀 간격 위반을 확인했다. R22를 90° 회전하고 인접 SPI_IO3 비아까지 옮긴 배치에서는 IO_1V8 동박과 드릴 이격을 위반했다. 현행 초도판은 유지하고 CN10 하우징 깊이와 삽입 중 접점·부품 여유를 실측한다. 현행 원본의 ERC, DRC, 미연결, 회로도 대조를 다시 실행해 각각 0건을 확인했다. 현재 원본의 넷 425개 전체를 60 Ω 초도 KiCad ZIP과 견적 ZIP의 기본판·TX 검토안·소량 조달안 XML에 대조했다.

## X61 실물 검사 위치와 판정 기준

[부품 공차를 적용한 조립 STEP](../review/assets/manufacturing/a3-60r-mechanical-assembly.step) · [겹쳐 보는 간격 STEP](../review/assets/manufacturing/a3-x61-inspection.step) · [양면 위치 도면](../review/assets/manufacturing/a3-x61-inspection.svg) · [실측 기록 CSV](manufacturing/a3-x61-inspection.csv) · [좌표와 각도 계산](data/a3-x61-inspection.json)

60 Ω 초도 조립 STEP의 273개 부품을 다시 읽었다. 검사 STEP의 274개 직육면체는 부품 위치에서 필요한 빈 공간을 표시한다. J3는 양면에 따로 표시했다. 각 직육면체의 XY는 몸체 또는 단자까지의 외곽이다. 두께는 라미네이트 표면 밖 돌출량에 **초도 검사 여유 0.20 mm**를 더한 값이다. 겹쳐 볼 때 조립 STEP과 검사 STEP을 모두 같은 절대 원점으로 가져온다. 기판 휨, 조립 오차, 납땜, 계측 오차는 완성 보드에서 확인한다. 0.20 mm는 초도 검사 목표이며 실제 기구 공차는 실측으로 결정한다.

| 검사 위치 | 라미네이트 밖 검사 돌출 | 완성 보드에서 확인할 빈 깊이 |
| --- | ---: | ---: |
| 상면 U1 위 덮개 및 절연재 | 1.8454 mm | ≥2.0454 mm |
| 상면 J3 위, 하면 J3 아래 | 1.665 / 0.3512 mm | ≥1.865 / ≥0.5512 mm |
| 하면 U10·U19·U40·U41 아래 | 1.185 mm | ≥1.385 mm |
| 하면 U22 아래 | 1.285 mm | ≥1.485 mm |
| 하면 U2 아래 | 1.085 mm | ≥1.285 mm |
| 하면 0805 6개 및 FB3–FB5 아래 | 1.035 mm | ≥1.235 mm |

C94와 C132·C133·C137–C139의 몸체 상한은 길이 2.20, 폭 1.45, 두께 0.95 mm다. 검사 STEP에는 중심·회전을 유지하고 제조사 XY 상한과 두께 상한을 넣었다. 공용 STEP의 몸체 높이는 1.25 mm다. 최대 치수 조립 STEP은 초도판 조립 데이터에서 일곱 개 모델의 형상만 교체한다. 좌표 원점과 착좌면을 유지했고, 나머지 266개 모델과 라미네이트의 외곽을 다시 읽어 대조했다. 주황색 부품이 바뀐 일곱 곳이다. [하면 3D](../review/assets/manufacturing/a3-60r-mechanical-bottom.png) · [부품별 모델 치수](data/a3-mechanical-assembly.json) 완성 보드의 표면에서 깊이를 재서 CSV에 기록하고, 실물 부품 돌출량을 얻으면 깊이에서 그 값을 빼 잔여 간격을 갱신한다. 측정 오차가 0.20 mm 여유를 잠식하면 동일 위치를 다시 측정한다. [삼성 CL21A475KOCLRNC 계열](https://weblib.samsungsem.com/mlcc/mlcc-ec-data-sheet.do?partNumber=CL21A475KOCLRN) · [삼성 CL21A226MOCLRNC 도면](https://media.digikey.com/pdf/Data%20Sheets/Samsung%20PDFs/CL21A226MOCLRNC_Spec.pdf#page=1)

U22의 KiCad 공용 모델 몸체는 1.00 mm다. 발주 품번의 TI 도면은 1.20 mm 최대 높이를 지정한다. 검사 모델에서 1.285 mm가 라미네이트 밖으로 나오므로 **U22 주변 하면을 우선 측정**한다. 기판의 실제 J1 도금면, U22 단자와 납땜 높이를 함께 재고, 그 실측값으로 Mini Card 하면 1.35 mm 한도와 비교한다. U1은 Lattice 도면의 실장면 기준 1.76 mm 최대 높이를 적용했다. [TI SN74HCS08PWR 도면](https://www.ti.com/lit/ds/symlink/sn74hcs08.pdf#page=30) · [Lattice 381볼 caBGA 도면](https://www.latticesemi.com/api/document/download?id=213#page=121)

**U22 저상형 배치 검토.** 같은 SN74HCS08의 WQFN(BQA, 최대 0.80 mm)은 높이를 0.40 mm 줄일 수 있다. BQA의 14개 기능 핀 번호는 PW와 같고, 노출 패드는 GND에 연결할 수 있다. 기존 구역에 TI의 BQA0014A 랜드를 배치해 확인한 결과, X=118.35 mm 부근에서는 기존 GND·ALL_RAILS_OK·USB_AUX3V3 관통 비아와 패드 간격이 부족했다. X=115.16 mm 부근에서는 0.25 mm 패드-드릴 간격을 확보할 수 있었지만, 새 전원·상태 신호 관통 경로가 기존 SPI·리셋·PCIe 수신 배선과 충돌했다. DYY(최대 1.10 mm)도 같은 위치 범위에서 비아 간섭을 확인했다. 초도판은 PW를 사용한다. 실측에서 U22 아래 여유가 부족하면 U22와 C150 주변의 전원·상태 신호 인출을 함께 재배치할 필요가 있다. [TI 핀 표](https://www.ti.com/lit/ds/symlink/sn74hcs08.pdf#page=3) · [BQA0014A 랜드](https://www.ti.com/lit/ds/symlink/sn74hcs08.pdf#page=28) · [DYY0014A 도면](https://www.ti.com/lit/ds/symlink/sn74hcs08.pdf#page=20)

**삽입 중 접촉.** 접점 끝에서 카드 안쪽으로 향하는 좌표를 s, 라미네이트 아랫면을 z=0으로 잡았다. 카드가 접점 끝의 중앙선을 중심으로 들린다고 가정했다. 각도별로 회전된 몸체 단면을 z=0에서 잘라, 아래에 남은 단면이 시작되는 s를 구했다. 아래 수치는 카드 폭 방향에서 소켓이 해당 부품과 겹치고, 소켓 하단 립의 윗면이 z=0인 경우다. 각 부품의 최대 치수를 적용했다. [Yageo R120 도면](https://yageogroup.com/component-documentation/download/specsheet/RC0402FR-07100KL) · [Yageo R22 도면](https://yageogroup.com/component-documentation/download/specsheet/RC0402FR-074K7L)

| 카드 뒤쪽을 든 각도 | R120 | R22 | U22 |
| --- | ---: | ---: | ---: |
| 0° | 5.675 mm | 5.885 mm | 5.970 mm |
| 2° | 5.695 mm | 5.905 mm | 5.990 mm |
| 5° | 립 윗면 위 | 립 윗면 위 | 6.034 mm |
| 10° | 립 윗면 위 | 립 윗면 위 | 6.146 mm |

착좌 직전에 R120·R22·U22를 우선 본다. 카드가 미끄러지는 거리, 실제 삽입 각도, 상부 립과 내부 접점의 움직임은 실물에서 확인한다. 상부는 R5 최대 몸체 시작 4.875 mm, 조립 외곽 시작 4.655 mm를 기준으로 소켓의 상단 플라스틱과 비교한다. X61 계열 사용자 개조 사례에는 CN10 교체 및 별도 지지대 제작이 기록되어 있어 FRU별 소켓과 지지대를 확인할 근거가 된다. 보고에서 출고 소켓의 높이와 노트북 내부 간극은 확인되지 않는다. [X61 계열 CN10 사용자 장착 기록](https://thinkpad-forum.de/threads/nachr%C3%BCstung-2-minipci-e-slot-f%C3%BCr-x60-und-x61.87437/page-3#post-853908) · [Mini Card 규격 Fig. 2-6, 2-7](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=18)

**체결.** 두 홀에서 외곽까지의 명목 거리는 각각 2.90 mm다. 홀에 대한 체결 축 이동을 예시로 최대 0.20 mm 적용하면, 바깥으로 돌출하지 않는 원형 접촉면의 상한은 Ø5.40 mm다. 실제 나사 머리·받침 외경과 중심 이동을 재서 외곽까지 남은 거리와 비교한다. 오른쪽 위 D5의 조립 외곽까지는 3.078 mm, 왼쪽 아래 R133까지는 3.043 mm다. 암나사 높이 차이, 절연재와 납땜 포함 간섭, 나사 머리 들뜸을 체결 상태에서 확인한다.

먼저 AC와 배터리를 분리하고 M1을 꽂는다. Gerber를 직접 읽어 M1과 A3의 52개 접점 중심·크기·면, 삽입부 외곽 13개 요소, Ø2.60 mm NPTH 2곳이 일치함을 확인했다. M1 뒤쪽에는 A3의 J3 절개가 없으므로 J3 확인에는 A3 원본과 검사 STEP을 사용한다. M1으로 삽입 끝 위치, 하우징 입구의 높이·깊이, 스탠드오프 기준면을 얻은 후 A3의 양면 공간을 확인한다. 기록에 X61 보드 FRU, 하우징 입구의 상·하단 높이와 깊이, 두 나사 머리·받침의 외경과 축 이동, 덮개를 닫았을 때 양면 간격을 함께 남긴다. 현재 기록은 CAD 기준이며 X61 실측값은 비어 있다. 새 KiCad 출력의 ERC·DRC·미연결·회로도 대조는 0건이다. XML 넷 425개, 거버 15개 및 드릴·슬롯 656개를 견적 ZIP의 실제 형상과 대조했다. 검사 STEP을 별도로 열어 274개 직육면체의 좌표와 치수를 대조했다. [M1 KiCad·Gerber·STEP 및 시험 순서](manufacturing/x61-cn10-probe.md)

## 저상형 A3와 U46 조립 STEP 비교

| 두 모델에서 일치한 측정 | 명목 치수 |
| --- | ---: |
| 골드핑거 끝단부터 상면 R5 몸체 | 4.900 mm |
| 골드핑거 끝단부터 하면 R120 몸체 | 5.700 mm |
| 좌측 체결 5.80 mm 사각 구역부터 R133 몸체 | 0.515 mm |
| 우측 체결 5.80 mm 사각 구역부터 U30 몸체 | 0.500 mm |
| 하면 착좌면부터 U2 최저점 | 1.000 mm |
| 하면 라미네이트부터 J3 쉘 최저점 | 0.3512 mm |

STEP에서 저상형 A3 273개와 U46 검토본 281개 몸체를 읽고 각 CPL에 대조했다. 위 체결 여유는 조립 STEP 몸체의 바운딩 박스와 Ø5.80 mm 원을 감싸는 사각형 사이의 거리다. CAD 코트야드, 납땜, 나사 머리·와셔와 실물 삽입 각도는 기판과 소켓의 조립 상태에서 확인한다. U46 검토본의 J3 도금 슬롯 4곳과 SMT 랜드 사이에서 0.15 mm 미만은 없었다. [저상형 A3 조립·기구 자료](../review/a3-direct-monitor/A3-TMP303C-TPS3898-ENGINEERING.zip) · [U46 조립 STEP과 검사](../review/a3-direct-monitor/A3-thermal-window-routed-review.zip)

## TPS2553 기준판의 실장 높이와 수정 이력

| 부품 | 기준판 발주 품번 | 기준판 STEP | 도면 최대 | 수정 경로 |
| --- | --- | ---: | ---: | --- |
| U2 | TPS2553DBVR | 1.550 mm | 1.450 mm | 상면 이설 또는 입력 경로 재설계가 필요하다. [TI 전기 특성](https://www.ti.com/lit/ds/symlink/tps2553.pdf#page=6) |
| U31 | TPS2553DRVT | 0.820 mm | 0.800 mm | WSON으로 변경했다. 제조사 도면 기준 하면 한도까지 0.550 mm 여유다. [TI 부품과 포장](https://www.ti.com/product/TPS2553/part-details/TPS2553DRVT) |
| U8 | TPS3808G18DRVR | 0.820 mm | 0.800 mm | WSON을 현행 PCB와 BOM에 반영했다. 데이터시트 기준 하면 한도까지 0.550 mm 여유다. [TI 핀 표와 패키지 도면](https://www.ti.com/lit/ds/symlink/tps3808.pdf) |
| U14 | 93LC56BT-E/MNY | 0.750 mm, 상면 | 0.800 mm | 128×16 Microwire TDFN-8. 상면 개별 높이 한도 2.40 mm까지 1.60 mm 여유. [Microchip MN 도면](https://ww1.microchip.com/downloads/aemDocuments/documents/MPD/ProductDocuments/DataSheets/93AA56X-93LC56X-93C56X-2-Kbit-Microwire-Compatible-Serial-EEPROM-Data-Sheet.pdf#page=32) |
| U40 | TPS22919DCKR | 1.100 mm | 1.100 mm | SC-70-6으로 변경했다. 하면 한도까지 0.250 mm 여유다. [TI DCK0006A 도면](https://www.ti.com/lit/ds/symlink/tps22919.pdf#page=24) |

C94와 C132·C133·C137·C138·C139의 KiCad 공용 0805 모델은 1.250 mm로 표시된다. 두 발주 품번의 몸체 두께는 0.85 ± 0.10 mm다. 최대 몸체 0.95 mm 기준으로 하면 한도까지 0.40 mm가 남는다. 패키지 도면 최대 높이와 STEP 공용 모델의 형상을 각각 기록했고, 최종 장착 판정에는 납땜 및 기판 공차와 굽힘을 적용한다. [Samsung 4.7 µF 품번](https://weblib.samsungsem.com/mlcc/mlcc-ec-data-sheet.do?partNumber=CL21A475KOCLRN) · [Samsung 22 µF 품번](https://product.samsungsem.com/mlcc/CL21A226MOCLRN.do)

U8의 핀은 `1 VIN_PROTECTED`, `2 IO_1V8`, `3 CT_U8_RESET`, `4 ALL_RAILS_OK`, `5 GND`, `6 PROGRAM_N`, `7 EP/GND`다. C152의 130 pF는 유지하고 U8의 남서쪽으로 옮겼다. CT는 B.Cu 0.125 mm의 수평·수직·45°로 1.930 mm를 연결하며 비아는 없다. In6 기준면이 중심선 전 구간을 덮는다. 인접 동박 비교 창의 커버리지는 94.53%에서 84.75%로 줄었으며 CT 기생 용량과 리셋 지연은 실물에서 측정한다. U8 EP의 페이스트 개구 두 곳은 구리 랜드의 약 62.0%를 덮는다. U8.7 두 곳과 C152.2 한 곳의 기존 관통 비아를 IPC-4761 Type VII 충전·평탄화·캡 목록에 추가했다. [배선 전후 확대](../review/a3-direct-monitor/a3-u8-wson-comparison.png) · [넷리스트·CAM 대조](data/a3-u8-wson-review.json) · [TI Table 5-1과 DRV0006A 도면](https://www.ti.com/lit/ds/symlink/tps3808.pdf)

## U14 TDFN 상면 배치

U14를 상면 (116.50, 89.20) mm에 180°로 옮겼다. Sheet 12는 CS 1번, CLK 2번, DI 3번, DO 4번, GND 5번, VCC 8번, EP 9번을 표시한다. 6번과 7번에는 개별 NC 표시를 넣었고 EP는 별도 GND 배선으로 보인다. XML 넷리스트의 기능 연결 418개를 직전 판본과 비교했다. U14 핀 재배정만 바뀌었으며 ERC·DRC·미연결·회로도 대조는 모두 0건이다. [현행 회로도 12쪽](schematics/history/x61-accelerator-A3-TPS2553.pdf#page=12) · [핀·배선 검사](data/a3-u14-top-review.json)

EEPROM 신호는 0.10 mm로 연결했다. 네 신호 중 CLK만 In3로 넘어가며 나머지는 각 기존 접속점까지 전면 경로를 사용한다. USB 3.3 V 본선은 패키지 남쪽 F.Cu에서 0.30 mm 폭으로 통과한다. D3를 좌측 0.12 mm, 아래쪽 0.32 mm 옮겨 LED와 DO가 교차하지 않게 했다. PG·DONE·D3·U14 실크와 핀 1 표시를 Gerber 확대에서 확인했다. (114.85, 88.475) mm의 Ø0.15 mm 비아 하나가 U14.5와 USB 브리지 U11.49 랜드에 걸친다. 양면 충전·평탄화·캡 대상으로 제조 자료에 포함했다. [Gerber 확대](../review/a3-direct-monitor/a3-u14-cam.png) · [FT232H EEPROM 사양](https://ftdichip.com/wp-content/uploads/2024/09/DS_FT232H.pdf#page=49)

## U31 USB 주 전원 스위치

U31을 하면 (105.800, 91.050) mm에 놓았다. Sheet 10의 실제 핀은 1 OUT, 2 ILIM, 3 FAULT_N, 4 EN, 5 GND, 6 IN, 7 EP/GND다. TI의 Active High, 자동 복귀와 역전압 차단 기능을 유지하는 소형 릴 품번이다. U31을 제외한 XML 넷리스트의 단자 연결이 직전 판본과 모두 같다. GND 핀과 EP를 하면 0.20 mm 동박으로 연결했다. 입력과 출력의 국부 배선은 0.30 mm이며, 주분기 기존 0.50 mm 인출에 연결한다. C131의 입력 배선과 C94의 접지 복귀를 조정했다. 기존 8층에서 변경한 선분은 수평·수직·45°이고 변경한 접합부는 모두 45° 이하다. [회로도 10쪽](schematics/history/x61-accelerator-A3-TPS2553.pdf#page=10) · [하면 Gerber 확대](../review/a3-direct-monitor/a3-u31-cam.png) · [배선·넷리스트 대조](data/a3-u31-wson-review.json)

Gerber에서 U31의 구리와 마스크 랜드 7곳을 각각 대조했다. 6번·7번의 Ø0.20 mm 및 2번의 Ø0.15 mm 관통 비아가 랜드에 걸치므로 충전·평탄화·동 캡을 지정했다. U31 EP의 두 스텐실 개구는 구리 랜드 면적의 약 62%다. 조립 STEP에서 WSON 높이는 0.82 mm다. [제조 검토](manufacturing/a3-routed-cam-rfq.md) · [TI 부품 도면](https://www.ti.com/lit/ds/symlink/tps2553.pdf)

새 동박의 커넥터 VBUS→U31 입력은 37.72 mΩ, U31 출력→U32 입력은 34.75 mΩ다. 스위치 최대 150 mΩ, 75% 벅 효율, 0.70 A 출력 모델에서 J3 4.75 V이면 U32에 4.555 V가 들어와 PWM 정확도 조건 4.399 V 대비 156 mV 여유가 있다. J3 4.40 V이면 U32 입력은 4.192 V로 같은 조건보다 낮다. C131 접지·입력 루프의 과도 파형, USB 케이블 강하와 기동 전류는 분리된 카드에서 측정한다. [전류 및 전압 계산](usb-c-hardware-design.md#전원-허용-조건과-전류) · [동박 수치](data/a3-u31-wson-review.json)

## U40 USB 브리지 전원 스위치

U40은 기존 PCB의 하면 (123.700, 78.100) mm에 TPS22919DCKR로 실장한다. Sheet 11에서 1 VIN과 3 ON은 VBUS, 2는 GND, 5는 QOD, 6은 브리지 전원이다. 4번은 제조사 지정 NC이며 회로도와 PCB에 접속을 남기지 않았다. C93은 기존 램프 커패시터 자리에서 VBUS–GND 1 µF, 16 V X7R 바이패스로 변경했다. VBUS 직접 연결은 명목 3.3 µF다. 상면 기존 전원과 D5 분기 사이에 0.50 mm 경로를 만들고 U40 하면 입력·출력은 0.30–0.35 mm로 그렸다. R43 100 Ω의 방전 연결은 유지한다. [회로도 11쪽](schematics/history/x61-accelerator-A3-TPS2553.pdf#page=11) · [TPS22919 데이터시트](https://www.ti.com/lit/ds/symlink/tps22919.pdf)

핀 4를 제외한 U40 기능과 C93.2의 넷이 유지됐다. U40의 6개 랜드와 C93의 2개 랜드를 각각 하면 Gerber 구리·마스크와 대조했다. U40.3에 겹치는 기존 Ø0.20 mm 관통 비아를 제조사 충전·평탄화·동 캡 요청에 포함했다. U40과 C93의 식별 문자를 실제 실크에서 확인했다. [하면 Gerber 확대](../review/a3-direct-monitor/a3-u40-cam.png) · [넷리스트·전원 계산](data/a3-u40-sc70-review.json)

## 남은 하면 부품

U2 DBV 온저항 상한 135 mΩ 조건에서 계산한 X61 3접점 입력 복귀 여유는 +5.480 mV다. 같은 PCB에서 WSON 온저항 140 mΩ를 적용하면 +3.131 mV, 150 mΩ를 적용하면 −1.578 mV다. 기존 도면과 저항을 유지할 수 있는 상면 이설을 우선 검토한다. [TI Table 6-4·6-5](https://www.ti.com/lit/ds/symlink/tps2553.pdf#page=6) · [입력 조건 및 계산](data/a3-routed-input.json)

저상형 U2 시험판은 C168 입력 바이패스를 연결했고 8층 KiCad ERC·DRC·미연결·회로도 대조가 모두 0건이다. 시험판의 1.00 mm U2는 Mini Card 하면 한도까지 0.35 mm가 남으며, 동박을 포함한 X61 3접점 복귀 여유는 +44.37 mV다. 첫 PCIe 기동 시간과 실제 X61 장착은 검증이 남아 있다. [저상형 시험판의 회로도·거버·부품·조립 STEP 및 계산](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/a3-u2-low-profile.md)

## TPS2553 기준판의 삽입부·체결부·USB-C

- **접점 끝단.** 모델에 포함된 상면 몸체의 최인접 부품은 R5로 끝단에서 4.900 mm다. 하면은 R120 5.700 mm, R22 5.910 mm, U22 6.020 mm다. R120의 명목 여유는 F1 규격 5.10 mm 대비 0.600 mm, 소켓 몸체를 5.60 mm로 가정하면 0.100 mm다. 5.60 mm 가정은 소켓 업체와 실제 보드 확인 대상이며 실장 외곽을 포함한 KiCad의 보수적 범위는 5.455 mm부터 시작한다. [Full-Mini 무부품 구역](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=19) · [기존 실장 외곽 좌표](data/a3-mechanical-clearance.json)
- **고정홀.** Ø2.60 mm 두 NPTH 중심에 놓은 5.80 mm 사각 구역과 STEP 몸체의 최소 간격은 왼쪽 R133 0.515 mm, 오른쪽 U30 0.500 mm다. 이 수치는 몸체 바운딩 박스 기준이다. 이전에 확인한 왼쪽 R133 조립 외곽은 0.060 mm 여유다. 실물 나사 머리·와셔와 스탠드오프를 확인할 때 이 두 값을 함께 사용한다. [5.80 mm 체결 구역 도면](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=19) · [실장 외곽과 동박 감사](data/a3-mechanical-clearance.json)
- **J3.** 기준판 조립 STEP에서 금속 쉘의 최저점은 하면 라미네이트 바깥으로 0.3512 mm, 하면 부품 착좌면 아래로 0.2662 mm다. 앞서 기록한 0.385 mm는 별도의 명목 1.0 mm J3 조립 모델에서 잰 값이다. X61 실측에는 카드가 기울어진 삽입 중의 공간과 체결 후 공간을 모두 기록한다. 외부 USB-C 케이블은 카드를 꺼낸 상태에서 연결한다. [Hirose 공식 모델 근거](3d-review.md#j3-usb-c--hirose-공식-모델)

## TPS2553 기준판 재현 자료

OpenCascade에서 269개 실장 모델을 직접 불러와 참조번호를 CPL에 대조하고, STEP의 라미네이트와 모델 착좌면을 따로 사용했다. J1과 J2는 구리 접점 구조다. J3처럼 양면에 걸치는 부품의 돌출량은 양면을 확인했다. 부품 몸체를 비교하므로 커넥터 삽입 각도, 휨, 절연 시트와 실장 공차는 X61에서 측정한다. [위치와 높이 그림](../review/a3-direct-monitor/a3-x61-fit.svg) · [부품별 모델 좌표와 출처](data/a3-x61-fit.json) · [STEP 검사 스크립트](../scripts/check_a3_x61_fit.py)
