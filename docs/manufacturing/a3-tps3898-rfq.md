# 저상형 A3 제작·조립 견적 검토

대상은 **TPS259470A · TMP303C · TPS3898A**를 쓰는 8층 가속카드다. 첫 견적 BOM은 **FB3·FB4·FB5에 TDK MPZ1608Y600BTD25**를 지정한다. 17장 회로도와 PCB의 ERC·DRC·회로도 대조·미연결은 각각 0건이다. Gerber 15개, PTH·NPTH, 홀·슬롯 656개, Type VII 168곳, 구매 BOM·실장 좌표·STEP 각 273개, C1–C4 쿠폰을 한 ZIP에 묶었다. [초도 제작·조립 견적 ZIP](../../review/a3-60r-first-article-rfq.zip) · [업체 전달용 영문 명세](a3-tps3898-factory-rfq.md) · [초도 조립 회로도 17장](../../review/a3-direct-monitor/A3-60R-schematic.pdf)

**베어보드 전기검사**에는 상면 동박으로 직접 연결되는 켈빈 넷타이 일곱 곳을 반영한 `CAM/A3-60R.ipc`를 쓴다. 1,950개 위치를 보존하고 전기검사 그룹을 418개로 정리했다. U13.1–4의 상면 접근 표시는 실제 마스크 개구와 맞췄다. 회로 검토용 425개 논리 넷, 넷타이별 양단 검사점, 프로브 후보 좌표와 노출 크기도 같은 ZIP에 담았다. [베어보드 검사 절차](a3-bare-board-test.md)

현행 실장 BOM에 적용한 [5·10·20장 부품비 및 합산 예산](current-board-budget.md)에는 FPGA 백오더 가격과 정밀저항 3종의 소량 조달 제약이 있다.

