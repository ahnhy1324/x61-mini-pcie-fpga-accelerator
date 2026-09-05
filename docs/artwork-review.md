# Gerber·아트워크 검토

**REVIEW_ONLY / NOT_FOR_FABRICATION.** 현재 A2와 B0.1은 배선이 끝나지 않았다. 아래 파일은 실제 KiCad에서 출력한 검토 자료이며 발주 파일이 아니다. Gerber를 생성할 수 있다는 사실이나 일반 DRC 위반 0건은 제작 가능 판정이 아니다.

| 항목 | 가속카드 A2 | 인터페이스 벤치 B0.1 |
|---|---:|---:|
| 외곽 중심선 크기 | 30.00 × 50.95mm | 150.00 × 108.00mm |
| 동박 층 / nominal 두께 | 6층 / 1.0mm | 4층 / 1.6mm |
| 부품 / 번호 있는 패드 | 153 / 772 | 53 / 327 |
| 트랙 선분 / via | 9 / 3 | 0 / 0 |
| PCIe·REFCLK 트랙 선분 | 0 | 0 |
| 미배선 DRC 항목 | **456** | **124** |
| 일반 DRC / 회로도 parity | 0 / 0 | 0 / 0 |
| PTH 드릴 / NPTH 드릴 | 3 / 2 | 175 / 10 |
| Gerber X2 층 파일 | 13 | 11 |

숫자는 [재현 가능한 감사 결과](../review/data/fabrication.json)의 KiCad 9.0.7 실행 결과다. 패드 수에는 동일 번호를 가진 별도 패드도 각각 포함한다. 일반 DRC와 미배선은 보고서의 서로 다른 배열에서 집계했다. PCB 모델 메타데이터가 바뀌면 같은 스크립트로 다시 출력하여 SHA-256을 갱신한다.

## 확인한 출력

- [A2 CAM 파일](../review/fabrication/card/REVIEW_ONLY_NOT_FOR_FABRICATION.txt), [벤치 CAM 파일](../review/fabrication/bench/REVIEW_ONLY_NOT_FOR_FABRICATION.txt): 모든 동박, 앞뒤 mask·silk·paste, Edge.Cuts의 **Gerber X2**와 PTH/NPTH를 분리한 mm Excellon, SVG 드릴 맵을 포함한다. 파일명과 Gerber/드릴 주석에 검토 전용 상태를 넣었다. 주석 추가로 도형은 바꾸지 않았다.
- Gerber와 Excellon을 **Gerbonara로 다시 읽어** 각 층 SVG/PNG와 앞뒤 합성도를 만들었다. KiCad SVG를 Gerber 미리보기로 바꿔 부르지 않았다. 원본 KiCad 층별 SVG/PNG도 따로 남겼다.
- 두 보드의 Edge.Cuts는 KiCad에서 닫힌 외곽 polygon으로 읽힌다. Gerber의 외곽 선폭 포함 경계는 CAD 경계와 **0.01mm 이내**로 일치한다. 드릴 객체 합계는 CAD의 실제 구멍 합계와 일치한다. 레이어 누락이나 외곽 크기 전환 오류는 이 비교에서 발견되지 않았다.
- A2의 0.2mm 트랙은 GND와 buck SW 주변의 짧은 연결뿐이다. In2/In3에는 via land 3개만 있고, 이 층을 신호 배선 완료로 해석할 수 없다. GND 영역은 In1/In4에 존재한다. 벤치는 내부 두 층에 GND 영역이 있지만 외부 신호·전원 트랙은 없다.
- A2 드릴은 via 0.3mm 3개와 2.6mm NPTH 2개다. 벤치 PTH는 0.7/1.0/1.3mm, NPTH는 1.1/1.6/2.35/2.7/3.2mm다. 실제 tool별 좌표·구멍 수는 JSON과 드릴 맵에서 확인한다. 벤치 B.Paste는 뒷면 실장 부품이 없어 빈 파일로 출력되며, 누락 파일과 구분한다.

## 제작을 막는 항목

