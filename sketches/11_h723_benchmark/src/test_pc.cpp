#include <cstdio>
#include <cstdlib>
#include <vector>
#include "checks.h"
alignas(32) char a2Mem[A2_MEM];
int main() {
  bool ok = true;
  const int LEN = 1500, n = 3072;
  std::vector<float> mem(60000), h(4096), x(n), y(n), ref(n);
  makeIr(h.data(), LEN);
  auto chk = [&](const char* s, float e) { printf("%-22s 오차 %.2e\n", s, e); ok &= e < 1e-5f; };
  static ir::UniformIr<128, 256> u128; static ir::UniformIr<64, 128> u64; static ir::UniformIr<48, 128> u48; static ir::UniformIr<32, 64> u32;
  static ir::HybridIr<64> h64; static ir::HybridIr<32> h32;
  chk("균일 128", irError<128>(u128, mem.data(), h.data(), LEN, x.data(), y.data(), n));
  chk("균일 64", irError<64>(u64, mem.data(), h.data(), LEN, x.data(), y.data(), n));
  chk("균일 48", irError<48>(u48, mem.data(), h.data(), LEN, x.data(), y.data(), n));
  chk("균일 32", irError<32>(u32, mem.data(), h.data(), LEN, x.data(), y.data(), n));
  chk("분산 64", irError<64>(h64, mem.data(), h.data(), LEN, x.data(), y.data(), n));
  chk("분산 32", irError<32>(h32, mem.data(), h.data(), LEN, x.data(), y.data(), n));
  for (const A2Api* a : {&a2_128, &a2_64, &a2_48, &a2_32}) {
    std::vector<float> p(a->poolFloats);
    if (!a->build(p.data(), a->poolFloats)) { printf("A2 %d 풀 부족\n", a->block); ok = false; continue; }
    float e = 0, pk = 0;
    for (int i = 0; i < n; i += a->block) a->process(&x[i], &y[i]);
    if (a == &a2_128) ref = y;
    for (int i = 0; i < n; i++) { e = fmaxf(e, fabsf(y[i] - ref[i])); pk = fmaxf(pk, fabsf(y[i])); }
    printf("A2-Lite 블록 %3d: 128과 차이 %.2e, 출력 최대 %.4f, 상태 %.1fKB\n", a->block, e, pk, a->poolFloats * 4 / 1024.0);
    ok &= e < 1e-6f && pk > 0;
  }
  puts(ok ? "통과" : "실패");
  return !ok;
}
