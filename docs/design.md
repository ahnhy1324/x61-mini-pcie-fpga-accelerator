# 설계문서 — A2 PCB 갱신

작성/갱신: 2026-09-05. 용도: **FPGA 연산·데이터 처리 시험**. 대상: 일반 X61 / WWAN 추정 슬롯 / SATA2 unlock BIOS / 64비트 Linux. 현재는 PCB만 진행합니다. 구체적인 연결·MPN·전원값·배치는 [A2 PCB 설계](a2-pcb-design.md), 결과는 [검증 결과](validation-results.md)를 참조합니다. A1 문서는 이전 단계의 기록입니다.

## 1. 목표와 요구사항

| ID | 요구사항 | 검증 |
|---|---|---|
| R01 | X61에서 PCIe endpoint로 열거 | 실제 슬롯에서 lspci 및 반복 부팅 |
| R02 | Gen1 x1을 최소 링크 목표로 사용 | LnkSta: 2.5GT/s, Width x1 |
| R03 | BAR0 레지스터와 내부 RAM 접근 | 호스트 패턴 읽기/쓰기 비교 |
| R04 | CRC32 또는 정수 벡터 연산 1개 | CPU 기준 결과와 bit-exact 비교 |
| R05 | 플래시 부팅과 JTAG 복구 경로 | 콜드부팅 및 재프로그램 |
| R06 | 슬롯 전력·기구·온도 제한 준수 | 전류 파형, 치수, 열 측정 |
| R07 | KiCad에서 편집 가능한 설계 유지 | CLI 파싱·내보내기 및 최종 ERC/DRC |

외장 DDR, 다중 레인, GPU/AI 프레임워크, 배터리 대기 중 연산은 A0 범위 밖입니다. DMA는 PIO 기능 검증 이후 단계로 분리합니다.

## 2. 링크 및 시스템 가정

X61의 실제 메인보드·BIOS·슬롯 배선은 미확인입니다. ICH8 계열 자료를 근거로 Gen1 x1을 보수적인 설계 목표로 둡니다[S2]. WLAN/WWAN 슬롯의 모양만으로 PCIe 배선을 확정하지 않습니다. USB 전용 연결이면 본 설계는 동작하지 않습니다.

2.5 GT/s × 8/10 ÷ 8 = **250 MB/s/방향**은 Gen1 x1 인코딩 이후의 이론 상한입니다. TLP/DLLP 및 소프트웨어 오버헤드를 제외하지 않았으므로 실효 전송속도나 가속 성능 보장이 아닙니다. 작은 작업은 전송·호출 비용 때문에 CPU보다 느릴 수 있습니다.

## 3. 구조

```mermaid
flowchart LR
  H[X61 PCIe root port] <-->|Gen1 x1| J[Mini PCIe card edge]
  J <-->|TX / RX| P[FPGA SERDES + PCIe endpoint]
  J -->|REFCLK / PERST| C[Clock conditioning / reset]
  C --> P
  P <--> B[BAR registers + BRAM]
  B <--> A[CRC32 / integer engine]
  J -->|3.3V| V[Protection + sequenced regulators]
  V --> P
  F[SPI configuration flash] --> P
  D[JTAG debug] --> P
```

FPGA·전원·구성 메모리·JTAG의 하드웨어 연결은 A2 회로도에 구현했습니다. 전체 PCB 배선은 진행 중입니다. BAR backend는 이전 작업이며 이번 단계에서 수정하지 않았습니다. PCIe endpoint 논리 통합도 이번 PCB 작업 범위 밖입니다.

## 4. FPGA 선정

| 후보 | 판단 | 선정 전 조건 |
|---|---|---|
| LFE5UM-25, caBGA381 | 초기 우선 후보 | endpoint 및 시험 코어 자원·타이밍 실측 |
| LFE5UM-45, caBGA381 | 더 큰 연산 코어가 필요할 때 | 전력·가격·실장 비용 비교 |
| LFE5UM5G | 후속 대안 | 별도 전압/클록 조건 확인, 단순 대체 금지 |
| LFE5U | 직접 PCIe 연결 후보에서 제외 | SERDES 없음[S3] |

17 × 17 mm, 0.8 mm 피치 381볼 패키지를 배치 검토 후보로 삼습니다[S3]. A1 상세 후보 `LFE5UM-25F-8BG381C`의 381개 ball과 KiCad footprint 번호를 대조했습니다[S11,S12]. 이것은 구매 BOM 확정이 아닙니다. 재고, IP 지원, 전력·열, 전체 endpoint 타이밍을 부품 고정 전에 확인합니다.

Lattice 공식 PCIe endpoint를 우선 검토하되, IP 라이선스와 사용 가능한 합성 도구를 확보하고 예제 bitstream을 먼저 생성해야 합니다[S5]. 오픈소스 endpoint는 별도 대안 검증 대상이며 특정 ECP5 조합에서 이미 동작한다고 가정하지 않습니다. SERDES reset 관련 제조사 공지[S6]를 해당 실리콘·IP 버전에 적용합니다.