1. **미배선과 신호 무결성:** PCIe·REFCLK·주요 전원 배선을 완료해야 한다. 현재 연결되지 않은 패드와 평면 사이의 신호 귀환, 길이 편차, 전원 전압강하를 Gerber 외관만으로 검증할 수 없다.
2. **층 구성과 제약:** 두 PCB 모두 상세 dielectric/copper stackup이 저장되지 않았다. nominal 두께만으로 85/90/100Ω 중 어떤 전송선 요구도 달성했다고 판단하지 않는다. 현재 Default netclass만 있으며 인터페이스별 배정과 custom 길이·skew 규칙은 없다. 제조사 층 구성과 인터페이스 조건을 확정한 뒤 실제 폭·간격·제약을 입력한다.
3. **제조 최소값:** 전역 minimum track width와 silk clearance가 0이고 mask 확장·최소 web도 0이다. 다만 **Default netclass clearance 0.2mm는 설정돼 있다.** 이를 “clearance 검사가 없다”고 해석하지 않는다. 공급 업체의 동박·mask·silk·드릴 공정 한계를 반영해야 한다. 현재 보이는 실크 글자 최소 높이는 0.8mm, 선폭은 0.1mm다.
4. **카드 엣지 제작 조건:** A2의 Gerber 동박·외곽은 커넥터 형태를 담지만, 발주용 gold-finger 도금·bevel·공차·마스킹 지시는 아직 승인된 제조 도면으로 완성되지 않았다. 벤치 소켓·카드 지지대의 조립 높이와 삽입성은 별도 기구/3D 검토와 실물 시험 대상이다.

제조사 조건이 없는 수치를 임의로 강화하여 통과 표시를 만들지 않았다. 이 감사는 CAD를 수정하거나 zone을 다시 채우지 않고 저장된 상태를 읽었다.

## 시각 비교와 한계

앞뒤 Gerber 합성도에서 실크 방향, 커넥터 핀 1, 카드 엣지 key, 실장 면과 드릴 배치를 CAD 출력과 대조했다. 화면의 녹색 soldermask와 금속색은 렌더러 표시색이며 실제 도금·기판 색상 명세가 아니다. 아래의 좌우 그림은 크기와 배치를 비교하는 자료이며 픽셀 단위 동등성 검사가 아니다.

![A2 앞면: 실제 Gerber 재읽기와 CAD 출력](../review/assets/artwork/card/REVIEW_ONLY_top-comparison.png)

![벤치 앞면: 실제 Gerber 재읽기와 CAD 출력](../review/assets/artwork/bench/REVIEW_ONLY_top-comparison.png)

[A2 뒷면 비교](../review/assets/artwork/card/REVIEW_ONLY_bottom-comparison.png), [벤치 뒷면 비교](../review/assets/artwork/bench/REVIEW_ONLY_bottom-comparison.png). 각 동박·mask·silk·paste·외곽 층의 원본 Gerber, 재읽기 SVG/PNG, CAD SVG/PNG 경로는 JSON에 담았다.

Gerbonara는 KiCad의 RoundRect macro 미사용 인자와 Excellon의 header 이후 G90 배치에 경고를 냈다. 도형·드릴 읽기는 완료됐고 경고 원문도 JSON에 보존했다. 이 파서 한 종류의 해석과 외곽/드릴 비교만으로 모든 aperture, stencil, annular ring, 제조사 CAM 공정을 인증하지 않는다. 최종 배선 이후 다른 CAM 뷰어와 제조사 DFM을 추가로 대조해야 한다. 사용한 파서의 기능과 형식 범위는 [Gerbonara 공식 문서](https://gerbolyze.gitlab.io/gerbonara/)에 따른다.

## 재생성

일반 Python에 `gerbonara==1.5.0`, `resvg-py`, `Pillow`가 필요하다. 이 작업 환경에서는 `build/fabrication-deps` 아래에 설치했으며 시스템 Python 환경을 변경하지 않았다.

```powershell
python -m pip install --target build/fabrication-deps gerbonara==1.5.0 resvg-py Pillow
python scripts/audit_fabrication.py --kicad-cli 'C:\Program Files\KiCad\9.0\bin\kicad-cli.exe' --kicad-python 'C:\Program Files\KiCad\9.0\bin\python.exe'
```

`--board card` 또는 `--board bench`로 하나만 갱신할 수 있다. 각 실행은 보드를 `build/fabrication-snapshots`에 복사하여 출력하며, 원본은 저장하지 않는다. JSON은 원본 SHA-256, 실행 중 원본 변경 여부, 실제 export 옵션·로그 및 모든 산출물 checksum을 기록한다. **원본 hash가 달라지면 해당 CAM 묶음은 최신본으로 취급하지 않는다.**
