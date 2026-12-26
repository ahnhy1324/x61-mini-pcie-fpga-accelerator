# B1.11 소켓별 전원 실장

B1.11의 한 PCB를 네 가지로 실장할 수 있다. A3 가속카드를 3.3 V만으로 시험하면서 다른 날 3.3 Vaux가 필요한 일반 PCIe 카드도 시험하려면 `MINI-3V3-CEM-AUX` 조합을 사용한다. Raspberry Pi 5의 FFC는 전원을 모두 끈 상태에서 **JH1 또는 JH2 중 한 곳**에만 연결한다. JC1은 물리 x16, 전기 x1 소켓이다. [Pi 5 FFC 사양](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf) · [B1.11 기본형 KiCad·제조](../../review/b1-cem-release-timer/B1.11-CEM-RELEASE-ENGINEERING.zip)

| 조립 | 실장 | 미실장 | 연결할 DUT 전원 |
| --- | --- | --- | --- |
| 기본형 | R30, R35, R46 | R32, R33, R47 | Mini JP1.2 3.3 V와 JP1.3 1.5 V. CEM JP2.2 3.3 V와 JP2.3 12 V. |
| `MINI-3V3` | R32 10 kΩ, R35, R46 | R30, R33, R47 | Mini의 JP1.3은 비워 둔다. CEM 전원은 기본형과 같다. |
| `CEM-AUX` | R30, R33 47.5 kΩ, R47 1 kΩ | R32, R35, R46 | Mini 전원은 기본형과 같다. CEM 주전원과 JP2.4 3.3 Vaux를 연결한다. |
| `MINI-3V3-CEM-AUX` | R32 10 kΩ, R33 47.5 kΩ, R47 1 kΩ | R30, R35, R46 | Mini는 JP1.2만, CEM은 JP2.2/.3/.4를 사용한다. |

모든 조립에서 JP1.1과 JP2.1은 GND다. CEM 사용 시 JG1의 공급원 정상 신호는 사용하는 레일의 상태를 반영해야 한다. 특히 AUX 조립에서는 주전원을 유지하고 AUX만 제한·차단한 상태에서도 실제 JC1.A11의 리셋 동작을 확인한다. [B1.11 리셋 시간 및 초도 시험](b1-cem-release-timer.md) · [A3와 벤치 전원 연결](../a3-b1-bring-up.md#1-전원-연결과-기준-dut-확인)

## 제조 파일 선택

네 조합의 기본 C12는 모두 1.5 nF다. 통합 조립에서 Mini 전원 감시기의 지연을 길게 비교할 때만 지그 C12를 10 nF로 교체한다. R30·R35·R46은 계속 미실장이다. 이 시험에는 같은 동박과 통합 조립 스텐실을 사용한다. [교체 위치와 리셋 측정](b1-11-mini-startup.md)

ZIP에서 한 조립 폴더를 선택하고 같은 폴더의 `Assembly/BOM.csv`·CPL과 상면 스텐실 `CAM/pcie_interface_bench-F_Paste.gbr`를 함께 사용한다. 구매 BOM은 CPL의 127개 실장 위치에 해당하며 전체 심볼과 DNP는 `Verification/BOM-all.csv`에 있다. 동박 4층, 외곽, 마스크, 실크, 하면 스텐실과 두 드릴은 기본형과 동일한 형상이다. IPC-D-356도 공용이다. 옵션 저항 R32·R33·R47은 모두 상면이다. 작업표에 조립명을 기록해 기본형과 구별한다. [옵션 KiCad·CAM·BOM/CPL·STEP ZIP](../../review/b1-cem-release-timer/B1.11-POPULATION-OPTIONS.zip) · [핀 및 출력 검사 데이터](../data/b1-11-populations.json)

각 조합의 KiCad 10장 ERC·DRC·미연결·회로도 대조는 각각 0건이다. 넷 194개와 실장 위치 127개를 대조했다. 독립 Gerber 검사에서 `MINI-3V3`, `CEM-AUX`, 통합 조합은 상면 페이스트 개구 각각 2개, 4개, 6개씩을 교체했다. 3D STEP의 부품 참조와 좌표는 CPL 및 새 상면 개구와 대조했다.

Mini 3.3 V 조립에서는 1.5 V 공급을 연결하지 말고 TP11 전압과 JM1.22의 리셋을 확인한다. CEM AUX 조립에서는 AUX의 전압을 TP17과 실제 JC1.B10에서 확인한다. 두 경우 모두 기준 x1 카드로 첫 열거와 전원 복귀 시 열거를 기록한다. A3의 열 및 전원 보호도 실제 초도품에서 계측한다. [중간 계측점·PCIe 시험 절차](../a3-b1-bring-up.md) · [B1.11 통합 조립과 체결 치수](../bench-mechanical-design.md#b111-통합-실장-전체-조립)
