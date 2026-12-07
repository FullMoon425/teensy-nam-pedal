#pragma once
// 블록 크기마다 a2.cpp를 따로 컴파일해 만든 A2-Lite (Makefile 참고)
struct A2Api {
  int block;
  int poolFloats;                              // 상태 메모리 (float 수)
  bool (*build)(float* mem, int cap);          // 더미 가중치 + 상태 0. 매번 같은 값
  void (*process)(const float* in, float* out);
};
constexpr int A2_MEM = 20480;
extern char a2Mem[A2_MEM];  // main.cpp / test_pc.cpp에서 잡음
extern const A2Api a2_128, a2_64, a2_48, a2_32;
