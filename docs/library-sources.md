# CAD 라이브러리 출처 — A3 / B1

확인일 2026-09-05. 제조사 사이트 외에 Mouser·DigiKey 및 연결된 CAD 제공 서비스를 확인했다. **제조사가 자체 3D solid를 제공하지 않는다는 안내만으로 유통사 라이브러리에도 모델이 없다고 판단할 수 없다.** 실제 채택한 모델의 파일·SHA-256·좌표 변환과 형상 대조 결과는 [3D 검토](3d-review.md), [원본 출처 기록](../review/3d/vendor/README.md), [모델 감사 JSON](../review/data/models.json)에 있다.

## FPGA: 전기 품번과 3D 파일을 구분

현재 A3 회로도와 [BOM](../hardware/x61_accel/bom-a2.csv)의 U1은 `LFE5UM-25F-8BG381C`다. 3D 모델의 출처는 DigiKey의 **`LFE5U-25F-8BG381C`용 Ultra Librarian 라이브러리**다. 다운로드한 `LFE5U_25F_8BG381C.zip`에 `CABGA381_LAT.step`이 들어 있다. 이는 실제 UM 품번의 제조사 인증 모델이 아니라 **동일 패키지에 맞춘 제3자 모델(`package_match`)**로 분류한다. U형의 심볼·핀 기능·넷리스트로 전기 설계를 교체하지 않았다. [DigiKey 모델 페이지](https://www.digikey.co.il/en/models/5358091).

| 확인한 경로 | 확인 결과 |
|---|---|
| [Mouser: 정확한 UM 품번](https://www.mouser.com/en/ProductDetail/Lattice/LFE5UM-25F-8BG381C?qs=SElPoaY2y5J82lO7tUZJGA%3D%3D) | ECAD의 제작·요청 안내와 Library Loader 링크를 확인했다. 이 페이지 안내만으로 정확한 UM 품번의 STEP 파일이 준비됐다고 확정하지 않았다. |
| [DigiKey: 정확한 UM 품번](https://www.digikey.com/en/products/detail/lattice-semiconductor-corporation/LFE5UM-25F-8BG381C/5358097) | 실제 품번과 381-CABGA 17×17mm 패키지를 확인했다. 이번 조사에서는 이 품번에 직접 연결된 STEP 다운로드를 확인하지 못했다. |
| [DigiKey: 동일 BG381 패키지의 U 품번](https://www.digikey.co.il/en/models/5358091) | 3D 모델 제공 표시를 확인하고 STEP이 포함된 라이브러리를 실제로 다운로드했다. |

따라서 **정확한 UM 품번용 STEP의 제공 여부는 미확인**이며 “없음”으로 기록하지 않는다. ECAD 아이콘·심볼·풋프린트 존재와 실제 3D 파일 취득은 별도 확인 항목이다.

패키지 대응 근거는 다음과 같다.

- Lattice ECP5 데이터시트의 주문표 §5.2.1, p100–101은 두 정확한 품번을 모두 lead-free caBGA 381로 분류한다. Table 1.1, p12의 공통 패키지 행은 17×17mm, 피치 0.8mm다. [ECP5 데이터시트 Rev 3.4](https://www.latticesemi.com/view_document?document_id=50461).
- 패키지 도면 §116, p121은 LAE5UM-45F만 제외하는 381-ball caBGA 공통 도면이므로 위 두 품번이 모두 해당한다. 도면은 20×20 배열에서 일부 볼이 생략된 381볼, 몸체 17mm, 피치 0.8mm, 최대 전체 높이 1.76mm를 규정한다. [Lattice Package Diagrams Rev 8.8](https://www.latticesemi.com/view_document?document_id=213).

이는 패키지 수준에서 모델을 적용할 근거다. 파일의 실제 볼 배치·원점·방향·높이는 별도로 대조하며, 진행된 수치 대조만 [3D 검토](3d-review.md)에 기록한다. 명목 모델이 제조 공차, 실장 높이, 납땜 형상이나 전체 조립 간섭을 보증하지 않는다.

## 벤치 커넥터

JM1은 TE `2041262-1`의 공식 고객용 STEP, JC1은 Samtec `PCIE-164-02-F-D-TH`의 공식 CADENAS STEP을 사용한다. Samtec 모델은 이메일·가입 없이 공식 구성 화면에서 취득했다. 두 부품의 정확한 다운로드 출처, 모델 원본과 도면의 차이, PCB 좌표 대조는 [3D 검토](3d-review.md)와 [원본 출처 기록](../review/3d/vendor/README.md)에 남겼다. [TE 제품 페이지](https://www.te.com/en/product-2041262-1.html), [Samtec 공식 CAD 구성 화면](https://samtec-embedded.customer-domain.samtec.com/3d-cad-models/sso/?PORTAL=pcomm&catalog=samtec&page=CADmodels&part=PCIE-164-02-F-D-TH&partFixed=false).

## A3 신규 IC와 USB-C

A3는 카드에 USB-C·FT232HQ 브리지·1.8 V JTAG 격리·정밀 전압 감시 회로를 추가했습니다. 다음 7종 IC는 **DMQ/RGP 원본 STEP 취득·검증과 나머지 공식 도면 기반 STEP 작성·검증을 완료**했습니다. 모델 미확보를 심볼·풋프린트·PCB 회로 미구현과 혼동하지 않습니다.

| 부품군 | reference | 검증할 패키지 |
|---|---|---|
| TPS62825A | U3/U4/U5 | DMQ0006A 비대칭 6핀 |
| TPS386000 | U20/U21 | RGP20, EP 2.15 mm |
| FT232HQ | U11 | QFN48, 8×8 mm, EP 6.2 mm |
| TUSB320LAI | U12 | RWB0012A |
| TPS7A2033 | U13 | DQN0004A |
| SN74AXC4T774 | U15 | RSV0016A |
| TMUX1574 | U16 | RSV0016A |

각 DigiKey·TI/Ultra Librarian URL과 exact land·pin1 검증 조건은 [A3 모델 확보 기록](card-model-sources.md)에 있습니다. 다운로드 승인, 파일 취득, 치수·방향 검증, PCB 연결 완료를 각각 구분합니다. 실제 파일·SHA·binding이 없는 항목을 모델 완료로 세지 않습니다.

J3 `CX90M-16P`는 Hirose가 직접 제공한 모델을 사용합니다. [Hirose 공식 STEP](https://www.hirose.com/en/product/document?clcode=CL0480-0513-0-00&productname=CX90M-16P&series=CX&documenttype=3DDrawing_STEP&lang=en&documentid=CX90M-16P_4800513000_3D_STEP)을 이미 확보했고 접점·shell tab·offset·PCB notch·상하 돌출을 대조했습니다. [모델 검사](../review/3d/vendor/CX90M-model-check.json), [USB-C 하드웨어](usb-c-hardware-design.md).

## Pi 5와 벤치 기구

Pi 5는 [Raspberry Pi 공식 모델 배포](https://pip.raspberrypi.com/categories/892-raspberry-pi-5)의 STEP를 사용합니다. 원본 ZIP·SHA·MIT 라이선스와 모델 정확도 안내는 [기구 모델 출처](../review/3d/bench-mechanics/vendor/README.md)에 보존했습니다. [B1 기구 설계](bench-mechanical-design.md)의 baseplate·upright·jaw는 프로젝트 설계 CAD이고, FFC와 미선정 CEM 카드 외형은 명시된 공간 모델입니다. 제조사 부품 CAD로 표시하지 않습니다.
