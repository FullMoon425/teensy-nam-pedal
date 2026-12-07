// 11_h723_benchmark: Nucleo-H723ZG에서 A2-Lite + 캐비닛 IR의 블록당 사이클 측정. 라이브러리 없는 베어메탈.
//
// 520MHz로 돌리고 550MHz 값으로 환산합니다. 550MHz는 칩 옵션 바이트(CPUFREQ_BOOST)를 바꿔야 해서 피했습니다.
// 코드는 ITCM, 데이터는 DTCM/AXI이고 AXI 클럭은 항상 CPU의 절반이라 사이클 수는 같습니다.
#include <cstdint>
#include <initializer_list>
#include "checks.h"

#define R(a) (*(volatile uint32_t*)(a))
constexpr uint32_t RCC = 0x58024400, PWR = 0x58024800, GPIOB = 0x58020400, GPIOD = 0x58020C00, USART3 = 0x40004800;
#define CYCCNT R(0xE0001004)

extern "C" uint32_t _estack, _siitcm, _sitcm, _eitcm, _sidata, _sdata, _edata;
extern "C" void (*__init_array_start[])();
extern "C" void (*__init_array_end[])();
extern "C" int main();
extern "C" void __cxa_pure_virtual() { while (1) {} }
void operator delete(void*) noexcept {}
void operator delete(void*, unsigned) noexcept {}

constexpr int IR_LEN = 4096, DTCM_POOL = 28400;  // 블록 64용 (113.6KB)
__attribute__((section(".dtcm_pool"), aligned(8))) static float poolDtcm[DTCM_POOL];
__attribute__((section(".axi"), aligned(32))) static float poolAxi[38000];
__attribute__((section(".axi"), aligned(32))) static float irMem[23000];
__attribute__((section(".axi"), aligned(32))) static float irH[IR_LEN], xs[3072];
__attribute__((section(".axi"), aligned(32))) char a2Mem[A2_MEM];
static float* const ys = poolDtcm;          // 정확성 검사 때만 씀 (그때 poolDtcm은 비어 있음)
static float* const ref = poolDtcm + 3072;

// ---------------------------------------------------------------- 시작 코드 (플래시에서 실행)
#define BOOT __attribute__((section(".boot"), noinline, optimize("O1", "no-tree-loop-distribute-patterns")))
extern "C" BOOT __attribute__((noreturn)) void Reset_Handler() {
  R(0xE000ED88) |= 0xF << 20;  // FPU
  __asm volatile("dsb\nisb");
  // RAM은 ECC가 있어 64비트 단위로 먼저 채움. 스택이 있는 DTCM 맨 위 1KB는 건드리지 않음
  for (volatile uint64_t* p = (uint64_t*)0x24000000; p < (uint64_t*)0x24050000; p++) *p = 0;
  for (volatile uint64_t* p = (uint64_t*)0x20000000; p < (uint64_t*)0x2001FC00; p++) *p = 0;
  for (volatile uint64_t* p = (uint64_t*)0x8; p < (uint64_t*)0x10000; p++) *p = 0;
  volatile uint32_t* s = &_siitcm;
  for (volatile uint32_t* d = &_sitcm; d < &_eitcm;) *d++ = *s++;
  s = &_sidata;
  for (volatile uint32_t* d = &_sdata; d < &_edata;) *d++ = *s++;
  __asm volatile("dsb\nisb");
  for (auto f = __init_array_start; f < __init_array_end; f++) (*f)();
  main();
  while (1) {}
}
extern "C" BOOT void Fault_Handler() {  // 빨간 LED (LD3, PB14) 켜고 멈춤
  R(RCC + 0xE0) |= 2; (void)R(RCC + 0xE0);
  R(GPIOB) = (R(GPIOB) & ~(3u << 28)) | (1u << 28);
  R(GPIOB + 0x18) = 1u << 14;
  while (1) {}
}
typedef void (*Vec)();
__attribute__((section(".vectors"), used)) static const Vec vectors[16] = {
  (Vec)&_estack, Reset_Handler, Fault_Handler, Fault_Handler, Fault_Handler, Fault_Handler, Fault_Handler};

