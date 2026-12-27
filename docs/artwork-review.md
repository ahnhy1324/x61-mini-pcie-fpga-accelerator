# Gerber·아트워크 검토 — A3 / B1

[현재 카드 R4.10](manufacturing/a3-ntc-r4.md)는 8층, [B1.12](manufacturing/b1-12-mini-delay.md)는 4층입니다. R4.10의 U1 동박·마스크·페이스트 각각 381개, U46 각 10개를 확인했습니다. 홀 654개와 비아 648개 중 충전·평탄화·도금 대상 188개를 확인했습니다. [커패시터 패드 226개·스텐실 개구 224개](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-lands.svg)를 대조했습니다. [구리 영역과 접지 변경](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-copper.svg) · [R171과 U6.2의 공용 비아 검토](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-io1.svg)

## 이전 60 Ω 카드와 B1.9

저상형 가속카드 A3는 8층, B1.9는 4층입니다. KiCad ERC, DRC, 회로도–PCB 대조 및 미연결은 양쪽 모두 0건입니다. 제조 승인과 실물 시험은 남아 있습니다. [A3 60 Ω CAM·검사 ZIP](../review/a3-direct-monitor/A3-FB3-FB5-60R-REVIEW-ONLY.zip) · [B1.9 CAM·검사 ZIP](../review/b1-source-power-good/B1.9-CEM-ENGINEERING.zip)

| 항목 | 가속카드 A3 | 인터페이스 벤치 B1 |
|---|---|---|
| 외곽 / nominal 두께 | 30.00×50.95 mm / 1.0 mm, USB-C rear notch 포함 | 150.00×108.00 mm / 1.6 mm |
| 동박 층 | 8층 | 4층 |
| 배선 상태 | 배선 완료, ERC·DRC·회로도 대조·미연결 0건 | 배선 완료, ERC·DRC·회로도 대조·미연결 0건 |
| 공급업체 기준 | PCBWay 맞춤 8층 견적, 최종 적층 승인 대기 | JLC04161H-3313 |

트랙·비아·드릴 통계와 출력 옵션은 A3 초도 견적 ZIP의 `Checks/A3-60R-assembly-verification.json`과 B1.9 검토 ZIP의 `Verification/engineering-checks.json`에서 확인합니다. 이전 A3 기준판의 거버는 [배선 이력](../review/routing.html)과 [기준판 보관 자료](archive/a3-baseline/)에서 볼 수 있습니다.

## 출력과 비교 방법

[60 Ω 초도 제작 CAM](../review/a3-60r-first-article-rfq.zip)과 [B1.9 벤치 CAM](../review/b1-source-power-good/B1.9-CEM-ENGINEERING.zip)은 동박, 양면 마스크·실크·페이스트와 Edge.Cuts의 Gerber X2 및 PTH/NPTH Excellon을 포함합니다. Gerbonara로 Gerber·Excellon을 다시 읽어 층별 이미지와 합성도를 만들었습니다. KiCad에서 직접 출력한 CAD 도면도 옆에서 확인할 수 있습니다.

