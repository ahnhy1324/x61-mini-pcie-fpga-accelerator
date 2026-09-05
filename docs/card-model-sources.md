# A3 추가 부품의 3D 모델 확보 기록

검토일 2026-09-05. 이 문서는 새 전원·USB 부품의 CAD 제공 경로와 검증 기준을 기록한다. 기존 A2의 모델 수를 A3 조립 완료 수로 사용하지 않는다. 배포처에 CAD 항목이 있다는 사실, 실제 STEP 다운로드, 패키지 치수·방향 검증, PCB에 연결했다는 사실은 각각 구분한다.

## 확인한 제공 경로

| Reference / 전기 부품 번호 | 패키지 | 확인한 공개 CAD 제공 페이지 |
| --- | --- | --- |
| U3/U4/U5 TPS62825ADMQ, 주문 suffix TPS62825ADMQR | DMQ0006A, 6핀, 1.5×1.5 mm | [DigiKey 13627455](https://www.digikey.com/en/models/13627455), [TI 연결 Ultra Librarian](https://vendor.ultralibrarian.com/TI/embedded/?gpn=TPS62825A&package=DMQ&pin=6) |
| U20/U21 TPS386000RGPR | RGP20, 4×4 mm, EP 2.15×2.15 mm | [DigiKey 2232784](https://www.digikey.ca/en/models/2232784), [TI 연결 Ultra Librarian](https://vendor.ultralibrarian.com/TI/embedded/?gpn=TPS386000&package=RGP&pin=20) |
| U11 FT232HQ-REEL | QFN48, 8×8 mm, EP 6.2×6.2 mm | [DigiKey 2614626](https://www.digikey.com/en/models/2614626), [TRAY 포장 4006919](https://www.digikey.com/en/models/4006919) |
| U12 TUSB320LAIRWBR | RWB0012A, X2QFN12, 1.6×1.6 mm | [DigiKey 5722618](https://www.digikey.com/en/models/5722618) |
| U13 TPS7A2033PDQNR | DQN0004A, X2SON4, 1×1 mm | [DigiKey 13245700](https://www.digikey.com/en/models/13245700) |
| U15 SN74AXC4T774RSVR | RSV0016A, UQFN16, 1.8×2.6 mm | [DigiKey 10715369](https://www.digikey.com/en/models/10715369) |
| U16 TMUX1574RSVR | RSV0016A, UQFN16, 1.8×2.6 mm | [DigiKey 9954163](https://www.digikey.com/en/models/9954163) |

TI의 외부 CAD 링크에서도 위 DMQ/RGP 구성의 STEP 형식과 3D 미리보기가 제공된다. 이를 TI가 직접 인증한 기계 공차 모델로 표현하지 않는다. `TPS62825ADMQ`만 검색한 항목과 실제 `TPS62825ADMQR`의 라이브러리 항목이 다를 수 있다. 설치된 KiCad 모델과 최신 공개 Packages3D 목록에서 해당 이름의 STEP/WRL을 찾지 못했다는 사실은 유통사에도 모델이 없다는 뜻이 아니다.

위 7종 중 **DMQ와 RGP는 원본 STEP를 확보해 `package_match`로 연결**했다. 나머지 U11/U12/U13/U15/U16은 아래 공식 기계 도면에서 작성한 네 개의 STEP를 `drawing_derived`로 연결한다. 파일·접촉면·방향 검증을 완료한 생성 모듈의 상태이며, 최종 PCB 반영 여부는 최신 [3D 감사](../review/data/models.json)로 확인한다. J3 USB-C의 공식 Hirose 모델은 별도로 확보·검증되어 [USB-C 하드웨어 문서](usb-c-hardware-design.md)에 기록되어 있다.

## DMQ / RGP 다운로드와 실제 패드 검증

2026-09-05 사용자가 가입 없이 다운로드 이용 조건에 동의하는 것을 승인했다. DigiKey의 Ultra Librarian 다운로드 모달은 Download 클릭이 `MODEL DOWNLOAD AGREEMENT`에 대한 동의라고 표시했다. 별도 체크박스나 계정 가입은 사용하지 않았다. RGP의 첫 STEP+KiCad 복합 다운로드는 서버 오류로 실패했으며, 이후 **STEP 단독** 다운로드가 성공했다. DMQ도 STEP 단독으로 받았다. 실제 약관 링크 주소를 확보하지 못했으므로 추정 주소를 기재하지 않는다. 이 동의 기록을 원본 모델에 대한 별도의 공개 라이선스 부여로 해석하지 않는다.

원본 ZIP과 STEP는 [vendor 폴더](../review/3d/vendor/)에 그대로 보관한다. 출처·SHA256·접촉면·패드별 겹침과 pin1 판단 근거는 [기계 검증 JSON](../review/3d/vendor/A3-DMQ-RGP-model-check.json)에 있다. 분류는 `package_match`다. 해당 **정확한 전기 품번의 유통사 항목에서 받은 패키지 라이브러리 모델**이며, 제조사가 모든 공차를 인증한 CAD라는 뜻은 아니다. 전기 심볼과 풋프린트는 교체하지 않았다.

| 모델 / 연결 Ref | OCP 실측 외형 | 접촉면 대응 | KiCad 모델 변환 |
| --- | --- | --- | --- |
| `DMQ0006A.stp` / U3, U4, U5 | 1.5×1.5×1.0mm, 좌우 길이가 다른 6단자 | 실제 6개 패드 모두 구리·mask 개구 내 접촉면 100% | scale 1; XYZ offset 0; XYZ 회전 0° |
| `RGP0020A.stp` / U20, U21 | 4×4×1.0mm, EP 2.15×2.15mm | 20단자+EP, 21개 패드 모두 구리·mask 개구 내 접촉면 100% | scale 1; XYZ offset 0; XYZ 회전 0° |

접촉면은 원본 STEP의 Z=0 평면을 OpenCascade에서 0.001mm 편차로 표본화하고, **실제 PCB에서 읽어 F면·각도 0°·원점으로 정규화한 패드**와 비교했다. RGP의 EP 모서리 0.30mm chamfer가 풋프린트의 좌상단 pin1 표시와 대응한다. DMQ는 짧은 왼쪽 단자열의 pin1만 직사각형 접촉면이고, 반대편의 긴 단자열까지 번호별로 확인했다. STEP의 별도 상면 점 표시가 렌더된다고 가정하지 않았다.

검사용 소형 PCB에서 앞·뒤 및 회전을 포함한 실제 KiCad 렌더도 확인했다. 아래 그림은 이 검사용 배치이며, 완성 카드의 부품 위치도는 최신 전체 조립도를 사용한다. 접촉면 겹침은 납땜 높이·공차·필렛·열 패드 공정의 합격 판정이 아니다.

![DMQ/RGP 앞면 검사용 실제 KiCad 렌더](../review/3d/vendor/A3-package-check-front.png)

![DMQ/RGP 뒷면 검사용 실제 KiCad 렌더](../review/3d/vendor/A3-package-check-back.png)

## 모델 검증 및 연결 기준

[card_vendor_models.py](../scripts/card_vendor_models.py)는 원본 STEP를 Open CASCADE로 읽어 조립 변환, 곡면 극값을 포함한 외형, solid, 평면 접촉면과 존재하는 곡선 표시를 측정한다. 검증된 파일만 SHA256과 함께 `MODEL_BINDINGS`에 추가하며, 연결할 전기 품번과 풋프린트 이름도 확인한다. 연결 helper는 메모리에 올라온 PCB의 3D 모델 블록만 수정하며 보드를 저장하지 않는다.

- DMQ는 좌우 단자 길이가 다른 6핀 패키지다. 일반 대칭 WSON6을 대신 넣지 않는다. [TPS62825A 기계·land 도면](https://www.ti.com/lit/ds/symlink/tps62825a.pdf)
- TPS386000의 RGP는 EP 2.15 mm다. 이름이 비슷한 KiCad RGP0020D/EP 2.7 mm 또는 RGP0020H/EP 2.4 mm 모델로 치환하지 않는다. [TPS386000 기계·land 도면](https://www.ti.com/lit/ds/symlink/tps386000.pdf)
- RWB/DQN/RSV는 작은 본체뿐 아니라 비대칭 단자 및 pin1 방향을 확인한다. RSV 두 부품이 같은 공식 기계 도면을 사용하더라도 전기 symbol/MPN은 각각 유지한다. [TUSB320LAI](https://www.ti.com/lit/ds/symlink/tusb320lai.pdf), [TPS7A20](https://www.ti.com/lit/ds/symlink/tps7a20.pdf), [SN74AXC4T774](https://www.ti.com/lit/ds/symlink/sn74axc4t774.pdf), [TMUX1574](https://www.ti.com/lit/ds/symlink/tmux1574.pdf)
- 실제 금속 단자의 접촉 영역과 PCB copper land의 겹침을 확인한다. 제조사가 권장하는 land는 단자보다 길 수 있으므로 두 중심이 완전히 같다는 조건만으로 모델을 판정하지 않는다.
- 원본 파일을 변형하지 않고 KiCad의 scale 1, 회전·offset을 사용한다. 명목 외형 검증과 기계 공차·납땜 높이·전체 조립 간섭 판정은 구분한다.

## USB 다섯 부품: 기계 도면 기반 모델

가입 없는 제공처를 추가로 조사했다. 최신 [KiCad Packages3D](https://gitlab.com/kicad/libraries/kicad-packages3D) 공개 API의 SON/QFN 디렉터리를 확인했고, U13 유사 모델 `UDFN-4-1EP_1x1mm_P0.65mm_EP0.48x0.48mm.step`은 실제 높이가 **0.57mm**여서 DQN의 0.40mm 상한과 맞지 않았다. 이 후보는 채택하지 않았다. [Antmicro 공개 라이브러리](https://github.com/antmicro/hardware-components)는 FT232HQ와 RSV의 Blender 모델을 제공하지만 해당 저장소에서 기계 검토용 STEP를 확보하지 못했다.

[TI 직원의 DQN0004A 공개 답변](https://e2e.ti.com/support/power-management-group/power-management/f/power-management-forum/381934/lp5907-about-the-accurate-package-dimensions)에는 실제 STEP와 3D PDF가 포함된 ZIP 링크가 있다. 그러나 직접 다운로드는 HTTP403, 브라우저 다운로드는 차단되어 파일을 받지 못했다. 따라서 “제조사 모델이 없다”라고 판단하지 않는다. DigiKey의 소진된 게스트 할당을 우회하거나 다른 계정을 만들지 않았다.

[생성 코드](../scripts/build_card_package_models.py)는 제조사의 **package outline** 치수를 입력으로 사용하며 PCB land를 읽지 않는다. 단자와 노출 패드의 금속 solid를 각각 만들고 몸체에서 해당 공간을 제거한다. 파란 몸체는 프로젝트 생성 모델임을 나타낸다. 상면 pin1 점의 크기·색은 방향 설명용이며 제조사 실제 인쇄나 로고를 재현한 것이 아니다. 생성 파일에 `DRAWING_` 접두사를 붙이고 `drawing_derived`로 분류한다. **원본 제조사 CAD나 치수 공차 인증으로 표시하지 않는다.**

| Ref / 모델 | 공식 도면과 생성 치수 | 실제 접촉면 → PCB 판정 |
| --- | --- | --- |
| U11 / `DRAWING_FT232HQ_QFN48.step` | [FTDI Figure8.1, p51](https://ftdichip.com/wp-content/uploads/2024/09/DS_FT232H.pdf); 8×8×0.85mm, 높이 범위0.80–0.90; 48핀, pitch0.5, 단자0.25×0.55, EP6.2×6.2 | 49접점 모두 별도 패드와 대응; Cu/mask100% |
| U12 / `DRAWING_RWB0012A.step` | [RWB0012A 4221631/B](https://www.ti.com/lit/ds/symlink/tusb320lai.pdf); 1.6×1.6×0.4mm, 12핀; 좌우4단자 길이0.50, 상하8단자0.30, 폭0.20 | 12접점 대응; Cu/mask 최소98.195%. 직각 단자 안쪽 모서리 일부가 둥근 land 끝을 벗어나는 명목 형상 차이를 기록 |
| U13 / `DRAWING_DQN0004A.step` | [DQN0004A 4215302/E](https://www.ti.com/lit/ds/symlink/tps7a20.pdf); 1×1×0.4mm, 사선 안쪽 끝의4단자; EP0.48 정사각형을45°회전 | 5접점 대응; Cu100%, mask 최소96.620%. 제조사 지정 solder-mask-defined land의 개구보다 금속 접촉면이 일부 넓음 |
| U15/U16 / `DRAWING_RSV0016A.step` | [SN74AXC4T774 p33](https://www.ti.com/lit/ds/symlink/sn74axc4t774.pdf), [TMUX1574 p36](https://www.ti.com/lit/ds/symlink/tmux1574.pdf)의 공통4220314/C; 1.8×2.6×0.50mm, 높이 범위0.45–0.55; 16핀, pin1 길이0.50/chamfer0.10, 나머지 길이0.40 | 각16접점 대응; Cu/mask100%. 동일 모델을 공유해도 두 전기 MPN은 유지 |

위 겹침은 **명목 접점의 위치·방향 감사**다. 100% 미만인 값에 맞추기 위해 단자나 PCB를 줄이지 않았다. U12의 작은 모서리 차이 및 U13의 mask 개구는 납땜 공정 검토 시 실제 부품·공급사 공차와 함께 확인해야 한다. 제조사 권장 land와 모델 검증은 독립된 자료다.

[입력 치수·공차·생략 상세 JSON](../review/3d/vendor/A3-USB-drawing-model-dimensions.json)과 [OCP 실측·모든 접점 대조 JSON](../review/3d/vendor/A3-USB-drawing-model-check.json)에 원자료, SHA256, 패드별 비율과 좌표를 기록했다. DQN 도면에서 선택 사항으로 명시한 EP pin1 notch, 가변 side tie bar는 생략했다. FTDI의 선택적 단자 안쪽 곡률과 RWB의 치수 미지정 chamfer는 도면을 따른 시각적 세부로 별도 표기했다. 금속·몸체 공정, 내부 die, solder/fillet와 공차 누적은 모델 범위 밖이다.

모든 모델은 scale1/offset0/회전0으로 연결한다. 정규화된 풋프린트의 왼쪽 위 pin1과 대응하도록 STEP를 작성했다. 사본 보드에만 모델 블록을 적용한 저장·재읽기 검사에서 비모델 CAD 토큰이 같았고, 기존 두 패키지와 새 다섯 부품을 포함한10개 참조의 모델 연결을 확인했다. 실제 PCB 저장·전기 핀·배치 변경은 하지 않았다. 아래는 실카드와 별개인 앞·뒷면 검사용 PCB이며 U16의180°회전을 포함한 실제 KiCad 렌더다.

![도면 기반 USB 패키지 앞면 검사](../review/3d/vendor/A3-USB-package-check-front.png)

![도면 기반 USB 패키지 뒷면 검사](../review/3d/vendor/A3-USB-package-check-back.png)

Mini Card의 바닥 부품 한계1.35mm에 대해 U11의 제조사 높이 상한0.90mm는 명목0.45mm를 남긴다. 모델에 포함되지 않은 솔더 두께, PCB 공차, 케이스·필름·다른 부품과의 간격을 이 값에 포함한 것으로 해석하지 않는다. 전체 실제 배치·높이 검토는 최신 전체 카드 조립 감사와 함께 수행한다.

검증 재실행: 일반 Python3.12에서 `python scripts/check_card_package_models.py`를 실행한다. KiCad Python과 OCP 경로는 스크립트에 명시되어 있다. `build_card_package_models.py`로 기하를 다시 만들면 결과의 SHA를 재검토한 후 binding을 갱신해야 하며, 미검토 파일은 자동으로 연결하지 않는다.

## U13 land 간격의 도면 근거

TPS7A20 데이터시트의 DQN0004A land pattern, TI 도면 **4215302/E**, PDF p58은 solder-mask-defined land다. 네 신호 pad의 mask 개구는 0.36×0.21 mm이고 0.05 mm 이상 copper overlap을 요구한다. 중앙 exposed-pad mask는 0.48 mm 정사각형을 45° 회전한 형태다. Cu가 mask 아래로 확장되어 인접 copper 간격은 명목 0.12 mm가 된다. 현재 stock footprint에서 계산되는 0.1196 mm는 이 도면에 부합한다.

따라서 U13 내부 pad 사이에만 0.11 mm clearance 규칙을 적용할 근거가 있다. 이를 보드 전체 배선 간격으로 확대하거나 외부 track과의 간격 완화에 사용하지 않는다. 이 검토는 실제 3D 모델 검증과 별개의 footprint 검토다. [TI TPS7A20, 기계 도면 및 land pattern](https://www.ti.com/lit/ds/symlink/tps7a20.pdf)
