# A3 Master SPI 데이터 풀업 검토판

ECP5 구성 핀 표의 Master SPI 권장값에 맞춰 SPI_IO0–3을 각각 IO_1V8에 10 kΩ으로 풀업했다. R170과 R171을 IO0·IO1에 추가했고, IO2·IO3의 R25·R26을 4.7 kΩ에서 10 kΩ으로 바꿨다. 네 위치의 주문 품번은 Yageo RC0402FR-0710KL이다. R17/R19의 470 Ω 구성 스트랩과 R23 4.7 kΩ CS# 및 R24 1 kΩ MCLK는 유지했다. [Lattice 구성 핀 표 4.5](https://www.latticesemi.com/api/document/download?id=50462#page=14) · [Yageo 0402 치수와 사양](https://yageogroup.com/component-documentation/download/specsheet/RC0402FR-0710KL)

## 아트웍·제조 검증

- 기존 8층에서 R170·R171을 U6 남쪽 하면에 배치했다. 두 신호 분기는 0.125 mm, IO_1V8 분기는 0.150 mm 일정 폭으로 수동 배선했다. 두 저항이 공유하는 전원 비아는 Ø0.45/0.20 mm이며 양면 텐팅을 적용한다. 내층의 가장 가까운 이종 동박인 SLOT_3V3와 완성 홀 가장자리 이격은 0.300 mm다. Ø0.232 mm 공구와 반경 방향 0.020 mm 손실 가정에서 링은 0.089 mm다. 새 비아는 SMT 랜드와 겹치지 않는다.
- 회로도 17장 ERC, PCB DRC, 회로도–PCB 대조, 미연결은 각각 0건이다. 425개 넷 명칭을 유지하며 세 넷에서 새 저항의 네 핀을 확인했다. BOM·CPL·STEP의 실장품은 275개다. Gerber 15개와 Excellon을 다시 읽어 새 하면 랜드 네 곳의 동박·마스크·페이스트, 실크와 추가 PTH 한 곳을 확인했다. IPC-D-356 검사 레코드는 1,955개다.
- PCIe·REFCLK 기존 트랙, 쌍내 길이 차이와 신호 비아는 동일하다. 전원 감지와 고속선 기준면 검사 창 60개의 동박 결과는 이전판과 일치한다. 새 전원 비아에는 In1 및 In6의 국부 접지 개구가 있다. 초도품에서는 실제 SPI 읽기 에지와 REFCLK에서 노이즈를 확인한다.
- STEP에서 신규 두 저항의 명목 하면 돌출은 0.435 mm다. 삽입 끝 기준 KiCad 조립 외곽은 R170 **5.170 mm**, R171 **5.210 mm**다. 규격 F1 구역 5.10 mm에 각각 0.070/0.110 mm의 명목 여유가 있다. 깊이 5.60 mm 소켓 가정에서는 이 두 저항이 하우징 경계에 들어온다. 사용자 X61의 CN10 깊이와 하부 유효 높이를 직접 확인한 뒤 이 위치의 사용 여부를 확정한다. [Mini Card Fig. 2-7](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=19)

이 ZIP은 SPI 바이어스 수정과 제조 형상을 검토하는 엔지니어링 자료다. 기존 60 Ω 초도 견적에는 업체용 가공·쿠폰·리워크 자료가 있으며 이 검토판의 파일과 혼용하면 안 된다. 수정판의 업체 견적 전에는 실제 CN10 장착, 전체 견적 패키지 갱신과 공급사 CAM 확인이 필요하다. X61의 냉간 부팅에서 SPI 첫 읽기·INIT_N·DONE·PERST#와 Detect의 시간 관계도 계속 확인한다.

Mouser 미국 공개 컷테이프 단가는 10개부터 USD 0.011/개다. 네 위치를 모두 합한 부품 소계는 5·10·20장에 각각 USD 0.22·0.44·0.88이며, 견적에는 이전 R25/R26 품번 비용을 빼고 두 위치의 실장 비용을 추가해야 한다. [Mouser 컷테이프 단가](https://www.mouser.com/en/ProductDetail/YAGEO/RC0402FR-0710KL?qs=I1mnnYJTTsxUoNwrUsQExA%3D%3D)