// ---------------------------------------------------------------- 클럭, 캐시, 시리얼
static bool hseOk;
static void clockInit() {
  R(PWR + 0x0C) = (R(PWR + 0x0C) & ~7u) | 2;         // LDO 전원
  while (!(R(PWR + 4) & (1 << 13))) {}
  R(PWR + 0x18) |= 3u << 14;                          // VOS1
  while (!(R(PWR + 0x18) & (1 << 13))) {}
  R(PWR + 0x18) &= ~(3u << 14);                       // VOS0
  while (!(R(PWR + 0x18) & (1 << 13))) {}
  R(0x52002000) = 0x37; (void)R(0x52002000);          // 플래시 대기 7 (코드는 ITCM이라 측정과 무관)
  R(RCC) |= 1 << 18; R(RCC) |= 1 << 16;               // HSE 바이패스: ST-LINK가 주는 8MHz
  for (int i = 0; i < 2000000 && !(R(RCC) & (1 << 17)); i++) {}
  hseOk = R(RCC) & (1 << 17);
  R(RCC + 0x28) = hseOk ? (2 | 4 << 4) : (0 | 32 << 4);   // 8/4 또는 HSI 64/32 = 2MHz
  R(RCC + 0x2C) = 1 << 2 | 1 << 16;                       // 입력 2~4MHz, 넓은 VCO, P 출력
  R(RCC + 0x30) = (260 - 1) | 0 << 9 | 1 << 16 | 1 << 24; // x260 = 520MHz, P = 1
  R(RCC) |= 1 << 24;
  while (!(R(RCC) & (1 << 25))) {}
  R(RCC + 0x18) = 8 | 4 << 4;                             // AXI = CPU/2, APB3 /2
  R(RCC + 0x1C) = 4 << 4 | 4 << 8;
  R(RCC + 0x20) = 4 << 4;
  (void)R(RCC + 0x20);
  R(RCC + 0x10) = (R(RCC + 0x10) & ~7u) | 3;
  while (((R(RCC + 0x10) >> 3) & 7) != 3) {}
}
static uint32_t dcSets, dcWays;
static void flushD() {  // D캐시 비우기 (clean + invalidate)
  __asm volatile("dsb");
  for (uint32_t s = 0; s <= dcSets; s++) for (uint32_t w = 0; w <= dcWays; w++) R(0xE000EF74) = s << 5 | w << 30;
  __asm volatile("dsb\nisb");
}
static void cacheInit() {
  R(0xE000ED84) = 0;
  __asm volatile("dsb");
  const uint32_t c = R(0xE000ED80);
  dcSets = (c >> 13) & 0x7FFF; dcWays = (c >> 3) & 0x3FF;
  for (uint32_t s = 0; s <= dcSets; s++) for (uint32_t w = 0; w <= dcWays; w++) R(0xE000EF60) = s << 5 | w << 30;
  R(0xE000EF50) = 0;
  __asm volatile("dsb\nisb");
  R(0xE000ED14) |= 1 << 16 | 1 << 17;
  __asm volatile("dsb\nisb");
  R(0xE000EDFC) |= 1 << 24; R(0xE0001FB0) = 0xC5ACCE55; CYCCNT = 0; R(0xE0001000) |= 1;  // 사이클 카운터
  uint32_t f; __asm volatile("vmrs %0, fpscr" : "=r"(f)); f |= 1 << 24;                   // 비정규수 0 처리
  __asm volatile("vmsr fpscr, %0" : : "r"(f)); R(0xE000EF3C) |= 1 << 24;
}
static void uartInit() {  // USART3 PD8/PD9 = ST-LINK 가상 COM, 115200
  R(RCC + 0xE0) |= 1 << 3; R(RCC + 0xE8) |= 1 << 18; (void)R(RCC + 0xE8);
  R(RCC + 0x54) = (R(RCC + 0x54) & ~7u) | 3;  // HSI 64MHz
  R(GPIOD) = (R(GPIOD) & ~(0xFu << 16)) | (0xAu << 16);
  R(GPIOD + 0x24) = (R(GPIOD + 0x24) & ~0xFFu) | 0x77;
  R(USART3 + 0x0C) = 556;
  R(USART3) = 0xD;
}
static void put(char c) { while (!(R(USART3 + 0x1C) & (1 << 7))) {} R(USART3 + 0x28) = (uint8_t)c; }
static void ps(const char* s) { while (*s) { if (*s == '\n') put('\r'); put(*s++); } }
static void pu(uint32_t v, int w = 0) {
  char b[12]; int n = 0;
  do { b[n++] = '0' + v % 10; v /= 10; } while (v);
  while (w-- > n) put(' ');
  while (n) put(b[--n]);
}
static void p1(float v, int w = 3) { const uint32_t t = (uint32_t)(v * 10 + 0.5f); pu(t / 10, w); put('.'); put('0' + t % 10); }
static uint32_t cpuMhz() {  // HSI 기준 시리얼 전송 시간으로 실제 CPU 클럭 확인 (오차 약 2%)
  while (!(R(USART3 + 0x1C) & (1 << 6))) {}
  const uint32_t t = CYCCNT;
  for (int i = 0; i < 100; i++) put(' ');
  while (!(R(USART3 + 0x1C) & (1 << 6))) {}
  return (uint32_t)((CYCCNT - t) / (100 * 10 * 556 / 64.0f) + 0.5f);
}

