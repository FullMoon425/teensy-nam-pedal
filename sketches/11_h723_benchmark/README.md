# 11_h723_benchmark

**Nucleo-H723ZG**에서 NAM A2-Lite + 캐비닛 IR(4096샘플)이 실시간으로 도는지 측정해 MCU를 확정합니다([platform-plan.md 6장](../../docs/platform-plan.md)).
더미 가중치라 소리는 나지 않고, 배선도 필요 없습니다.

## 실행
```bash
make test     # PC에서 정확성 검사
make          # build/h723_bench.bin
```
1. Nucleo의 ST-LINK USB를 PC에 연결하면 USB 드라이브(`NOD_H723ZG` 비슷한 이름)가 나타남
2. `build/h723_bench.bin`을 그 드라이브에 복사
3. `sudo screen /dev/ttyACM0 115200` 을 열고(끝내기: Ctrl+A, K, Y) `r`을 누르면 다시 측정하고 표를 출력

초록 LED = 측정 끝, 빨간 LED(LD3) = 오류로 멈춤.
컴파일러와 CMSIS-DSP는 PlatformIO의 Teensy 패키지를 쓰므로 06을 한 번 빌드한 PC면 따로 설치할 것이 없습니다.

## 측정하는 것
| 항목 | 값 |
|---|---|
| 블록 | 128, 64, 48, 32 |
| A2-Lite 상태 위치 | AXI SRAM / DTCM. 블록 128은 147KB라 DTCM(128KB)에 안 들어가 AXI만 |
| IR | 없음 / 균일(06과 같은 방식) / 분산(뒷부분 계산을 여러 블록에 나눔, 블록 64·32) |

- **판정:** "캐시 비움 최대" ≤ 70%. 블록마다 데이터 캐시를 비운 나쁜 조건입니다.
- 오디오 입출력, UI, EQ 등은 빠져 있습니다.
- 520MHz로 돌리고 550MHz로 환산합니다. 550MHz는 칩 옵션 바이트를 바꿔야 해서 피했고, AXI가 항상 CPU의 절반 클럭이라 사이클 수는 같습니다.
- PSRAM 속도와 SAI 오디오는 부품이 필요해 이 스케치에서 재지 않습니다.

## 통과 기준
- CPU 측정이 520MHz 근처, 정확성 검사 모두 통과
- 블록 48 이하(3ms 목표)에서 "합격"이 하나 이상이면 H723 확정. 블록 128이나 64에서만 합격이면 지연 목표를 다시 정함