## 5. 전원 설계

호스트 입력은 3.3V 핀을 이용하는 계획입니다. 규격의 전압·전류 표는 확보했지만 X61 실제 공급 능력은 미확인입니다. Mini Card 입력 허용범위와 FPGA VCCIO 권장범위가 달라 입력을 VCCIO에 직결하는 안은 사용하지 않습니다. 자세한 산식과 rail 방향은 [A1 검토](a1-design-review.md)에 있습니다.

| 전원 블록 | 계획 | 확정 조건 |
|---|---|---|
| 입력 보호 | 전류 제한, soft start, 역급전 차단 검토 | 슬롯 공급 특성·돌입전류 측정 |
| FPGA core | LFE5UM용 regulator | 최신 부품 데이터시트 전압·허용오차 |
| SERDES | 필터링된 전원 분기 | 제조사 체크리스트 및 잡음 예산 |
| AUX / configuration I/O | 별도 rail, flash와 전압 일치 | bank별 전압·기동 순서 |
| reset supervisor | 전원 안정과 구성 완료 연동 | PERST 해제와 endpoint 준비시간 |

최신 체크리스트는 VCCIO를 VCC/VCCAUX보다 먼저 또는 함께 기동하도록 안내합니다[S4]. 정확한 rail 조건과 미사용 SERDES 핀 처리는 선택 부품의 데이터시트와 함께 확정합니다. 구형 평가보드 회로를 그대로 복사하지 않습니다.

예산 계산은 `P_in = Σ(V_rail × I_rail / 효율) + 기타부하`, `I_in = P_in / 최소입력전압`으로 작성합니다. 초기 시험 할당량과 전류 제한 계산은 A2 문서에 있습니다. 실제 idle/configuration/active/peak 전류와 열 측정 결과는 아직 없습니다.

외부 전원은 호환성 시험용 별도 fixture에만 검토합니다. 호스트 3.3V와 외부 3.3V를 직접 병렬 연결하지 않으며, 전원 차단 시 신호 핀 역급전도 검토합니다. 슬롯 1.5V는 A0에서 사용하지 않습니다.

## 6. 클록·reset·신호 무결성

호스트 REFCLK는 AC coupling을 거쳐 전용 SERDES reference 입력으로 연결합니다. A2의 R1/R2 shunt 종단은 source-terminated PCIe 호스트를 기준으로 기본 DNP이며, FPGA EXTREF의 내부 DC bias 활성화와 내부 종단 Hi-Z가 필요합니다. 실제 소스가 receiver-side 종단을 요구할 때만 선택 저항을 검토합니다. 상세 회로와 검증 조건은 A2 문서에 명시했습니다. ECP5와 ECP5-5G의 조건을 혼용하지 않습니다.

PERST#는 U7에서 1.8V로 변환해 FPGA에 입력합니다. 구성 미완료 동안의 endpoint reset은 별도 논리 조건입니다. A2 CLKREQ#는 시험용 상시 요청 strap이며 동적 clock 전원 관리 회로는 아닙니다. 전체 기동 타이밍은 후속 검증 항목입니다.

PCIe TX에 C1/C2 100nF를 배치했습니다. 호스트 송신 방향에는 카드에서 중복 coupling capacitor를 넣지 않았습니다. 극성·볼 번호를 독립 검사합니다.

## 7. PCB·기구

Full-Mini 규격 Rev1.2 원문의 도면을 확보하여 30 × 50.95 mm nominal 외곽, 카드 edge finger, 키 홈과 2개 NPTH 홀을 구현했습니다[S13]. 정확한 허용오차, 접점도금/bevel, X61 소켓 적합성과 부품 높이는 추가 검토해야 하며 제작 승인 상태가 아닙니다.

6층을 초기 검토안으로 설정합니다. 제조사 stackup을 받아 신호-접지 참조면, 전원 분배, BGA 탈출배선을 결정합니다. PCIe 데이터 차동 임피던스는 100Ω 목표로 검토하고 규격/PHY 허용범위와 제조사 coupon 결과로 확정합니다. 선폭·간격·길이차 수치는 stackup 확정 전 입력하지 않습니다. 클록은 별도 조건을 적용합니다.

차동쌍은 연속된 접지면을 참조하며 스텁, 불필요한 via, plane split 횡단을 피합니다. 금도금 접점, bevel, mask 개방, 동박 keepout, 장착홀 및 상하 부품 높이를 도면에 명시한 뒤 제작 검토합니다.

## 8. 제작으로 넘어가기 위한 조건

표준/제조사 자료에 따른 회로·배선을 계속 진행하면서 호스트 적합성 확인을 병행합니다. 호스트 미실측이나 FPGA 소프트웨어 작업 보류를 PCB 설계 중단 조건으로 두지 않습니다. 제작 전에는 부품·stackup·전원·기구 확정, 미연결 0, SI/PI/DFM 검토가 필요합니다. A2 BOM은 검토용이며 Gerber 발주는 아직 진행하지 않습니다.

출처 ID는 [sources.md](sources.md)를 참조합니다.
