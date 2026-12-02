#pragma once
// A2-Lite 순전파 + 가중치 로딩 (10_nam_listen 임시판)
// 계산은 06 벤치마크 bench_models.h의 A2Lite(최적화 후, 600MHz 49%)와 같고, 여기에 실제 가중치 로딩과 prewarm을 더함.
// 정식 구현은 S1에서 firmware/src/nam/A2Lite로 옮기고 PC에서 공식 코어 출력과 비교함 (이 파일은 아직 공식 출력과 비교 안 함).
//
// 근거: NeuralAmpModelerCore NAM/wavenet/a2_fast.cpp
//   _load_weights(): rechannel(3) → 층마다 [conv (out i, in j, tap k) + bias 3, mixin 3, layer1x1 (out i, in j) + bias 3]
//                    → 헤드 (in j, tap k) + bias → head_scale (스트림 마지막 값)
//   process(): layer_in = rechannel * x, 층마다 conv(dilated) + mixin*x → LeakyReLU(0.01) → head_sum += a, layer_in += layer1x1(a)
//              출력 = (헤드 conv K=16 over head_sum + bias) * head_scale

#include <cmath>
#include <cstring>

namespace a2lite_shape {  // 클래스 밖에 둬야 배열 크기 계산에 constexpr로 쓸 수 있음
constexpr int LAYERS = 23;
constexpr int K[LAYERS] = {6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 15, 15, 6, 6, 6, 6, 6, 6, 6};
constexpr int D[LAYERS] = {1, 3, 7, 17, 41, 101, 239, 1, 3, 7, 17, 41, 101, 239, 1, 13, 1, 3, 7, 17, 41, 101, 239};
constexpr int C = 3, HEAD_K = 16, MAX_FRAMES = 128;
constexpr int ringFrames(int lookback) { return lookback + 2 * MAX_FRAMES; }  // R = lookback + 블록, + 미러 블록
constexpr int totalRingFloats() {
  int t = 0;
  for (int i = 0; i < LAYERS; i++) t += ringFrames((K[i] - 1) * D[i]) * C;
  return t + ringFrames(HEAD_K - 1) * C;
}
}  // namespace a2lite_shape

class A2Lite {
public:
  static constexpr int C = a2lite_shape::C;
  static constexpr int LAYERS = a2lite_shape::LAYERS;
  static constexpr int HEAD_K = a2lite_shape::HEAD_K;
  static constexpr int MAX_FRAMES = a2lite_shape::MAX_FRAMES;
  static constexpr int WEIGHT_COUNT = 1871;

  // 성공하면 true. n이 다르면 false (아무것도 안 바꿈)
  bool load(const float* w, int n) {
    if (n != WEIGHT_COUNT) return false;
    int p = 0;
    for (int i = 0; i < C; i++) rech_[i] = w[p++];
    for (int li = 0; li < LAYERS; li++) {
      Layer& L = L_[li];
      L.K = kK[li];
      L.D = kD[li];
      for (int i = 0; i < C; i++)          // out
        for (int j = 0; j < C; j++)        // in
          for (int k = 0; k < L.K; k++)
            L.w[k * 9 + j * 3 + i] = w[p++];
      for (int i = 0; i < C; i++) L.cb[i] = w[p++];
      for (int i = 0; i < C; i++) L.mix[i] = w[p++];
      for (int i = 0; i < C; i++)          // out
        for (int j = 0; j < C; j++)        // in (bottleneck)
          L.l1w[j * 3 + i] = w[p++];
      for (int i = 0; i < C; i++) L.l1b[i] = w[p++];
    }
    for (int j = 0; j < C; j++)
      for (int k = 0; k < HEAD_K; k++) headW_[k][j] = w[p++];
    headB_ = w[p++];
    headScale_ = w[p++];
    initRings();
    reset();
    return p == WEIGHT_COUNT;
  }

  void reset() {
    memset(ringMem_, 0, sizeof(ringMem_));
    for (auto& L : L_) L.wp = 0;
    headWp_ = 0;
  }

