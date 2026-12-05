# A3 1.1 V 레일 독립 저전압 감시

U43 LTC2962가 CORE, SERDES, RX, TX 1.1 V를 각각 감시한다. 네 레일이 복귀 문턱을 넘고 RT 지연이 끝나야 U43의 오픈 드레인 출력이 `CORE_GROUP_OK`를 해제한다. 외부 1.2 V 기준전압이 서서히 떨어질 때 검출 문턱도 함께 낮아졌던 회로를 이 방식으로 교체했다. U20은 IO, 보호 입력, SERDES AUX, AUX를 담당하며 U21 자리를 U43에 재사용했다. [ADI LTC2962 전기 특성과 설정 표](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC2962-2963-2964.pdf#page=13) · [이전 기준전압 검토](card-core-monitor-placement.md)

[KiCad 프로젝트, 검사 원본, BOM/CPL, 검토용 Gerber/Drill](../review/a3-direct-monitor/A3-direct-monitor-REVIEW-ONLY.zip) · [Sheet 4, 7–8, 14–15 벡터 PDF](../review/a3-direct-monitor/A3-direct-monitor-sheets.pdf) · [수치 및 해시](data/card-direct-monitor.json)

## 회로와 문턱

U43의 PG1–4를 자체 REF에 묶어 네 채널에 +ADJ를 설정하고 DVCC를 GND에 연결했다. RDIS와 MR_N은 VIN_PROTECTED에 연결한다. R118의 100 kΩ 풀업과 후단 FPGA 시퀀스 연결은 승계했다. C149는 220 nF X7R, C144는 470 pF C0G ±1%다. U20 채널 2는 2.704 V 보호 입력을, 채널 3은 2.420 V SERDES AUX를 감시한다. IO와 AUX 문턱은 1.744 V와 2.420 V다. [ADI 핀 기능](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC2962-2963-2964.pdf#page=9) · [TI TPS386000](https://www.ti.com/lit/ds/symlink/tps386000.pdf)

| 감시 | Kelvin | U43 핀 | 상단 / 하단 | 하강 문턱 명목 | 계산 최저–최고 | 열간 DC 포함 조건부 복귀 여유 |
|---|---|---:|---:|---:|---:|---:|
| CORE | NT2 | 16 | 1 kΩ + 124 Ω / 1 kΩ | 1.062 V | 1.05543–1.06859 V | +7.714 mV |
| SERDES | NT3 | 15 | 1 kΩ + 118 Ω / 1 kΩ | 1.059 V | 1.05245–1.06556 V | +3.170 mV |
| RX | NT5 | 14 | 1 kΩ + 118 Ω / 1 kΩ | 1.059 V | 1.05245–1.06556 V | +0.959 mV |
| TX | NT6 | 13 | 1 kΩ + 118 Ω / 1 kΩ | 1.059 V | 1.05245–1.06556 V | **−0.199 mV** |

문턱은 `VADJ × (1 + R상단/R하단) ± IMON × R상단`으로 계산했다. U43의 497.5–502.5 mV와 ±15 nA, 두 저항 계열의 초기 공차와 65°C 온도 변화, 저항별 납땜 편차 예산 ±0.05% 및 접점당 0.05 Ω를 적용했다. 1 kΩ은 Stackpole RNCF0402TKY1K00이며, 직렬 저항은 Susumu RG1005P-1240-B-T5/RG1005P-1180-B-T5다. 네 분압기의 합계 부하는 명목 전압에서 약 2.1 mA다. [ADI 전기 특성](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC2962-2963-2964.pdf#page=3) · [Stackpole 저항](https://www.digikey.com/en/products/detail/stackpole-electronics-inc/RNCF0402TKY1K00/5432231) · [Susumu 124 Ω](https://www.digikey.com/en/products/detail/susumu/RG1005P-1240-B-T5/969012) · [Susumu 118 Ω](https://www.digikey.com/en/products/detail/susumu/RG1005P-1180-B-T5/1254482)

### PCB 동박의 열간 전압차

현 배치의 동박 폴리곤과 비아를 두 해상도의 DC 유한요소 모델로 계산했다. 85°C, 내층 24.9 µm, 외층 28 µm, 비아 벽 16 µm, 동박 도전율 계수 0.95를 적용했다. Mini PCIe 접지 14개를 모델 경계로 두고 FPGA 접지 볼 85개에 0.52 A를 배분하는 최악 조건을 계산했다. 두 해상도 가운데 불리한 값을 적용했다. 양전원 동박에서 감지점 대비 FPGA 볼의 추가 강하는 CORE 최대 2.214 mV, TX 최대 0.485 mV였다. SERDES와 RX의 상한은 이 모델에서 반올림하면 0 mV다.

| 레일 | FPGA 접지와 비교기 유효 접지 사이의 최대 검출 손실 | 보정 후 느린 저전압 검출 여유 |
|---|---:|---:|
| CORE | 5.607 mV | +2.605 mV |
| SERDES | 5.596 mV | +1.858 mV |
| RX | 5.493 mV | +1.961 mV |
| TX | 5.491 mV | +1.478 mV |

느린 검출 여유는 문턱 하한에서 FPGA 최소 1.045 V와 접지·공급의 독립 최악 편차를 뺐다. 조건부 복귀 여유는 이전 저용량 부하 스텝의 탭 최저 전압에서 문턱 상한, 이번 접지 편차와 분압 부하·배선용 임시 0.5 mV를 뺐다. TX 복귀 계산의 접지 편차가 0.50 mV에서 약 0.83 mV로 올라 이전 +0.13 mV 판정이 −0.199 mV로 바뀌었다. 이 계산 범위는 정적 동박과 기존 과도응답 탭 전압이다. 접점·패키지 임피던스, 고주파 리턴 및 비교기의 펄스 응답은 계측이 필요하다. [현재 계산값과 메시 해시](data/card-direct-monitor.json) · [이전 과도응답 모델](data/card-monitor-ground.json)

TX 직렬 분압기만 118 Ω에서 116 Ω으로 낮추면 같은 모델에서 검출 +0.487 mV, 복귀 +0.810 mV다. 117 Ω은 각각 +0.982/+0.306 mV, 115 Ω은 −0.009/+1.315 mV다. 116/117 Ω은 기존과 같은 ±0.1%, ±25 ppm/°C를 가정한 민감도 계산이며 주문 품번이나 동작 여유를 확정하기에는 부족하다. 현 검토 BOM에는 118 Ω이 실려 있다. 과전압은 [별도 전압 예산](card-power-design.md)에서 검토한다.

TX 분압기를 저항 두 개로 줄이면 현재 미연결인 R110–R165 사이 노드를 없앨 수 있다. 상단 2.40 kΩ / 하단 2.15 kΩ을 ±0.02%, ±5 ppm/°C로 가정하면 검출 +0.675 mV, 복귀 +0.720 mV다. ±0.05%, ±10 ppm/°C로 완화하면 −0.017/+0.017 mV다. 정밀 0402 사양은 확인했으며, 양쪽의 소량 조달과 새 분압기 접지 위치의 검증이 남아 있다. [Susumu RG 규격](https://media.digikey.com/pdf/Data%20Sheets/Susumu%20PDFs/RG%20series.pdf#page=3) · [2.40 kΩ 주문 품번](https://www.digikey.jp/ja/products/detail/susumu/RG1005V-242-P-T1/1248654) · [2.15 kΩ 품번](https://www.ic-components.es/products/Susumu/RG1005V-2151-P-T1.jsp)

C144의 명목 리셋 복귀 지연은 5.64 ms다. 데이터시트의 1.5 nF 조건 상한 24 ms를 선형 환산한 7.61 ms는 추정치이며 470 pF에서의 보증 상한이 아니다. RST의 짧고 얕은 저전압 펄스 반응도 확인한다. X61의 실제 슬롯에서 전원 상승, REFCLK, PERST_N, PROGRAM_N, INIT_N, DONE을 같은 시간축으로 계측해야 PCIe 부팅 예산을 검증할 수 있다. [ADI RT 특성](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC2962-2963-2964.pdf#page=16) · [PCIe 시간 관계](power-startup-timing.md)

### U20 보호 입력 지연

C147(5.6 nF)과 C166(6.8 nF)을 U20.4와 접지 사이에 병렬로 연결했다. 두 부품은 0402 C0G ±2%이며 합계 명목 값은 12.4 nF다. C140·C143·C146은 1 nF C0G ±5%를 유지하고 0201을 사용했다. U20 주변에 네 타이밍 채널과 기존 접지 비아가 모인다. 참조번호는 KiCad의 B.Fab을 켜거나 실장 좌표에서 확인할 수 있다. [5.6 nF](https://www.digikey.com/en/products/detail/murata-electronics/GRM1555C1H562GE01D/16033494) · [6.8 nF](https://www.digikey.com/en/products/detail/murata-electronics/GRM1555C1H682GE01D/16033407) · [1 nF](https://www.digikey.com/en/products/detail/murata-electronics/GRM0335C1H102JE01D/16033845)

`C × VTH / ICT`에 TI의 CT2 한계와 ±2% 부품 공차 및 60 K 온도 변화를 적용하면 보호 입력의 지연은 **39.214–70.037 ms**다. TMP302 준비 시간의 35 ms 설계 기준보다 하한이 4.214 ms 길다. 넷리스트에서 U22가 `CORE_GROUP_OK` 뒤에 AUX를 켜고, U20의 두 AUX 감시 출력은 `AUX_GROUP_OK`에 묶인 것을 확인했다. 보호 입력 70.037 ms, IO 5.577 ms, U43 7.610 ms 추정, 병렬 AUX 감시 중 늦은 쪽 5.814 ms, U8 1.750 ms를 합하면 **90.788 ms**다. 레일 상승, FPGA 구성 및 링크 진입 시간은 별도다. 100 ms 목표의 실물 확인이 필요하다. [TI TPS386000 CT 특성](https://www.ti.com/lit/ds/symlink/tps386000.pdf) · [열 차단과 기동 시간 근거](power-startup-timing.md)

## 배치와 제조 출력

8층 검토 PCB에 3 × 3 mm U43을 배치했다. 주변 랜드는 ADI UD 도면의 0.70 × 0.25 mm, 0.50 mm 피치이고 중앙 랜드는 1.45 × 1.45 mm다. 3D 검토에는 같은 몸체 외형의 KiCad 모델을 사용했다. 그 모델의 중앙 패드 치수는 1.70 mm이며 솔더 랜드는 PCB 도면 치수를 따른다. U43 전원과 설정 핀, U20 입력 리셋 연결 일부에는 0.125/0.150 mm 수동 배선을 넣었다. [ADI UD 도면](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC2962-2963-2964.pdf#page=18)

U43의 중앙 패드와 GND·DVCC 핀을 기존 접지 비아에 연결했다. C144와 RX 분압기, TX 감시 입력과 하단 분압기를 0.125 mm로 연결했다. TX 감시선은 In2.Cu를 거치며 0.35 mm 랜드와 0.15 mm 드릴 관통 비아 두 개를 사용한다. 기존 감시기 배선에서 막다른 비아 세 개와 연결된 선분을 제거했다.

U20 타이밍과 접지에 새로 그린 19개 선분은 모두 0.125 mm다. 출발판과 비교해 추가 선분 83개 중 71개는 0.125 mm, 12개는 0.150 mm다. 선폭이 넓은 12개는 U43 국부 전원·접지 경로다. 시작점·끝점·층·선폭·드릴을 대조했을 때 PCIe 데이터·REFCLK·USB 데이터 배선과 비아 160개 항목이 출발판과 일치한다. 영역을 다시 채운 뒤 인접 접지면을 사용하는 6개 USB 넷·층 조합에서 접지 중심선 공백 증가가 0 mm였다. KiCad 적층의 마스크 포함 명목 두께는 1.018799 mm이며 실제 접점의 도금 후 두께 공차는 [별도 제조 도면](card-eight-layer-stack.md)에서 관리한다.

KiCad 9.0.7 검사에서 ERC, DRC 형상 오류·경고, 회로도–PCB 불일치가 각 0건이다. **미연결은 9건**이다. CORE/SERDES 감시선 각 세 곳, TX 상단 분압기 한 곳, U20의 보호 입력과 SERDES AUX 감시선 각 한 곳이다. 새 회로에 대한 제조 출도에는 이 배선과 전압 검증이 필요하다.

Gerbonara로 새 Gerber 15개와 PTH/NPTH 드릴을 읽었다. 8층 동박, 외곽, 홀·슬롯 651개와 전면 U1 381개·후면 U43 17개의 동박 및 마스크 중심을 대조했다. 검토 BOM 304행과 실장 좌표 274행에서 감시 회로 관련 20개 참조번호의 값이 일치한다. [하면 Gerber와 CAD 비교](../review/a3-direct-monitor/bottom-gerber-vs-cad.png) · [하면 3D](../review/a3-direct-monitor/assembly-bottom.png)
