# 플랫폼 부품 선정 (1차)

> 상태: 2026-12-03 1차 선정, 같은 날 LCSC 재고 확인, 2026-12-07 대체 부품 반영. 회로 근거는 [platform-hardware.md](platform-hardware.md)에 있습니다.
> **재고와 가격은 2026-12-03 브라우저로 LCSC 상품 페이지를 직접 열어 확인한 값입니다.** LCSC 자체 재고(바로 발송)와, 같은 페이지의 "다른 공급처(Other Suppliers)" 재고를 나눠 적었습니다. 다른 공급처는 LCSC 입고까지 며칠~수개월이 걸립니다.
> JLC 구분: **Basic** = 추가 수수료 없음, **Extended** = 부품 종류마다 조립 수수료 추가. 아래 부품은 Extended로 봅니다(TPS563208, TLV9162는 JLC 구분 확인 필요).

---

## 1. JLC가 조립하는 핵심 부품 (재고 확인 2026-12-03, 오피앰프·벅·릴레이는 12-07)

| 블록 | 부품 | LCSC 번호 | 패키지 | LCSC 재고 | 단가 1+ / 100+ | 다른 공급처 | 판정 |
|---|---|---|---|---|---|---|---|
| 코덱 | TI PCM3060PWR | C2651841 | TSSOP-28 | **690** | $4.72 / $3.41 | 5,348개 3~5일 ($3.55, 10+) 외 | ✅ 가능. 선주문 전에 미리 확보 |
| 오피앰프 ×4 | TI TLV9162IDR | C4368076 | SOIC-8 | 1,390 | $1.81 / 10+ $1.64, 500+ $1.34 | 6,000개 5~7일 | ✅ OPA2197(재고 48) 대체 |
| 벅 3.3V | TI TPS563208DDCR | C468250 | SOT-23-6 | 70,450 | 10+ $0.08 / $0.064 | 10만 개 이상 | ✅ TPS54308($14.74) 대체. 입력 17V까지라 과전압 차단 회로 필수 |
| 5V 아날로그 LDO | TI TPS7A4901DGNR | C16430 | HVSSOP-8 | 6,454 | $1.64 / $1.17 | 수만 개 | ✅ 문제없음 |
| (제외) PSRAM | AP Memory APS6404L-3SQR-SN | C5333729 | SOP-8 | 재고·가격 표시 없음 | — | — | ❌ 현재 구매 불가로 보임 |
| PSRAM 8MB | AP Memory APS6404L-3SQR-**ZR** | C3040877 | USON-8 | 1,081 | $4.91 / $3.36 | 20,637개 | ✅ JLC 조립이라 패키지 문제 없음 |
| 패드 스위치 (후보) | Vishay DG411DY-T1-E3 | C17218 | SOIC-16 | 13,843 | $1.96 / $1.29 | — | ✅ 재고 충분. 9V 동작 확인 필요(3장) |
| 패드 스위치 (대안) | TI TMUX7211PWR | C3657378 | TSSOP-16 | 520 | $4.48 / $2.86 | 2,000개, 22,000개 | ✅ 재고가 늘고 가격도 내려감(검색 때 16개, $6.4) |
| 릴레이 ×3 | Hongfa HFD4/3-SR (3V 코일) | C90259 | SMD 10×6.5mm | 2,279 | $2.02 / 10+ $1.64, 500+ $1.10 | — | ✅ TQ2-9V(재고 18) 대체. JLC Economic 조립 불가 → 직접 납땜(2026-12-12). 9V 코일은 다른 제품도 10개 안팎. 예비: HFD4/5-SR (C64399, 5,071개) |

**세트당 핵심 부품 비용 (100세트 기준 추정):** PCM3060 $3.41 + TLV9162 ×4 약 $5.8 + TPS7A4901 $1.17 + PSRAM $3.36 + DG411 $1.29 + HFD4/3 ×3 약 $3.9 + TPS563208 $0.06 ≈ **약 $19 (약 2.6만원)**. TLV9162와 릴레이는 100개 이상 단가를 보수적으로 잡은 추정입니다. MCU, 수동 부품, PCB, JLC 조립비는 별도입니다.

---

## 2. 회로 수정 사항 (부품 선정 중 발견)

| 처음 설계 | 문제 | 수정 |
|---|---|---|
| 입력 오피앰프 OPA1642(JFET) | 입력 범위 위쪽 한계가 (V+) − 3.5V. 9V 전원 유니티 버퍼에서 스윙이 약 ±1V뿐 | OPA2197을 거쳐 **TLV9162**로 변경 (재고) |
| Vref 4.5V | TLV9162는 입력이 약 (V+) − 2V를 넘으면 교차 왜곡 가능 (레일 약 8.65V → 약 6.65V) | **Vref 약 3.3V** (6Vpp 신호가 0.3~6.3V 안에 들어옴) |
| TVS + 퓨즈 | 벅(17V)과 오피앰프(16V)가 18V 어댑터를 못 견딤 | **약 14V 과전압 차단 회로** 추가 ([platform-hardware.md](platform-hardware.md) 2-1절) |
| 9V 코일 릴레이 | LCSC에 9V 코일 재고가 거의 없음 | **3V 코일을 3.3V 레일에서 구동** |
| 패드 스위치 TMUX6136 | 단전원 최소 10V(9V에서 동작 범위 밖), 로직 최소 2V | **TMUX7211**로 변경 |
| 잭 감지: 스위칭 잭 감지 접점 | 감지 접점이 오디오 신호와 붙어 있음 | **TRS 잭의 RING 접지로 감지**(TS 플러그가 RING을 GND로 묶음). 잭 4개를 같은 TRS 부품으로 통일 |

