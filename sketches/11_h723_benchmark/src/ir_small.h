#pragma once
// 작은 블록용 캐비닛 IR 컨볼루션 (보드: CMSIS rfft, PC: 기준 DFT)
//   UniformIr<B, N>  균일 분할. 06의 bench_ir.h와 같은 방식을 블록 크기만 바꿈 (N >= 2B, 2의 거듭제곱)
//   HybridIr<B>      앞 256샘플은 블록 B로 바로, 나머지는 128 분할로 계산을 여러 블록에 나눠서 (B = 32, 64)
// 둘 다 추가 지연 없음.
#include <cmath>
#include <cstring>
#if defined(__arm__)
#include <arm_math.h>
#include <arm_common_tables.h>
#endif

namespace ir {

template <int N> struct Fft {
#if defined(__arm__)
  arm_rfft_fast_instance_f32 s;
  void init() {
    static_assert(N == 64 || N == 128 || N == 256, "FFT 크기");
    s.Sint.fftLen = N / 2;
    s.fftLenRFFT = N;
    if constexpr (N == 64) {
      s.Sint.pTwiddle = twiddleCoef_32; s.Sint.pBitRevTable = armBitRevIndexTable32;
      s.Sint.bitRevLength = ARMBITREVINDEXTABLE_32_TABLE_LENGTH; s.pTwiddleRFFT = (float32_t*)twiddleCoef_rfft_64;
    } else if constexpr (N == 128) {
      s.Sint.pTwiddle = twiddleCoef_64; s.Sint.pBitRevTable = armBitRevIndexTable64;
      s.Sint.bitRevLength = ARMBITREVINDEXTABLE_64_TABLE_LENGTH; s.pTwiddleRFFT = (float32_t*)twiddleCoef_rfft_128;
    } else {
      s.Sint.pTwiddle = twiddleCoef_128; s.Sint.pBitRevTable = armBitRevIndexTable128;
      s.Sint.bitRevLength = ARMBITREVINDEXTABLE_128_TABLE_LENGTH; s.pTwiddleRFFT = (float32_t*)twiddleCoef_rfft_256;
    }
  }
  void fwd(float* in, float* out) { arm_rfft_fast_f32(&s, in, out, 0); }
  void inv(float* in, float* out) { arm_rfft_fast_f32(&s, in, out, 1); }
#else
  void init() {}
  void fwd(float* in, float* out) {
    for (int k = 0; k <= N / 2; k++) {
      double re = 0, im = 0;
      for (int n = 0; n < N; n++) { double a = -2 * M_PI * k * n / N; re += in[n] * cos(a); im += in[n] * sin(a); }
      if (k == 0) out[0] = re; else if (k == N / 2) out[1] = re; else { out[2 * k] = re; out[2 * k + 1] = im; }
    }
  }
  void inv(float* in, float* out) {
    for (int n = 0; n < N; n++) {
      double x = in[0] + in[1] * ((n & 1) ? -1.0 : 1.0);
      for (int k = 1; k < N / 2; k++) { double a = 2 * M_PI * k * n / N; x += 2 * (in[2 * k] * cos(a) - in[2 * k + 1] * sin(a)); }
      out[n] = x / N;
    }
  }
#endif
};

// y += x * h (CMSIS rfft 형식)
template <int N> inline void mac(float* __restrict y, const float* __restrict x, const float* __restrict h) {
  y[0] += x[0] * h[0];
  y[1] += x[1] * h[1];
  for (int k = 2; k < N; k += 2) {
    const float xr = x[k], xi = x[k + 1], hr = h[k], hi = h[k + 1];
    y[k]     += xr * hr - xi * hi;
    y[k + 1] += xr * hi + xi * hr;
  }
}

template <int B, int N> class UniformIr {
public:
  static constexpr int parts(int len) { return (len + B - 1) / B; }
  static constexpr int floats(int len) { return 2 * parts(len) * N; }  // 필요한 저장소
  void init(float* mem, const float* h, int len) {
    P_ = parts(len); H_ = mem; X_ = mem + P_ * N; pos_ = 0;
    fft_.init();
    float t[N];
    for (int p = 0; p < P_; p++) {
      for (int i = 0; i < N; i++) t[i] = (i < B && p * B + i < len) ? h[p * B + i] : 0.0f;
      fft_.fwd(t, H_ + p * N);
    }
    memset(X_, 0, sizeof(float) * P_ * N);
    memset(hist_, 0, sizeof(hist_));
  }
  void process(const float* in, float* out) {
    float t[N], Y[N];
    memmove(hist_, hist_ + B, sizeof(float) * (N - B));
    memcpy(hist_ + N - B, in, sizeof(float) * B);
    memcpy(t, hist_, sizeof(t));
    fft_.fwd(t, X_ + pos_ * N);
    memset(Y, 0, sizeof(Y));
    int s = pos_;
    for (int p = 0; p < P_; p++) { mac<N>(Y, X_ + s * N, H_ + p * N); if (--s < 0) s = P_ - 1; }
    if (++pos_ == P_) pos_ = 0;
    fft_.inv(Y, t);
    memcpy(out, t + N - B, sizeof(float) * B);
  }
private:
  Fft<N> fft_;
  float *H_, *X_, hist_[N];
  int P_ = 0, pos_ = 0;
};

// 128샘플 프레임 k가 다 모이면 프레임 k+1 동안 S번에 나눠 계산하고 프레임 k+2에 내보냄 → IR의 256샘플 이후를 맡음
template <int B> class HybridIr {
  static constexpr int T = 128, N = 256, S = T / B, HEAD = 2 * T;
  static_assert(T % B == 0 && S >= 2, "B는 32 또는 64");
public:
  static constexpr int tailParts(int len) { return (len - HEAD + T - 1) / T; }
  static constexpr int floats(int len) { return UniformIr<B, 2 * B>::floats(HEAD) + 2 * tailParts(len) * N; }
  void init(float* mem, const float* h, int len) {  // len > 256
    head_.init(mem, h, HEAD);
    mem += UniformIr<B, 2 * B>::floats(HEAD);
    P_ = tailParts(len); H_ = mem; X_ = mem + P_ * N; pos_ = 0; ph_ = 0;
    fft_.init();
    float t[N];
    for (int p = 0; p < P_; p++) {
      for (int i = 0; i < N; i++) { const int j = HEAD + p * T + i; t[i] = (i < T && j < len) ? h[j] : 0.0f; }
      fft_.fwd(t, H_ + p * N);
    }
    memset(X_, 0, sizeof(float) * P_ * N);
    memset(hist_, 0, sizeof(hist_)); memset(play_, 0, sizeof(play_)); memset(next_, 0, sizeof(next_));
  }
  void process(const float* in, float* out) {
    head_.process(in, out);
    float t[N];
    if (ph_ == 0) {
      memcpy(play_, next_, sizeof(play_));
      memcpy(t, hist_, sizeof(t));  // 직전 프레임까지의 256샘플
      fft_.fwd(t, X_ + pos_ * N);
      memset(Y_, 0, sizeof(Y_));
      memmove(hist_, hist_ + T, sizeof(float) * T);
    }
    for (int i = 0; i < B; i++) out[i] += play_[ph_ * B + i];
    memcpy(hist_ + T + ph_ * B, in, sizeof(float) * B);
    for (int p = ph_ * P_ / S; p < (ph_ + 1) * P_ / S; p++) {
      int s = pos_ - p; if (s < 0) s += P_;
      mac<N>(Y_, X_ + s * N, H_ + p * N);
    }
    if (++ph_ == S) {
      ph_ = 0;
      fft_.inv(Y_, t);
      memcpy(next_, t + T, sizeof(next_));
      if (++pos_ == P_) pos_ = 0;
    }
  }
private:
  UniformIr<B, 2 * B> head_;
  Fft<N> fft_;
  float *H_, *X_, hist_[N], Y_[N], play_[T], next_[T];
  int P_ = 0, pos_ = 0, ph_ = 0;
};

}  // namespace ir
