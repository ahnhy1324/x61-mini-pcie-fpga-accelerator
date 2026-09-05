# FPGA 시험 로직

`accel.py`는 Amaranth로 작성한 합성 가능한 하드웨어입니다. Python에서 계산 결과만 흉내 내는 모델이 아니라 register, RAM, FSM, CRC 조합회로를 생성합니다. `python -m fpga.build`로 portable Verilog와 RTLIL을 내보냅니다.

**PCIe SERDES/endpoint 및 BAR transaction adapter는 포함하지 않습니다.** FPGA에 다운로드할 bitstream도 아직 없습니다. vendor endpoint IP와 별개로 내부 연산 로직을 검증하기 위한 모듈입니다.

## 실행

Python 3.12에서 다음 순서로 실행합니다.

```powershell
python -m venv build/venv
./build/venv/Scripts/python.exe -m pip install -r fpga/requirements.txt
./scripts/validate_fpga.ps1
```

다른 환경에서는 활성화한 venv에서:

```bash
python -m pytest fpga/tests -q
python -m fpga.build
yowasp-yosys -p 'read_rtlil build/fpga/x61_accel.il; synth_ecp5 -top x61_accel -json build/fpga/x61_accel_ecp5.json; check -assert; stat'
```

## BAR adapter 계약

모든 신호는 하나의 `clk` domain을 사용하고 `rst`는 active-high 동기 reset입니다. PCIe user clock과 다르면 이 모듈 외부에서 CDC를 구현해야 합니다.

| 신호 | 방향 | 의미 |
|---|---|---|
| req_valid / req_ready | 입력 / 출력 | 동시에 1인 rising edge에서 요청 수락 |
| req_write | 입력 | 1: 쓰기, 0: 읽기 |
| req_addr[15:0] | 입력 | BAR 내부 byte offset, 4바이트 정렬 |
| req_wdata[31:0] | 입력 | little-endian 32비트 데이터 |
| req_wstrb[3:0] | 입력 | 쓰기 byte enable, bit0=최하위 byte |
| rsp_valid / rsp_ready | 출력 / 입력 | 동시에 1인 rising edge에서 응답 소비 |
| rsp_rdata[31:0] | 출력 | 읽기 데이터, 쓰기 응답은 0 |

한 번에 요청 하나만 처리합니다. 수락 edge 직후 response가 유효하며 소비될 때까지 유지됩니다. 응답이 대기 중이면 새로운 요청을 받지 않습니다. 응답 소비와 새 요청 수락 사이에는 한 cycle 간격이 있습니다. Adapter는 `req_ready`를 기다리는 동안 요청 신호를 유지하고, 쓰기 응답도 반드시 소비해야 합니다. PCIe posted write 자체에는 completion을 보내면 안 되므로 adapter가 내부 쓰기 응답을 소모해야 합니다.

미할당/정렬 위반 offset은 읽기 0, 쓰기 무시입니다. endpoint adapter가 TLP validation과 unsupported request 처리를 수행해야 하며 이 동작이 PCIe 오류 응답 정책을 대신하지 않습니다. reset 중에는 요청을 받지 않고 진행 중 연산·대기 response를 취소합니다. 주소는 64 KiB BAR 안의 offset만 전달해야 합니다.

## 동작

[레지스터 표](../docs/fpga-software.md)를 구현했습니다. LENGTH/SCRATCH에는 byte-enable 쓰기를 지원합니다. CONTROL은 byte0가 enabled일 때만 명령이 실행됩니다. BUSY 중 LENGTH, RAM write와 START는 무시하지만 CLEAR는 실행합니다. BUSY 중 RAM read는 허용합니다.

START는 입력 길이를 latch합니다. 0바이트는 CRC=0으로 즉시 완료, 4096 초과는 ERROR입니다. 정상 연산은 byte마다 동기 RAM read 1 cycle + CRC 갱신 1 cycle로 구성하여 `CYCLES = 2 × LENGTH`입니다. START 수락 cycle과 호스트 전달 시간은 제외한 수치입니다. 이것은 검증하기 쉬운 초기 구조이며 최대 처리율을 목표로 한 구현은 아닙니다.

CLEAR는 연산을 취소하고 STATUS/RESULT/CYCLES를 0으로 만듭니다. SCRATCH/LENGTH/RAM은 보존합니다. rst는 레지스터와 응답을 초기화하지만 RAM을 다시 지우지 않습니다. 현재 생성 도구가 FPGA 구성 시 RAM 초기값을 0으로 넣어도 소프트웨어는 그 값에 의존하면 안 됩니다.

## 검증 범위

`zlib.crc32`를 독립 기준으로 삼아 0~4096 경계 길이, 알려진 시험 벡터, byte mask, RAM 양 끝, misaligned/unmapped 접근, BUSY 중 쓰기, CLEAR 우선순위, reset 중 요청, stall 중 응답 보존을 검사합니다. 이 시험은 PCIe 링크 훈련·TLP·MSI·DMA·전원·FPGA timing을 검증하지 않습니다.
