# 자료 목록과 근거 수준

조사일: 2026-09-05. 제조사/규격기관 자료를 우선 사용했습니다. 원문 PDF를 무단으로 저장소에 재배포하지 않습니다. 링크가 존재하는 것과 전체 내용을 검증한 것은 구분합니다.

| ID | 자료 | 확인 수준 및 용도 |
|---|---|---|
| S1 | [Lenovo X60/X60s/X61/X61s HMM 후보 42x3550_04](https://download.lenovo.com/pccbbs/mobiles_pdf/42x3550_04.pdf) | 원문 직접 취득 실패. 모델 일치/개정/슬롯 기구를 후속 확인해야 함 |
| S1a | [Lenovo X60 Tablet/X61 Tablet Mini Card 교체](https://support.lenovo.com/lk/en/solutions/pd012596-pci-express-mini-card-removal-and-installation-lan-thinkpad-x60-tablet-x61-tablet) | 공식 페이지 검색 내용 확인. Tablet용이므로 일반 X61 슬롯 배선 증거로 사용하지 않음 |
| S1b | [Wistron KS note-3 / 06216-1 Rev -1 회로도 공개 사본](https://www.informaticanapoli.it/download/SCHEMIELETTRICI/IBM-LENOVO/IBM_X61.pdf) | 2026-12-05에 23, 42, 73장을 시각 대조. CN10 WWAN PCIe Port 1·USB Port 2 및 VCC3WAN 스위치, 부품 실장 옵션 확인. 사용자 장비 FRU 대조 필요. |
| S2 | [Intel ICH8 datasheet](https://www.intel.de/content/dam/www/public/us/en/documents/datasheets/io-controller-hub-8-datasheet.pdf) | 공식 PDF 검색 색인 확인, 직접 열람 실패. X61 장착 chipset과 실제 링크는 실측 필요 |
| S3 | [Lattice ECP5 제품/패키지 표](https://www.latticesemi.com/ecp5) | 원문 열람. UM의 SERDES, U의 SERDES 부재, 패키지 후보 확인 |
| S4 | [ECP5 Hardware Checklist, FPGA-TN-02038-2.1](https://www.latticesemi.com/view_document?document_id=50482) | 원문 열람. 전원/구성/PCB 검토의 기준. §4 전원 순서, §5 전력 추정, §15/16 layout/checklist |
| S5 | [PCIe Soft IP Ease of Use, FPGA-TN-02045-1.2](https://www.latticesemi.com/view_document?document_id=51965) | 원문 열람. §2/3 도구 및 IP 라이선스 조건, Gen1 ECP5 지원. 현재 도구 조합은 별도 확인 |
| S6 | [LFE5UM SERDES reset workaround, FPGA-PB-02001](https://www.latticesemi.com/view_document?document_id=53318) | 제조사 공지 원문 접근 확인. 구현 전 전체 workaround와 적용 대상 확인 필요 |
| S7 | [PCI-SIG specifications](https://pcisig.com/specifications) | 최신 규격 목록. A1에서는 별도 S13의 Rev1.2 원문을 확보 |
| S8 | [Coral Mini PCIe datasheet](https://coral.ai/static/files/Coral-Mini-PCIe-datasheet.pdf) | 공식 PDF 검색 색인의 핀 명칭 교차 확인용. 타사 카드이며 X61 공급 능력의 근거 아님 |
| S9 | [Lattice ECP5 PCI Express Development Kit](https://www.latticesemi.com/ecp5pciekit) | 제조사 예제 보드 조사. Mini PCIe/X61 호환성 보증 아님 |
| S10 | [KiCad symbols](https://gitlab.com/kicad/libraries/kicad-symbols) | 로컬 KiCad 9.0.7 Connector 심볼 사용. 별도 THIRD_PARTY.md 참조 |
| S11 | [ECP5 Family Datasheet 3.4](https://www.latticesemi.com/view_document?document_id=50461) | A1 원문 확보. Table3.2 전압 범위 및 주문코드 확인 |
| S12 | [ECP5UM-25 Pinout](https://www.latticesemi.com/view_document?document_id=50490) | CSV 직접 확보. 381볼과 KiCad 패드 번호 대조 |
| S13 | [PCI-SIG Mini Card CEM Rev1.2, TI 게시본](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf) | A1 원문·기구도면 이미지·Table3-6/3-9 확인. X61 host fit은 별도 검증 |
| S14 | [Amaranth 0.5.8 Memory](https://amaranth-lang.org/docs/amaranth/v0.5.8/stdlib/memory.html), [Simulator](https://amaranth-lang.org/docs/amaranth/v0.5.8/simulator.html) | 구현·시뮬레이터 API 확인 |
| S15 | [ECP5 SerDes/PCS User Guide 1.8](https://www.latticesemi.com/view_document?document_id=50463) | PCIe termination, EXTREF termination/DC-bias 설정과 전용 clock input 확인 |
| S16 | [Electrical Recommendations for Lattice SERDES 3.3](https://www.latticesemi.com/view_document?document_id=20815) | ECP5 reference clock 입력 회로 및 외부 AC coupling/bias 조건 확인 |
| S17 | [TI TPS6282x datasheet Rev C](https://www.ti.com/lit/ds/symlink/tps62822.pdf) | 핀 도면 이미지, 0.6V FB 식, LC 범위, PG 및 기동 조건 확인 |
| S18 | [TI TPS2553 datasheet Rev F](https://www.ti.com/lit/ds/symlink/tps2553.pdf) | SOT-23 핀 도면 및 전류 제한 상하한 식 이미지 확인 |
| S19 | [TI SN74LVC1G07 Rev AG](https://www.ti.com/lit/gpn/sn74lvc1g07) | open-drain 변환, DBV 핀 번호 및 입력/전원 조건 확인 |
| S20 | [TI TPS3808 Rev N](https://www.ti.com/lit/ds/symlink/tps3808.pdf) | MR/RESET 및 CT 개방 지연, pull-up 권고 확인 |
| S21 | [Winbond W25Q32JW Rev H, MikroElektronika 게시본](https://download.mikroe.com/documents/datasheets/W25Q32JW%20Datasheet.pdf) | Winbond 작성 원문. 1.8V 32Mbit, SPI 핀, WSON-ZP/EP 및 높이 확인 |
| S22 | [Murata DFE201610P](https://www.murata.com/~/media/webrenewal/products/inductor/chip/tokoproducts/wirewoundmetalalloychiptype/m_dfe201610p.ashx) | P-R47M=P2, 470nH, DCR 및 패키지 후보 확인 |
| S23 | [Murata ferrite component list 2602](https://www.murata.com/-/media/webrenewal/tool/library/common-pdf/static-model/component-list-fb-s-2602.ashx?cvid=20260515010000000000&la=en-sg) | BLM18PG121SN1, 120Ω@100MHz, DCR 0.05Ω, 0603 후보 확인 |
| S24 | [Lattice Package Diagrams 8.8](https://www.latticesemi.com/view_document?document_id=213) | p121 caBGA381 도면 이미지: A max 1.76mm, 17×17mm. Mini Card 앞면 높이 검토 |
| S25 | [PCI-SIG PCIe Design Guides, TI 보관본](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/639/7851.PCIe_5F00_designGuides.pdf) | slide 17 source-terminated reference clock. A2 REFCLK shunt 기본 DNP 수정 근거 |
| S26 | [TI PCIe Clocking, SNAA386](https://www.ti.com/lit/an/snaa386/snaa386.pdf) | §4.1 PCIe clock 종단 검토; ECP5 EXTREF 내부 bias/종단 설정은 S15/S16과 함께 적용 |
| S27 | [Raspberry Pi Connector for PCIe](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf) | 16핀 FFC 핀 매핑·케이블. §2.1.2 p6의 DET_WAKE 3k6/6k8 분압기와 상시 3.3V / 2k2 대안 확인 |

S4 구버전 검색 결과 URL은 실패했지만 제품 페이지의 `view_document?document_id=50482` 링크로 최신 문서를 읽었습니다. 다른 실패 링크는 검증 완료로 표시하지 않았습니다.

2026-09-05 추가 확인: S1의 [ThinkPads 미러](https://thinkpads.com/support/hmm/hmm_pdf/42x3550_04.pdf)도 HTTP 403으로 원문 확보에 실패했습니다. 검색 색인의 WWAN/Turbo Memory 슬롯 공유 설명을 사용자 기기의 배선 확정 근거로 승격하지 않았습니다. 사용자 제공 정보(일반 X61, WLAN 옆 WWAN 추정 슬롯, SATA2 unlock BIOS)는 `host-validation.md`에 별도로 기록했습니다.

## 반드시 추가 확보할 자료

1. 사용자 X61 정확한 machine type, BIOS, 메인보드 FRU 및 슬롯 연결 증거.
2. SERDES/PCS 및 sysCONFIG 가이드의 실제 연결/제약 검토. Family Data Sheet와 package pinout은 A1에서 확보.
3. 사용 endpoint IP user guide, 지원 버전, 라이선스, 생성 예제 및 제약 파일.
4. X61 소켓 drawing, 핀 전류 정격 및 호스트 rail 공급능력. Mini Card Rev1.2 규격 도면은 A1에서 확보.
5. regulator/flash/clock 부품 데이터시트와 조립업체 stackup/설계 규칙.

일반적인 Gen1 상한 계산은 설계문서의 산식이며 실기기 성능 자료가 아닙니다. BIOS whitelist 및 WWAN PCIe 배선은 조사만으로 확정하지 않았습니다.
