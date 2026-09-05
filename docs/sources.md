# 자료 목록과 근거 수준

조사일: 2026-09-05. 제조사/규격기관 자료를 우선 사용했습니다. 원문 PDF를 무단으로 저장소에 재배포하지 않습니다. 링크가 존재하는 것과 전체 내용을 검증한 것은 구분합니다.

| ID | 자료 | 확인 수준 및 용도 |
|---|---|---|
| S1 | [Lenovo X60/X60s/X61/X61s HMM 후보 42x3550_04](https://download.lenovo.com/pccbbs/mobiles_pdf/42x3550_04.pdf) | 원문 직접 취득 실패. 모델 일치/개정/슬롯 기구를 후속 확인해야 함 |
| S1a | [Lenovo X60 Tablet/X61 Tablet Mini Card 교체](https://support.lenovo.com/lk/en/solutions/pd012596-pci-express-mini-card-removal-and-installation-lan-thinkpad-x60-tablet-x61-tablet) | 공식 페이지 검색 내용 확인. Tablet용이므로 일반 X61 슬롯 배선 증거로 사용하지 않음 |
| S2 | [Intel ICH8 datasheet](https://www.intel.de/content/dam/www/public/us/en/documents/datasheets/io-controller-hub-8-datasheet.pdf) | 공식 PDF 검색 색인 확인, 직접 열람 실패. X61 장착 chipset과 실제 링크는 실측 필요 |
| S3 | [Lattice ECP5 제품/패키지 표](https://www.latticesemi.com/ecp5) | 원문 열람. UM의 SERDES, U의 SERDES 부재, 패키지 후보 확인 |
| S4 | [ECP5 Hardware Checklist, FPGA-TN-02038-2.1](https://www.latticesemi.com/view_document?document_id=50482) | 원문 열람. 전원/구성/PCB 검토의 기준. §4 전원 순서, §5 전력 추정, §15/16 layout/checklist |
| S5 | [PCIe Soft IP Ease of Use, FPGA-TN-02045-1.2](https://www.latticesemi.com/view_document?document_id=51965) | 원문 열람. §2/3 도구 및 IP 라이선스 조건, Gen1 ECP5 지원. 현재 도구 조합은 별도 확인 |
| S6 | [LFE5UM SERDES reset workaround, FPGA-PB-02001](https://www.latticesemi.com/view_document?document_id=53318) | 제조사 공지 원문 접근 확인. 구현 전 전체 workaround와 적용 대상 확인 필요 |
| S7 | [PCI-SIG specifications](https://pcisig.com/specifications) | Mini Card Electromechanical Specification 항목 확인. 규격 전문 미확보; 기구·전기 규격 확정 근거로 아직 부족 |
| S8 | [Coral Mini PCIe datasheet](https://coral.ai/static/files/Coral-Mini-PCIe-datasheet.pdf) | 공식 PDF 검색 색인의 핀 명칭 교차 확인용. 타사 카드이며 X61 공급 능력의 근거 아님 |
| S9 | [Lattice ECP5 PCI Express Development Kit](https://www.latticesemi.com/ecp5pciekit) | 제조사 예제 보드 조사. Mini PCIe/X61 호환성 보증 아님 |
| S10 | [KiCad symbols](https://gitlab.com/kicad/libraries/kicad-symbols) | 로컬 KiCad 9.0.7 Connector 심볼 사용. 별도 THIRD_PARTY.md 참조 |

S4 구버전 검색 결과 URL은 실패했지만 제품 페이지의 `view_document?document_id=50482` 링크로 최신 문서를 읽었습니다. 다른 실패 링크는 검증 완료로 표시하지 않았습니다.

## 반드시 추가 확보할 자료

1. 사용자 X61 정확한 machine type, BIOS, 메인보드 FRU 및 슬롯 연결 증거.
2. 선택 FPGA의 최신 Family Data Sheet, 해당 package pinout, SERDES/PCS 및 sysCONFIG 가이드. S3의 공식 문서 목록에서 확보.
3. 사용 endpoint IP user guide, 지원 버전, 라이선스, 생성 예제 및 제약 파일.
4. 실제 Mini Card 규격 도면과 X61 소켓 drawing, 핀 전류 정격 및 호스트 rail 공급능력.
5. regulator/flash/clock 부품 데이터시트와 조립업체 stackup/설계 규칙.

일반적인 Gen1 상한 계산은 설계문서의 산식이며 실기기 성능 자료가 아닙니다. BIOS whitelist 및 WWAN PCIe 배선은 조사만으로 확정하지 않았습니다.
