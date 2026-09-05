# 작업 목록

- [x] FPGA 연산·데이터 처리 시험으로 목표 확정
- [x] GitHub 인증 및 KiCad 9.0.7 CLI 확인
- [x] 설계문서와 출처 목록 작성
- [x] KiCad 프로젝트/커넥터 회로도/PCB 검토 틀 생성
- [x] 규격 원문 기반 카드 접점·키 홈·장착홀 및 기구 자동검사
- [x] LFE5UM-25F-8BG381C 381볼 매핑과 검토용 KiCad 심볼 생성
- [x] BAR backend / RAM / CRC32 구현, 독립 기준 시뮬레이션 및 ECP5 합성
- [ ] X61 machine type, BIOS, OS, 슬롯, 전원, 기구 실측 확보 — G1
- [ ] FPGA MPN 및 PCIe IP 도구/라이선스 선정, 예제 빌드 — G2
- [ ] FPGA 심볼 전기적 속성·기능/전원 연결 검토, 카드 edge 제조 공차·host fit 검토
- [ ] 입력 보호/전원/SPI flash/JTAG/clock/reset 전체 회로 구현 — G3
- [ ] rail별 전류·전력 예산, configuration timing 확정
- [ ] 제조 stackup 협의 및 완전한 외곽/키/홀 작성
- [ ] 배치·배선·SI/PI/DFM 및 ERC/DRC 검토 — G4
- [ ] 시험 PCB 제작, 전원/JTAG/PCIe bring-up — G5/G6
- [ ] BRAM/CRC32 기능 및 성능시험 — G7/G8
- [ ] 후속 DMA 개발 필요성 결정

최우선 입력은 **정확한 X61 모델/BIOS와 사용할 슬롯**입니다. 상세 부품 후보와 내부 연산 로직은 준비했지만 endpoint IP 예제 빌드 및 호스트 호환성은 여전히 G1/G2의 미통과 항목입니다. 부품 구매, PCB 주문 또는 BIOS 변경은 아직 수행하지 않았습니다.
