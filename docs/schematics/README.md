# 회로도

| 보드 | 초도 검토 기준 | 벡터 회로도 | 편집 원본 및 검증 |
| --- | --- | --- | --- |
| X61 가속카드 A3 NTC | 저상형 8층, U45·U44 열 보호, R173 조정 | [18장 PDF](../../review/a3-ntc-push-pull/A3-NTC-schematics.pdf) · [P2 4·7·8·14·15쪽](../../review/a3-ntc-push-pull/A3-NTC-P2-sheets.pdf) · [전원·열 14–18쪽](../../review/a3-ntc-push-pull/A3-NTC-power-thermal-sheets.pdf) | [기본형·소량형 KiCad와 검증 ZIP](../../review/a3-ntc-push-pull/A3-NTC-FIRST-ARTICLE-RFQ.zip) |
| PCIe 인터페이스 벤치 B1.11 | Pi 5, Mini PCIe 및 일반 PCIe, 4층, U22 CEM 리셋 타이머 | [10장 PDF](../../review/b1-cem-release-timer/B1.11-schematic.pdf) | [기본형 KiCad와 검증 ZIP](../../review/b1-cem-release-timer/B1.11-CEM-RELEASE-ENGINEERING.zip) · [실장 옵션 ZIP](../../review/b1-cem-release-timer/B1.11-POPULATION-OPTIONS.zip) |

[통합 검토 화면](../../review/index.html)의 시트 선택에서 페이지별 벡터 도면, 동박과 3D를 열 수 있습니다. [A3·B1 시트별 회로 안내](../schematic-review.md)

A3 NTC의 1쪽에서 하위 시트를 열고, 18쪽에서 TH1의 온도 판정, 16쪽에서 `INPUT_OK`와 FPGA 전원 허가를 확인합니다. [P0–P2 항목별 결과](../a3-review-findings.md)

이전 회로도에는 TMP303C를 사용하는 A3 SPI, B1.10, 120 Ω A3 비교 기준과 B1.2 이하가 있습니다. [A3 SPI 17장](../../review/a3-spi-bias/A3-SPI-bias-schematic.pdf) · [B1.10 10장](../../review/b1-12v-monitor/B1.10-schematic.pdf) · [이전 판본 폴더](history/)
