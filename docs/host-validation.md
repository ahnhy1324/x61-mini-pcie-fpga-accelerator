# X61 호스트 검증

실기기 검증은 아직 실행하지 않았습니다. 현재 작업 PC에서 GitHub/KiCad를 확인한 것과 X61 하드웨어 접근은 구분합니다.

**P2E E.1**  [기동과 절전 복귀](manufacturing/a3-p2e-start.md) · [E.1 계측점](../review/a3-ntc-push-pull/A3-P2E-probes.svg) · [장착 검사](manufacturing/a3-p2e-clearance.csv)

**비교판 P2D D.2**  [WWAN 접점·전원과 리셋 검사](manufacturing/a3-p2d-cn10.md) · [D.2 기구 실측표](manufacturing/a3-p2d-clearance.csv) · [M1.2와 D.2 파형 도구](../review/x61-cn10-m1/X61-CN10-M1-ENGINEERING.zip)

## 기록할 정보

| 항목 | 현재 값 |
|---|---|
| 모델 | 일반 ThinkPad X61 — 2026-09-05 사용자 확인 |
| machine type 및 메인보드 FRU | 미확인 |
| BIOS | SATA2 unlock용 개조 버전 — 사용자 설명. 배포명·버전·패치 목록 미확인 |
| EC 버전 | 미확인 |
| OS, 커널, 32/64비트 | 64비트 Linux — 사용자 확인. 배포판/커널 버전 미확인 |
| 사용 슬롯: WLAN / WWAN | WLAN 카드 옆의 WWAN 추정 슬롯 — 사용자 설명, 실물/배선 미확인 |
| PCIe root port 및 기존 카드 ID | 미확인 |
| 기존 카드 제거 시 네트워크 대체 방법 | 미확인 |
| 슬롯 전류 한계, 상하 부품 높이 | 미확인 |

Lenovo의 해당 모델 유지보수 문서[S1]를 확보하고, AC 어댑터와 배터리를 분리한 상태에서 슬롯·나사·높이·주변 간섭을 기록합니다. Tablet 문서를 일반 X61 배선의 증거로 사용하지 않습니다.

## 현재 설계에 반영한 조건

대상은 일반 X61로 고정하고 WLAN 옆의 WWAN 추정 슬롯을 우선 시험 대상으로 삼습니다. WLAN 카드를 유지하는 구성을 목표로 하되, 물리적 위치만으로 소켓 정체나 PCIe 신호 연결을 확정하지 않습니다. 현재 Mini PCIe Gen1 x1 설계 목표는 유지합니다.

SATA2 unlock이라는 설명만으로 BIOS를 Middleton 등 특정 배포판으로 식별하거나 whitelist 제거를 확인한 것으로 처리하지 않습니다. SATA 설정에 대한 사용자 설명은 PCIe 링크 속도의 측정 근거도 아닙니다. BIOS 설정 화면의 버전·날짜 및 보관 중인 업데이트 파일의 배포명/설명으로 이력을 기록하고 실제 endpoint의 POST·열거 결과로 호환성을 판정합니다. SMBIOS 버전 문자열만으로 개조 내용 전체를 입증할 수는 없습니다.

G1 통과에는 목표 슬롯에서 **PCIe endpoint의 열거와 링크 확인**, 카드 장착 공간 및 전원 공급 검증이 필요합니다. WWAN 모뎀의 존재나 USB 장치 인식만으로 PCIe 연결 검증을 대체하지 않습니다. 현재 이 조건들은 미통과입니다.

## X61 메인보드 회로도로 확인한 WWAN 경로

