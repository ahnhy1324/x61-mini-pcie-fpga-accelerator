# 카드의 검토된 GND 보강 경로

[`route_card_ground_repair.py`](../scripts/route_card_ground_repair.py)는 98f 배선 전처리 후보에서 누락된 GND 패드 45개를 연결한 검토 결과를 재사용한다. 좌표·레이어·폭은 [`card-ground-routes-98f.json`](data/card-ground-routes-98f.json)에 실제 KiCad 정수 nm 단위로 기록했다. 라이브 PCB나 본선 배선 파이프라인을 이 모듈 자체가 열거나 저장하지 않는다.

```python
from route_card_ground_repair import prepare, audit

report = prepare(board)
# 호출자가 zone fill → save → reload를 수행한다.
result = audit(reloaded_board, report)
```

`prepare(board)`는 35개 경로 그룹의 필요성을 먼저 판단한다. 그룹의 대상 패드가 모두 기존 GND 주 연결 그룹에 속하면 해당 그룹 전체를 건너뛴다. U12.10/.11처럼 공통 가지를 사용하는 패드는 함께 판단한다. 일부만 연결된 그룹은 나머지 패드를 위해 공통 경로를 유지하며, 이때 그룹 전체의 검토된 패드 위치와 면이 일치해야 한다. 필요한 경로와 정확히 같은 기존 구리는 중복 추가하지 않는다.

적용 전에는 외부 net의 실제 구리·드릴, 보드 모서리, 새 비아의 두 기존 GND 기준면 접촉을 검사한다. 트랙에 0.128 mm 구리 간격, 드릴에 0.255 mm 여유 기준을 사용한다. 이는 보드 규칙 0.125/0.25 mm에 계산 여유를 둔 값이다. 슬롯은 `HasDrilledHole()`에 의존하지 않고 실제 드릴 크기와 hole polygon으로 검사한다. 추가될 구리까지 포함한 연결 그래프를 계산하므로, 기존 공유 GND 앵커가 다른 후보에서 없어지면 패드 위치가 같더라도 연결 성공으로 처리하지 않는다. 검사 실패는 `ValueError`로 알리며 구리를 추가하지 않는다.

KiCad의 native `BuildConnectivity()`가 기존 트랙 net을 접촉 패드의 net으로 재지정할 수 있으므로, helper는 기존 net identity를 보관한다. 재지정이 발생하면 원래 net을 복원하고 실패한다. 잘못 연결된 외부 net을 GND 경로로 받아들이지 않는다. 연결 여부는 native pad/track/via 인접 관계와 **각 저장된 GND filled polygon에 대한 양의 구리 접촉**으로 판단한다. 같은 net 이름만으로 서로 떨어진 island를 합치지 않는다.

`audit(board, report)`는 검토된 구리의 폭·레이어·위치가 실제 구리에 포함되는지, 외부 net/드릴 간격과 기준면 접촉이 유지되는지, 대상 45개 패드가 접지 주 연결 그룹에 속하는지 확인한다. 트랙의 native T-junction 분할은 같은 구리 면적을 보존하면 허용한다. 전체 GND 패드의 미연결 수와 `all_ground_pads_connected`도 별도로 반환한다. 새 후보에 추가된 다른 패드까지 이 45개 경로가 해결한다고 가정하지 않는다. 이후 native 전체 심각도 DRC 및 보호 회로 검사도 필요하다.

## 98f 기준 검증

검증 입력 SHA256은 `98f0b792cfdd9ac4288b45de6d91640460277359e17b33151f512d5133f541f0`이다. 이전 755 SES import 후보와 구분한다. 원래 GND 패드 340개 중 295개가 연결됐으며, 누락 45개는 모두 기존 인접 트랙이 없는 단독 패드였다.

- GND 트랙 57개(폭 0.125 mm), through-via 2개(직경/드릴 0.4/0.2 mm)를 추가한다. 기존 패드와 구리 UUID/net/레이어/폭/좌표는 보존한다.
- 새 비아 중심은 (116.4, 117.6), (117.6, 117.6) mm이다. J1.26/.29에서 각각 2.0 mm로 연결된다. 금도금 land와 annulus 간격은 0.6 mm인 off-pad 비아다. 접점 부근의 허용 창은 이 검토된 경로에 한정된다.
- 접점 경로 최대 길이는 4.393 mm, 부품 GND 보강 경로 최대는 C36.2의 2.721 mm이다. U12.10/.11은 공통 직각 가지로 C93.2 GND에 연결한다.
- 정확한 구리 재현, 재적용 시 추가 0개, U12 공유 그룹을 먼저 연결한 부분 적용, 외부 구리 교차 거부, native net 재지정 거부를 확인했다. 실패 fixture에서도 기존 구리와 패드는 보존됐다.
- fill/save/reload 후 **GND 340/340 연결**, 총 트랙 865개·비아 298개. native 구리/드릴/모서리/슬리버 위반은 0개다. 기존 다른 net의 `via_dangling` 50개는 남아 있다.
- 전체 미연결은 338→293개다. power Kelvin 4개, load pickup 8개, SENSE/CT 16개, U8 reset CT, TMP302 로컬 전원 검사도 통과했다.

재현 기록은 ignored `build/card-ground-fanout-98f/formal-helper-check.json`, `formal-replay-drc.json`, `formal-protected-audits.json`에 있다. 원래 검토 후보의 전체 구리와 재현 결과를 직접 대조했다. 이후 배치·보호 경로가 바뀌면 이 수치를 그대로 최종 검사값으로 사용하지 않는다.

이 검사는 구리 연결과 간격을 확인한다. 접지 전압차, 전류 분포, 고주파 return 경로의 임피던스·인덕턴스 또는 EMC 성능을 검증한 결과는 아니다. 다른 net의 배선과 최종 제조 검토는 계속 필요하다.