// ---------------------------------------------------------------- 측정
struct Stat { uint32_t max; float avg; };
static bool allOk = true;
template <class F> static Stat measure(int B, bool cold, F f) {
  uint32_t mx = 0; uint64_t sum = 0; int cnt = 0;
  float out[128];
  for (int pass = 0; pass < 12; pass++)
    for (int i = 0; i + B <= 3072; i += B) {
      if (cold) flushD();
      const uint32_t t = CYCCNT;
      f(xs + i, out);
      const uint32_t d = CYCCNT - t;
      if (pass < 2) continue;  // 예열
      if (d > mx) mx = d;
      sum += d; cnt++;
    }
  return {mx, (float)sum / cnt};
}
static float pct(float cyc, int B) { return cyc * 48000.0f / (550e6f * B) * 100.0f; }

template <int B, class Ir> static void bench(const A2Api& a, bool dtcm, Ir* c, const char* irName) {
  float* mem = dtcm ? poolDtcm : poolAxi;
  ps("| "); pu(B, 3); ps(dtcm ? " | DTCM | " : " | AXI  | "); ps(irName); ps(" | ");
  if (!a.build(mem, dtcm ? DTCM_POOL : 38000)) { ps("메모리 부족 |\n"); allOk = false; return; }
  if (c) c->init(irMem, irH, IR_LEN);
  auto f = [&](const float* in, float* out) {
    if (c) { float t[B]; a.process(in, t); c->process(t, out); } else a.process(in, out);
  };
  const Stat w = measure(B, false, f), k = measure(B, true, f);
  p1(pct(w.avg, B)); ps(" | "); p1(pct(w.max, B)); ps(" | "); p1(pct(k.max, B)); ps(" | ");
  pu(w.max, 7); ps(pct(k.max, B) <= 70.0f ? " | 합격 |\n" : " | 초과 |\n");
}
#define AXI __attribute__((section(".axi"), aligned(32))) static
AXI ir::UniformIr<128, 256> u128; AXI ir::UniformIr<64, 128> u64_; AXI ir::UniformIr<48, 128> u48; AXI ir::UniformIr<32, 64> u32_;
AXI ir::HybridIr<64> h64; AXI ir::HybridIr<32> h32;