정밀저항은 현행 품번 및 R9·Stackpole 후보와 함께 소량 초도 옵션 D를 별도 견적한다. 옵션 D는 −7I FPGA, Panasonic R9와 두 Vishay 분압기 쌍을 사용한다. ZIP의 `Quote-Option-Small-Lot/`에서 해당 회로도·BOM·CPL과 60 Ω 전압 검토를 함께 확인할 수 있다. [소량 조달·전압 검토](a3-precision-resistor-options.md#60-ω-초도-소량-조립-옵션-d) · [옵션 D 수량별 예산](current-board-budget.md#소량-초도-옵션-d)

C25 유효 17.03 µF에서 초도 60 Ω 조립의 최저 감시·전압 상한 여유는 **+5.32 / +4.03 mV**다. 120 Ω은 동일 조건의 비교용 한 장으로 별도 견적하며, 고유 시리얼로 식별한다. 60 Ω은 Lattice의 120 Ω 권장 회로에서 달라진 실장이므로 정상·온도 조건의 전압 극값과 2.2 MHz 리플·고조파, PCIe Gen1 x1을 초도품에서 확인한다. [동박·전압·노이즈 비교](../a3-current-pdn.md#실제-c25-품번의-용량과-부하-여유) · [120 Ω 제작 공정 참조 자료](../../review/a3-tps3898-cam-assembly-rfq.zip)

## PCBWay에 확인할 가공 조건

**C4 차동 임피던스 쿠폰**은 제품과 같은 명목 8층 단면에 상면·하면 각각 100 Ω와 90 Ω 시험선을 두었다. 마스크로 덮인 네 쌍의 균일부는 각 150 mm다. Gerber로 선폭·간격, In1/In6 접지, 프로브 개구와 도금홀 위치를 확인했다. 본품과 쿠폰의 동박 분포가 다르므로, 업체에는 패널 위치·프로브 호환성·압착 후 절연층 두께와 4개 TDR 파형을 요청한다. 쿠폰 제작과 계측비는 개별 견적 항목이다. [C4 양면 거버](../../review/assets/manufacturing/a3-c4-tdr-cam.png) · [KiCad·CAM·STEP·측정표 ZIP](../../review/A3-C4-tdr-coupon.zip) · [가공 및 시험 명세](a3-c4-tdr-coupon.md)

PCBWay Advanced를 우선 검토한다. 핵심은 **1.50 mm 키를 사이에 둔 두 접점 구간의 모따기**와 **Ø0.15 mm 설계 비아의 도금 및 충전**이다. 키 양쪽의 접점을 경질 금도금하고, 각 면의 삽입축 모따기 길이 0.15 ±0.05 mm와 완성 접점 이격 최대 0.25 mm를 동시에 만족해야 한다. 압착·도금 후 접점 두께 허용 범위는 0.90–1.10 mm다. 모따기 경로와 완성 치수 검사, 보정 드릴과 남는 환형 링을 업체 CAM 회신에서 확인한다. [가공 도면](../../review/assets/manufacturing/a3-tps3898-contact-bevel.svg) · [PCBWay 가공 조건](https://www.pcbway.com/advanced-pcb-capabilities.html)

### 키를 나중에 가공하는 모따기 순서

현행 A3의 `Edge.Cuts`와 출고 검토용 Gerber에서 키 폭 **1.50 mm**, 깊이 **4.00 mm**, 반원 끝 **R0.75 mm**, 양면 접점 26개씩을 대조했다. 표준은 완성 키·모따기 형상과 도금 포함 접점 두께를 지정한다. **가공 순서 대안**은 패널에서 키 위치의 재료와 어깨 쪽 여유를 남긴 상태로 CAM Y=−120.95 mm의 X=102.15–127.85 mm, **25.70 mm를 면당 한 번 직선 가공**한 후 키와 양쪽 어깨를 최종 외곽대로 라우팅하는 방식이다. 이 순서에서는 모따기 공구가 1.50 mm 키 안에서 나갔다 들어올 필요가 없다. 패널 지지와 공구 진입·이탈, 도금용 임시 연결 제거 및 키 끝의 버 처리는 제조사 CAM 검토 사항이다. 내층 동박의 최근접 거리는 가공 전 끝에서 **1.55 mm**, 최대 0.20 mm 투영 뒤 여유는 **1.35 mm**다. [현행 도면](../../review/assets/manufacturing/a3-tps3898-contact-bevel.svg) · [Mini Card 그림 2-5·2-6](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=17) · [NASA의 일반 라우팅·모따기 공정 설명](https://ntrs.nasa.gov/api/citations/20220012424/downloads/Workshop%20G%20August%2022%20PRINTED%20CIRCUIT%20BOARD%20INSPECTION%20AND%20QUALITY%20CONTROL%208.17.2022.pdf#page=109)

양면 마스크 Gerber에는 각각 **개별 개구 26개**, 접점 사이 명목 마스크 폭 **0.20 mm**, 접점 페이스트 개구 0개가 있다. 두 구간을 접점 뿌리까지 한꺼번에 열면 REFCLK·PCIe·3.3 V 등의 연결 배선이 접점 밖에서 추가로 노출된다. **삽입단부터 1.60 mm만 열고 개별 뿌리 개구를 유지**하는 대안은 개구 경계를 0.05 mm 넓힌 모델에서도 추가 동박 노출이 0이다. 2.10 mm에서는 하면 긴 구간의 `SLOT_3V3`가 일부 노출된다. 기본 Gerber는 개별 개구를 사용한다. 업체가 연속 개구를 요구할 경우 1.60 mm 대안의 마스크 정합과 소켓 접점이 쓸고 지나가는 범위를 확인한다. [CAM과 개구 좌표·면적](../data/a3-tps3898-fabrication-edge.json) · [PCBWay 마스크 개구 안내](https://www.pcbway.com/pcb_prototype/PCB_Gold_fingers.html)

**C3 접점 쿠폰**은 제품과 동일한 키·양쪽 어깨·양면 52접점 및 마스크 개구를 가진 30.00 × 15.00 mm 시험 기판이다. 같은 패널에 배치해 양쪽 접점군 끝의 8곳에서 모따기 길이·각도와 금속 시작점을 측정하고, 양면 도금 두께와 52개 독립 넷의 절연을 확인한다. 임시 도금 연결이나 금속 버가 남으면 쿠폰의 전기 검사에서 검출할 수 있다. 제품에는 자체 IPC-D-356과 실제 소켓 삽입 검사를 적용한다. PCBWay 상세표는 ±0.10 mm보다 좁은 모따기 깊이 공차를 별도 검토 대상으로 둔다. 기계 깊이의 측정축과 A3 도면의 삽입축 방향을 업체에 각각 확인한다. [C3 측정 명세](a3-c3-edge-coupon.md) · [C3 양면 Gerber와 샘플 위치](../../review/assets/manufacturing/a3-c3-edge-cam.png) · [C3 KiCad·CAM·STEP](../../review/A3-C3-edge-coupon.zip) · [PCBWay 상세 공정표 31번](https://www.pcbway.com/capabilities.html)

| 비아 검토 항목 | 최신 PCB 실측 및 계산 |
| --- | --- |
| Ø0.150 mm 설계 홀 | 144곳. 동박 랜드 Ø0.350 mm 84곳, Ø0.380 mm 10곳, Ø0.390 mm 48곳, Ø0.400 mm 2곳 |
| Ø0.200 mm 설계 홀 | 506곳. 동박 랜드 Ø0.400 mm 427곳, Ø0.430 mm 51곳, Ø0.440 mm 6곳, Ø0.450 mm 22곳 |
| Type VII | Ø0.150 mm 40곳, Ø0.200 mm 128곳. 실제 SMT 랜드와 겹치는 위치를 독립 대조 |
| 양쪽 비아의 공구 직경을 32 µm 키운 예시 | 홀–홀 최소 간격 0.302655 mm. 도금 16 µm를 가정하면 충전 전 개구는 각각 Ø0.150/0.200 mm |
| 공정 여유가 작은 곳 | Ø0.350/0.400 mm 랜드에서 예시 공구와 3 mil 링을 적용하면 호칭 좌표차를 뺀 반경 여유가 약 7 µm. 확대된 Ø0.380 mm 랜드 10곳은 최소 22.6 µm |

Ø0.35 mm 랜드 10곳을 Ø0.38 mm로 넓혔다. 대상은 Type VII 밖의 소구경 비아다. 홀 지름과 위치는 그대로다. 동박 간격이 줄거나 PCIe·REFCLK 기준면의 동박 공백이 늘어난 후보는 제외했다. 최종 보드에서 ERC·DRC·회로도 대조·미연결 각각 0건이다. [수정 위치 도면](../../review/assets/manufacturing/a3-tps3898-via-land-update.svg) · [내층과 기준면 비교](../data/a3-tmp303c-tps3898.json)

Ø0.200 mm 비아 51곳의 랜드를 Ø0.400 → Ø0.430 mm로 보강했다. PCB 레이어, 선폭, 트랙 및 비아 위치는 기존과 같다. 보강한 랜드에서 다른 넷까지 최소 동박 간격은 **0.1440 mm**, Ø0.232 mm 예시 공구에서 다른 넷까지는 **0.2430 mm**다. 3 mil 링을 확보하고 남는 공정 반경 예산은 보강한 51곳 중 최소 **22.16 µm**다. In1·In6의 실제 GND는 각각 한 영역으로 이어지고 민감 신호 60개 기준면 검사 구간의 중심선 공백과 면적 비율은 일치했다. 8개 동박 Gerber와 IPC-D-356에서 변경한 랜드를 대조했고, BGA 상면 동박 381곳과 드릴·장공 656곳을 다시 읽었다. 조립 STEP 비교는 173,993개 요소가 일치했다. [51곳 위치 도면](../../review/assets/manufacturing/a3-tps3898-0p20-via-lands.svg) · [제작 및 검사 ZIP](../../review/a3-60r-first-article-rfq.zip)

**현행 Excellon 좌표와 KiCad 내층 동박을 대조했다.** Ø0.182/0.232 mm 공구에서 명목 CAD–Excellon 중심차를 차감한 최솟값은 **0.21327 mm**이고, 6 mil과 예시 등록 오차 20 µm를 합한 0.1724 mm 미만은 0곳이다. 공구 사이 최소 간격은 0.302655 mm다. ZIP의 `A3-all-via-process-screen.csv`에서 나오는 0.21394 mm는 이전 공칭 동박 거리의 최소값이다. 그 CSV는 위치를 찾는 데 사용하고, 제조 판정은 현행 거버와 `A3-TPS3898-drill-envelope.json`을 사용한다. [내층 검사와 공구별 수치](../data/a3-tps3898-drill-envelope.json) · [144개 소구경 비아의 좌표별 CSV](../data/a3-tps3898-drill-envelope.csv)

공구·동박 위치 오차에 반경 20 µm를 배정하면 Ø0.182/0.232 mm 공구에 필요한 원형 랜드는 각각 Ø0.3744/0.4244 mm에 호칭 좌표차 여유를 더한 값이다. 이 가정에서 3 mil 링 여유가 부족한 비아는 Ø0.15 mm 설계 홀 **84곳**, Ø0.20 mm 설계 홀 **427곳**이다. 전체 511곳은 Type VII 117곳을 포함한다. 작은 비아 중 0.130 mm 동박 간격을 유지하면서 단순 원형 랜드를 키우기 어려운 위치는 47곳이며 Type VII 8곳을 포함한다. 업체가 제시하는 실제 공구와 공차를 받아 환형 링과 수지 충전 요건을 확인한다. [작은 비아 지도](../../review/assets/manufacturing/a3-tps3898-small-vias.svg)

### 완성 모따기 3D 대조와 초도 측정

C3 실제 Gerber 외곽을 가진 유전체에 모따기를 적용해, **키를 가공하기 전 25.70 mm 직선 모따기**와 접점군별 모따기가 같은 최종 형상을 만드는지 OpenCascade로 대조했다. 0.10 mm·38°, 0.15 mm·45°, 0.20 mm·52° 세 경우 모두 일치했다. 0.20 mm·52°에서 C3 유전체 선단 두께는 0.437 mm이며, A3에서 절삭 범위 끝부터 내층 동박까지 1.35 mm가 남는다. 이 STEP은 명목 유전체 형상이며 금도금 접점의 완성 두께는 별도로 측정한다. [완성 형상 STEP](../../review/assets/manufacturing/A3-C3-bevel-nominal.step) · [계산 및 대조 결과](../data/a3-c3-bevel-geometry.json)

Mini Card 도면의 **모따기 길이 0.25 mm 상한**과 **완성 금속 접점 후퇴 0.25 mm 상한**은 각각의 측정 항목이다. 모따기가 0.20 mm일 때 금속이 추가로 0.05 mm 후퇴하면 여유가 0 mm다. 업체용 견적 ZIP에 양면 8개 지점의 공차, 측정 불확도, 사진 번호를 기록할 CSV를 넣었다. 도금 버와 접점 닦임 자국, 실제 소켓 삽입 상태는 초도품에서 확인한다. [C3 가공과 검사 순서](a3-c3-edge-coupon.md#machining-model-and-measurement-record)

### U1 조립 개구 및 Type VII 환형 링

양면 페이스트 거버와 실장 목록을 대조해 초도 조립용 상면에서 R1/R2 개구 네 곳을 제거했다. 0.08 mm 포일 기준 양면의 모든 개구가 면적비 0.66을 넘는다. 포일 변경에 따른 U2·U1 등의 체적과 J3 실드 탭 작업은 조립사에 별도 확인한다. [양면 스텐실·SPI 견적 조건](a3-stencil-first-article.md)

U1은 Lattice 권장을 따라 마스크 정의 랜드로 수정했다. 현행 Gerber에서 Ø0.40 mm 동박, Ø0.30 mm 마스크, Ø0.30 mm 페이스트의 381개 공통 위치를 대조했다. Type VII 21곳에서 환형 동박 직경을 30 µm 늘렸다. Ø0.15 mm 홀 2곳은 Ø0.35 → Ø0.38 mm, Ø0.20 mm 홀 19곳은 Ø0.40 → Ø0.43 mm로 확대했다. 이 중 세 곳은 U1 H6·J7·M16의 랜드와 겹친다. 168곳의 충전 위치와 해당 SMT 랜드를 다시 계산해 공정표와 맞췄다. +32 µm 공구와 반경 손실 20 µm를 적용한 모델에서 Type VII 링 미달은 **147 → 126곳**이다. 변경 랜드에서 다른 넷 동박까지는 최소 **0.1427 mm**다. 동박층 수는 8층이며 PCIe 기준면 중심선에 새 공백은 없다. [볼 랜드와 스텐실 조건](../a3-fpga-ball-review.md#pcb-납땜-랜드) · [현행 지오메트리와 Type VII 좌표](../data/a3-low-profile-bga-assembly.json) · [PCBWay Type VII 공정](https://www.pcbway.com/pcb_prototype/PCB_Via_Covering.html)

후속 수정에서 Type VII 30곳을 보강했다. Ø0.15 mm 홀 2곳은 Ø0.400 mm, Ø0.20 mm 홀 28곳은 Ø0.440 mm 또는 Ø0.450 mm 랜드를 사용한다. 새 동박과 다른 넷 사이의 최소 간격은 0.13659 mm다. +40 µm 공구와 반경 손실 20 µm를 적용한 판정에서 Type VII 미달은 **147 → 117곳**이다. +50 µm 공구에서는 **168 → 144곳**이다. 40곳을 확대했던 시험안은 REFCLK·USB 등의 기준면 동박 면적이 줄어 일부 위치를 제외했다. 최종판은 60개 기준면 검사 창에서 중심선 공백과 면적 비율을 비교했고 면적 비율의 최대 차이는 0.0000001이다. [30곳 좌표와 공구별 검증](../data/a3-tps3898-type-vii-rings.json) · [보강 위치 지도](../../review/assets/manufacturing/a3-tps3898-type-vii-rings.svg)

### PCBWay 상세 공정과 보정 공구 대조

PCBWay의 상세 Advanced 표는 Ø0.45 mm 이하 비아의 홀 간격 11 mil과 8층 내층 홀–동박 간격 9 mil을 일반 공정으로 표기한다. 내층 홀–동박 간격의 기준은 **보정 전**이며 7–9 mil은 중간 난도다. 별도의 공개 최소치는 홀–동박 6 mil과 비아 환형 링 3 mil이다. 표에 따라 홀 가장자리의 기준을 확인할 수 있도록, 현행 Excellon에서 보정 전과 두 공구 보정 시나리오를 각각 계산했다. [PCBWay 상세 Advanced 표 항목 10·13·17](https://www.pcbway.com/capabilities.html) · [공개 최소 공정표](https://www.pcbway.com/advanced-pcb-capabilities.html)

| Excellon 및 원본 동박을 대조한 항목 | 보정 전 Ø0.150/0.200 mm | +32 µm Ø0.182/0.232 mm | +40 µm Ø0.190/0.240 mm |
| --- | ---: | ---: | ---: |
| 최소 비아 홀–홀 가장자리 간격 | 0.334655 mm | 0.302655 mm | 0.294655 mm |
| 홀–홀 11 mil(0.2794 mm) 미만 | 0쌍 | 0쌍 | 0쌍 |
| 내층 홀–다른 넷 동박 최소 간격 | 0.22927 mm | 0.21327 mm | 0.20927 mm |
| 9 mil 미만 내층 위치 | 0 | 234 | 271 |
| 전 층 보정 공구 기준, 반경 손실 20 µm를 적용한 3 mil 링 미달 위치 | 0 | 511 | 572 |
| 위 환형 링 조건을 못 채우는 Type VII | 0 | 117 | 117 |

비아 12곳을 옮긴 뒤 +40 µm 공구에서 11 mil 미만은 **10 → 0쌍**이다. +50 µm 공구에서도 **12 → 0쌍**이고 최소 간격은 0.284655 mm다. 이동한 충전 비아 4곳의 기존 SMT 랜드 중첩을 앞뒷면에서 다시 확인했다. PCBWay 품질표의 Advanced PTH 동박은 최소 20 µm다. +40 µm 사례에서 3 mil 환형 링과 반경 여유 20 µm를 함께 확보하려면 호칭 좌표차를 빼기 전에 Ø0.3824/0.4324 mm 이상인 랜드가 필요하다. 실제 공구, 도금 편차, 충전 전 내경, 내층 등록과 검사 기준을 CAM에서 확인한다. [PCBWay Advanced 품질표](https://www.pcbway.com/oem/quality-control.html) · [이동한 12곳과 수정 전후 결과](../data/a3-tps3898-hole-spacing.json) · [Excellon 전체 검증](../data/a3-tps3898-drill-envelope.json)

#### 층별 환형 링

Type VII 16개 비아의 내층 플래시 80개를 Ø0.386 mm 또는 Ø0.436 mm로 보강했다. 외층 동박 플래시, SMT 랜드, 마스크·페이스트, 드릴 형상은 이전과 같다. PCBWay 공개 3 mil 값을 사용해 세 가지 계산을 비교했다. 일반적인 완성 외층 링과 내층 링의 측정 기준은 각각 도금 후 홀 가장자리와 드릴 가장자리다. 충전·캡 가공의 합격 기준은 PCBWay CAM에 확인한다. [외층·내층 환형 링 측정 설명](https://resources.altium.com/p/pcb-size-and-pad-size-guidelines) · [PCBWay Advanced 공정표](https://www.pcbway.com/advanced-pcb-capabilities.html)

| +40 µm 공구와 반경 손실 20 µm를 적용한 모델 | Type VII 3 mil 미달 전 → 후 |
| --- | ---: |
| 모든 층에서 보정 공구와 비아 플래시 사용 | 117 → 117곳 |
| 외층은 설계 완성 홀, 내층은 보정 공구, 동박은 비아 플래시 사용 | 117 → 111곳 |
| 같은 홀 기준에서 같은 넷의 연결 동박이 홀 둘레 전체를 덮는 범위까지 반영 | 117 → 101곳 |

앞선 In2–In5 수정은 Type VII 비아 82곳의 랜드 221개를 보강했다. 연결 동박 모델에서 네 층의 미달 랜드는 **373 → 152개**, 보드 전체 미달 비아는 **101 → 93곳**이었다. [In2–In5 보강 위치](../../review/assets/manufacturing/a3-tps3898-inner-ring-map.svg)

앞선 기준면 수정에서는 In1에서 47개, In6에서 57개를 보강했다. 연결 동박 모델에서 두 층의 미달 랜드는 각각 **79 → 32개**, **76 → 19개**이며 전체 미달 비아는 **93 → 86곳**이다. 혼합 홀·플래시 모델은 **111 → 107곳**, 전층 보정 공구·플래시 모델은 **117곳**이다. 기준면 60개 구간에서 동박 면적 비율에 차이가 없고 새 중심선 공백은 없었다. FB4.2의 In6 랜드는 확대할 때 `SENSE_SERDES_2V5`의 투영 접지 면적이 약 0.0095 mm² 줄어 기존 직경을 유지했다. [기준면 보강 지도](../../review/assets/manufacturing/a3-tps3898-reference-ring-map.svg) · [현행 층별 검증과 수정 좌표](../data/a3-tps3898-type-vii-layer-rings.json)

앞선 보강에서 11개 Type VII 비아의 In2–In5 랜드 34개를 Ø0.386/0.436 mm로 확대했다. 이 단계에서 +40 µm 공구와 반경 손실 20 µm를 적용한 연결 동박 모델의 미달 비아는 **86 → 84곳**이었다. [34개 보강 위치와 검사](../data/a3-tps3898-final-inner-lands.json)

현행판에서는 추가로 접지 Type VII 비아 3곳의 내층 랜드 8개를 Ø0.436 mm로 보강했다. U1.J2 옆 `DONE_BUF` 비아는 X 방향으로 0.015 mm 옮겼다. F.Cu와 In4.Cu의 연결부를 기존 0.10 mm 폭의 수평·수직·45° 형태로 정리했다. 이동 후 해당 홀의 설계 가장자리와 U1.J2 비아의 확대 랜드 사이 간격은 **0.2584 mm**, 보강한 랜드와 다른 넷 동박의 최단 간격은 **0.1435 mm**다. 동일 공정 모델에서 연결 동박 기준 미달 비아는 **84 → 82곳**, 혼합 홀·플래시 기준은 **107 → 106곳**이다. 전층 보정 공구·플래시 기준은 117곳이다. 내층 가공 수락은 실제 공구와 등록 공차로 확인한다. [현행 보강 좌표·공차](../data/a3-tps3898-done-via-lands.json) · [위치 지도](../../review/assets/manufacturing/a3-tps3898-done-via-lands.png)

연결 동박 모델은 포어와 트랙, SMT 랜드를 포함해 홀 둘레를 전부 감싸는 동박을 측정한다. 제조사에 해당 동박의 가공 판정 기준을 확인한다. 제작 ZIP의 `CAM/A3-Type-VII-layer-study.csv`에 현행 168개 비아 × 8층의 좌표별 결과가 있다. [제작·조립 검토 ZIP](../../review/a3-60r-first-article-rfq.zip)

추가 보강 시험에서 U1.T6과 U1.N10의 In1 랜드를 Ø0.400 mm에서 Ø0.436 mm로 확대하면 연결 동박 모델의 미달 비아가 82곳에서 80곳으로 줄고 KiCad DRC는 0건이었다. 다만 인접한 `KELVIN_AUX_2V5`와 `KELVIN_SERDES_1V1`의 In1 접지 투영 면적이 각각 0.00719 mm²와 0.01028 mm² 줄어 기존 랜드를 유지했다. 현행 출도에는 82곳 기준을 적용하고 실제 공정의 환형 링과 등록 공차를 확인한다.

같은 패널에 **25 × 15 mm C2 비아 단면검사 쿠폰**을 추가 견적한다. 기존 6개 행의 24개 도금홀은 열린 홀 8개와 Type VII 16개로 구성한다. 보정 공구 Ø0.190/0.240 mm를 가정하면 좁은 두 랜드의 중심 환형 링은 80 µm이고, 3 mil 대비 공정 오차 전 여유는 3.8 µm다. 업체에 벽동·층별 잔류 링·동 캡 실측값을 요청한다.

오른쪽에 본품의 가장 가까운 두 열린 홀 조합을 같은 방향과 90° 회전 방향으로 재현했다. W20(Ø0.200/0.200 mm)과 W15(Ø0.150/0.200 mm)의 보정 공구 가장자리 간격은 각각 **0.294655 / 0.301188 mm**다. 두 홀의 중심을 통과하는 단면에서 남은 절연재의 최소 폭을 확인한다. 실제 공구 지름·절단 편심·측정 불확도·판정 기준을 기록할 표를 같이 제공한다. C2 전체 홀은 32개다. [C2 단면 위치와 Gerber](../../review/assets/manufacturing/a3-c2-section-map.png) · [C2 KiCad·CAM·STEP ZIP](../../review/a3-c2-via-coupon.zip) · [영문 검사 명세](a3-c2-via-microsection.md)

U1 Ø0.400 mm 동박과 Ø0.300 mm 마스크 사이의 명목 겹침은 반경 50 µm다. PCBWay 공개 정합 ±2 mil을 반경 편차 50.8 µm로 대입하고 동박 식각 손실 10 µm와 개구 반경 증가 5 µm를 함께 적용하면 최악 방향 겹침은 −15.8 µm다. 현재 8층에서 동박을 일괄 Ø0.42 mm로 확대하면 42건, Ø0.44 mm로 확대하면 237건의 동박·홀 이격 위반이 발생했다. 견적판은 Ø0.400 mm 동박과 Lattice 권장 Ø0.300 mm 개구를 사용한다. 초도 C1 패널 쿠폰과 본품 U1에서 반경 정합 25 µm, 식각 후 동박 Ø0.380 mm 이상과 개구 Ø0.290–0.310 mm를 확인한다. C1 ZIP을 견적 자료에 포함했다. 쿠폰 배치와 검사 비용은 업체 가격 확인 항목이다. [C1 쿠폰·검사표](a3-c1-mask-coupon.md) · [PCBWay Advanced 마스크 정합](https://www.pcbway.com/oem/quality-control.html)

## 공개 제작 후기와 업체 후보

2026-12-09 기준으로 실제 제작자가 납품품이나 주문 과정을 설명한 사례를 대조했다. A3의 조건은 30.00 × 50.95 mm, 8층, 약 1.0 mm, 선택 전해 하드골드 Au ≥30 µin, 1.50 mm 키 양쪽의 분리 모따기와 Ø0.15/0.20 mm Type VII다. 아래 공개 사례에서는 이 조합 전체를 재현한 납품품을 확인하지 못했다.

| 실제 사용자 사례 | A3에 적용할 판단 |
| --- | --- |
| **PCBWay · MISRC 비디오 캡처 보드**. 주문자가 수지 충전과 동 캡을 제안받은 내용을 공개했다. 프로젝트 쪽에서는 앞서 출고된 주문을 참조해 SMT 랜드에 걸치는 비아를 전부 충전하라고 답했다. | 충전 대상 좌표와 동 캡을 명시하는 데 직접 참고했다. 해당 게시물에는 가공 홀 지름과 충전 단면 사진이 없다. [MISRC 주문자와 프로젝트 답변](https://www.reddit.com/r/vhsdecode/comments/1hsfo8r/) |
| **PCBWay · USB 엣지 카드**. 구매자가 수령한 기판의 삽입과 두께를 확인했다. 주문 화면에서 골드핑거를 선택했지만 실제 마감 종류는 확인하지 못했다고 기록했고, 일부 마스크 끝과 노출 동박을 사진으로 남겼다. | 옵션명이나 금색 외관으로 도금 종류를 판정하지 않는다. A3 도면에는 양면 26개 접점과 Au/Ni 하한이 있으며, 초도품에서 양면 마감을 확인한다. [irq5.io 실물 사진과 구매 후기](https://irq5.io/2018/04/07/pcbway-pcb-review/) |
| **JLCPCB · FPGA BGA와 엣지 모따기**. 설계자는 FPGA BGA via-in-pad 두 설계의 제작 결과가 좋았다고 보고했다. 다른 제작자는 PCI→AGP 어댑터를 4층·1.6 mm·ENIG·30° 모따기로 제작했다. 같은 글에 PCBWay 주문에서 모따기 문의가 있었다는 별도 구매자 후기도 있다. | 비용과 공정 대응의 참고 사례다. 일반 엣지의 ENIG 모따기와 키가 있는 A3의 하드골드 모따기는 적용 치수와 공정이 다르다. [FPGA 사용자 후기](https://www.reddit.com/r/PrintedCircuitBoard/comments/1e9ytjk/) · [PCI 어댑터 제작자와 주문자 기록](https://sdz-mods.com/index.php/2020/06/22/pci-to-agp-adapter/#comments) |
| **Bittele / 7PCB · 소량 실장**. 한 실무 사용자는 가격·품질은 합리적이었고 납기 오차는 수 주에 이르렀다고 기록했다. 같은 글의 소량 혼합 실장 후기는 업체가 맡긴 리뷰였으며 인덕터 풋프린트를 DFM에서 찾아낸 과정을 보여준다. | 비교 후보의 실장 이력이다. A3 기판의 모따기 공차와 금도금 실측을 공개한 납품 사례는 찾지 못했다. [Contextual Electronics 사용자 기록](https://forum.contextualelectronics.com/t/bittele-7pcb-for-mixed-smt-th-assembly/2107) |
| **JLCPCB · PCIe 캐리어 소량 실장**. KiCad 포럼의 제작자는 6층 ENIG CM5 캐리어의 단일 Gen3 M.2 링크에서 약 700 MB/s를 기록했다. 복잡한 USB-C 커넥터는 저가 실장 공정에서 숨은 핀이 단락됐고 표준 실장 공정에서는 문제없이 조립됐다고 보고했다. | B1의 PCIe 및 소량 PCBA 후보를 고르는 데 참고할 수 있다. A3의 미드마운트 J3는 실드 아래 신호 핀을 조립 검사 항목에 넣는다. 속도는 사용자의 파일 전송 결과이며 임피던스 검사 성적서는 공개되지 않았다. [KiCad 포럼의 CM5 제작자 후기](https://forum.kicad.info/t/what-is-your-recent-experience-with-pcbway-jlcpcb-etc/59561/8) |

- **PCBWay Advanced는 주문 조건을 검토할 1차 후보**다. 공개표에 CNC Ø0.15 mm 비아 충전과 전해 하드골드가 있으나, 분리 모따기 구간 간격은 최소 **5 mm**이고 A3의 키는 **1.50 mm**다. 일반 생산 라인 안내에서도 기판 두께 1.2 mm 이상을 요구한다. A3는 키 치수와 접점 두께를 유지한다. 키를 나중에 가공하는 순서와 초도 치수 성적서를 비교한다. [PCBWay Advanced 공정표](https://www.pcbway.com/advanced-pcb-capabilities.html) · [PCBWay 일반 라인 모따기 조건](https://www.pcbway.com/helpcenter/Engineering_Questions/The_requirement_of_beveling_on_gold_finger_area.html)
- **JLCPCB는 별도 소켓을 실장하는 B1 캐리어의 견적 후보**다. JLCPCB의 공개 가이드에는 A3에 필요한 전해 하드골드를 제공하지 않는다고 명시돼 있다. 모따기 도움말에는 5 × 5 cm 미만의 기판에 모따기를 제공하지 않는다고 적혀 있다. A3의 30.00 × 50.95 mm 외곽은 그 기준과도 맞지 않는다. [JLCPCB 확장카드 공정 가이드](https://jlcpcb.com/blog/expansion-card-pcb-design) · [JLCPCB 골드핑거 가공 조건](https://jlcpcb.com/help/article/jlcpcb-gold-fingers)
- **Bittele은 동일 도면으로 비교할 후보**다. 공개 규격에 8층 1.0 mm부터, 완성 홀 Ø0.15 mm부터, via-in-pad 및 전해 하드골드 엣지 도금이 있고, DFM 가이드에 45° 모따기가 있다. A3 키 형상, 면당 0.15 ±0.05 mm 모따기 길이, 수지 충전 후 링·캡 두께와 조합 가격은 미확인이다. [Bittele 기판 규격](https://www.7pcb.com/Upload_file/PCB-specifications.pdf#page=1) · [모따기 §4.13](https://www.7pcb.com/Upload_file/DFM_Guidelines.pdf#page=31) · [엣지 도금 §6.7](https://www.7pcb.com/Upload_file/DFM_Guidelines.pdf#page=41)
- **Multi-CB는 Mini PCIe 모따기 자체의 비교 기준**이다. 1.0 mm, 45°, 경질 금 0.8–2 µm를 공개했고, 45° 공정은 접점 동박을 외곽에서 0.25 mm 이격하도록 안내한다. A3의 0.15 mm 아트웍에는 별도 CAM 협의가 필요하다. 이격을 0.25 mm로 그리면 금속 후퇴 및 외곽 가공 오차의 여유가 0 mm다. 업체 페이지는 기업·공공기관 대상 판매를 명시하며, 공개 구매 후기에 소량 PCB 품질과 가격을 언급한 기록이 있다. [Multi-CB 공정표](https://www.multi-circuit-boards.eu/en/pcb-design-aid/pc-pci-boards.html) · [구매자 후기](https://www.reddit.com/r/AskElectronics/comments/1jwktio/european_pcb_manufacturer/)
- **Eurocircuits는 1.00 mm / 45° 가공 비교 후보**다. 45° 가공의 내층 동박 이격 1.00 mm와 면 수직 방향 가공 길이 40 mm를 공개했다. A3의 1.55 mm, 50.95 mm는 그 두 항목을 충족한다. 1.0 mm 8층은 일반 풀링 밖이며, Type VII 보정 공구 최솟값 0.20 mm는 A3의 0.15 mm 설계 홀에 대한 현재 0.182–0.190 mm 보정 예시보다 크다. 층별 링과 도금, 짧은 키의 절삭 제어를 함께 검토해야 한다. [Eurocircuits 엣지 가공](https://www.eurocircuits.com/technical-guidelines/pcb-design-guidelines/edge-connectors/) · [Type VII 공구 범위](https://www.eurocircuits.com/technical-guidelines/pcb-design-guidelines/via-filling/) · [8층 풀링 두께 범위](https://www.eurocircuits.com/services/standard-pool/)
- **PCBgogo Advanced도 공정 비교 후보**에 넣었다. 공개 표에 완성 수지 충전 홀 Ø0.10–0.90 mm와 대응 공구 Ø0.15–1.00 mm, 하드골드와 혼합 마감이 있다. 0.20 mm 이하 공구의 도금 종횡비, Ø0.15 mm 관통 충전·캡, 1.50 mm 키 모따기와 C1 마스크 정합은 별도 CAM 확인이 필요하다. [PCBgogo Advanced 공정표](https://www.pcbgogo.com/capabilities/advanced-pcb-manufacturing.html)
- **JLCPCB는 현행 A3 하드골드 기판 후보에서 제외**한다. 업체가 전해 하드골드를 제공하지 않는다고 명시하고, 일반 모따기는 단품 또는 패널 가로·세로 50 mm 이상이라고 안내한다. 4층 B1과 같이 엣지 하드골드가 필요 없는 보드에는 기존 비교를 적용한다. [JLCPCB 마감 정책](https://jlcpcb.com/blog/pcb-gold-plating-hard-gold-vs-enig#how-jlcpcb-supports-pcb-surface-finish-requirements) · [JLCPCB 모따기·최소 크기](https://jlcpcb.com/help/article/jlcpcb-gold-fingers)

첫 기판에서는 출고 검사에 두 구간 양면의 모따기 길이·각도, 골드핑거 시작점 이격, 완성 두께 및 Au/Ni 도금 두께를 포함한다. Type VII는 두 홀 지름의 단면과 캡 평탄도를 확인한다. 이 기록이 있어야 기판 가공과 조립 불량을 구분할 수 있다. 기존 5·10·20장 계산기 가격은 아래의 예산 이력이며, 이 조건을 적용한 새 업체 가격은 공개 후기로 확인할 수 없다. [초도 검사 항목과 공정 명세](a3-tps3898-factory-rfq.md)

## 수량별 예산 기준

2026-12-11에 PCBWay Advanced 계산기에서 현행 외형 50.95 × 30 mm, 8층, 두께 1.0 mm, 최소 0.15 mm 드릴, ENIG와 접점부 경질 금도금 옵션을 확인했다. 계산 단계에 업체 정책 및 수출 통제 확인 문구가 표시되어 새 가격은 확보하지 못했다. 현행 압착, Type VII 범위와 두 구간 모따기는 실제 CAM 기준의 업체 확인을 기다린다. 아래 금액은 기존 판본의 공개 계산기 이력이다. [PCBWay Advanced 계산기](https://www.pcbway.com/HighQualityOrderOnline.aspx)

기판·운임은 **2026-12-05 PCBWay 공개 계산기의 TPS2553 A3** 기록이다. 같은 외곽·8층·마감·운임 옵션의 예산 기준으로 사용한다. 아래 실장비는 새 보드에서 센 양면 SMT 273개, 납땜 접점 1,184개, 페이스트 개구 1,229개, J3 관통 탭 4개를 기존 JLCPCB 공개 요금 모형에 넣은 값이다. 두 출처의 값이므로 각 열을 별도로 읽는다. [PCBWay 계산기](https://www.pcbway.com/HighQualityOrderOnline.aspx) · [JLCPCB 실장 요금표](https://jlcpcb.com/help/article/pcb-assembly-price)

| 수량 | 이전 PCBWay 기판·한국 DHL 계획값 | 최신 CAD 실장비 일부 추정 |
| ---: | ---: | ---: |
| 5장 | $968.58 | $292.75 |
| 10장 | $976.25 | $349.10 |
| 20장 | $991.58 | $401.00 |

견적 BOM은 PCB·CPL과 일치하는 273개 위치의 주문 품번을 채웠다. 기존 264개는 값·풋프린트·CAD 품번을 대조했고, 새로 추가되거나 달라진 9개는 현재 KiCad 지정 품번을 사용했다. C166·R1·R2는 미실장이다. FPGA 공급, 부품·실장 총액, 세금 및 최신 가공 가격은 업체 회신이 필요하다. [이전 부품 공급 조사](a3-routed-procurement.md)

### U46 센서 전원 검토본의 실장비

U46 검토본에서 양면 실장 281개, SMT 납땜 접점 1,209개, 스텐실 개구 1,255개, J3 관통 탭 4개를 확인했다. 기존 계산과 같은 방식으로 임시 피더 105종과 보드당 X-ray 21개를 적용했다. JLCPCB가 2026-10-22 갱신한 공개 요금표에서 이 모델에 쓰는 단가를 대조했다. 60 Ω 조립판에 적용한 분압 저항과 비드는 같은 실장 좌표를 사용한다. 실제 피더·품목 단가 및 공급 가능 수량은 수정된 BOM으로 견적한다. [U46 60 Ω BOM/CPL과 CAM](../../review/a3-direct-monitor/A3-thermal-window-loaded-60r-review.zip) · [JLCPCB Standard PCBA 요금](https://jlcpcb.com/help/article/pcb-assembly-price)

| 표준 실장비 모델 | 5장 | 10장 | 20장 |
| --- | ---: | ---: | ---: |
| X-ray 21개/장 가정 | $51.45 | $69.30 | $138.60 |
| X-ray 포함 공정 일부 소계 | **$310.09** | **$337.94** | **$427.24** |

X-ray 단가는 5장의 105개에서 개당 $0.49, 10장·20장의 210개·420개에서 $0.33을 적용했다. 집계 구간이 바뀌면 보드당 실장품 수와 총 청구액이 비례하지 않는다. 이 표에는 기판, 부품비, 배송, 세금과 추가 취급 비용이 빠져 있다. U46의 Type VII는 별도 좌표 파일의 167곳이며, 가공 선택·최종 금액은 이 판본의 CAM으로 확인해야 한다. PCBWay 공개 계산의 기존 A3 금액은 위의 기판 예산 기준에 해당한다.

### U46 검토본의 비아 공정 여유

이 표의 가정은 Ø0.182/0.232 mm 공구, 3 mil 환형 링, 동박–공구 정합 및 식각을 합친 반경 손실 20 µm다. Gerber와 Excellon의 명목 중심차도 차감했다. 이때 직경 **0.030 mm**를 추가한 102개 비아는 검사 기준을 넘는다. 남는 496곳 중 **147곳**은 Type VII이며, 그중 Ø0.150 mm 홀은 19곳, Ø0.200 mm 홀은 128곳이다. 두 홀 등급에서 공구와 다른 넷 동박의 최소 거리는 0.214 및 0.213945 mm였다. [PCBWay Advanced 공정표](https://www.pcbway.com/advanced-pcb-capabilities.html) · [U46 위치 도면](../../review/a3-direct-monitor/a3-u46-via-land-map.png)

| CAD 홀 | 최종 랜드별 개수 | Type VII | 20 µm 가정에서 링 여유 부족 |
| --- | --- | ---: | ---: |
| Ø0.150 mm | Ø0.350 mm 90 / Ø0.380 mm 12 / Ø0.390 mm 48 | 39 | 91 → 90 |
| Ø0.200 mm | Ø0.400 mm 406 / Ø0.430 mm 101 | 128 | 507 → 406 |

Ø0.350/0.400 mm 랜드에서는 두 예시 공구 모두 중심이 같을 때 84 µm 링이 남는다. 3 mil을 확보하는 데 사용할 수 있는 여유는 명목 중심차까지 빼면 최악 약 **7.1 µm**다. 업체에는 공구 지름, 최대 위치 오차와 식각 편차, 외층 및 내층에서 환형 링을 판정하는 기준, 두 홀 등급의 충전·캡 단면을 요청한다. Ø0.150/0.200 mm 숫자를 완성 개구와 가공 공구 양쪽에 동시에 적용하지 않는다. [657개 좌표별 검사 CSV와 CAM](../../review/a3-direct-monitor/A3-thermal-window-routed-review.zip)
