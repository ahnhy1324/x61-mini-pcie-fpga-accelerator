# 3D 모델 및 기구 검토 — A3 / B1

현행 카드 A3와 벤치 B1의 조립을 검토합니다. U1은 DigiKey/Ultra Librarian의 동일 caBGA381 패키지 모델, J3/JM1/JC1은 해당 커넥터 품번의 제조사 모델을 사용합니다. 추가 IC 중 DMQ/RGP는 유통사 패키지 STEP를 취득·검증했고, U11/U12/U13/U15/U16은 공식 도면 기반 STEP 네 종류로 채웠습니다. 카드에 적용한 각 모델의 실제 패드 대응과 방향을 검사했습니다. [추가 모델 상태](card-model-sources.md)

[A3 R4.10 ZIP](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4.zip)의 `Assembly/RAMP.step`은 실장 294개와 대조했습니다. U7은 [Nexperia 74AUP1G07GW](https://assets.nexperia.com/documents/data-sheet/74AUP1G07.pdf)의 SOT353-1에 대응하는 KiCad 공용 SOT-353 모델입니다. R4에서 U7까지 0.850 mm, R5에서 R25까지 1.675 mm는 조립 STEP의 같은 면 본체 기준입니다. U20 옆 전면 저항 R182·R113 사이 모델 간격은 0.44 mm입니다. Q1의 CST3 최대 외형은 C114와 0.4475 mm 떨어져 있습니다. Q1의 홈은 게이트·소스 방향 표시이며 단자는 생략했습니다. U46은 단자를 생략한 최대 외형이며 C18과의 모델 간격은 0.63 mm입니다. C144·C172·C173·C174의 최대 본체와 인접 공칭 모델 간격은 각각 0.670·0.355·0.935·0.355 mm입니다. [C167 하면 작업 위치](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-C167.svg)는 공칭 본체 기준 R119에서 0.550 mm 떨어져 있고 마스크 개구 기준 R136에서 0.330 mm 떨어져 있습니다. 옮긴 R23·R25·R26·R171의 같은 면 본체 최소 여유는 0.924·0.715·0.610·0.644 mm입니다. R171의 최근접 부품은 C2입니다. R22에서 C84까지 0.859 mm, R120에서 U10까지 0.603 mm입니다. [장착 검사 공간 295개](a3-x61-fit.md)를 별도 STEP으로 제공하며 X61의 실제 체결 높이와 간섭 확인은 남아 있습니다. [R4.10 상면](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-top.png) · [R4.10 하면](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-bottom.png)

이전 A3의 패키지·장착면·높이는 아래 STEP 측정표에서 확인합니다. `review/data/models.json`의 카드 항목은 이전 A3 기준판의 모델 기록입니다.

## 저상형 A3 X61 장착 공간

저상형 시험판의 CPL과 조립 STEP에는 실장 Ref 273개가 일치한다. U2의 명목 모델 높이는 1.00 mm이고, U44의 모델은 0.63 mm, 제조사 패키지 높이 상한은 0.60 mm다. R1·R2·C166은 미실장이다. 아래 TPS2553 판본의 U2 초과 높이는 변경 전 측정값이며, X61 실삽입 및 하부 섀시 여유는 확인이 필요하다. [A3 60 Ω STEP와 검증 ZIP](../review/a3-direct-monitor/A3-FB3-FB5-60R-REVIEW-ONLY.zip) · [하면 조립 3D](../review/a3-direct-monitor/A3-60R-bottom.png)

60 Ω 초도판의 장착 모델은 U22와 하면 0805 여섯 개에 발주 품번의 최대 치수를 적용했다. 원본 조립의 참조번호 273개와 부품 착좌 기준을 유지한다. [조립 STEP과 간격 검사 도면](a3-x61-fit.md#x61-실물-검사-위치와-판정-기준)

## TPS2553 기준판의 기구 측정

TPS2553 기준판 리뷰 ZIP의 조립 STEP 269개 모델을 CPL과 비교했다. 하면 IC U2는 부품 도면 최대 1.45 mm로 Full-Mini 높이 한도 1.35 mm를 초과한다. U14는 상면으로 이동했고 Microchip 도면에서 만든 STEP 모델은 0.75 mm, 도면 상한은 0.80 mm다. U8은 WSON으로 변경했다. 제조사 최대 0.80 mm, 공용 조립 모델에서 0.82 mm다. U31도 WSON으로 변경해 제조사 최대 0.80 mm, 공용 조립 모델에서 0.82 mm다. U40 SC-70은 조립 STEP과 제조사 도면에서 1.10 mm다. J3 쉘은 기준판 조립 STEP의 라미네이트 하면에서 0.3512 mm 돌출된다. [장착 검토](a3-x61-fit.md) · [부품별 STEP 측정](data/a3-x61-fit.json)

## 실제 산출물과 모델 범위

B1의 MINI 조립에는 현행 저상형 A3를 장착했다. JM1 인서션 형상과 H1/H2 체결 공간의 STEP 측정은 [벤치 기구 설계](bench-mechanical-design.md#dut-지지와-접근)에 있다.

| 보드 | 실제 렌더 | 조립 STEP |
|---|---|---|
| A3 60 Ω 초도판 | [하면](../review/a3-direct-monitor/A3-60R-bottom.png) | [초도 KiCad·조립 ZIP](../review/a3-direct-monitor/A3-FB3-FB5-60R-REVIEW-ONLY.zip)의 `Review/A3-60R-assembly.step` |
| LP5912 A3 검토본 | [하면 국소 배치](../review/a3-direct-monitor/a3-lp5912-east-3d.png) | [LP5912 검토 ZIP](../review/a3-direct-monitor/A3-LP5912-routed-review.zip)의 `Evidence/A3-LP5912-assembly.step`. 실장 모델 276개. |
| TPS2553 기준판 A3 | [상면](../review/a3-direct-monitor/a3-routed-assembly-top.png), [하면](../review/a3-direct-monitor/a3-routed-assembly-bottom.png) | [TPS2553 기준판 ZIP](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip)의 `Evidence/3D/assembly.step` |
| B1.8 초도 벤치 | [상면](../review/b1-cem-low-overdrive/B1.8-top.png), [하면](../review/b1-cem-low-overdrive/B1.8-bottom.png) | [B1.8 제조 검토 ZIP](../review/b1-cem-low-overdrive/B1.8-CEM-ENGINEERING.zip)의 `Assembly/B1.8.step` |
| B1.2 기준판 | [앞면](../review/assets/3d/bench-top.png), [뒷면](../review/assets/3d/bench-bottom.png), [사시도](../review/assets/3d/bench-oblique.png) | [bench-assembly.step](../review/3d/bench-assembly.step) |

이전 A3 CLI 출력에서 상대 모델 경로 해석에 실패해 U1과 J3를 비롯한 여러 패키지가 누락됐다. 내보내기용 사본에서 경로를 원본 PCB 기준 절대 경로로 해석하고, STEP 로그에서 U1·J3·D1–D3·D5·U30이 포함됐음을 확인했다. 새 렌더의 상면과 하면에서 이를 확인했다. DNP는 렌더와 STEP에서 제외했다. A3 R1/R2는 빈 패드로 보인다. PCB 외곽·패드·실크·홀은 KiCad 원본에서 가져온 실제 데이터다. TPS2553 기준판의 실장면·명목 모델 높이·부품 도면 상한은 [A3 STEP 측정 기록](data/a3-x61-fit.json)에 있다. [B1과 이전 A3의 모델 경로·변환·DNP 및 분류](../review/data/models.json)

저상형 A3 PCB의 풋프린트는 313개, TPS2553 기준판은 308개, B1은 53개입니다. 이 수에 접점·장착홀·넷타이·미실장 부품이 포함됩니다. 각 실장 위치와 패드는 [부품 지도](../review/assembly.html)에서, TPS2553 기준판 실장 대상 모델 269개와 저상형 273개는 해당 STEP에서 확인할 수 있습니다.

| 분류 | 의미 |
|---|---|
| `stock` | 해당 KiCad 풋프린트에 대응하는 패키지 모델. 정확한 구매 MPN 공차를 인증하지 않음 |
| `package_match` | 동일 패키지의 유통사·제3자 모델. 전기 심볼과 실제 품번은 유지 |
| `vendor` | 해당 부품 구성의 제조사 제공 모델. 도면과 모델의 차이는 별도 기록 |
| `drawing_derived` | 공식 기계 도면에서 프로젝트가 작성한 패키지 형상. 제조사 제공 CAD와 구분 |
| 미확보 | 파일 취득·검증·연결이 끝나지 않은 상태. 모델 존재로 집계하지 않음 |
| 비대상 | 카드 에지, 개방 측정 패드, 나사가 없는 홀처럼 부품 body가 없는 항목 |
| DNP | footprint는 유지하되 기본 조립 모델에서 제외하는 실장 상태 |

회전·offset·scale·장착면·표시 플래그와 실제 파일 존재를 검사합니다. 표준 library 경로가 있다는 사실만으로 STEP가 설치되어 있다고 간주하지 않습니다. 구체적인 신규 IC 모델 검증 조건은 [모델 확보 기록](card-model-sources.md)에 있습니다.

## J3 USB-C — Hirose 공식 모델

카드 A3의 J3는 `CX90M-16P` mid-mount USB-C입니다. [Hirose 공식 STEP](https://www.hirose.com/en/product/document?clcode=CL0480-0513-0-00&productname=CX90M-16P&series=CX&documenttype=3DDrawing_STEP&lang=en&documentid=CX90M-16P_4800513000_3D_STEP)을 실제로 취득했고 원본 파일은 변형하지 않았습니다. scale 1, offset `(0, 2.20, -1.18)` mm, rotation 0으로 footprint 좌표에 맞춥니다.

접점·shell tab의 평면 접촉 영역, locating 형상, PCB cutout과 상하 돌출을 OpenCascade로 대조했습니다. 명목 상면 돌출 1.58 mm, 1.0 mm PCB 하면 아래 돌출 0.385 mm이며 rear notch의 milling radius 검토는 제조 제안과 공급업체 도면을 구분합니다. [원본·변환 검사 JSON](../review/3d/vendor/CX90M-model-check.json), [USB-C 기구·land 설계](usb-c-hardware-design.md). 이 포트는 X61에서 분리한 카드의 외부 시험용입니다.

## U1 caBGA381 — 동일 패키지 라이브러리

기존 stock Lattice 풋프린트 자체가 존재하지 않는 `Lattice_caBGA-381_17x17mm_Layout20x20_P0.8mm.step`을 참조했다. 설치 라이브러리와 2026-09-04 KiCad Packages3D master에서 해당 모델이 없음을 확인했다. [Lattice FAQ 7335](https://www.latticesemi.com/support/answerdatabase/7/3/3/7335)는 제조사가 3D solid를 제공하지 않는다고 설명한다. 일반 라이브러리를 다시 설치하는 것으로 해결되는 문제가 아니었다.

현재 모델은 [DigiKey LFE5U-25F-8BG381C CAD 페이지](https://www.digikey.co.il/en/models/5358091)의 [Ultra Librarian 항목](https://app.ultralibrarian.com/details/77e631a2-37c5-11ed-b159-0a34d6323d74/Lattice/LFE5U-25F-8BG381C?ref=digikey)에서 얻은 `CABGA381_LAT.step`이다. 실제 설계 부품은 계속 **LFE5UM-25F-8BG381C**이며 U 모델로 교체하지 않았다. 두 부품이 같은 caBGA381 기구 패키지라는 공식 근거는 [Lattice datasheet 50461 Table1.1 및 §5.2.1](https://www.latticesemi.com/view_document?document_id=50461), [Package Diagrams 8.8 §116 p121](https://www.latticesemi.com/view_document?document_id=213)이다. 조사 경로는 [라이브러리 출처 문서](library-sources.md)에 있다.

모델의 381개 SPHERICAL_SURFACE 중심을 읽어 실제 U1의 381개 패드 중심과 비교했다. **381/381 좌표가 정확히 일치**하며 20×20 배열에서 비어 있는 19자리도 동일하다. pitch는 0.8 mm, 중심 범위는 X/Y ±7.6 mm다. body 외곽은 16.992×16.992 mm, 최고점은 PCB 위 1.755 mm다. 핀1 표식 중심 source `(-6.797,+6.797)`이 KiCad 상면의 좌측 위로 대응하며 offset/rotation은 모두 0이다. [전체 패드 대응표](../review/3d/cabga381-package-check.json)에 검증 결과를 기록했다.

이 라이브러리는 이상적인 구형 볼을 사용한다. 볼 지름 0.4572 mm와 body 바닥 높이 0.456 mm는 도면의 b 최대 0.45 mm와 A1 최대 0.35 mm와 다르다. 따라서 **실장 볼 형상·납땜 접합·standoff 공차 검증에는 사용하지 않는다.** 전체 최대 높이는 도면의 1.76 mm를 기준으로 유지한다. 동일 패키지의 시각화 모델로 채택한 것이며 정확한 UM 부품의 제조사 인증 CAD로 분류하지 않았다.

## 벤치 제조사 커넥터 모델

| Reference | 출처와 배치 | 검토 |
|---|---|---|
| JM1 TE 2041262-1 | [TE 공식 페이지](https://www.te.com/en/product-2041262-1.html)의 STEP Rev D. scale 1, offset `(0,4.5,4.8)` mm, rotation `(-90,0,180)`° | source의 큰 peg X=+12.5는 PCB X=-12.5/1.6 mm 홀, 작은 peg는 PCB X=+12.5/1.1 mm 홀로 대응. 접점 열과 카드 키 방향을 확인. 원본 STEP은 수정하지 않음 |
| JC1 Samtec PCIE-164-02-F-D-TH | [Samtec 공식 CADENAS 구성기](https://samtec-embedded.customer-domain.samtec.com/3d-cad-models/sso/?PORTAL=pcomm&catalog=samtec&page=CADmodels&part=PCIE-164-02-F-D-TH&partFixed=false)의 정확한 164/02/F/D/TH 구성 AP214. scale 1, offset `(-9.51738,0,0)` mm, rotation `(-90,0,0)`° | 로그인·이메일 입력 없이 모델을 생성하고 다운로드함. 164개 tail 중심을 실제 패드와 일대일 비교; 최대 차이 0.0054 mm. locating peg 중심의 최대 차이 0.0086 mm. 원본 STEP은 수정하지 않음 |

JC1의 [전체 핀/패드 대응표](../review/3d/samtec164-placement-check.json)를 남겼다. 초기 확인에서 상품 페이지의 이메일 필드만 보고 다운로드에 이메일이 필요하다고 판단한 것은 정정한다. 공식 구성기로 정확한 모델을 확보했고 초기 주황색 외곽 모델을 교체했다.

JC1 모델의 최고점 10.0244 mm와 tail 길이 3.302 mm는 [Samtec 도면 Rev Y](https://suddendocs.samtec.com/prints/pcie-xxx-02-x-d-th-mkt.pdf)의 11 mm 및 2.31 mm와 다르다. 외곽 정점 범위도 일부 다르다. 모델의 핀 위치는 확인했지만 이 차이를 임의로 모델 변형이나 PCB 변경으로 보정하지 않았다. **치수 설계 기준은 제조사 도면이며 형상 차이와 실물 공차 확인은 열린 항목이다.** JM1도 명목 CAD 높이 6.75 mm와 도면 높이 6.8 mm를 구분한다.

## 높이와 전체 조립의 한계

| 대상 | 값 | 해석 |
|---|---|---|
| A3 / B1 PCB 두께 | 1.0 / 1.6 mm | KiCad stackup 설정 |
| Mini Card 부품 높이 | 앞 2.4 / 뒤 1.35 mm | [Mini Card CEM Rev1.2 그림2-6, TI 게시본](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf) |
| U1 최대 패키지 | 1.76 mm | 앞 한도에서 단순 차감 0.64 mm. 라이브러리 명목 최고점은 1.755 mm |
| U6 WSON-ZP 최대 | 0.80 mm | 뒤 한도에서 단순 차감 0.55 mm. [Winbond 패키지 도면](https://download.mikroe.com/documents/datasheets/W25Q32JW%20Datasheet.pdf); stock 모델 명목은 0.75 mm |
| A3 뒷면 수동부품 | stock 약 0.35–0.8 mm | 구매 부품의 공차 포함 실장 높이 1.35 mm 이하 조건은 별도 확정 필요 |
| JP1/JP2 단자대 | stock 위 13.8 mm, tail 3.5 mm | 보드 뒷면보다 약 1.9 mm 아래로 돌출 |
| JC1 locating peg | vendor 모델 보드 위면 아래 5.3848 mm | 1.6 mm 보드 뒷면보다 3.7848 mm 아래. 베이스플레이트 간격에 고려하되 실물/도면 차이 확인 필요 |

모델 치수는 명목 형상이며 제조 공차, solder fillet, 납땜 볼 압축, 방열재/방열판 및 실제 실장 높이를 포함한 최대 외형 인증값이 아니다. JSON의 일반 STEP 정점 범위는 곡면 극값과 내부 placement transform을 모두 반영하는 정밀 BRep bounding box가 아니다. U1 볼 좌표 및 JC1 tail 좌표는 별도 기하 해석으로 검증했다. 전체 부품 쌍의 정밀 collision 검사는 수행하지 않았다.

X61 본체·WWAN 슬롯 주변 구조·케이블은 모델링하지 않았습니다. A3의 뒷면에는 FT232HQ와 추가 USB·전원 부품이 있으므로 위 수동부품 높이만으로 전체 하면 여유가 확보됐다고 판단하지 않습니다. 추가 IC의 최대 높이는 패키지 도면을 기준으로 검토하며, 패키지 모델의 명목 높이와 최대 높이·납땜 높이를 구분합니다.

벤치 전체는 별도의 [기구 M1](bench-mechanical-design.md)으로 설계했습니다. [MINI 조립](../review/3d/bench-mechanics/assembly-mini-oblique.png), [CEM 조립](../review/3d/bench-mechanics/assembly-cem-oblique.png)은 공식 Pi 5 STEP·실제 KiCad PCB·베이스·지지대·jaw와 명목 spacer를 사용합니다. FFC 경로는 삽입 여유 포함 약 47.02 mm로 계산했고 Pi 고정홀을 실제 모델에서 확인했습니다. [기구 JSON](../review/3d/bench-mechanics/mechanics.json), [베이스 STEP/DXF](bench-mechanical-design.md#부품과-제조-도면).

파란 FFC는 공간 경로 모델이며 반투명 CEM 판은 미선정 DUT의 참고 외형입니다. 이 둘은 물리 조립 STEP에서 제외됩니다. 나사산·와셔·볼트 머리·냉각기·실제 DUT 브래킷은 전체 제조 형상으로 검증되지 않았습니다. Mini 삽입·retention, 원래 CEM 브래킷 체결, FFC 접점 방향·삽입 깊이·굽힘·하중과 공차는 실제 보드·케이블·DUT로 확인합니다.

## 재현과 보존

```powershell
& 'C:\Program Files\KiCad\9.0\bin\python.exe' scripts\audit_3d.py
& 'C:\Program Files\KiCad\9.0\bin\python.exe' scripts\audit_3d.py --render
& 'C:\Program Files\KiCad\9.0\bin\python.exe' scripts\audit_3d.py --render --project bench
```

첫 명령은 PCB를 저장하지 않고 모델 설정과 경로·기하 자료를 검사하여 JSON을 갱신합니다. `--render`는 실제 PNG와 DNP 제외 STEP을 출력하며 `--project`로 보드를 선택합니다. `--apply-models`는 설정된 reference의 모델 블록을 수정하는 별도 작업이므로 단순 출력 갱신과 구분합니다.

[model-only-change-check.json](../review/3d/model-only-change-check.json)은 과거 모델 교체 당시 비모델 토큰 동일성을 기록한 자료입니다. 이후 A3 배선·회로·부품 추가가 없었다는 증거가 아닙니다. 현행 A3 STEP과 부품 배치는 위 검토 패키지에서 엽니다. 생성기는 공통 모델 binding을 적용하고 추가 모델은 저장소 상대 경로를 사용합니다. `APPROX_*.step` 초기 외곽 파일은 미사용 이력으로 보존하며 실제 채택 모델로 집계하지 않습니다.

일반 KiCad 모델 라이브러리는 설치되어 있습니다. 추가 IC는 유통사 CAD와 공식 도면 기반 패키지 모델을 사용하며, 출처·권리 조건·패드 대응·형상 검증을 별도로 기록했습니다. 현행 A3 269개 실장 부품의 모델 위치와 높이는 [조립 STEP 검사](data/a3-x61-fit.json)에 있습니다. [B1 모델 목록](../review/data/models.json)에서 캐리어 부품별 모델을 확인합니다.

원본 STEP/ZIP 및 출처·권리 고지는 [vendor/README.md](../review/3d/vendor/README.md)와 [THIRD_PARTY.md](../THIRD_PARTY.md)에 있다. 제조사 CAD의 명목 형상과 배포처 라이브러리를 구분하며, 다운로드한 원본 STEP은 변형하지 않았다.