static void check(const char* s, float e, float lim) {
  const bool ok = e < lim; allOk &= ok;
  ps("  "); ps(s); ps(ok ? ": 통과\n" : ": 실패!\n");
}
static void run() {
  allOk = true;
  ps("\n\n=== H723 벤치마크 ===\nHSE "); ps(hseOk ? "8MHz" : "없음(HSI 사용)");
  const uint32_t mhz = cpuMhz();
  ps("\nCPU 측정 약 "); pu(mhz); ps("MHz (520 근처가 정상)\n정확성 검사\n");
  allOk &= mhz > 500 && mhz < 540;
  makeIr(irH, 1500);
  check("IR 균일 128", irError<128>(u128, irMem, irH, 1500, xs, ys, 3072), 1e-4f);
  check("IR 균일 64", irError<64>(u64_, irMem, irH, 1500, xs, ys, 3072), 1e-4f);
  check("IR 균일 48", irError<48>(u48, irMem, irH, 1500, xs, ys, 3072), 1e-4f);
  check("IR 균일 32", irError<32>(u32_, irMem, irH, 1500, xs, ys, 3072), 1e-4f);
  check("IR 분산 64", irError<64>(h64, irMem, irH, 1500, xs, ys, 3072), 1e-4f);
  check("IR 분산 32", irError<32>(h32, irMem, irH, 1500, xs, ys, 3072), 1e-4f);
  for (const A2Api* a : {&a2_128, &a2_64, &a2_48, &a2_32}) {
    float e = a->build(poolAxi, 38000) ? 0.0f : 1.0f, pk = 0;
    for (int i = 0; i < 3072; i += a->block) a->process(xs + i, ys + i);
    if (a == &a2_128) memcpy(ref, ys, sizeof(float) * 3072);
    for (int i = 0; i < 3072; i++) { const float d = fabsf(ys[i] - ref[i]); if (!(d <= e)) e = d; if (fabsf(ys[i]) > pk) pk = fabsf(ys[i]); }
    ps("  블록 "); pu(a->block); check(" A2-Lite 출력이 블록 128과 같음", pk > 0 ? e : 1.0f, 1e-5f);
  }
  makeIr(irH, IR_LEN);
  ps("\n550MHz 환산 CPU %, IR 4096샘플. 판정: 캐시 비움 최대 70% 이하\n");
  ps("| 블록 | 상태 | IR | 평균 | 최대 | 캐시 비움 최대 | 최대 사이클 | 판정 |\n|---|---|---|---|---|---|---|---|\n");
  bench<128>(a2_128, false, (decltype(u128)*)nullptr, "없음");
  bench<128>(a2_128, false, &u128, "균일");
  for (bool d : {false, true}) {
    bench<64>(a2_64, d, (decltype(u64_)*)nullptr, "없음");
    bench<64>(a2_64, d, &u64_, "균일");
    bench<64>(a2_64, d, &h64, "분산");
    bench<48>(a2_48, d, (decltype(u48)*)nullptr, "없음");
    bench<48>(a2_48, d, &u48, "균일");
    bench<32>(a2_32, d, (decltype(u32_)*)nullptr, "없음");
    bench<32>(a2_32, d, &u32_, "균일");
    bench<32>(a2_32, d, &h32, "분산");
  }
  ps(allOk ? "\n검사 모두 통과. " : "\n!! 검사 실패 있음. 위 숫자를 쓰지 마세요. ");
  ps("r = 다시 측정\n");
}
int main() {
  clockInit(); cacheInit(); uartInit();
  R(RCC + 0xE0) |= 2; (void)R(RCC + 0xE0);
  R(GPIOB) = (R(GPIOB) & ~3u) | 1;  // 초록 LED (LD1, PB0): 측정 끝
  while (1) {
    R(GPIOB + 0x18) = 1u << 16;
    run();
    R(GPIOB + 0x18) = 1;
    while (!((R(USART3 + 0x1C) & (1 << 5)) && (R(USART3 + 0x24) & 0xFF) == 'r')) R(USART3 + 0x20) = 8;
  }
}
