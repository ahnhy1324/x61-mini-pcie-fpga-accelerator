# 회로도

| 보드 | 초도 검토 기준 | 벡터 회로도 | 편집 원본 및 검증 |
| --- | --- | --- | --- |
| X61 가속카드 A3 | 저상형 8층, FB3–FB5 60 Ω, R17/R19 470 Ω | [17장 PDF](../../review/a3-direct-monitor/A3-60R-schematic.pdf) | [KiCad·검증 ZIP](../../review/a3-direct-monitor/A3-FB3-FB5-60R-REVIEW-ONLY.zip) |
| PCIe 인터페이스 벤치 B1.10 | Pi 5, Mini PCIe 및 일반 PCIe, 4층 | [10장 PDF](../../review/b1-12v-monitor/B1.10-schematic.pdf) | [KiCad·검증 ZIP](../../review/b1-12v-monitor/B1.10-CEM-ENGINEERING.zip) |

[통합 검토 화면](../../review/index.html)의 시트 선택에서 페이지별 벡터 도면, 동박과 3D를 열 수 있습니다. [A3·B1 시트별 회로 안내](../schematic-review.md)

[A3 Master SPI 바이어스 검토판](../a3-spi-bias-review.md)의 [별도 회로도 17장](../../review/a3-spi-bias/A3-SPI-bias-schematic.pdf)에는 R170/R171과 R25/R26의 10 kΩ 풀업이 반영돼 있습니다. 현행 업체 견적은 위 표의 60 Ω 초도판을 사용합니다.

[이전 판본](history/)에는 120 Ω A3 비교 기준과 B1.2 이하의 회로도가 있습니다. [B1.9의 전원 상실 예고 회로](../../review/b1-source-power-good/B1.9-schematic.pdf)와 [B1.8 비교판](../../review/b1-cem-low-overdrive/B1.8-schematic.pdf)도 이력으로 제공합니다. 소량 조립 조건을 별도로 검토할 때는 [A3 견적 ZIP](../../review/a3-60r-first-article-rfq.zip)의 `Quote-Option-Small-Lot/`을 확인합니다.