  // 무음을 수용 영역보다 길게 흘려 상태를 안정시킴 (공식 DSP::prewarm과 같은 목적). loop/setup에서만
  void prewarm() {
    float z[MAX_FRAMES] = {0}, o[MAX_FRAMES];
    for (int i = 0; i < 60; i++) process(z, o, MAX_FRAMES);  // 7680샘플 > 수용 영역 약 6350샘플
  }

  void process(const float* __restrict in, float* __restrict out, int n) {
    for (int f = 0; f < n; f++) {
      const float x = in[f];
      lin_[f * C] = rech_[0] * x; lin_[f * C + 1] = rech_[1] * x; lin_[f * C + 2] = rech_[2] * x;
    }
    memset(hsum_, 0, sizeof(float) * n * C);
    for (int i = 0; i < LAYERS; i++) layer(L_[i], in, n);
    head(out, n);
  }

private:
  static constexpr const int* kK = a2lite_shape::K;
  static constexpr const int* kD = a2lite_shape::D;

  struct Layer {
    int K = 0, D = 0;
    float w[15 * C * C];   // 탭마다 열 우선: w[k*9 + j*3 + i], j = 입력, i = 출력
    float cb[C], mix[C];
    float l1w[C * C];      // l1w[b*3 + c], b = bottleneck, c = 출력
    float l1b[C];
    float* buf = nullptr;  // 링 (프레임 × 3)
    int R = 0, wp = 0;
  };

  void initRings() {
    float* p = ringMem_;
    for (auto& L : L_) { L.buf = p; L.R = (L.K - 1) * L.D + MAX_FRAMES; p += (L.R + MAX_FRAMES) * C; }
    headBuf_ = p;
    headR_ = HEAD_K - 1 + MAX_FRAMES;
  }

  static void ringWrite(float* buf, int R, int& wp, const float* src, int n) {
    for (int f = 0; f < n; f++) {
      float* d = &buf[wp * C];
      d[0] = src[f * C]; d[1] = src[f * C + 1]; d[2] = src[f * C + 2];
      if (wp < MAX_FRAMES) {
        float* m = &buf[(R + wp) * C];
        m[0] = d[0]; m[1] = d[1]; m[2] = d[2];
      }
      if (++wp == R) wp = 0;
    }
  }
  static const float* ringAt(const float* buf, int R, int wp, int n, int back) {
    int s = wp - n - back;
    if (s < 0) s += R;
    return &buf[s * C];
  }