A3의 15개 거버와 PTH·NPTH, B1.9의 11개 거버와 PTH·NPTH를 KiCad에서 출력했습니다. 독립 읽기로 A3 홀·슬롯 656개와 B1.9 PTH 489개·NPTH 10개를 확인했습니다. B1.9의 U8 인접 패드 개구 및 JG1 주변 랜드와 드릴도 대조했습니다. [A3 층별 거버 및 드릴](../review/index.html#current-artwork) · [B1.9 거버 중첩](../review/index.html#b1-source-power-good)

색상은 렌더러의 레이어 표시입니다. 실제 기판색과 표면처리는 제조 명세에서 확인합니다. [A3 열 보호 회로의 하면 거버](../review/a3-direct-monitor/a3-tmp303c-tps3898-cam.png) · [TPS2553 기준판 상면 비교](../review/a3-direct-monitor/a3-routed-top-cam.png) · [B1.8 U8 주변 CAM](../review/b1-cem-low-overdrive/B1.8-registered-cam.svg) · [B1.2 기준판 양면](../review/index.html#visual)

## 적층·임피던스·배선

현행 A3는 8층 맞춤 적층과 완성 접점 두께 1.00 ± 0.10 mm를 요청합니다. B1은 JLCPCB의 4층 JLC04161H-3313을 사용합니다. A3의 예전 6층 계산 자료는 초기 임피던스 계산 이력에 남아 있습니다. [A3 8층 단면](card-eight-layer-stack.md) · [B1 4층 자료](../hardware/pcie_interface_bench/jlc-primary-sources/README.md)

B1의 Mini 데이터·REFCLK는 100 Ω 목표, CEM 데이터·선택 USB 데이터는 90 Ω 목표로 배선했습니다. 실제 폭·간격, 공급업체 계산 결과, 쌍내 skew, 귀환 경로·PTH launch·Kelvin 연결 및 부하 전압강하는 [B1 배선 문서](bench-routing.md)와 원본 보고서에 있습니다. 두 FFC 고속 경로는 분리되어 있습니다. 카드의 차동·전원 배선 진행 결과는 최종 감사에서 확인하며 B1의 통과 결과를 카드에 적용하지 않습니다.

현재 설계 규칙은 `.kicad_pro`와 `.kicad_dru` 및 독립 checker에 정의되어 있습니다. 과거의 “Default netclass만 있음”, “트랙 최소값 0”, “고속 배선 0개” 설명은 초기 A2/B0.1 상태의 기록입니다. 공급업체 land pattern에 근거한 특정 IC 내부 pad 간 예외를 보드 전체 간격 완화로 해석하지 않습니다.

## 제작·실물 검증 범위

- A3의 X61 하면 패키지 높이와 실제 삽입·체결 여유를 확인합니다. [X61 장착 검토](a3-x61-fit.md)
- 선택한 적층과 임피던스 계산은 공급업체의 최종 공정·쿠폰 승인으로 확정합니다. FFC·커넥터 launch, 귀환·스큐 보정의 실제 채널 특성은 별도 검증합니다.
- gold finger·bevel·도금, USB-C notch와 mask·annular ring·드릴 공차는 실제 주문 도면과 제조사 DFM에서 확인합니다. Gerber 외관만으로 제조 조건을 승인하지 않습니다.
- [기구 조립 M1](bench-mechanical-design.md)의 카드 고정·FFC·브래킷과 실제 DUT 공차를 시험합니다. 전원 제한·전압강하·열·기동·부하 급변 시험도 실물에서 확인합니다.

파서 경고와 외곽·드릴 비교만으로 모든 aperture·stencil·CAM 공정을 인증하지 않습니다. 최종 데이터는 다른 CAM 뷰어와 제조사 DFM에서도 대조합니다. [Gerbonara 공식 문서](https://gerbolyze.gitlab.io/gerbonara/).

## 재생성

일반 Python의 `gerbonara==1.5.0`, `resvg-py`, `Pillow`를 사용합니다. 다음 감사는 원본 PCB를 저장하지 않고 복사본을 출력하며 원본/출력 SHA와 실행 중 원본 변경 여부를 기록합니다.

```powershell
python -m pip install --target build/fabrication-deps gerbonara==1.5.0 resvg-py Pillow
python scripts/audit_fabrication.py --kicad-cli 'C:\Program Files\KiCad\9.0\bin\kicad-cli.exe' --kicad-python 'C:\Program Files\KiCad\9.0\bin\python.exe'
```

`--board card`는 비교 화면의 이전 A3 기준판을 사용합니다. 현행 A3를 새 디렉터리에 출력할 때는 `--board card --pcb hardware/x61_accel_a3/x61_accel.kicad_pcb --output-root build/current-a3-cam`을 사용합니다. [검토 화면 안내](review-guide.md#재생성)
