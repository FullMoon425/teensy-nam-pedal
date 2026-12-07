#pragma once
// 정확성 검사 (보드와 PC 공용)
#include "a2.h"
#include "ir_small.h"
struct Rand { unsigned s = 777; float operator()() { s = s * 1664525u + 1013904223u; return (float)(s >> 8) * (2.0f / 16777216.0f) - 1.0f; } };
inline void makeIr(float* h, int len) { Rand r; for (int i = 0; i < len; i++) h[i] = r() * expf(-(float)i / (len * 0.2f)) * 0.1f; }

// 직접 컨볼루션과 비교한 최대 오차. x, y는 n개, n은 B의 배수
template <int B, class T> float irError(T& c, float* mem, const float* h, int len, float* x, float* y, int n) {
  Rand r; r.s = 99;
  for (int i = 0; i < n; i++) x[i] = r() * 0.5f;
  c.init(mem, h, len);
  for (int i = 0; i < n; i += B) c.process(x + i, y + i);
  float e = 0;
  for (int i = 0; i < n; i++) {
    float a = 0;
    for (int j = 0; j < len && j <= i; j++) a += h[j] * x[i - j];
    const float d = fabsf(a - y[i]);
    if (!(d <= e)) e = d;  // NaN이면 NaN이 남음
  }
  return e;
}
