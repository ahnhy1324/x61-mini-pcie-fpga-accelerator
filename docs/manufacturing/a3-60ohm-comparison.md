# A3 60 Ω 비드 비교 조립본

공통 A3 8층 기판의 FB3·FB4·FB5에 **TDK MPZ1608Y600BTD25**를 실장한다. 이 구성을 첫 제작 견적의 기준으로 사용한다. 100 MHz 정격 임피던스 60 Ω, 상온 DCR 최대 30 mΩ, 본체 최대 높이 0.95 mm다. 패드는 0.60 × 0.80 mm, 패드 사이 간격은 0.80 mm다. 업체에는 가공 명세와 C1·C2 쿠폰이 포함된 초도 견적 ZIP의 Assembly 폴더를 사용한다. [초도 견적 ZIP](../../review/a3-60r-first-article-rfq.zip) · [TDK 제품 사양](https://product.tdk.com/en/search/emc/emc/beads/info?part_no=MPZ1608Y600BTD25) · [TDK 권장 랜드](https://product.tdk.com/system/files/dam/doc/product/emc/emc/beads/catalog/beads_automotive_power_mpz1608_en.pdf#page=6)

## 회로·제조 출력·기구

- 17장 회로도에서 Sheet 5의 FB3·FB4·FB5와 Sheet 3의 구성 스트랩 R17·R19를 반영했다. R17·R19는 Lattice의 500 Ω 미만 권장에 맞춰 470 Ω을 적용했다. 425개 넷 연결과 273개 실장 좌표를 기본판과 대조했다. ERC, DRC, 미연결, 회로도–PCB 불일치는 각각 0건이다. [기동 조건과 부품 사양](../power-startup-timing.md#60-ω-초도판의-fpga-구성과-호스트-시간)
- 현행 8층 PCB에서 거버 15층, PTH와 NPTH 2개 및 IPC-D-356을 다시 내보냈다. 독립 파서에서 거버의 형상·출력 순서·X2 연결 속성을 대조했다. 홀·슬롯 656곳과 Type VII 168곳은 같은 좌표를 사용한다. 기본판의 골드핑거, 적층 및 조립 가공 조건을 적용한다.
- FB3·FB4·FB5의 STEP에는 TDK 치수 상한 **1.80 × 0.95 × 0.95 mm**를 반영한 직육면체 외형을 사용했다. 조립 STEP 재읽기에서 라미네이트 하면 기준 돌출은 각각 **1.035 mm**이고, 1.35 mm 기구 한도까지 **0.315 mm**다. 실물에서는 X61 소켓 높이, 기판 휨과 실장 공차를 함께 대조한다. [기본 PCB 가공 명세](a3-tps3898-factory-rfq.md)

## C25 용량과 기본판 비교

Murata의 10 mVrms 전형 곡선에 0.80 × 0.95를 적용한 값은 1.155 V에서 현행 C25 **17.03 µF**(−55~85°C) 및 **19.25 µF**(−20~85°C)다. 이전 온도·AC 조건 조합에서는 16.18 µF가 사용됐다. 0603의 E01 계열도 조회한 두 DC 조건에서 같은 곡선이었다. 0805 47 µF E11의 −20~85°C 계산값은 24.32 µF지만 높이가 최대 1.45 mm라 하면 한도를 넘는다. 상면에 0402를 더하는 초기 시험에서 FT_TCK 도체와 교차했고, 대체 관통 비아의 후보 위치도 내층 JTAG·USB 전원과 충돌했다. 이 경로들은 비교 조립본에 포함하지 않았다. [Murata C25 DC 모델](https://ds.murata.com/simsurfing/mlcc.html?oripartnumbers=%5B%22GRM188R60J476ME15D%22%5D&partnumbers=%5B%22GRM188R60J476ME15%22%5D&rgear=suaykx&rgearinfo=com) · [Murata 0805 치수 목록](https://www.murata.com/-/media/webrenewal/tool/library/common-pdf/dynamic-model/component-list-d-mlcc-2608.ashx?cvid=20261106010000000000&la=ja-jp#page=39)

총 300 mA 및 TX 합계 60 mA 시차 부하 모델의 최저 감시·상한 여유는 비교본이 **+4.97 / +3.54 mV**다. 같은 동박의 120 Ω 구성은 **−4.22 / −4.98 mV**다. FB3의 2.2 MHz 감쇠는 60 Ω 사용 시 모델상 약 6.6 dB 줄어든다. 전류 한도·온도 조건에서 실제 C79/C81/C80/C161, TP37, U3 출력과 PCIe를 함께 시험한다. 비교본은 프로토타입 조립 및 계측용이다. [파형과 부품 조합](../a3-current-pdn.md#전류-제한을-유지한-시차-부하) · [초도 계측](../a3-b1-bring-up.md#11-v-부하-스텝-판정) · [제조사 곡선 판독값](../data/a3-c25-capacitance-screen.json)

기존 C25의 17.03 / 19.25 µF 유효 용량으로 다시 계산한 세 비드 비교본의 최저 감시 여유는 **+5.32 / +5.46 mV**, 상한 여유는 **+4.03 / +4.09 mV**다. 17.03 µF에서 FB4·FB5만 변경한 판의 상한 여유는 **−0.79 mV**다. 세 비드 시험판을 기본판 옆에 비교할 초도 조립안으로 사용하고, 실물에서 2.2 MHz 스위칭 리플·전압 극값과 링크를 확인한다. [용량별 비교와 한계](../a3-current-pdn.md#실제-c25-품번의-용량과-부하-여유) · [전체 코너 데이터](../data/a3-c25-load-margins.json)

공개 DigiKey 컷테이프 단가로 **5·10·20장에 필요한 15·30·60개는 약 $1.02, $1.79, $3.20**이다. 같은 PCB의 기판 가격과 조립비에는 기존 견적을 적용하고, 이 비교에 쓰는 부품 공급·교체 공임·배송·세금은 업체 견적에서 확인한다. [DigiKey 컷테이프](https://www.digikey.com/en/products/detail/tdk/MPZ1608Y600BTD25/5040325)

[KiCad·BOM/CPL·CAM·STEP ZIP](../../review/a3-direct-monitor/A3-FB3-FB5-60R-REVIEW-ONLY.zip) · [상세 회로도](../../review/a3-direct-monitor/A3-60R-schematic.pdf#page=5) · [하면 3D](../../review/a3-direct-monitor/A3-60R-bottom.png) · [검사 결과](../../review/a3-direct-monitor/a3-60r-fab-check.json)
