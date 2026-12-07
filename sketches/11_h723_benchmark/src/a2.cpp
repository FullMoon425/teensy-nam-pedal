// -DBENCH_MAX_FRAMES=블록 -Dbench=benchXX 로 블록마다 한 번씩 컴파일 (네임스페이스를 바꿔 서로 안 섞이게)
#include "../../06_nam_benchmark/src/bench_models.h"
#include "a2.h"
#include <new>
#define CAT2(a, b) a##b
#define CAT(a, b) CAT2(a, b)
constexpr int B = BENCH_MAX_FRAMES;
static bench::A2Lite* model;  // 가중치와 작업 버퍼. 블록별 모델이 a2Mem 하나를 같이 씀
static_assert(sizeof(bench::A2Lite) <= A2_MEM, "a2Mem 부족");
static bool build(float* mem, int cap) {
  model = new (a2Mem) bench::A2Lite;
  bench::Pool p(mem, cap);
  return model->build(p);
}
static void process(const float* in, float* out) { model->process(in, out, B, false); }
// 링: lookback 6346프레임 + 24개 × 블록 2개, 채널 3 (take()가 4의 배수로 올리는 여유 포함)
extern const A2Api CAT(a2_, BENCH_MAX_FRAMES);
const A2Api CAT(a2_, BENCH_MAX_FRAMES) = {B, (6346 + 24 * 2 * B) * 3 + 24 * 3, build, process};
