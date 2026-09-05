# Gerber·아트워크 검토 — A3 / B1

현재 가속카드 A3는 배선 진행 중이고, 벤치 B1은 배선을 완료했습니다. **검토용 CAM과 제작 승인 파일은 구분합니다.** 실제 상태는 [B1 배선 보고서](../hardware/pcie_interface_bench/routing-report.json), [CAM 감사 JSON](../review/data/fabrication.json)의 원본 SHA·DRC·미연결 배열을 기준으로 읽습니다. 출력의 SHA가 현재 PCB와 다르면 이전 스냅샷입니다.

| 항목 | 가속카드 A3 | 인터페이스 벤치 B1 |
|---|---|---|
| 외곽 / nominal 두께 | 30.00×50.95 mm / 1.0 mm, USB-C rear notch 포함 | 150.00×108.00 mm / 1.6 mm |
| 동박 층 | 6층 | 4층 |
| 부품 / 번호 있는 패드 | 296 / 1,247 | 53 / 327 |
| 배선 상태 | 진행 중; 최신 원본 보고서 참조 | 배선 완료; ERC·DRC·parity·미연결 0 |
| 공급업체 기준 | JLC06101H-3313 | JLC04161H-3313 |

트랙·비아·드릴·미연결 수는 작업 중 바뀌므로 이 문서에 고정하지 않습니다. `fabrication.json`의 보드 통계, 출력 옵션, 도구별 드릴 수와 검사 결과를 읽습니다. 동일 번호의 별도 패드는 각각 집계하며 일반 DRC와 미연결 결과를 구분합니다. 과거 A2의 456건, B0.1의 124건 미배선은 현재 설계의 판정이 아닙니다.

## 출력과 비교 방법

[카드 CAM](../review/fabrication/card/REVIEW_ONLY_NOT_FOR_FABRICATION.txt)와 [벤치 CAM](../review/fabrication/bench/REVIEW_ONLY_NOT_FOR_FABRICATION.txt)은 동박, 앞뒤 mask·silk·paste, Edge.Cuts의 Gerber X2 및 PTH/NPTH Excellon을 포함합니다. Gerbonara가 **내보낸 Gerber·Excellon을 다시 읽어** 층별 SVG/PNG·합성도를 만듭니다. 별도 KiCad SVG는 비교용 CAD 출력이며 Gerber 재읽기 결과로 표시하지 않습니다.

감사는 CAD와 CAM의 외곽 경계·폐곡선·드릴을 대조하고 모든 출력 hash를 기록합니다. 외곽 허용오차, 드릴 수 일치 여부, 파서 경고는 최신 JSON의 실제 결과를 따릅니다. 빈 B.Paste처럼 배치 조건상 내용이 없는 층은 누락 파일과 구분합니다. 모델 메타데이터만 변경해도 PCB SHA는 달라지므로 CAM 대응을 다시 갱신해야 합니다.

[앞면 카드 비교](../review/assets/artwork/card/REVIEW_ONLY_top-comparison.png) · [뒷면 카드 비교](../review/assets/artwork/card/REVIEW_ONLY_bottom-comparison.png) · [앞면 벤치 비교](../review/assets/artwork/bench/REVIEW_ONLY_top-comparison.png) · [뒷면 벤치 비교](../review/assets/artwork/bench/REVIEW_ONLY_bottom-comparison.png). 색상은 렌더러 표시이며 실제 기판색·표면처리 사양이 아닙니다.

## 적층·임피던스·배선

이전에는 nominal 두께만 있었으나 현재는 공급업체의 실제 적층 자료와 계산 응답을 보존했습니다. 카드의 [선택한 6층 구조](../hardware/x61_accel/jlc-primary-sources/card-stackup-selected.json)와 [원본 계산 자료](../hardware/x61_accel/jlc-primary-sources), 벤치의 [4층 자료](../hardware/pcie_interface_bench/jlc-primary-sources/README.md)는 서로 다른 두께의 스택입니다. 제조사 [JLCPCB 계산기](https://jlcpcb.com/pcb-impedance-calculator)에서 받은 dielectric·동박·mask·도체 단면 조건을 사용합니다. nominal foil과 도금 후 계산 단면을 혼동하지 않습니다.

B1의 Mini 데이터·REFCLK는 100 Ω 목표, CEM 데이터·선택 USB 데이터는 90 Ω 목표로 배선했습니다. 실제 폭·간격, 공급업체 계산 결과, 쌍내 skew, 귀환 경로·PTH launch·Kelvin 연결 및 부하 전압강하는 [B1 배선 문서](bench-routing.md)와 원본 보고서에 있습니다. 두 FFC 고속 경로는 분리되어 있습니다. 카드의 차동·전원 배선 진행 결과는 최종 감사에서 확인하며 B1의 통과 결과를 카드에 적용하지 않습니다.

현재 설계 규칙은 `.kicad_pro`와 `.kicad_dru` 및 독립 checker에 정의되어 있습니다. 과거의 “Default netclass만 있음”, “트랙 최소값 0”, “고속 배선 0개” 설명은 초기 A2/B0.1 상태의 기록입니다. 공급업체 land pattern에 근거한 특정 IC 내부 pad 간 예외를 보드 전체 간격 완화로 해석하지 않습니다.

## 제작·실물 검증 범위

- 카드의 남은 배선을 완료하고 해당 원본에서 DRC·연결·CAM을 다시 확인합니다.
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

`--board card` 또는 `--board bench`로 하나만 갱신할 수 있습니다. 전체 출력 순서는 [검토 화면 안내](review-guide.md#재생성)를 따릅니다.
