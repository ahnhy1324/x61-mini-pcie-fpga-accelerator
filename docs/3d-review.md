# 3D 모델 및 기구 검토 — A2 / B0.1

검토일 2026-09-05. 두 보드 모두 실제 부품 형태를 사용하는 KiCad 9.0.7 렌더와 STEP으로 갱신했다. A2 U1은 DigiKey/Ultra Librarian의 **동일 caBGA381 패키지 모델**, 벤치 JC1/JM1은 **해당 부품 번호의 제조사 제공 모델**이다. 현재 조립 렌더에 단순 주황색 외곽 상자는 없다. 미배선 보드의 형상 검토 자료이며 기구 간섭·실물 조립·제작 승인 결과는 아니다.

## 실제 산출물과 모델 범위

| 보드 | 실제 렌더 | 조립 STEP |
|---|---|---|
| X61 가속카드 A2 | [앞면](../review/assets/3d/card-top.png), [뒷면](../review/assets/3d/card-bottom.png), [사시도](../review/assets/3d/card-oblique.png) | [card-assembly.step](../review/3d/card-assembly.step) |
| 인터페이스 벤치 B0.1 | [앞면](../review/assets/3d/bench-top.png), [뒷면](../review/assets/3d/bench-bottom.png), [사시도](../review/assets/3d/bench-oblique.png) | [bench-assembly.step](../review/3d/bench-assembly.step) |

DNP는 렌더와 STEP에서 제외했다. A2 R1/R2는 빈 패드로 보인다. PCB 외곽·패드·실크·홀은 KiCad 원본에서 가져온 실제 데이터다. 모든 reference의 모델 경로, 파일 SHA256, 표시 상태, 회전, offset, scale, 장착면, DNP, source 좌표의 형상 정점 범위와 분류는 [models.json](../review/data/models.json)에 있다.

| 보드 | 풋프린트 | KiCad stock 패키지 | 동일 패키지 라이브러리 | 제조사 모델 | 근사 외곽 사용 | 모델 불필요 | 파일 누락 |
|---|---:|---:|---:|---:|---:|---:|---:|
| A2 | 153 | 139 | 1 | 0 | 0 | 13 | 0 |
| B0.1 | 53 | 27 | 0 | 2 | 0 | 24 | 0 |

A2 stock 139개에는 DNP 2개가 포함되어 기본 조립 렌더 대상은 138개다. B0.1은 29개다. 모델 불필요는 A2 J1 카드 에지/금도금 패드, J2 프로그래밍 접점, TP1–TP11 측정 패드와 벤치 TP1–TP18 및 H1–H6 구멍이다. 설치할 나사·스페이서는 아직 모델링하지 않았다.

166개 stock 모델의 경로·scale·offset·rotation은 해당 설치 KiCad 풋프린트 라이브러리 설정과 전부 일치하며, 모든 파일이 존재하고 표시 플래그가 켜져 있다. 이는 해당 풋프린트의 패키지 모델이라는 확인이며 구매 MPN의 제조사 인증 CAD라는 뜻은 아니다. stock 설정은 scale 1, offset 0, rotation 0이고 보드 뒷면 장착은 풋프린트 flip을 따른다.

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
| A2 / B0.1 PCB 두께 | 1.0 / 1.6 mm | KiCad stackup 설정 |
| Mini Card 부품 높이 | 앞 2.4 / 뒤 1.35 mm | [Mini Card CEM Rev1.2 그림2-6, TI 게시본](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf) |
| U1 최대 패키지 | 1.76 mm | 앞 한도에서 단순 차감 0.64 mm. 라이브러리 명목 최고점은 1.755 mm |
| U6 WSON-ZP 최대 | 0.80 mm | 뒤 한도에서 단순 차감 0.55 mm. [Winbond 패키지 도면](https://download.mikroe.com/documents/datasheets/W25Q32JW%20Datasheet.pdf); stock 모델 명목은 0.75 mm |
| A2 뒷면 수동부품 | stock 약 0.35–0.8 mm | 구매 부품의 공차 포함 실장 높이 1.35 mm 이하 조건은 별도 확정 필요 |
| JP1/JP2 단자대 | stock 위 13.8 mm, tail 3.5 mm | 보드 뒷면보다 약 1.9 mm 아래로 돌출 |
| JC1 locating peg | vendor 모델 보드 위면 아래 5.3848 mm | 1.6 mm 보드 뒷면보다 3.7848 mm 아래. 베이스플레이트 간격에 고려하되 실물/도면 차이 확인 필요 |

모델 치수는 명목 형상이며 제조 공차, solder fillet, 납땜 볼 압축, 방열재/방열판 및 실제 실장 높이를 포함한 최대 외형 인증값이 아니다. JSON의 일반 STEP 정점 범위는 곡면 극값과 내부 placement transform을 모두 반영하는 정밀 BRep bounding box가 아니다. U1 볼 좌표 및 JC1 tail 좌표는 별도 기하 해석으로 검증했다. 전체 부품 쌍의 정밀 collision 검사는 수행하지 않았다.

X61 본체·WWAN 슬롯 주변 구조·케이블은 모델링하지 않았다. 벤치에도 Pi5, FFC 길이/굽힘, 삽입된 DUT, M2.5 지지대, M3 나사, 브래킷, 베이스플레이트 및 외부 프로그래머가 없다. 따라서 이 결과는 각 PCB의 부품 모델 검토이며 전체 벤치 조립 검토 완료가 아니다. DUT 삽입 경로, Mini Card를 기울여 넣는 여유, 카드 고정 높이, FFC 방향과 인장 여유는 미확인 상태다.

## 재현과 보존

```powershell
& 'C:\Program Files\KiCad\9.0\bin\python.exe' scripts\audit_3d.py
& 'C:\Program Files\KiCad\9.0\bin\python.exe' scripts\audit_3d.py --render
& 'C:\Program Files\KiCad\9.0\bin\python.exe' scripts\audit_3d.py --render --project bench
```

첫 명령은 PCB를 바꾸지 않고 모델 설정/기하 대응을 검사하여 JSON을 갱신한다. `--render`는 실제 PNG와 DNP 제외 STEP을 생성하며 `--project`로 한 보드만 지정할 수 있다. 로그는 `review/3d`에 있다. `--apply-models`는 세 reference의 3D 모델 블록만 바꾸며 모델 이외 PCB 토큰 SHA256 동일성을 확인한다. 두 PCB는 SHA가 Git 체크아웃에서도 같도록 LF로 저장했다. [model-only-change-check.json](../review/3d/model-only-change-check.json)에 기준 commit과 비모델 데이터 동일성, 최종 SHA를 기록했다.

트랙·비아·패드·net·실크·외곽·풋프린트 위치·전기 MPN을 바꾸지 않았다. A2 재생성기는 같은 `attach_models()`를 호출하여 U1 모델 연결을 유지한다. 추가 모델은 `${KIPRJMOD}/../../review/3d/...`로 저장소 안을 참조한다. `review/3d/models/APPROX_*.step` 두 파일은 초기 치수 참고용 fallback 기록으로만 남겨 두었고 PCB나 조립 STEP에 연결되어 있지 않다. 일반 KiCad 모델 라이브러리는 이미 설치되어 있으며 이 프로젝트를 위해 추가 설치가 필요하지 않다.

원본 STEP/ZIP 및 출처·권리 고지는 [vendor/README.md](../review/3d/vendor/README.md)와 [THIRD_PARTY.md](../THIRD_PARTY.md)에 있다. 제조사 CAD의 명목 형상과 배포처 라이브러리를 구분하며, 다운로드한 원본 STEP은 변형하지 않았다.
