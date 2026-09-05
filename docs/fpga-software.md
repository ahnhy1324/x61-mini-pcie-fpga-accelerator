# FPGA 및 호스트 소프트웨어 계획

BAR backend(RAM/레지스터/CRC32)는 [fpga/accel.py](../fpga/accel.py)에 구현했습니다. 시뮬레이션과 ECP5 합성을 통과했지만 PCIe endpoint/adapter, bitstream, driver는 아직 없습니다. 아래는 구현된 ABI v1과 후속 연결 계획입니다.

## 단계

1. 제조사 endpoint 예제로 Gen1 x1 링크와 configuration space 확인.
2. BAR0를 64 KiB, 32비트 non-prefetchable memory BAR로 구성하는 안 검증. 작은 BAR로 구형 호스트 자원 배치 부담을 줄임.
3. ID, scratch register, counter, BRAM 창을 PIO로 접근.
4. BRAM 입력에 CRC32 또는 정수 연산을 수행하고 CPU 기준값 비교.
5. MSI 지원을 검증한 뒤 DMA를 별도 구현. DMA 없이도 1차 연산시험 수행 가능.

## BAR0 제안

모든 offset은 byte 기준, 레지스터는 little-endian 32비트이며 4바이트 정렬합니다.

| Offset | 이름 | 접근 | 정의 |
|---|---|---|---|
| 0x0000 | DESIGN_ID | RO | 0x58363141 (설계 식별자, PCI vendor ID 아님) |
| 0x0004 | ABI_VERSION | RO | 0x00000001 |
| 0x0008 | SCRATCH | RW | reset 값 0, 읽기쓰기 시험 |
| 0x000C | CONTROL | WO | bit0 START, bit1 CLEAR; 동시 설정 시 CLEAR 우선 |
| 0x0010 | STATUS | RO | bit0 BUSY, bit1 DONE, bit2 ERROR |
| 0x0014 | LENGTH | RW | 입력 바이트 수, 0..4096; BUSY 중 쓰기 무시 |
| 0x0018 | RESULT | RO | CRC32 결과 |
| 0x001C | CYCLES | RO | 완료 시 처리 사이클 수, 포화 32비트 |
| 0x1000..0x1FFF | INPUT_RAM | RW | 4 KiB 입력 창; BUSY 중 쓰기 금지 |

미할당/정렬 위반 영역은 0 반환, 쓰기 무시. reset은 STATUS/SCRATCH/LENGTH/RESULT/CYCLES와 대기 response를 초기화하고 작업을 취소합니다. RAM 초기값에는 의존하지 않습니다. START 시 LENGTH를 latch하며 BUSY 상태 START는 무시합니다. 범위를 벗어난 LENGTH는 ERROR, START는 실행하지 않음. CLEAR는 동작을 취소하고 STATUS/RESULT/CYCLES를 0으로 만듭니다. 정상 START도 이전 DONE/ERROR를 해제합니다. 완료 시 BUSY=0, DONE=1로 고정하며 CLEAR/새 START 전까지 유지합니다. CONTROL은 저장 레지스터가 아닌 쓰기 명령입니다.

구현 알고리즘은 CRC-32/ISO-HDLC: reflected polynomial 0xEDB88320, init/xorout 0xFFFFFFFF, byte 입력 순서 유지. ASCII `123456789`의 기대 결과는 `0xCBF43926`, 길이 0은 `0x00000000`. 시험은 Python 표준 라이브러리 `zlib.crc32`와 비교합니다. 동기 RAM을 사용해 byte마다 2 cycle이 소요되며 CYCLES는 START 수락 다음 cycle부터 완료까지를 셉니다. bus handshake·byte enable 조건은 [FPGA README](../fpga/README.md)에 있습니다.

PCI vendor/device ID는 사용 권한이 있는 값을 정해야 하며 기존 WLAN 카드 ID를 복사하지 않습니다. 위 DESIGN_ID는 BAR 내부 값입니다.

## DMA 후속 설계

드라이버가 OS DMA API로 매핑한 시험 버퍼만 대상으로 합니다. 호스트 주소를 고정값으로 넣지 않습니다. DMA mask, scatter/gather, boundary, endian, timeout, 취소 및 reset을 설계합니다. X61의 IOMMU 존재나 활성화를 가정하지 않습니다. 초기 구현은 32비트 DMA 주소 지원 여부부터 검증합니다.

## 성능 기록

입력 길이 64 B, 1 KiB, 4 KiB에서 CPU 시간, 호스트→카드 전송, 연산, 결과 읽기, 전체 지연을 각각 기록합니다. FPGA 코어 사이클만으로 가속률을 주장하지 않습니다. 동일 입력·동일 알고리즘의 CPU 대비 end-to-end 속도로 보고합니다.