---

## 3. 결정이 필요한 부품: 입력 패드 스위치

처음 검색 때는 TMUX7211의 LCSC 재고가 16개, 가격이 약 $6.4였습니다. **2026-12-03 직접 확인 결과 재고 520개, 100개 기준 $2.86**으로 바뀌었습니다. DG411($1.29)과의 차이는 세트당 약 $1.6(약 2,200원)으로 줄었습니다.

| 방안 | 세트당 비용 | 장점 | 단점 |
|---|---|---|---|
| A. TMUX7211 유지 | 약 $2.9 | 온저항 2.4Ω으로 왜곡 없음, 칩 1개로 두 채널 | DG411보다 약 $1.6 비쌈 |
| B. 더 싼 9V 동작 아날로그 스위치 탐색 | 확인 필요 | 비용 절감 | 후보를 다시 찾아야 함 (ADG1211 등) |
| C. 패드 1채널만 (J1만 전환, J2는 고정 −6dB) | 같은 칩이 필요하므로 비용 같음 | — | 비용이 줄지 않음. 의미 적음 |
| D. 소형 신호 릴레이로 패드 전환 | 릴레이 1개 (2극으로 두 채널) | 9V 코일, 왜곡 없음, 이미 쓰는 부품 | 부피, 전환 시 딸깍 소리, 두 채널이 같이 바뀜 |

**결정 (2026-12-03):** J1·J2는 **따로** 전환합니다(2채널 필요). 부품은 **B로 더 싼 후보를 검증하고, 안 되면 A(TMUX7211)**로 갑니다. D는 J1·J2가 같이 바뀌므로 제외합니다(따로 하려면 릴레이 2개).

**B 후보: Vishay DG411DY** (LCSC C17218, SOIC-16, 4채널 SPST)
- LCSC 표기 전원 범위 5~44V, 단전원 동작 가능, 로직 TTL 호환(VIH 2.4V)이라 3.3V GPIO로 구동할 수 있습니다.
- 확인할 것:
  1. ~~가격과 재고~~: 확인 완료 (13,843개, 100+ $1.29)
  2. **9V에서 온저항과 평탄도**: 데이터시트는 12V 단전원 기준. 10kΩ 분압의 한쪽에 들어가므로 수십 Ω 수준이면 문제없지만, 신호에 따른 변화가 왜곡이 될 수 있어 측정 필요
  3. **로직 전원(VL) 핀**: 5V 아날로그 레일에 연결할지, 3.3V에서 동작하는지 데이터시트로 확인
  4. 제조사별 차이: Maxim(현 ADI) 판은 단전원 최소 10V, ADI DG411F는 9V부터라 **Vishay 판의 9V 동작을 데이터시트로 확인**
- 참고: ADG1211은 LCSC 품절이고 로직 기준이 맞지 않아 제외했습니다.

---

## 4. 일반 부품 (JLC Basic에서 고를 것)

LCSC 번호는 [tools/fab.py](../hardware/schematics/platform/tools/fab.py)의 표에 있습니다(2026-12-08 값·전압·패키지 확인, 재고는 주문 때 확인).

| 용도 | 종류 | 비고 |
|---|---|---|
| 역극성 보호, 과전압 차단 | AO3401A ×2 (LCSC C15127) | + BZT52C10 ×2, BZT52C13, MMBT5401. 회로는 platform-hardware.md 2-1절 |
| USB 전원 선택 | AO3401A ×1 추가, SS14, 1N5819WS | platform-hardware.md 2-5절 |
| 코덱 3.3V | XC6206P332MR급 소형 LDO | PCM3060 VDD 전용, +5VA에서 공급 |
| 서지, 단락 | SMAJ18CA + PTC 0.5A (30V 이상) | |
| 릴레이 구동 | AO3400A ×2 + 1N4148W ×2 (K1과 K3은 같이 구동) | 2N7002는 3.3V 게이트 구동에 부적합 |
| 익스프레션 보호 | 쇼트키 듀얼 BAT54S | 7장 |
| USB ESD | USB 2.0 데이터선용 ESD 다이오드 어레이 (USBLC6-2급). 주문: UMW USBLC6-2SC6 C2687116 (ST C7519 재고 부족) | USB-C |
| 저항·캐패시터 | 0603/0805 | 오디오 경로 캐패시터는 C0G(NP0) 또는 필름, 결합용 대용량은 전해 또는 X7R 고내압 |
| 크리스털 | 24.576MHz | MCU HSE 겸 오디오 클럭 |
| 인덕터 | 3.3µH, 포화 전류 4A 이상, 차폐형 | TPS563208용 |

