# A3 NTC FT232H 바이패스 옵션

이 KiCad 시험판은 A3 NTC 초도판에 C172와 C173을 추가한다. C172는 FB20 뒤의 VPHY, C173은 FB21 뒤의 VPLL에 연결한다. 두 자리 모두 기본 DNP다. C100·C101의 100 nF는 기존 자리를 사용한다. 시험품은 Murata `GRM155R61A475MEAAJ` 4.7 µF, 10 V, X5R, 0402이며 최대 높이는 0.65 mm다. [부품 도면](https://www.mouser.com/datasheet/2/281/1/GRM155R61A475MEAA_01A-1983870.pdf) · [A3 NTC 시험판 ZIP](../../review/a3-ntc-push-pull/A3-NTC-FTDI-BYPASS-ENGINEERING.zip)

| 위치 | 배선 |
| --- | --- |
| C172 하면 (108.00, 83.70) mm | 기존 VPHY 비아와 GND 스티칭 비아에 연결. 초기에 검토한 SPI판의 위치에선 기존 NTC판의 열린 비아 홀이 랜드와 겹쳤다. |
| C173 상면 (120.05, 83.60) mm | PCB 상면에서 새 PLL 비아로 내려가 In4의 기존 VPLL 전원선에 연결. GND는 상면 아래쪽 스티칭 비아에 도달한다. |

기판은 8층이다. 신규 트랙 10개는 폭 0.15 mm로 수평·수직·45°를 사용했다. PCB 동박에서 두 전원 랜드는 각 비드 후단, 두 접지 랜드는 GND까지 이어진다. 가까운 코트야드까지의 거리는 C172 **0.290 mm**, C173 **0.370 mm**이며, 랜드 가장자리에서 명목 드릴까지의 최소 거리는 각각 **0.201 mm**, **0.153 mm**다. 기존 Type VII 충전 위치는 172곳이다. 새 PLL 비아(랜드 Ø0.39 mm, 완성 홀 Ø0.15 mm)에 보정 공구 Ø0.182 mm와 반경 손실 20 µm를 적용하면 남는 링은 **84 µm**다. 이 공구와 주변 이종 동박 간격은 최소 **0.244 mm**, 다른 보정 비아 드릴까지는 **0.704 mm**다. 실제 가공 공차는 제작사와 확인한다. [CAM과 동박 검사 결과](../data/a3-ntc-ftdi-options.json)

KiCad ERC·DRC·미연결·회로도 대조는 각각 0건이다. 독립 검사에서 Gerber 15개, 유지한 PTH 661개와 새 PTH 한 개, NPTH 2개, 스텐실 개구 및 실장 위치 286개를 확인했다. 전기검사는 논리 넷 429개에 대해 실제 연결을 반영한 422개 물리 그룹, 1,992개 레코드다. 3D STEP에서는 기본 조립 부품 286개의 경계가 기준판과 일치하고, 실장 옵션 두 개는 별도 STEP에서 위치를 확인할 수 있다.

## 실장값과 시험

FTDI 5 V 버스 전원 구성에서 VCCD는 내부 3.3 V 레귤레이터 출력이다. FTDI v1.82 그림 6.1은 VPHY와 VPLL의 4.7 µF를 미실장(N.F.)으로 표시한다. Nordic이 같은 Murata 계열에 대해 제시한 3 V 전형 용량은 공칭 대비 약 30% 감소한 **3.29 µF**다. 3.3 V의 정확한 유효 용량은 부품 편차와 온도·바이어스에 따라 달라진다. 공칭값을 사용하면 3.3 V까지 충전에 **한 개 15.5 µC**, 두 개 **31.0 µC**가 필요하다. 두 개를 1 ms에 올리면 31 mA, 0.2 ms에 올리면 155 mA의 평균 추가 충전 전류에 해당한다. 실제 VCCD 상승 파형과 VBUS 전류는 기동 시험에서 확인한다. [FTDI 5 V 버스 구성](https://datasheet.lcsc.com/datasheet/pdf/a5477c06d1b04eeabd99a41787031fb7.pdf?productCode=C82158#page=52) · [Nordic의 DC 바이어스 비교](https://docs.nordicsemi.com/r/bundle/nwp_030/page/wp/nwp_030/dc_bias.html) · [Murata SimSurfing](https://ds.murata.com/simsurfing/mlcc.html?partnumbers=%5B%22GRM155R61A475MEAA%22%5D)

1. X61과 B1 소켓에서 카드를 분리한다. 두 자리 DNP, C172만 실장, C173만 실장, 두 자리 실장의 네 조합을 같은 카드에서 비교한다. 기본 스텐실은 두 자리 모두 페이스트를 생략한다. 실장 비교는 전원을 분리한 상태에서 재작업한다.
2. 두 플러그 방향에서 냉간 연결과 재연결을 반복한다. J3의 VBUS·입력 전류, C96의 VCCD, C100·C101 필터 후단과 TP30을 같은 시간축에 기록한다. 기본 전류·1.5 A·3.0 A 광고, 주전원 진입 및 suspend/resume을 각각 확인한다.
3. 두 방향 모두 480 Mb/s로 열거되고 전송 중 리셋이나 재열거가 없어야 한다. 정상 동작과 FPGA 전원 투입 중 VPHY·VPLL은 계측 불확도를 포함해 3.0–3.6 V를 만족해야 한다. 바이패스를 실장해도 초기 레일 상승과 절전 전류가 허용 조건 안에 들어오는지 확인한다. [외부 USB 전원과 파형 기록](a3-usb-first-article.md)

시험 ZIP에는 18장 회로도, 8층 KiCad, 시험판 Gerber·드릴·IPC, 미실장 스텐실, 기본 BOM/CPL 및 3D STEP이 들어 있다. 기본 NTC RFQ와 시험판의 CAM 세트를 프로젝트별로 사용한다.