Wistron **06216-1 / KS note-3, Rev -1** 공개 회로도의 23·42·73장을 대조했다. 42장의 WWAN용 **CN10**은 23장에서 ICH8-M PCIe Port 1로 연결된다. WLAN용 CN9는 별도 Port 2다. [CN10 회로도, 42장](https://www.informaticanapoli.it/download/SCHEMIELETTRICI/IBM-LENOVO/IBM_X61.pdf#page=42) · [ICH8-M 연결, 23장](https://www.informaticanapoli.it/download/SCHEMIELETTRICI/IBM-LENOVO/IBM_X61.pdf#page=23)

| CN10 핀 | 회로도상 기능 | 가속카드 J1 대조 |
| --- | --- | --- |
| 23/25 | 호스트 RX −/+ | FPGA TX에서 카드 C2/C1을 거쳐 출력 |
| 31/33 | 호스트 TX −/+ | 호스트의 C795/C800을 거친 신호. 카드 RX에서 커플링 커패시터를 중복 배치할 이유가 없다 |
| 11/13 | WWAN REFCLK −/+ | 카드 REFCLK 입력 |
| 7, 22 | 클록 요청, 플랫폼 리셋 | CLKREQ#, PERST# |
| 36/38 | ICH8-M USB Port 2 −/+ | Mini Card 접점의 USB와 카드 분리 상태에서 쓰는 프로그래밍용 USB-C는 별개 |
| 2/24/52 | VCC3WAN | 세 3.3 V 접점. 73장의 Q75 전원 스위치와 WWAN 장착 옵션을 확인 |

공개 X61 회로도에서 CN10.13/11은 U67의 SRC0+/−에 직접 연결된다. CN10.7은 R855를 거쳐 SRC4의 OE4#에 해당하는 CLKREQ_ROBSON 넷과 이어진다. TP114와 TP85·TP87을 함께 측정한다. 7번 LOW만으로 WWAN 클럭 동작을 판정하지 않는다. [U67 회로](https://www.informaticanapoli.it/download/SCHEMIELETTRICI/IBM-LENOVO/IBM_X61.pdf#page=18) · [A3 종단과 시험 절차](a3-pcie-signal-review.md)

[X61 06216-1의 42장](https://www.informaticanapoli.it/download/SCHEMIELETTRICI/IBM-LENOVO/IBM_X61.pdf#page=42)에서 CN10.22는 PLTRST_NEAR#다. [ICH8-M PCIe 경로](https://www.informaticanapoli.it/download/SCHEMIELETTRICI/IBM-LENOVO/IBM_X61.pdf#page=23)는 포트 1에서 23·25번으로 수신하고 C795·C800을 통해 31·33번으로 송신한다.

CN10과 Q75에는 WWAN 장착 여부에 따라 실장 여부가 달라지는 옵션이 표시돼 있다. 06216-1의 회로상 근거를 확보했으며 사용자 기기의 FRU와 옵션은 아직 미확인이다. 실물 검증은 해당 슬롯의 3.3 V와 PERST#/REFCLK 파형, 알려진 PCIe 카드의 POST·열거, 실제 부하에서 전압 강하 순으로 기록한다. [WWAN 전원 스위치, 73장](https://www.informaticanapoli.it/download/SCHEMIELETTRICI/IBM-LENOVO/IBM_X61.pdf#page=73)

CN10의 39·41번 3.3 V와 37·43번 GND는 42장 그림의 **Akita 옵션**으로 묶여 있다. A3는 39·41을 2·24·52와, 37·43을 GND와 연결한다. 삽입 전 M1.2의 독립 패드에서 네 접점 모두의 배선을 확인한다. [52핀 대조표](../review/x61-cn10-m1/Contacts.csv)

### 무부하 CN10 측정점

M1.2 수동 계측 카드는 A3에 앞서 전원 2/24/52, 1.5 V의 6/28/48과 Akita 옵션 37/39/41/43을 각각 확인한다. 7번 CLKREQ#와 22번 PERST#도 따로 노출한다. X61 메인보드의 **TP85(+)/TP87(−)**에서 WWAN REFCLK를 읽는다. **TP115는 PLTRST_FAR#**이므로 소켓 리셋은 M1 P22에서 읽는다. P37/P43은 GND, P39/P41은 같은 3.3 V 전원 또는 각각 미연결임을 확인하고 기준 PCIe Endpoint의 POST·열거를 이어서 확인한다. M1은 무부하 기판이며 공급 여유는 A3 실장 상태에서 기록한다. [M1 계측 절차·자료](manufacturing/x61-cn10-probe.md) · [메인보드 테스트포인트 78장](https://www.informaticanapoli.it/download/SCHEMIELETTRICI/IBM-LENOVO/IBM_X61.pdf#page=78)

### P2D D.2를 장착할 때

M1.2의 무부하 시험과 기준 카드의 PCIe 열거, B1.14-M 전원 시험 및 실장 간격을 먼저 확인한다. D.2는 U7.1과 U7.2 사이가 IO 전원이다. J1.22의 신호는 R5를 거쳐 U7.4에 도달하며 U7.5가 FPGA 리셋을 구동한다. R4.2는 GND다. M1.2 ZIP의 Checks/P2D-events.csv와 measure_p2d_cn10.py를 함께 사용한다. [공급 조건과 충전 중첩 비교](../review/index.html#p2d-cn10)

D.2의 U2.1과 U2.5는 모두 SELECTED_3V3에 연결된다. PERST#가 내려가도 슬롯 전원이 남을 수 있다. 절전 구간은 M1.2 ZIP의 `Checks/P2D-sleep.csv`와 [D3cold 판정 절차](manufacturing/a3-p2d-cn10.md#절전-중-전원-확인)를 사용한다.

## 이전 기판의 전원 기록

### 구형 R4.10 전용 · D.2에 적용 금지

[전원 및 리셋 판정](x61-slot-margin.md)과 [공급 조건 비교](../review/index.html#x61-slot-power)를 사용한다. J1 접점 전압과 U7.5−U7.3 전압을 함께 기록한다. PERST#는 J1.22와 U7.2, 출력 R4.2를 구분한다. R4.10 ZIP의 `Checks/X61-events.csv`에 카드 전원 및 호스트 1.5 V 유효 시각을 각각 기록한다. D3cold에서 3.3 V가 남는지 확인하고, 깨우기 비활성 시 1초 평균 5 mA를 넘으면 절전 승인을 보류한다.

### A3 NTC 초도판의 슬롯 전원

**A3 NTC 슬롯 전원**은 X61의 2·24·52번을 기준으로 계산했다. 상류 3.003 V, 접점당 50 mΩ에서 카드 445.2 mA, NT8.1 복귀 여유 +47.2 mV다. 접점당 100 mΩ과 상류 100 mΩ을 함께 적용하면 −7.4 mV다. B1.11은 JP1 3.3165 V, 각 55 mΩ에서 R7 약 410.7 mA다. 실측 전까지 초도 시험은 R7 0.50 A 이하로 제한한다. [A3 NTC 슬롯 입력과 저전압 복귀](a3-ntc-slot-input.md) · [조건별 전압과 전류](../review/index.html#ntc-slot)

### 60 Ω 초도판 3.3 V 공급 여유

아래는 TMP303C 비교판에만 적용하는 계산 기록이다.

견적 ZIP과 짝을 이루는 60 Ω KiCad를 다시 열었다. 17장 ERC, PCB DRC, 미연결, 회로도 대조는 각각 0건이며 새 XML과 동봉 XML의 425개 넷·핀과 부품 값·품번을 대조했다. 양전원 경로는 85°C 동박과 비아, 접점당 50 mΩ, U33 50 mΩ, U2 45 mΩ으로 계산했다. 접지 전압차·리플·기타 강하에 별도로 40 mV를 잡았다. CORE 300 mA·IO 100 mA·AUX 120 mA, 벅 효율 75%, 기타 입력 전력 150 mW를 적용했다. [초도판 KiCad](../review/a3-direct-monitor/A3-FB3-FB5-60R-REVIEW-ONLY.zip) · [KiCad·동박·계산 데이터](data/a3-60r-slot-input.json) · [계산 스크립트](../scripts/check_a3_60r_slot_input.py)

| 양전원 접점 조건 | 접점부터 U33까지 | 3.003 V에서 입력 전류 | 부하 상태 복귀 여유 | 여유가 0인 상류 전압 |
| --- | ---: | ---: | ---: | ---: |
| X61 주 전원 3접점, 각 50 mΩ | 32.7 mΩ | 443.4 mA | 44.4 mV | 2.960 V |
| X61 주 전원 3접점, 각 100 mΩ | 49.7 mΩ | 444.6 mA | 36.6 mV | 2.968 V |
| X61에서 2·24·52 중 하나 개방, 나머지 각 50 mΩ | 39.2–47.5 mΩ | 443.9–444.5 mA | 37.6–41.4 mV | 2.963–2.967 V |
| B1 5접점, 각 50 mΩ, 카드 입력 경로만 | 24.7 mΩ | 442.8 mA | 48.0 mV | 2.956 V |

3접점의 모델 전류는 2/24/52번에서 **118/147/179 mA**다. 접점 하나가 개방된 경우 나머지 접점 하나에 최대 약 **253 mA**가 걸린다. 개방과 100 mΩ 조건은 고장 민감도 비교다. X61의 노후 접점 허용 전류와 Q75의 공급 능력을 실측한다. 0.70 A는 카드 내부의 설계 할당이다. [Mini Card Rev 1.2 §3.4.3](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=55) · [X61 Q75 회로](https://www.informaticanapoli.it/download/SCHEMIELETTRICI/IBM-LENOVO/IBM_X61.pdf#page=73)

정적 모델에서 공급 여유를 먼저 소진하는 지점은 **NT8의 부하 상태 복귀 문턱 2.839 V**다. 이때 U33 슬롯 입력은 2.905 V, U2 입력은 2.875 V, U5 입력은 2.823 V다. 각 기준은 순서대로 약 2.740 V(우선 선택 분압기와 PR1 상한), 2.700 V(eFuse 권장 입력 하한), 2.638 V(AUX 벅 입력 하한 추정)다. [TPS386000 감시기](https://www.ti.com/lit/ds/symlink/tps386000.pdf#page=7) · [TPS2117 선택기](https://www.ti.com/lit/ds/symlink/tps2117.pdf#page=6) · [TPS25947 권장 조건](https://www.ti.com/lit/ds/symlink/tps25947.pdf#page=8) · [TPS62825A 듀티와 강하](https://www.ti.com/lit/ds/symlink/tps62825a.pdf)

50 mΩ 접점 세 개를 기준으로 공통 상류 저항이 50 mΩ 추가되면 필요한 공급 전압은 **2.982 V**다. 상류 전압 3.003 V에서 추가 공통 저항이 **95.7 mΩ**이면 계산상 복귀 여유를 모두 쓴다. 두 수치는 정적 한계다. 상류 전압은 추가 저항 앞에서 정의한다. C134는 접점 뒤에 있으므로 TP33·TP7·TP35와 함께 계측한다. [계측과 기동 판정](a3-b1-bring-up.md#x61-슬롯-전압-강하와-복귀)

## X61 WWAN 슬롯 사용자 실물 사례

- **Middleton BIOS와 Linux의 X61에서 PCIe Wi‑Fi가 동작했다.** 한 사용자는 WWAN 슬롯에 AX210 기반 Mini PCIe 카드를 꽂은 최종 구성과 Xubuntu의 `lspci` 출력, 실제 네트워크 사용을 공개했다. 동일 모델군에서 WWAN 슬롯의 PCIe가 실제로 사용된 사례이며, 이 프로젝트의 X61은 BIOS 배포명과 메인보드 FRU를 확인한 뒤 자체 열거를 기록한다. [AX210 장착·Linux 열거 기록](https://www.reddit.com/r/thinkpad/comments/zevxf6/)
- **다른 X61에서는 2230 NVMe도 동작했다.** 글쓴이는 Mini PCIe–M.2 어댑터와 SSD의 장착 사진을 공개했고 댓글에서 디스크 벤치마크와 사용 속도를 설명했다. 해당 조합에서 2230은 들어갔고 2242는 길다고 했으며 NVMe 부팅은 되지 않았다고 답했다. 물리적인 높이와 길이는 어댑터·부품 배치에 따라 달라지므로 A3는 자체 STEP과 실물로 대조한다. [NVMe 장착과 사용기](https://www.reddit.com/r/thinkpad/comments/1yadzmw/nvme_ssd_in_my_x61/)
- **WLAN을 유지한 채 WWAN에 두 번째 Wi‑Fi 카드를 넣은 사례도 있다.** 일반 X61에 Middleton BIOS와 Debian 13을 사용한 작성자는 WWAN에 AC8265를 추가하고 장시간 부하에서 시스템이 따뜻해졌다고 적었다. 댓글의 70°C는 오버클럭한 CPU 이야기로, WWAN 슬롯이나 가속카드의 측정 온도로 사용하지 않는다. [두 번째 AC8265 장착 기록](https://www.reddit.com/r/thinkpad/comments/1qllov4/my_upgraded_x61/)
- **WWAN 가속카드의 팜레스트 발열 후기가 있다.** X61 사용자는 H.264 가속카드 운전 중 손을 얹기 불편할 만큼 뜨거웠다고 보고했다. 카드 품번, 소비전력과 표면 온도 수치는 공개되지 않았다. Lenovo HMM §1150은 WWAN 장착형 X61/X61s의 보조 팬을 별도로 다룬다. 보조 팬 유무와 동작을 기록하고, 같은 조건에서 카드 장착 전후 팜레스트 온도를 함께 잰다. [H.264 가속카드 사용기](https://www.reddit.com/r/thinkpad/comments/1nkboz6/been_daily_driving_an_x61_for_six_months_now/) · [Lenovo HMM §1150](https://thinkpads.com/support/hmm/hmm_pdf/42x3550_04.pdf#page=89)

## Linux에서 수집

최종 A3와 B1의 전원·리셋 접점, 측정 순서 및 기준 DUT 사용법은 [초기 검증 절차](a3-b1-bring-up.md)에 정리했다. 60 Ω 초도판은 위의 [CN10 접점 계산](#60-ω-초도판-33-v-공급-여유)과 [전압 강하·복귀 계측 절차](a3-b1-bring-up.md#x61-슬롯-전압-강하와-복귀)를 함께 사용한다.

`bash scripts/collect-host-info.sh`를 X61에서 실행합니다. 결과는 `host-results/`에 저장되며 Git에서 제외됩니다. 커널 로그는 권한 때문에 일부 누락될 수 있습니다. 스크립트는 PCI 구성 쓰기나 BIOS 변경을 하지 않습니다.

기존 정상 WLAN 카드로 `lspci -nn`, `lspci -tv`, `lspci -vv`를 비교해 카드와 upstream port를 연결합니다. 기존 카드에서 x1/2.5GT/s가 보이면 해당 경로의 증거가 되지만 다른 슬롯 배선을 증명하지 않습니다.

## 새 endpoint 시험

1. 목표 슬롯의 기존 카드로 정상 부팅 기준선 기록.
2. 전원 차단 후 알려진 정상 PCIe endpoint/시험 fixture로 호환성 확인.
3. POST 오류, 특히 unauthorized network card 종류 오류 발생 여부를 기록. 실제 BIOS 제한은 미확인이며 FPGA도 통과한다고 가정하지 않음.
4. OS에서 링크 폭·속도, BAR 할당, MSI, reset 후 재열거를 확인.
5. PCIe 미배선/BIOS 차단이면 카드 PCB 제작 전에 호스트 또는 연결 경로를 재선정.

BIOS 패치 및 카드 ID 위장은 이 검증 절차에 포함하지 않습니다. 기존 BIOS는 변경하지 않았습니다.

## 전원/기구 측정

[D.2의 296개 실장품과 297곳 검사 공간](a3-x61-fit.md)을 먼저 확인한다. 초기 저상형 A3는 U2 등을 저상형 패키지로 조정했다. U2의 높이 1.00 mm와 Mini Card의 하면 한도 1.35 mm를 대조했다. 목표 WWAN 소켓의 몸체 깊이, 체결 높이, 하부 절연 시트·구조물과 삽입 궤적은 X61에서 직접 확인한다. Lenovo HMM은 X61의 M2 × 2.5 mm 웨이퍼헤드 나사 두 개를 명시한다. [초기 저상형 A3와 STEP](a3-u2-low-profile.md) · [Lenovo HMM](https://thinkpads.com/support/hmm/hmm_pdf/42x3550_04.pdf#page=83)

소켓 전류 한계는 유지보수 문서만으로 충분하지 않을 수 있습니다. 메인보드 회로/전원부 부품 근거 및 적절한 전류 측정 fixture로 확인합니다. 확인 전 임의 부하를 슬롯에 연결하지 않습니다. 입력 전압 droop, cold boot 돌입전류, 부하 과도전류, shutdown 시 역급전을 측정합니다.

기구는 카드 길이·폭·두께, 키 위치, 홀 중심, 잠금 구조, 상하 높이, 방열 공간을 실측합니다. 결과를 `docs/measurements/`에 정리하고 보드 외곽에 반영합니다.
