# A3 1.1 V 레일 독립 저전압 감시

U43 LTC2962가 CORE, SERDES, RX, TX 1.1 V를 각각 감시한다. 네 레일이 복귀 문턱을 넘고 RT 지연이 끝나야 U43의 오픈 드레인 출력이 `CORE_GROUP_OK`를 해제한다. 외부 1.2 V 기준전압이 서서히 떨어질 때 검출 문턱도 함께 낮아졌던 회로를 이 방식으로 교체했다. U20은 IO, 보호 입력, SERDES AUX, AUX를 담당하며 U21 자리를 U43에 재사용했다. [ADI LTC2962 전기 특성과 설정 표](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC2962-2963-2964.pdf#page=13) · [이전 기준전압 검토](card-core-monitor-placement.md)

[KiCad 프로젝트, 검사 원본, BOM/CPL, 검토용 Gerber/Drill](../review/a3-direct-monitor/A3-direct-monitor-REVIEW-ONLY.zip) · [Sheet 4, 7–8, 14–15 벡터 PDF](../review/a3-direct-monitor/A3-direct-monitor-sheets.pdf) · [수치 및 해시](data/card-direct-monitor.json)

## 회로와 문턱

U43의 PG1–4를 자체 REF에 묶어 네 채널에 +ADJ를 설정하고 DVCC를 GND에 연결했다. RDIS와 MR_N은 VIN_PROTECTED에 연결한다. R118의 100 kΩ 풀업과 후단 FPGA 시퀀스 연결은 승계했다. C149는 220 nF X7R, C144는 470 pF C0G ±1%다. U20 채널 2에 2.704 V 보호 입력과 기존 12 nF 지연(C147)을 연결하고, 채널 3에 2.420 V SERDES AUX와 1 nF 지연(C146)을 연결했다. IO와 AUX의 기존 문턱은 1.744 V와 2.420 V다. [ADI 핀 기능](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC2962-2963-2964.pdf#page=9) · [TI TPS386000](https://www.ti.com/lit/ds/symlink/tps386000.pdf)

| 감시 | Kelvin | U43 핀 | 상단 / 하단 | 하강 문턱 명목 | 계산 최저–최고 | 조건부 복귀 여유 |
|---|---|---:|---:|---:|---:|---:|
| CORE | NT2 | 16 | 1 kΩ + 124 Ω / 1 kΩ | 1.062 V | 1.05543–1.06859 V | +8.08 mV |
| SERDES | NT3 | 15 | 1 kΩ + 118 Ω / 1 kΩ | 1.059 V | 1.05245–1.06556 V | +3.54 mV |
| RX | NT5 | 14 | 1 kΩ + 118 Ω / 1 kΩ | 1.059 V | 1.05245–1.06556 V | +1.29 mV |
| TX | NT6 | 13 | 1 kΩ + 118 Ω / 1 kΩ | 1.059 V | 1.05245–1.06556 V | +0.13 mV |

문턱은 `VADJ × (1 + R상단/R하단) ± IMON × R상단`으로 계산했다. U43의 497.5–502.5 mV와 ±15 nA, 두 저항 계열의 초기 공차와 65°C 온도 변화, 저항별 납땜 편차 예산 ±0.05% 및 접점당 0.05 Ω를 적용했다. 1 kΩ은 Stackpole RNCF0402TKY1K00이며, 직렬 저항은 Susumu RG1005P-1240-B-T5/RG1005P-1180-B-T5다. 네 분압기의 합계 부하는 명목 전압에서 약 2.1 mA다. [ADI 전기 특성](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC2962-2963-2964.pdf#page=3) · [Stackpole 저항](https://www.digikey.com/en/products/detail/stackpole-electronics-inc/RNCF0402TKY1K00/5432231) · [Susumu 124 Ω](https://www.digikey.com/en/products/detail/susumu/RG1005P-1240-B-T5/969012) · [Susumu 118 Ω](https://www.digikey.com/en/products/detail/susumu/RG1005P-1180-B-T5/1254482)

복귀 여유는 이전 8층 모델의 저용량 부하 스텝에서 계산한 Kelvin 탭 전압에서 새 문턱 상한과 임시 1.0 mV를 뺀 값이다. 이전 회로에서 계산한 접지 변화 약 0.5 mV와 분압 부하·배선용 임시 0.5 mV를 이 안에 포함했다. TX의 0.13 mV는 새 배선의 섭동과 계측 오차를 흡수할 수치로 쓰기 어렵다. U43 GND와 FPGA 볼 사이의 열간 DC 및 고주파 응답을 새 배선에서 다시 검증해야 한다. 보호 하한 1.045 V 위의 비교기 여유는 공간 편차에 앞서 CORE 10.43 mV, SERDES/RX/TX 7.45 mV다. 앞선 별도 CORE 모델에서 전원 볼과 탭 위치 차가 최대 2.15 mV였다. 네 채널은 저전압용이며 레일 과전압 한계는 [별도 전압 예산](card-power-design.md)에서 관리한다. [이전 구리·과도응답 모델](data/card-monitor-ground.json)

C144의 명목 리셋 복귀 지연은 5.64 ms다. 데이터시트의 1.5 nF 조건 상한 24 ms를 선형 환산한 7.60 ms는 추정치이며 470 pF에서의 보증 상한이 아니다. RST의 짧고 얕은 저전압 펄스 반응도 확인한다. X61의 실제 슬롯에서 전원 상승, REFCLK, PERST_N, PROGRAM_N, INIT_N, DONE을 같은 시간축으로 계측해야 PCIe 부팅 예산을 검증할 수 있다. [ADI RT 특성](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC2962-2963-2964.pdf#page=16) · [PCIe 시간 관계](power-startup-timing.md)

## 배치와 제조 출력

8층 검토 PCB에 3 × 3 mm U43을 배치했다. 주변 랜드는 ADI UD 도면의 0.70 × 0.25 mm, 0.50 mm 피치이고 중앙 랜드는 1.45 × 1.45 mm다. 3D 검토에는 같은 몸체 외형의 KiCad 모델을 사용했다. 그 모델의 중앙 패드 치수는 1.70 mm이며 솔더 랜드는 PCB 도면 치수를 따른다. U43 전원과 설정 핀, U20 입력 리셋 연결 일부에는 0.125/0.150 mm 수동 배선을 넣었다. [ADI UD 도면](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC2962-2963-2964.pdf#page=18)

U43의 중앙 패드와 GND·DVCC 핀을 기존 접지 비아에 연결했다. C144와 RX 분압기, TX 감시 입력과 하단 분압기를 0.125 mm로 연결했다. TX 감시선은 In2.Cu를 거치며 0.35 mm 랜드와 0.15 mm 드릴 관통 비아 두 개를 사용한다. 기존 감시기 배선에서 막다른 비아 세 개와 연결된 선분을 제거했다. 접지 도통은 KiCad에서 확인했으며 열간 기준점 전위는 새 배선 기준으로 재계산해야 한다.

출발판과 비교해 추가 선분 66개 중 54개는 0.125 mm, 12개는 0.150 mm다. 선폭이 넓은 12개는 U43 국부 전원·접지 경로다. 시작점·끝점·층·선폭 또는 드릴 치수를 대조했을 때 PCIe 데이터·REFCLK·USB 데이터 배선과 비아 160개 항목이 출발판과 일치한다. 영역을 다시 채운 뒤 인접 접지면을 사용하는 6개 넷·층 조합에서 접지 중심선 공백 증가가 0 mm였다. KiCad 적층의 마스크 포함 명목 두께는 1.018799 mm이며 실제 접점의 도금 후 두께 공차는 [별도 제조 도면](card-eight-layer-stack.md)에서 관리한다.

KiCad 9.0.7 검사에서 ERC, DRC 형상 오류·경고, 회로도–PCB 불일치가 각 0건이다. **미연결은 10건**이다. CORE/SERDES 감시선 각 세 곳, TX 상단 분압기 한 곳, U20의 보호 입력 및 SERDES AUX 감시선 각 한 곳, C147 타이밍 연결 한 곳이 포함된다. 새 회로에 대한 제조 출도는 이 배선과 전압 검증을 완료한 뒤 진행할 수 있다.

Gerbonara로 새 Gerber 15개와 PTH/NPTH 드릴을 읽었다. 8층 동박, 외곽, 홀·슬롯 651개와 전면 U1 381개·후면 U43 17개의 동박 및 마스크 중심을 대조했다. 검토 BOM 303행과 실장 좌표 273행에서 감시 회로 관련 17개 참조번호의 값이 일치한다. [하면 Gerber와 CAD 비교](../review/a3-direct-monitor/bottom-gerber-vs-cad.png) · [하면 3D](../review/a3-direct-monitor/assembly-bottom.png)