  void layer(Layer& L, const float* __restrict cond, int n) {
    ringWrite(L.buf, L.R, L.wp, lin_, n);
    const int K = L.K, D = L.D;
    float* __restrict z = z_;
    {
      const float* __restrict wk = &L.w[0];
      const float* __restrict src = ringAt(L.buf, L.R, L.wp, n, (K - 1) * D);
      const float w0 = wk[0], w1 = wk[1], w2 = wk[2], w3 = wk[3], w4 = wk[4], w5 = wk[5], w6 = wk[6], w7 = wk[7], w8 = wk[8];
      const float b0 = L.cb[0], b1 = L.cb[1], b2 = L.cb[2];
      for (int f = 0; f < n; f++) {
        const float s0 = src[f * C], s1 = src[f * C + 1], s2 = src[f * C + 2];
        float a0 = b0 + w0 * s0, a1 = b1 + w1 * s0, a2 = b2 + w2 * s0;
        a0 += w3 * s1; a1 += w4 * s1; a2 += w5 * s1;
        a0 += w6 * s2; a1 += w7 * s2; a2 += w8 * s2;
        z[f * C] = a0; z[f * C + 1] = a1; z[f * C + 2] = a2;
      }
    }
    for (int k = 1; k < K - 1; k++) {
      const float* __restrict wk = &L.w[k * 9];
      const float* __restrict src = ringAt(L.buf, L.R, L.wp, n, (K - 1 - k) * D);
      const float w0 = wk[0], w1 = wk[1], w2 = wk[2], w3 = wk[3], w4 = wk[4], w5 = wk[5], w6 = wk[6], w7 = wk[7], w8 = wk[8];
      for (int f = 0; f < n; f++) {
        const float s0 = src[f * C], s1 = src[f * C + 1], s2 = src[f * C + 2];
        float a0 = z[f * C], a1 = z[f * C + 1], a2 = z[f * C + 2];
        a0 += w0 * s0; a1 += w1 * s0; a2 += w2 * s0;
        a0 += w3 * s1; a1 += w4 * s1; a2 += w5 * s1;
        a0 += w6 * s2; a1 += w7 * s2; a2 += w8 * s2;
        z[f * C] = a0; z[f * C + 1] = a1; z[f * C + 2] = a2;
      }
    }
    const float* __restrict wk = &L.w[(K - 1) * 9];
    const float* __restrict src = ringAt(L.buf, L.R, L.wp, n, 0);
    const float w0 = wk[0], w1 = wk[1], w2 = wk[2], w3 = wk[3], w4 = wk[4], w5 = wk[5], w6 = wk[6], w7 = wk[7], w8 = wk[8];
    const float m0 = L.mix[0], m1 = L.mix[1], m2 = L.mix[2];
    const float l0 = L.l1w[0], l1 = L.l1w[1], l2 = L.l1w[2], l3 = L.l1w[3], l4 = L.l1w[4], l5 = L.l1w[5],
                l6 = L.l1w[6], l7 = L.l1w[7], l8 = L.l1w[8];
    const float lb0 = L.l1b[0], lb1 = L.l1b[1], lb2 = L.l1b[2];
    float* __restrict hs = hsum_;
    float* __restrict li = lin_;
    for (int f = 0; f < n; f++) {
      const float s0 = src[f * C], s1 = src[f * C + 1], s2 = src[f * C + 2];
      const float cf = cond[f];
      float a0 = z[f * C], a1 = z[f * C + 1], a2 = z[f * C + 2];
      a0 += w0 * s0; a1 += w1 * s0; a2 += w2 * s0;
      a0 += w3 * s1; a1 += w4 * s1; a2 += w5 * s1;
      a0 += w6 * s2; a1 += w7 * s2; a2 += w8 * s2;
      a0 += m0 * cf; a1 += m1 * cf; a2 += m2 * cf;
      a0 = fmaxf(a0, a0 * 0.01f);
      a1 = fmaxf(a1, a1 * 0.01f);
      a2 = fmaxf(a2, a2 * 0.01f);
      hs[f * C] += a0; hs[f * C + 1] += a1; hs[f * C + 2] += a2;
      float r0 = lb0, r1 = lb1, r2 = lb2;
      r0 += l0 * a0; r1 += l1 * a0; r2 += l2 * a0;
      r0 += l3 * a1; r1 += l4 * a1; r2 += l5 * a1;
      r0 += l6 * a2; r1 += l7 * a2; r2 += l8 * a2;
      li[f * C] += r0; li[f * C + 1] += r1; li[f * C + 2] += r2;
    }
  }

  void head(float* __restrict out, int n) {
    ringWrite(headBuf_, headR_, headWp_, hsum_, n);
    for (int f = 0; f < n; f++) out[f] = headB_;
    for (int k = 0; k < HEAD_K; k++) {
      const float* __restrict s = ringAt(headBuf_, headR_, headWp_, n, HEAD_K - 1 - k);
      const float h0 = headW_[k][0], h1 = headW_[k][1], h2 = headW_[k][2];
      for (int f = 0; f < n; f++) out[f] += h0 * s[f * C] + h1 * s[f * C + 1] + h2 * s[f * C + 2];
    }
    for (int f = 0; f < n; f++) out[f] *= headScale_;
  }

  Layer L_[LAYERS];
  float rech_[C];
  float headW_[HEAD_K][C];
  float headB_ = 0.0f, headScale_ = 1.0f;
  float* headBuf_ = nullptr;
  int headR_ = 0, headWp_ = 0;
  float lin_[MAX_FRAMES * C];
  float hsum_[MAX_FRAMES * C];
  float z_[MAX_FRAMES * C];
  float ringMem_[a2lite_shape::totalRingFloats()] __attribute__((aligned(16)));  // 약 147KB, DTCM
};
