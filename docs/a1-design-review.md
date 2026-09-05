# A1 기구·FPGA 검토

2026-09-05. 이 단계에서는 호스트 실측과 독립적으로 검증할 수 있는 기구 초안·핀맵·연산 로직을 구현했습니다. 실제 카드 회로와 PCIe endpoint는 아직 완성하지 않았습니다.

## 카드 기구

[PCI-SIG Mini Card CEM Rev1.2 원문, TI 게시본](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf)의 그림 2-3/2-5/2-6/2-7을 이미지로 읽고 반영했습니다. 최신 규격이나 X61 소켓 적합성 인증을 대신하지 않습니다.

| 항목 | A1 구현값 |
|---|---|
| Full-Mini 외곽 | nominal 30 × 50.95 mm |
| 접점 | 앞면 홀수 26개 / 뒷면 짝수 26개 |
| 피치 / 앞뒤 offset | 0.8 mm / 0.4 mm |
| 접점 폭 / 실제 동박 길이 | 0.60 mm / 2.40 mm |
| 카드 끝에서 접점 안쪽 끝 | 2.55 mm; 끝단 setback 0.15 mm 선택 |
| 키 홈 | 중심 x=11.15 mm, 폭 1.50 mm, 깊이 4.00 mm |
| 장착홀 | Ø2.60 mm NPTH 2개, 중심 간 24.20 mm |
| 두께 | nominal 1.00 mm |

좌표는 앞면에서 접점이 아래, pin1이 왼쪽인 방향입니다. 원점은 보드 왼쪽 위입니다. 홀 중심은 (2.90,2.90), (27.10,2.90) mm입니다. 접점·외곽 치수는 `check_card_geometry.py`로 저장 파일을 다시 읽어 검사합니다.

고정홀 주변에는 라우팅/copper keepout을 만들고 NPTH 구멍 자체만 예외 영역으로 뺐습니다. 부품 keepout은 문서와 Dwgs.User를 함께 검토해야 하며 완전한 자동검사로 구현하지 않았습니다. 접점에 paste layer는 없습니다. 도금, edge bevel, 제조공차, 소켓 접촉 깊이, 상하 부품 높이는 발주 전에 확정해야 합니다. A1은 Gerber 발주용이 아닙니다.

## FPGA 상세 후보

`LFE5UM-25F-8BG381C`를 상세 검토 후보로 정했습니다. [제조사 datasheet](https://www.latticesemi.com/view_document?document_id=50461)의 주문 코드에 있는 부품입니다. 구매·IP 적합성을 아직 확정하지 않았습니다.

[제조사 CSV 50490](https://www.latticesemi.com/view_document?document_id=50490)의 caBGA381 열을 읽어 381개 ball을 중복 없이 추출했습니다. KiCad BGA381 footprint의 pad 번호 집합과 일치합니다. 전용 `x61_fpga.kicad_sym`은 13개 unit으로 나눴고, 실제 회로도에는 아직 배치하지 않았습니다. configuration pin의 전기적 타입 등은 보수적인 초안이며 최종 ERC 검토 전에 확정해야 합니다.

| PCIe 역할 | FPGA ball / 기능 | J1 연결 계획 |
|---|---|---|
| FPGA RX+ / RX- | Y5 / Y6, HDRXP/N0_D0CH0 | 33 / 31 (HOST_TX) |
| FPGA TX+ / TX- | W4 / W5, HDTXP/N0_D0CH0 | 25 / 23 (HOST_RX), coupling 필요 |
| SERDES reference clock + / - | Y11 / Y12 | 13 / 11, 입력 conditioning 검토 |
| JTAG TCK/TDI/TDO/TMS | T5/R5/V4/U5 | 디버그 커넥터, VCCIO8 기준 |

이 표는 연결 계획입니다. 아직 실제 copper나 FPGA 핀 제약에 연결되지 않았습니다. 미사용 SERDES channel 1, NC/RESERVED, bank 전원 처리와 SPI 구성 핀은 다음 회로 설계에서 검토합니다.

## 전원에서 확인된 중요한 제약

규격 Table 3-9의 3.3Vaux 허용편차는 ±9%입니다. 따라서 계산 범위는 3.003~3.597V입니다. 반면 LFE5UM 데이터시트 Table 3.2의 VCCIO 권장 상한은 3.465V입니다. **SLOT_3V3를 FPGA VCCIO에 직결하는 계획은 전체 입력 허용범위를 만족하지 않습니다.**

A1에서는 regulated 1.8V configuration/JTAG I/O와 그 전압을 지원하는 SPI flash를 우선 검토합니다. 호스트 3.3V 제어 신호에는 적절한 level shifting이 필요합니다. core 1.1V, AUX 2.5V 및 SERDES rail은 별도 공급/필터와 기동 순서 검토가 필요합니다. regulator와 flash MPN, 전류 예산은 미정입니다. 클록 입력도 일반 GPIO level shifter로 처리하지 않습니다.

Mini Card 규격의 normal/peak 전류값은 각각 1초/100µs 평균 기준입니다. 이를 X61에서 임의로 인출 가능한 전류로 해석하지 않습니다. 또한 CLKREQ#가 FPGA 설정 완료를 기다려야만 활성화되면 기동 clock이 없는 상황이 생길 수 있으므로, 설정 전에도 clock을 요청할 수 있는 회로가 필요합니다. 상세 전력상태·기동 회로는 미구현입니다.

## 로직 검증

CRC32 backend는 Amaranth simulator에서 Python `zlib.crc32`와 대조했습니다. 합성 결과 4개 `DP16KD`, 676개 `LUT4`, 341개 `TRELLIS_FF`를 사용합니다. 다중 read port 때문에 RAM이 복제되는 결과가 포함됩니다. 이는 **backend만**의 자원량이며 PCIe IP, PHY, clock/reset 회로, timing closure나 실제 소비전력은 포함하지 않습니다.

## 재현 기록

원본은 `build/sources/`에 보관하고 Git에는 넣지 않았습니다. PDF 내용은 추출 텍스트뿐 아니라 관련 도면을 렌더링하여 확인했습니다.

| 원본 | SHA-256 |
|---|---|
| Mini Card CEM Rev1.2 | `15a60d91ca90d483c9da3661e7931530c5d33668c2976625f0e91ba4b3f38667` |
| ECP5 datasheet 3.4 | `26570f8bb2b800123120829cacd75d818d7a985d573797610521b5bda2e293c3` |
| ECP5UM-25 CSV | `ad6a2d57caef417f9f53d372cb1b0bdcaaa51429ea2f03e0d41a1082b829ec15` |

CSV 헤더는 Revision 1.0, Revised Nov. 2, 2015입니다. 웹 목록 날짜와 파일 내부 날짜는 구분해 `fpga-pin-audit.json`에 기록했습니다.
