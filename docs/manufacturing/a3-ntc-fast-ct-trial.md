# A3 NTC 330 pF 기동 시험 조립

1 nF NTC 초도품을 대조군으로 사용한다. 두 번째 조립품 또는 재작업한 카드에서 C140·C143·C146을 Murata `GRM0335C1E331GA01D`(330 pF ±2%, 25 V, C0G, 0201)로 교체한다. 열 보호용 C171은 지정된 330 pF ±1%를 사용한다. 시험 조립에는 NTC 초도품과 같은 8층 PCB와 스텐실을 쓴다. [330 pF 시험 ZIP](../../review/a3-ntc-push-pull/A3-NTC-330PF-TIMING-TRIAL.zip) · [Murata 품번](https://www.digikey.com/en/products/detail/murata-electronics/GRM0335C1E331GA01D/7363116)

| 실장 값 | 아날로그 기동 비교 | SPI 페이로드까지 | FPGA 초기화 최대 33 ms를 전부 더한 경우 |
| --- | ---: | ---: | ---: |
| NTC 1 nF 대조군 | 34.18 ms | 56.61–61.50 ms | 89.61–94.50 ms |
| NTC 330 pF 시험군 | 26.44 ms | 48.87–53.76 ms | 81.87–86.76 ms |

전원 상승 시간을 직렬로 포함한 별도 예에서 TP1은 42.21 → 34.47 ms로 앞당겨진다. 감시 타이머를 바꿔도 벅 자체의 상승 기울기와 충전 전류는 그대로다. [기동 전류·전원 상승 비교](a3-ntc-inrush.md)

아날로그 비교는 이미 안정된 공급과 공통 시작점을 가정하고 TPS386000 후속 두 단계에 1 ms를 더한다. SPI 페이로드는 4.45–5.42 Mbit를 49.6 MHz에서 클럭당 4비트로 읽는 예다. 호스트가 1 ms에 PERST#를 해제하면 Detect 시한은 전원 유효 시점에서 21 ms다. 두 조립 모두 계산상 21 ms를 넘는다. [A3·B1 연결과 계산 근거](../power-startup-timing.md#a3-ntc-초도판) · [PCI-SIG Detect 시간](https://pcisig.com/PCI%20Express/ECN/Base/RelaxedDetectTiming)

1. C134.1–.2, TP7, TP35–TP38, TP5, TP1–TP3을 기록한다. 냉간 기동과 순간 저전압 복구에서 C74·C71·C73·C83의 실제 부하 전압과 다음 단계의 허가를 비교한다. 앞 레일이 안정되기 전에 다음 단계가 켜지거나 전압이 허용 범위를 벗어나면 1 nF를 다시 실장한다. [TI TPS386000 지연 설정](https://www.ti.com/lit/ds/symlink/tps386000.pdf#page=27)
2. 고온 기동 억제, TH1 단선·단락, 냉각 복귀 및 입력 저전압 복귀를 확인한다. TP7, R178.1, R179.1, TP35를 본다. [B1.11 Mini](b1-11-mini-startup.md)와 실제 X61 WWAN에서 REFCLK, 호스트와 FPGA의 PERST#, DONE, Detect를 같은 시간축에 기록한다. [파형 기록과 판정](../a3-b1-bring-up.md#시간-기록과-판정)
3. 시험 ZIP에 수정 KiCad, 실장 BOM·CPL·STEP, 전체 회로도 18장과 변경 시트 14·15, 동일 제품 CAM을 넣었다. 재출력한 Gerber 15개와 드릴 2개, 넷 429개, 실장 위치 및 STEP 외곽 286개를 대조했다. 초도 제작 설정은 기본 견적 ZIP을 기준으로 한다. 330 pF 선택은 실제 레일 안정과 냉간 열거를 확인한 뒤 결정한다. [검사 결과](../data/a3-ntc-fast-ct-trial.json) · [기본 견적](a3-ntc-first-article.md)
