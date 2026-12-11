# A3 NTC와 B1.10 초도 실크 검토

실크에서 먼저 읽어야 할 것은 소켓 용도, 전원과 접지, LED의 기능, 시험 신호다. 부품 번호는 가까운 부품과 혼동 없이 배치하고, 조밀한 영역의 부품 식별은 KiCad 조립도와 CPL 좌표를 사용한다. PCBWay 공개 공정표의 문자 높이 0.80 mm와 획 0.15 mm를 A3의 기능 표기에 적용했다. 마스크 개구와 실크의 0.15 mm 간격은 양쪽 보드의 CAD와 제조 플롯을 검토하는 기준으로 사용했다. 제작사 CAM의 인쇄 및 등록 공차는 초도 승인 때 확인한다. [PCBWay 실크 공정표](https://www.pcbway.com/capabilities.html) · [JLCPCB 문자·마스크 간격 지침](https://jlcpcb.com/blog/character-design-specifications)

| 적용 대상 | 수정 사항 | 실제 마스크 개구와 글자 사이의 최소 간격 |
| --- | --- | --- |
| A3 NTC 상면 | `PRG`, `UEN`, `FLT`, `R32`, `U14` 이동. U12 출력 계측점 TP14·TP15를 `OUT1`·`OUT2`로 표시. | 0.090 → 0.165 mm |
| A3 NTC 하면 | `U6`을 인접 패드와 칩 외곽선에서 띄웠다. `JTAG 1V8`과 상면 기능 표기의 획을 0.15 mm로 맞췄다. | 0.144 → 0.153 mm |
| B1.10 상면 | `JH1`·`JH2`·`JC1`·`C8`·`R33`·`R21`을 인접 패드에서 띄웠다. | 0.003 → 0.178 mm |
| B1.10 하면 | TP3과 TP6의 표기를 Pi 쪽 `M_DET_WAKE`·`C_DET_WAKE`로 교정했다. DUT 쪽 WAKE#와 버퍼 출력은 서로 다른 넷이다. | 0.173 mm |

A3의 `C9`·`R9`, `R2`·`FLT`·`R5`, `D3`과 LED 기능 표기는 최종 3D와 실크 플롯을 함께 확인했다. `D1 PWR`·`D2 PG`·`D3 DONE`은 BOM·CPL에 모두 실장으로 들어 있다. TP12 `V5`에는 별도 부품이 없고, 인근의 U30·U40과 USB-C 커넥터 J3는 모두 실장한다. R1·R2·C166은 DNP다. TP14·TP15에서는 U12 TUSB320LAI의 전류 광고 상태 출력을 읽는다. TI 표 3에서 OUT1은 1.5 A와 3.0 A 광고 모두에서 LOW여서 기존 전원 허가 판정과 일치한다. [A3 NTC 회로도 10–12쪽](../../review/a3-ntc-push-pull/A3-NTC-schematics.pdf#page=10) · [TI TUSB320LAI 표 3](https://www.ti.com/lit/ds/symlink/tusb320lai.pdf#page=12) · [B1.10 WAKE 경로](../interface-bench.md#wake-격리와-측정)

KiCad의 문자 윤곽과 재임포트한 양면 실크·마스크 형상을 같은 좌표로 비교했다. 플롯 공차 0.001 mm를 적용한 범위에서 A3 문자 66개와 B1.10 문자 189개의 윤곽이 최종 Gerber에 남고, 개구와 겹치는 실크 면적 및 기판 외곽 밖의 잉크 면적은 양면 모두 0이었다. 이 수치는 설계 출력의 형상 판정이다. 일부 소형 참조번호는 0.10–0.14 mm 획을 유지하므로 제작사에서 인쇄 재현성을 검토하고, 조립품 식별에는 CPL도 함께 사용한다. [양면 CAD·Gerber·3D 검토](../../review/index.html) · [A3 형상 데이터](../data/a3-ntc-silkscreen.json) · [B1.10 형상 데이터](../data/b1-10-silkscreen.json)