---

## 5. 사용자가 납땜하는 부품 (키트에 동봉, LCSC 외 구매처도 검토)

| 부품 | 수량 | 요구 사항 | 비고 |
|---|---|---|---|
| 1/4" TRS 잭 | 4 | PCB 실장, 케이스 벽 너트 고정, TRS, **TIP 스위칭 접점 있음**(J1·J2는 빈 잭을 GND로) | 감지 방식(8장) 때문에 TRS로 통일. **Neutrik NMJ6HCD2 (확정, 2026-12-07)**, 너트 포함, LCSC C368502(재고·가격 확인 필요) |
| DC 잭 | 1 | 2.1mm, 패널 고정, 절연형(플라스틱 나사) | 전선 + JST XH 3핀 (확정). 센터 마이너스로 배선 |
| (JLC 조립) USB-C 리셉터클 | 1 | USB 2.0, SMD형 | 손납땜이 어려워 JLC 조립으로 이동 |
| EC11 인코더 | 4 | 누름 스위치 포함, 디텐트 20 안팎, 샤프트 길이는 케이스·노브에 맞춤 | 4개 같은 부품 |
| 풋스위치 | 2 | 모멘터리 소프트터치 SPST, 12mm 페달용 | 케이스에 고정, 전선 + JST XH 2핀 (확정) |
| LED | 2 | 3mm + 베젤 | |
| 노브 | 4 | 인코더 샤프트(D형 또는 널링)에 맞춤 | |
| OLED | 1 | Waveshare 2.23" 128x32 SPI 모듈 | HAT 옆 7핀 헤더를 짧은 전선 7개로 J9에 연결 (platform-hardware.md 11-1절) |
| (JLC 조립) microSD 소켓 | 1 | 푸시-푸시 SMD | 손납땜이 어려워 JLC 조립으로 이동 |
| 케이스 | 1 | PCB 배치 후 결정 | |

---

## 6. 다음 할 일

1. ~~HFD4 데이터시트에서 미세 신호 최소 부하 확인~~: 10mV 10µA (2024 Rev 1.00)
2. 패드 스위치: DG411로 진행. 데이터시트상 단전원 5~44V 동작 확인, 9V 온저항과 왜곡은 시제품에서 측정 (3장)
3. DC 잭, EC11, 풋스위치 구체 부품 선정 (케이스 크기와 함께)
4. PCM3060 데이터시트 최신판으로 권장 회로·후단 필터 값 확인
5. 선정 부품으로 KiCad 심볼·풋프린트 준비 (JLC 부품 번호 연결)

## 출처
- [TI PCM3060 데이터시트](https://www.ti.com/lit/gpn/PCM3060), [LCSC C2651841](https://www.lcsc.com/product-detail/C2651841.html)
- [TI OPA2197](https://www.ti.com/product/OPA2197), [LCSC C139363](https://www.lcsc.com/product-detail/C139363.html)
- [TI TPS54308](https://www.ti.com/product/TPS54308), [LCSC C168839](https://www.lcsc.com/product-detail/C168839.html)
- [LCSC TPS7A4901DGNR C16430](https://www.lcsc.com/product-detail/C16430.html)
- [LCSC APS6404L-3SQR-SN C5333729](https://www.lcsc.com/product-detail/C5333729.html), [LCSC APS6404L-3SQR-ZR C3040877](https://www.lcsc.com/product-detail/C3040877.html)
- [TI TMUX7211 데이터시트](https://ti.com/lit/pdf/scds416), [LCSC C3657378](https://lcsc.com/product-detail/Analog-Switches-Multiplexers_Texas-Instruments-TMUX7211PWR_C3657378.html)
- [TI TMUX6136 데이터시트](https://www.ti.com/lit/gpn/tmux6136)
- [LCSC DG411DY C17218](https://www.lcsc.com/product-detail/C17218.html), [Vishay DG411 데이터시트](https://www.mouser.com/datasheet/2/427/VISH_S_A0003397361_1-2568961.pdf), [ADI DG411F 데이터시트](https://www.analog.com/media/en/technical-documentation/data-sheets/DG411F-DG413F.pdf)
- [LCSC TQ2-9V 데이터시트 C3001849](https://lcsc.com/datasheet/lcsc_datasheet_2204291600_PANASONIC-TQ2-9V_C3001849.pdf)
- [TI TLV9162](https://www.ti.com/product/TLV9162), [TI TPS563208 데이터시트](https://www.ti.com/lit/gpn/TPS563208), [LCSC HFD4/3-SR C90259](https://www.lcsc.com/product-detail/C90259.html)
