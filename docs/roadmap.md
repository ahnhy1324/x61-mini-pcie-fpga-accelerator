# 작업 목록

- [x] FPGA 연산·데이터 처리 시험으로 목표 확정
- [x] GitHub 인증 및 KiCad 9.0.7 CLI 확인
- [x] 설계문서와 출처 목록 작성
- [x] KiCad 프로젝트/커넥터 회로도/PCB 검토 틀 생성
- [x] 규격 원문 기반 카드 접점·키 홈·장착홀 및 기구 자동검사
- [x] LFE5UM-25F-8BG381C 381볼 매핑과 검토용 KiCad 심볼 생성
- [x] BAR backend / RAM / CRC32 구현, 독립 기준 시뮬레이션 및 ECP5 합성
- [x] 일반 X61 대상 확인; WWAN 추정 슬롯 및 SATA2 unlock BIOS라는 사용자 정보 기록
- [x] 64비트 Linux 사용 확인
- [x] A2 9장 회로도 및 153개 부품 배치, 772개 pad 연결 대조
- [x] 전원·플래시·JTAG·PCIe 회로 초안과 초기 SW/GND 배선, ERC 0 및 parity 0
- [x] PWR/PG/DONE LED와 버퍼 배치, NC 252핀 목록 및 디버깅 절차
- [x] 카드 분리 상태의 카드 내 USB-C 전원·JTAG 프로그래밍 구조 검토
- [ ] USB-C 브리지·레벨 변환·전원 mux 상세 회로 및 PCB 통합
- [x] 가속카드 앞뒤 실크: 94개 reference, 22개 기능 표기
- [x] 독립 Pi 5 호스트 기준 인터페이스 벤치 B0.1: 두 소켓, 5장 회로, 53부품 배치
- [x] 주요 회로도 연속 배선으로 재작성, A2 IO→core→aux 및 REFCLK DNP 수정, 벤치 DET_WAKE 분압기 정정
- [x] 첫 페이지 시트 안내 보강, 전체 회로도 14장 페이지·파일 대조와 미리보기
- [x] 실제 KiCad 3D 렌더 6개·STEP 2개, 부품별 모델 출처·좌표계·누락 분류 검토
- [x] TE·Samtec 공식 STEP 및 DigiKey/Ultra Librarian FPGA 패키지 대응 STEP 취득, 정확한 전기 품번과 모델 적용 범위 구분
- [x] 실제 Gerber·Excellon 출력과 Gerbonara 재읽기, CAD 외곽·드릴 대조
- [x] 회로도·3D·층별 아트워크·미완료 사항을 함께 보는 로컬 통합 검토 화면과 재생성 문서
- [ ] X61 섀시 및 Pi 5·FFC·삽입 DUT·브래킷·지지대 포함 전체 조립/삽입/간섭 검증
- [ ] FPGA 동작 rail 범위를 보장하는 brownout 검출·종료 순서 회로 검토
- [ ] 벤치 배선·stackup·베이스플레이트·전원/링크 실기 검증
- [ ] X61 machine type, BIOS 배포/버전, 커널, 목표 슬롯 PCIe 연결, 전원, 기구 실측 확보 — G1, 설계와 병행
- [ ] FPGA MPN 및 PCIe IP 도구/라이선스 선정, 예제 빌드 — G2, 현재 소프트웨어 작업 보류
- [ ] FPGA 심볼 전기적 속성·기능/전원 연결 검토, 카드 edge 제조 공차·host fit 검토
- [ ] A2 입력 보호/전원/SPI flash/JTAG/clock/reset 회로의 최종 전기 검토 — G3
- [ ] rail별 전류·전력 예산, configuration timing 확정
- [ ] 제조사 dielectric·동박 적층 구조 확정, PCIe 임피던스·길이·skew 제약과 제조 공정 하한 설정
- [ ] 카드 접점 도금·bevel·공차를 포함한 제작 도면 확정
- [ ] 배치·배선·SI/PI/DFM 및 ERC/DRC 검토 — G4
- [ ] 시험 PCB 제작, 전원/JTAG/PCIe bring-up — G5/G6
- [ ] BRAM/CRC32 기능 및 성능시험 — G7/G8
- [ ] 후속 DMA 개발 필요성 결정

일반 X61이라는 모델 정보는 확보했습니다. 다음 호스트 검증은 **WLAN 옆 WWAN 추정 슬롯의 PCIe 열거와 개조 BIOS에서의 POST 통과 여부**입니다. BIOS는 SATA2 unlock용이라는 사용자 설명까지 확보했으며 정확한 배포명과 패치 범위는 미확인입니다. 상세 부품 후보와 내부 연산 로직은 준비했지만 endpoint IP 예제 빌드 및 호스트 호환성은 여전히 G1/G2의 미통과 항목입니다. 부품 구매, PCB 주문 또는 BIOS 변경은 아직 수행하지 않았습니다.

현재 우선 작업은 **PCB 전원 루프·BGA escape·차동쌍 배선**입니다. 문서/표준으로 정할 수 있는 설계는 계속 진행하며 G1의 실측 대기를 이유로 중단하지 않습니다. FPGA 소프트웨어는 이번 작업에서 제외합니다.

시각·CAM 검토 후에도 A2 미배선 456건, B0.1 미배선 124건과 두 보드의 PCIe·REFCLK track 0개는 남아 있습니다. 검토용 Gerber ZIP은 제작 완료 단계로 계산하지 않습니다. 현재 상태와 파일별 근거는 [통합 검토 화면](../review/index.html) 및 [검토 안내](review-guide.md)에서 확인합니다.
