# C79 100nF 0201 선정

**TDK C0603X7S1A104K030BC**를 선택했다. 기존 100nF 명목값을 유지하고 패키지를 0201로 줄여 U1의 설정 핀 6개 인출과 RX의 bulk/bypass 두 부품을 함께 배치했다. C26 10µF는 유지한다.

공식 사양은 [TDK 제품 페이지](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C0603X7S1A104K030BC)와 [TDK characterization PDF](https://product.tdk.cn/system/files/dam/doc/product/capacitor/ceramic/mlcc/charasheet/c0603x7s1a104k030bc.pdf)에 대응한다. PDF 원본의 SHA256은 `6360f673c74d48201312527fca9f5ef556c19af89f5d1e877bf5d0237b0b784b`; 파일 날짜는 2016-01-03이다. 2026-09-06 공식 제품 페이지의 현재 사양/곡선도 root가 브라우저에서 확인했다.

사양: 100nF ±10%, 10V, X7S ±22%, −55…125°C, 몸체 0.60±0.03 × 0.30±0.03 × 0.30±0.03mm. 최대 높이 **0.33mm**라 B면 1.35mm component envelope 안에 있다. 납땜 높이와 실제 X61 bay clearance는 이 수치에서 제외된다.

PDF의 DC 그래프를 직접 확인하면 1V에서 약 90nF, 2V에서 약 70nF다. RX 최대 1.155V의 선형 시각보간은 약 87nF이며 **80nF**를 프로젝트 DC 바이어스 배당값으로 잡는다. 그래프를 정밀 CSV로 추출한 수치로 주장하지 않는다. 별도로 tolerance 0.9, X7S temperature 0.78, aging 가정 0.95, 미확보 AC-amplitude 여유 0.8을 곱하면 **42.68nF**의 스크리닝 배당값이다. 이는 TDK가 보증한 최소 실효 용량이 아니다. 효과 간 상호작용, 주파수/AC 진폭, lot/수명 편차를 곱셈으로 엄밀하게 보증하지 않는다. 최종 PDN·ripple 실측 조건은 남는다.

TDK 권장 land 범위 PA 0.25–0.35, PB 0.20–0.30, PC 0.25–0.35mm의 중앙값으로 gap 0.30, 각 land 0.25×0.30, pitch 0.55mm를 작성했다. PA/PB/PC의 화살표 매핑도 [공식 land 도면](https://product.tdk.com/system/files/dam/img/product/capacitor/ceramic/mlcc/010101_mlcc-a_la0402.png)에서 root가 직접 확인했다. Stencil 0.225×0.27mm는 제작사의 0201 공정 검토를 위한 제안이다. 이 프로젝트는 이미 R16에 0201을 사용하며, 추가 패키지 크기는 그 공정 범위 안이다.

이 부품은 FPGA rail의 regulator 안정성용 output capacitor를 대체하지 않는다. C79는 비드 뒤 local bypass이며 C26 bulk 10µF를 제거하지 않았다. nominal bypass 값 보존, 실제 RX source 연결, 구리 DC drop 검사는 통과했지만 고주파 PDN 임피던스나 EMC 적합성의 보증을 의미하지 않는다.

3D는 custom footprint에 연결된 KiCad `C_0201_0603Metric.step`를 유지한다. OpenCascade 실체 범위는 0.60×0.30×0.30mm로 명목 몸체와 일치한다. 0.33mm 최대 높이는 구매 부품 메타데이터에 별도로 적용한다. 정확한 모델 SHA, 비교 방법과 UUID/배치 보존 검증은 [부품 정보 동기화 기록](card-metadata-synchronization.md)에 있다. stock 모델은 TDK의 공차·납땜·실물 조립 검증을 대체하지 않는다.
