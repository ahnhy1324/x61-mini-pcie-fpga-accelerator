# 하드웨어 작업 상태

ThinkPad X61용 A3 가속카드와 Raspberry Pi 5 기반 PCIe 시험 벤치의 설계·가공·실물 검증 상태다.

## 설계와 제조 자료

| 대상 | 현행 설계와 산출물 |
| --- | --- |
| A3 60 Ω 비교판 | 저상형 8층 PCB, 17장 회로도, USB-C 외부 시험용 FT232HQ JTAG, PWR/PG/DONE LED, 전원 감시 회로를 포함한다. ERC·DRC·미연결·회로도 대조는 각각 0건이다. Gerber/Drill, BOM/CPL, STEP, 접점·비아 가공 도면을 견적 ZIP에 묶었다. [이전 SPI판 판정표](a3-review-findings.md#이전-tmp303c-spi판의-p0p2-판정) · [비교판 ZIP](../review/a3-60r-first-article-rfq.zip) |
| A3 U46 검토판 | U42 센서 전원과 별도 감지 경로의 단선 및 전압 창 감시를 추가했다. 비교용 회로도, 배선, 제조 출력과 시험 절차가 있다. [U46 설계와 검증](a3-thermal-rail-trial.md#센서-18-v-단선-및-과전압-감시) |
| B1.9 현행 | 4층 PCB, 9장 회로도, Mini PCIe와 물리 x16·전기 x1 CEM, 외부 전원 감시 JG1, 션트와 AUX 선택을 포함한다. ERC·DRC·미연결·회로도 대조는 각각 0건이다. [B1.9 회로·제조·계측](manufacturing/b1-source-power-good.md) · [제조 검토 ZIP](../review/b1-source-power-good/B1.9-CEM-ENGINEERING.zip) |
| 측정 지그와 기구 | P1은 CEM 접점에서 레일과 제어 신호를 읽는다. X61 M1은 WWAN 슬롯 접점 계측용이다. A3 L1은 부하 스텝을 인가한다. 벤치 베이스, Pi 고정 및 카드 브래킷의 모델과 도면이 있다. [통합 검토 화면](../review/index.html) · [벤치 기구](bench-mechanical-design.md) |

## 초도 승인에 필요한 증빙

- [ ] A3 제조사 CAM 승인. 8층 압착 단면, 외층 임피던스, 0.15 mm 비아의 Type VII 공정, 하드골드와 키 홈·단부 모따기 공차를 견적 및 초도 검사서와 대조한다. [A3 제조·조립 견적](manufacturing/a3-tps3898-rfq.md)
- [ ] X61 장착. 대상은 사용자가 설명한 WLAN 옆 WWAN 추정 슬롯과 SATA2 unlock BIOS다. 실제 섀시의 소켓 위치, PCIe 지원, 전원, 삽입 여유와 부팅·열거 결과가 필요하다. [호스트 검증](host-validation.md) · [X61 기구 검토](a3-x61-fit.md)
- [ ] A3 전기·열 시험. 부하 스텝에서 CORE·TX 전압 여유, USB에서 광고 전류 및 기동, 덮개를 닫은 X61에서 U42 온도와 FPGA 온도 추정, REFCLK 및 PERST#를 기록한다. [초도 레일 검증](manufacturing/a3-rail-first-article.md) · [센서 차단 기준](thermal-environment-design.md) · [공통 초도 절차](a3-b1-bring-up.md)
- [ ] B1.9 실물 시험. 두 소켓에서 순차적으로 Pi 5 64비트 Linux Gen1 x1 링크, 삽입·체결, JG1 선행 경보, 12 V 완만 하강 및 Pi 5 V 상실 시 PERST#를 확인한다. [B1.9 초도 시험](manufacturing/b1-source-power-good.md#입력-계산과-실측)

초도 파일은 견적 및 시험 제작 검토 단계다. FPGA 소프트웨어는 현행 하드웨어 작업 범위에서 제외한다. 초기 A2/B0.1 설계 수치는 [과거 회로도](schematics/history/)와 [설계 이력](a2-pcb-design.md)에서 확인할 수 있다.
