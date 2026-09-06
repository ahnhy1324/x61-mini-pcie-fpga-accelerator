# 배선 후보의 부품 정보와 UUID 동기화

`scripts/sync_card_metadata.py`는 최종 후보의 기존 native 객체에 확정 정보를 적용한다. `apply(board, reference_original)` 호출 시에만 JSON/BOM/SCH를 읽으며, 모듈 import에서는 파일을 읽거나 PCB를 변경하지 않는다. PCB 저장·zone refill·연결 검사·최종 채택은 호출자가 수행한다.

현재 입력은 PCB 부품307개, BOM299행, 명시 MPN49개다. NT1–NT8은 BOM에서 제외된다. 나머지 BOM250행에 신규 MPN을 추정해 넣지 않는다. Value·Footprint와 이미 선정된 Manufacturer·MPN·Datasheet·최대 높이는 `a2-connectivity.json`, BOM, 각 schematic unit 사이에 일치해야 진행한다.

승인된 변경22개는 U33, R114, R11, R12, R106, R107, R112, R113, C15, C26, C27, R16, C79, R7, R9, R10, R101, R103, R105, R109, R111, R115다. 마지막 R115는 같은10kΩ/0402에서 Stackpole 0.01%/5ppm 품번을 적용한 변경이다. [R115 적용 검증](data/card-r115-selection.json). 다른 부품에서 예상하지 못한 Value/FPID 차이를 발견하면 중단한다. C26/C27 0402, R16 0201, C79 custom 0201의 물리 footprint가 먼저 반영되어 있어야 한다. 예전 패키지를 FPID 문자열만 바꿔 새 패키지로 표시하지 않는다.

UUID 복원은 C26/C27/R16의 기존 기록과 원본 PCB를 대조하고, C79는 원본 PCB의 footprint와 번호 패드 UUID를 사용한다. `KIID.Clone()`으로 현재 객체의 UUID만 복원한다. 4개 footprint와 번호 패드 8개만 대상이며, 새 paste-only 패드 UUID는 유지한다. 기존 Path, net, pad 형상, footprint 배치, 구리, 3D 모델과 R22 위치는 수정하지 않는다. 중복 UUID·원본 Path/핀 net 불일치는 적용 전에 거부한다.

호출 예:

```python
import pcbnew
from sync_card_metadata import apply

# 두 보드는 서로 다른 native 객체여야 한다.
original = pcbnew.LoadBoard("hardware/x61_accel/x61_accel.kicad_pcb")
candidate = pcbnew.LoadBoard("build/<final-candidate>.kicad_pcb")
report = apply(candidate, original)
# root의 기존 저장/refill/reload 및 모든 net·구리/HS/전원 검사로 이어간다.
# 이 함수 자체는 SaveBoard나 Fill을 호출하지 않는다.
```

## 실제 6층·8층 회귀

검증 스크립트는 `build/card-metadata-sync/validate.py`; 요약 증거는 [card-metadata-sync.json](data/card-metadata-sync.json)이다. 아래는 승인13개·명시MPN40개였던 시점의 역사 회귀이며 현재22개 적용 결과로 바꾸어 해석하지 않는다. 그 검증은 원본 live와 원본 후보 파일을 변경하지 않았다.

| 입력 fixture | Cu 객체 | 전체 패드 | metadata / UUID 변경 | native error 전→후 | 미연결 전→후 |
|---|---:|---:|---:|---:|---:|
| `card-completion-eight-layer/six-layer-merged` | 3295 | 1326 | 48 / 12 | 0 → 0 | 133 → 133 |
| `card-completion-eight-layer/result` | 3811 | 1326 | 48 / 12 | 0 → 0 | 86 → 86 |

두 보드 모두 동일 native footprint/pad/copper 객체 집합을 유지했다. 저장 후 재읽기에서 모든 패드 좌표·net·구리 기하가 정확히 같았고, 허용된 metadata/UUID만 제거한 **전체 native PCB 토큰**도 같았다. 따라서 custom pad primitive, paste 패드, zone, silk/Fab 그래픽과 모델도 보존되었다. 두 번째 적용은 변경 0이다. 적용 후 강제 실패를 주입한 시험에서는 변경한 metadata와 UUID를 원복했다.

기존 경고도 각각 206개/141개로 동일하다. 이 숫자는 해당 과거 fixture의 미완성 상태이며 최종 통합본의 상태가 아니다. 동기화 통과는 배선 완료나 제작 승인 의미가 아니다. 최종 채택 시에는 변경된 SHA와 복원된 UUID를 사용하는 연결·ERC/parity·3D·CAM 보고서를 다시 작성해야 한다.

## C79 3D 모델

TDK C0603X7S1A104K030BC의 [공식 characterization PDF](https://product.tdk.cn/system/files/dam/doc/product/capacitor/ceramic/mlcc/charasheet/c0603x7s1a104k030bc.pdf)는 몸체를 0.60±0.03 × 0.30±0.03 × 0.30±0.03mm로 규정한다. 최대 높이는 0.33mm다. 저장된 공식 PDF의 SHA는 기존 [선정 근거](card-c79-selection.md)와 동일하다.

현재 custom footprint는 KiCad stock `C_0201_0603Metric.step`를 scale 1, offset/rotation 0으로 참조한다. OpenCascade가 모든 STEP solid/assembly transform과 곡면 극값을 포함해 계산한 범위는 x −0.30…0.30, y −0.15…0.15, z 0…0.30mm다. 명목 몸체와 일치하므로 STEP를 수정하지 않는다. 모델 SHA256은 `453afba1c6e8ad718c79c3b370606cdf345221d24ac8202778236e8b3bfb19c7`이다.

이것은 TDK exact-part CAD가 아닌 KiCad stock 명목 패키지 모델이다. `audit_3d.py`는 기존대로 stock으로 분류하며, local footprint의 모델 binding도 일치한다. 높이 공차 0.03mm는 모델을 임의 확대한 값이 아니라 구매 부품의 `HeightMax_mm=0.33`로 기록한다. 납땜 높이, 패키지 공차 조합과 실물 조립 여유를 모델이 보증하지 않는다. 현재 `populate_pcb_a2.py`와 custom footprint는 이 올바른 binding을 유지하므로 모델 생성/연결 코드 변경은 필요하지 않았다.
