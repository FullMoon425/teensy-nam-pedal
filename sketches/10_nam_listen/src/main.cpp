// 10_nam_listen: 09 브레드보드 구성에 실제 NAM A2-Lite 모델을 넣어 소리를 들어보는 임시 스케치
// 저장소 루트에서:  pio run -d sketches/10_nam_listen -t upload
// 시리얼 모니터:   pio device monitor -b 115200
//
//   기타 → 입력 버퍼(9V) → 실드 LINE IN
//     → [Peak IN] → 입력 보정 → 노이즈게이트 → Gain → NAM A2-Lite → 출력 정규화 → EQ 3밴드 → Master + 소프트 클리퍼 → 바이패스 페이드 → [Peak OUT]
//     → LINE OUT / 헤드폰
// 모델은 src/model_data.h (tools/nam_to_header.py로 .nam에서 생성). SD 로딩, IR은 아직 없음.
// 09와 같은 UI(노브 페이지, 캐치, 프리셋, 바이패스, 미터).
// 노이즈게이트 (software-design.md 6장): 엔벨로프 어택 1ms / 릴리즈 50ms + 히스테리시스 6dB + 홀드 30ms,
//   임계값 Gate 노브 0 = 끔, 0.02~1 = -80~-40dBFS. 입력 보정 뒤, Gain 앞에서 판단·적용 (Gain을 바꿔도 임계값이 그대로)
//
// 레벨 맞춤 (NAM 플러그인과 같은 방식, 확인 필요: NAM 문서의 input_level_dbu / loudness 정의)
//   입력: 모델의 input_level_dbu(0dBFS 사인이 몇 dBu였는지)와 코덱 풀스케일(lineInLevel)의 차이만큼 디지털로 보정
//   출력: 메타데이터 loudness를 -18dB로 맞추는 고정 게인
//
// 시리얼 명령: m NAM 켜기/끄기(같은 게인 체인에서 A/B) | o 화면 | f fps | c 밝기 | b 바이패스 | l/L lineInLevel
//             s 통계 | p 포트 | n 다음 프리셋 | k 입력 보정 켜기/끄기 | g 게이트 임계값 순환 (끔/-70/-60/-50/-40)
//             1~9 모델 전환 (model_data.h에 넣은 순서)

#include <Arduino.h>
#include <Audio.h>
#include <Encoder.h>
#include <U8g2lib.h>
#include <SPI.h>
#include "a2lite.h"
#include "model_data.h"

// ================= 핀 배치 (firmware/src/pins.h와 같게 유지) =================
// 오디오실드: I2S 7, 8, 20, 21, 23 / I2C 18, 19 (건드리지 않음)
// 13번은 OLED SCK + 보드 LED 공용. 10번은 실드 SD CS와 공용이라 실드 SD 슬롯은 쓰지 않음.
#define PIN_POT1      14
#define PIN_POT2      15
#define PIN_POT3      16
#define PIN_ENC_A     2
#define PIN_ENC_B     3
#define PIN_ENC_SW    4
#define PIN_FOOTSW    5
#define PIN_LED       9
#define PIN_OLED_CS   10
#define PIN_OLED_DC   24
#define PIN_OLED_RST  25

// ================= 동작 상수 =================
// 포트를 아직 안 달았으면 0. 아날로그 핀이 떠 있으면 값이 제멋대로 움직여 Gain/Master가 튐(갑자기 큰 소리).
// 실행 중에는 시리얼 'p'로도 켜고 끌 수 있음
#define USE_POTS         0

#define DEBOUNCE_MS      20
#define LONG_PRESS_MS    600
#define POT_HYST         0.01f
#define POT_INTERVAL_MS  10
#define ENC_COUNTS_PER_DETENT 4
#define CATCH_WINDOW     0.02f
#define POPUP_MS         1500
#define PREVIEW_MS       3000
#define REPORT_MS        1000
#define BYPASS_FADE_MS   8       // 바이패스 크로스페이드 (software-design.md 6장: 5~10ms)

// 파라미터 범위 (software-design.md 6장)
#define GAIN_MIN_DB    -12.0f
#define GAIN_MAX_DB     24.0f
#define MASTER_MIN_DB  -40.0f
#define MASTER_MAX_DB    6.0f
#define EQ_RANGE_DB     12.0f    // ±12dB, 노브 0.5 = 0dB
#define EQ_BASS_HZ     120.0f
#define EQ_MID_HZ      700.0f
#define EQ_MID_Q         0.7f
#define EQ_TREBLE_HZ  3000.0f
#define CLIP_CEIL        0.7f    // 소프트 클리퍼 최대 출력(약 -3dBFS). EQ 부스트 여유

// 미터
#define METER_FLOOR_DB  -48.0f
#define CLIP_DB          -0.5f   // 이 이상이면 CLIP
#define CLIP_SHOW_MS    1000
#define PEAK_HOLD_MS    1000

// 코덱
#define LINE_OUT_LEVEL  29
#define HEADPHONE_VOL   0.5f
const float LINE_IN_VPP[16] = {3.12f, 2.63f, 2.22f, 1.87f, 1.58f, 1.33f, 1.11f, 0.94f,
                               0.79f, 0.67f, 0.56f, 0.48f, 0.40f, 0.34f, 0.29f, 0.24f};

// ================= 오디오 =================
// SGTL5000 enable()은 44.1kHz(0x0004)를 쓰므로 48kHz(0x0008)로 덮어씀 (06과 같음)
class Codec48k : public AudioControlSGTL5000 {
public:
  bool setSysFs48k() { return write(0x0004, 0x0008); }
};

// 게인(블록마다 선형 램프로 지퍼 잡음 방지) + 선택적 소프트 클리퍼. float로 처리해서 int16 포화를 피함.
// clip = true면 y = c * tanh(x / c): 작은 신호는 그대로, 큰 신호는 c로 부드럽게 눌림.
class GainStage : public AudioStream {
public:
  explicit GainStage(bool clip) : AudioStream(1, inputQueue), clip_(clip) {}
  void setGainDb(float db) { target_ = powf(10.0f, db / 20.0f); }  // 32비트 float 쓰기는 원자적

  void update() override {
    audio_block_t* b = receiveWritable(0);
    if (!b) return;
    float g = cur_;
    const float step = (target_ - g) / AUDIO_BLOCK_SAMPLES;
    for (int i = 0; i < AUDIO_BLOCK_SAMPLES; i++) {
      float x = b->data[i] * (1.0f / 32768.0f) * g;
      g += step;
      if (clip_) x = CLIP_CEIL * tanhf(x / CLIP_CEIL);
      if (x > 1.0f) x = 1.0f;
      if (x < -1.0f) x = -1.0f;
      b->data[i] = (int16_t)(x * 32767.0f);
    }
    cur_ = g;
    transmit(b);
    release(b);
  }

private:
  audio_block_t* inputQueue[1];
  const bool clip_;
  volatile float target_ = 1.0f;
  float cur_ = 1.0f;
};

// NAM 단: 입력 보정 × Gain(램프) → A2-Lite → 출력 정규화. 모델 계산 시간을 사이클로 잼
#define OUTPUT_TARGET_DB  -18.0f   // loudness를 이 값으로 맞춤 (NAM 플러그인의 출력 정규화와 같은 목적)

// 노이즈게이트
#define GATE_MIN_DB     -80.0f    // 노브 0.02
#define GATE_MAX_DB     -40.0f    // 노브 1
#define GATE_OFF_BELOW   0.02f    // 노브가 이보다 작으면 게이트 끔
#define GATE_HYST_DB      6.0f    // 열림 임계값보다 이만큼 아래로 내려가야 닫힘 (경계에서 떨림 방지)
#define GATE_HOLD_MS     30.0f    // 닫힘 조건이 이만큼 이어져야 닫기 시작
#define GATE_ATTACK_MS    1.0f    // 엔벨로프·게이트 열림 속도
#define GATE_RELEASE_MS  50.0f    // 엔벨로프·게이트 닫힘 속도
#define GATE_FLOOR       0.0f     // 닫혔을 때 게인 (0 = 완전 무음)

A2Lite model;   // 링버퍼 포함 약 160KB (DTCM)

class NamStage : public AudioStream {
public:
  NamStage() : AudioStream(1, inputQueue) {}
  void setGainDb(float db) { gainTarget_ = powf(10.0f, db / 20.0f); }
  void setTrimDb(float db) { trim_ = powf(10.0f, db / 20.0f); }
  void setOutDb(float db)  { out_ = powf(10.0f, db / 20.0f); }
  // 게이트 임계값. off면 항상 열림
  void setGate(bool on, float thDb) {
    gateTh_ = powf(10.0f, thDb / 20.0f);
    gateThClose_ = powf(10.0f, (thDb - GATE_HYST_DB) / 20.0f);
    gateOn_ = on;
  }
  volatile bool enabled = false;      // false면 모델 없이 게인만 (A/B용)
  volatile bool muteReq = false;      // true면 한 블록에 걸쳐 0으로 줄인 뒤 모델을 건드리지 않음 (모델 교체용)
  volatile bool idle = false;         // 뮤트가 끝나 모델을 안 쓰는 상태. loop는 이걸 보고 교체
  volatile uint32_t cycMax = 0;       // loop에서 읽고 0으로
  volatile uint32_t gateClosedBlocks = 0, gateBlocks = 0;  // 통계: 닫혀 있던 블록 비율

  void update() override {
    audio_block_t* b = receiveWritable(0);
    if (!b) return;
    float x[AUDIO_BLOCK_SAMPLES], y[AUDIO_BLOCK_SAMPLES];
    float g = gainCur_;
    const float step = (gainTarget_ - g) / AUDIO_BLOCK_SAMPLES;
    const float trim = trim_;
    const bool gateOn = gateOn_;
    const float th = gateTh_, thClose = gateThClose_;
    const int holdSamples = (int)(GATE_HOLD_MS * AUDIO_SAMPLE_RATE_EXACT / 1000.0f);
    float env = env_, gg = gateGain_;
    bool open = open_;
    int hold = hold_;
    for (int i = 0; i < AUDIO_BLOCK_SAMPLES; i++) {
      float v = b->data[i] * (1.0f / 32768.0f) * trim;
      if (gateOn) {
        // 엔벨로프: 커질 때는 어택, 작아질 때는 릴리즈 속도로 따라감
        const float a = fabsf(v);
        env += (a > env ? kAtt_ : kRel_) * (a - env);
        // 히스테리시스 + 홀드
        if (env >= th) { open = true; hold = holdSamples; }
        else if (env < thClose) { if (hold > 0) hold--; else open = false; }
        // 게이트 게인도 열릴 때 빠르게, 닫힐 때 천천히 (뚝 끊기는 소리 방지)
        const float target = open ? 1.0f : GATE_FLOOR;
        gg += (target > gg ? kAtt_ : kRel_) * (target - gg);
        v *= gg;
      } else {
        gg = 1.0f;
        open = true;
      }
      x[i] = v * g;
      g += step;
    }
    gainCur_ = g;
    env_ = env; gateGain_ = gg; open_ = open; hold_ = hold;
    gateBlocks++;
    if (!open) gateClosedBlocks++;

    // 모델 교체 중: 뮤트가 다 된 뒤에는 모델을 안 부르고 무음
    const float muteTarget = muteReq ? 0.0f : 1.0f;
    if (muteTarget == 0.0f && muteG_ == 0.0f) {
      idle = true;
      memset(b->data, 0, sizeof(b->data));
      transmit(b);
      release(b);
      return;
    }
    idle = false;

    if (enabled) {
      const uint32_t t0 = ARM_DWT_CYCCNT;
      model.process(x, y, AUDIO_BLOCK_SAMPLES);
      const uint32_t dt = ARM_DWT_CYCCNT - t0;
      if (dt > cycMax) cycMax = dt;
      const float o = out_;
      for (int i = 0; i < AUDIO_BLOCK_SAMPLES; i++) y[i] *= o;
    } else {
      for (int i = 0; i < AUDIO_BLOCK_SAMPLES; i++) y[i] = x[i];
    }
    // 뮤트/해제는 한 블록(2.7ms)에 걸쳐 선형으로
    float mg = muteG_;
    const float mstep = (muteTarget - mg) / AUDIO_BLOCK_SAMPLES;
    for (int i = 0; i < AUDIO_BLOCK_SAMPLES; i++) { y[i] *= mg; mg += mstep; }
    muteG_ = muteTarget;
    for (int i = 0; i < AUDIO_BLOCK_SAMPLES; i++) {
      float v = y[i];
      if (v > 1.0f) v = 1.0f;      // EQ가 int16이라 여기서 넘치면 잘림. 정규화로 보통 -18dB 근처
      if (v < -1.0f) v = -1.0f;
      b->data[i] = (int16_t)(v * 32767.0f);
    }
    transmit(b);
    release(b);
  }

private:
  audio_block_t* inputQueue[1];
  volatile float gainTarget_ = 1.0f;
  float gainCur_ = 1.0f;
  volatile float trim_ = 1.0f;
  volatile float out_ = 1.0f;
  float muteG_ = 1.0f;
  // 게이트 상태
  volatile bool gateOn_ = false;
  volatile float gateTh_ = 0.0f, gateThClose_ = 0.0f;
  float env_ = 0.0f, gateGain_ = 1.0f;
  bool open_ = true;
  int hold_ = 0;
  // 한 극 필터 계수: 1 - exp(-1 / (시간 × fs))
  const float kAtt_ = 1.0f - expf(-1000.0f / (GATE_ATTACK_MS * AUDIO_SAMPLE_RATE_EXACT));
  const float kRel_ = 1.0f - expf(-1000.0f / (GATE_RELEASE_MS * AUDIO_SAMPLE_RATE_EXACT));
};

AudioInputI2S       audioIn;
AudioAnalyzePeak    peakIn;
NamStage            drive;         // 입력 보정 + Gain + NAM + 출력 정규화
AudioFilterBiquad   eq;            // 단 0 = Bass, 1 = Mid, 2 = Treble
GainStage           master(true);  // Master + 출력단 소프트 클리퍼 (software-design.md 6장)
AudioEffectFade     fadeWet;
AudioEffectFade     fadeDry;
AudioMixer4         mix;
AudioAnalyzePeak    peakOut;
AudioOutputI2S      audioOut;

AudioConnection c1(audioIn, 0, peakIn, 0);
AudioConnection c2(audioIn, 0, drive, 0);
AudioConnection c3(drive, 0, eq, 0);
AudioConnection c4(eq, 0, master, 0);
AudioConnection c5(master, 0, fadeWet, 0);
AudioConnection c6(audioIn, 0, fadeDry, 0);
AudioConnection c7(fadeWet, 0, mix, 0);
AudioConnection c8(fadeDry, 0, mix, 1);
AudioConnection c9(mix, 0, peakOut, 0);
AudioConnection c10(mix, 0, audioOut, 0);
AudioConnection c11(mix, 0, audioOut, 1);
Codec48k codec;
int lineInLevel = 0;  // 0 = 3.12Vpp에서 시작 (hardware-design.md 3-1절)

// ================= 화면 =================
U8G2_SSD1305_128X32_ADAFRUIT_F_4W_HW_SPI oled(U8G2_R0, PIN_OLED_CS, PIN_OLED_DC, PIN_OLED_RST);
// U8G2_SSD1305_128X32_NONAME_F_4W_HW_SPI oled(U8G2_R0, PIN_OLED_CS, PIN_OLED_DC, PIN_OLED_RST);

#define SCREEN_W     128
#define UI_FONT      u8g2_font_6x10_tf
#define POPUP_FONT   u8g2_font_10x20_tf
const uint8_t LINE_Y[3] = {7, 18, 29};
#define LINE_PRESET  0
#define LINE_LABEL   1
#define LINE_VALUE   2
#define KNOB_AREA_W  90
#define METER_X      92
#define METER_BAR_X  (METER_X + 7)
#define METER_BAR_W  (SCREEN_W - METER_BAR_X)
#define METER_H      7

const uint16_t FRAME_CHOICES[3] = {50, 200, 1000};  // 20 / 5 / 1 fps ('f'로 순환)
int frameChoice = 0;
bool screenOn = true;
bool statsOn = true;

// ================= 파라미터·페이지·프리셋 =================
enum ParamId { P_BASS, P_MID, P_TREBLE, P_GAIN, P_GATE, P_MASTER, P_COUNT };
const char* const PARAM_NAME[P_COUNT]  = {"Bass", "Mid", "Treble", "Gain", "Gate", "Master"};
const char* const PARAM_SHORT[P_COUNT] = {"Bass", "Mid", "Treb", "Gain", "Gate", "Mstr"};

struct KnobPage { const char* name; ParamId pot[3]; };
const KnobPage PAGES[] = {
  {"EQ",     {P_BASS, P_MID, P_TREBLE}},
  {"IN/OUT", {P_GAIN, P_GATE, P_MASTER}},
};
const int PAGE_COUNT = sizeof(PAGES) / sizeof(PAGES[0]);

// 노브 0~1 ↔ dB. 0dB 위치: Gain 12/36 = 0.333, Master 40/46 = 0.870, EQ 0.5
#define GAIN_0DB    ((0.0f - GAIN_MIN_DB) / (GAIN_MAX_DB - GAIN_MIN_DB))
#define MASTER_0DB  ((0.0f - MASTER_MIN_DB) / (MASTER_MAX_DB - MASTER_MIN_DB))

struct Preset { const char* name; float p[P_COUNT]; };  // ParamId 순서
const Preset PRESETS[] = {
  // Gain: 0.333 = 0dB, 1칸(1/36)이 1dB. EQ 0.5 = 0dB, Master 0.870 = 0dB
  // Gate 0.51 = -60dBFS (0 = 끔). 시리얼 g로 바꿀 수 있음
  {"NAM 0dB",      {0.50f, 0.50f, 0.50f, GAIN_0DB,          0.51f, MASTER_0DB}},
  {"NAM +6dB",     {0.50f, 0.50f, 0.50f, GAIN_0DB + 6/36.0f,  0.51f, MASTER_0DB}},
  {"NAM +12dB",    {0.50f, 0.50f, 0.50f, GAIN_0DB + 12/36.0f, 0.51f, MASTER_0DB}},
  {"NAM -6dB",     {0.50f, 0.50f, 0.50f, GAIN_0DB - 6/36.0f,  0.51f, MASTER_0DB}},
};
const int PRESET_COUNT = sizeof(PRESETS) / sizeof(PRESETS[0]);

// ================= 상태 =================
float params[P_COUNT];
int presetIdx = 0;
int page = 0;
bool bypass = false;

bool previewing = false;
int previewIdx = 0;
unsigned long previewAt = 0;

int popupParam = -1;
unsigned long popupAt = 0;

const uint8_t potPins[3] = {PIN_POT1, PIN_POT2, PIN_POT3};
float potPos[3] = {-1, -1, -1};
bool potLocked[3] = {true, true, true};
unsigned long potLastReadAt = 0;

Encoder enc(PIN_ENC_A, PIN_ENC_B);
long encBase = 0;

enum ButtonEvent { BTN_NONE, BTN_SHORT, BTN_LONG };
struct Button {
  uint8_t pin;
  bool raw;
  unsigned long rawSince;
  bool pressed;
  unsigned long pressedAt;
  bool longFired;
};
Button encBtn  = {PIN_ENC_SW};
Button footBtn = {PIN_FOOTSW};

// 미터 상태 (화면 프레임마다 갱신)
struct Meter {
  float level = 0;        // 0~1 (dBFS를 METER_FLOOR_DB~0으로 환산)
  float hold = 0;
  unsigned long holdAt = 0;
  unsigned long clipAt = 0;
  bool everClipped = false;
  float maxDb = -120;     // 통계 구간 최대
  uint32_t clips = 0;     // 통계 구간 CLIP 횟수 (프레임 단위)
};
Meter mIn, mOut;

unsigned long lastFrameAt = 0, lastReportAt = 0;
uint32_t sendSumUs = 0, sendMaxUs = 0, sendFrames = 0, loopMaxUs = 0;

// ================= DSP 파라미터 적용 (loop에서 계산, 오디오에는 결과만) =================
float eqDb(float v) { return (v - 0.5f) * 2.0f * EQ_RANGE_DB; }

// RBJ Audio EQ Cookbook 피킹. 라이브러리가 a1, a2 부호를 뒤집어 저장하므로 표준 형태로 넘긴다.
void setPeaking(int stage, float hz, float q, float db) {
  double A = pow(10.0, db / 40.0);
  double w0 = 2.0 * M_PI * hz / AUDIO_SAMPLE_RATE_EXACT;
  double alpha = sin(w0) / (2.0 * q);
  double a0 = 1.0 + alpha / A;
  double c[5] = {(1.0 + alpha * A) / a0, (-2.0 * cos(w0)) / a0, (1.0 - alpha * A) / a0,
                 (-2.0 * cos(w0)) / a0, (1.0 - alpha / A) / a0};
  eq.setCoefficients(stage, c);
}

void applyParam(int id) {
  switch (id) {
    case P_BASS:   eq.setLowShelf(0, EQ_BASS_HZ, eqDb(params[P_BASS]), 1.0f); break;
    case P_MID:    setPeaking(1, EQ_MID_HZ, EQ_MID_Q, eqDb(params[P_MID])); break;
    case P_TREBLE: eq.setHighShelf(2, EQ_TREBLE_HZ, eqDb(params[P_TREBLE]), 1.0f); break;
    case P_GAIN:   drive.setGainDb(GAIN_MIN_DB + params[P_GAIN] * (GAIN_MAX_DB - GAIN_MIN_DB)); break;
    case P_MASTER: master.setGainDb(MASTER_MIN_DB + params[P_MASTER] * (MASTER_MAX_DB - MASTER_MIN_DB)); break;
    case P_GATE: {
      const bool on = params[P_GATE] >= GATE_OFF_BELOW;
      const float th = GATE_MIN_DB + (params[P_GATE] - GATE_OFF_BELOW) / (1.0f - GATE_OFF_BELOW) * (GATE_MAX_DB - GATE_MIN_DB);
      drive.setGate(on, th);
      break;
    }
  }
}

void setBypass(bool on) {
  bypass = on;
  if (on) { fadeWet.fadeOut(BYPASS_FADE_MS); fadeDry.fadeIn(BYPASS_FADE_MS); }
  else    { fadeDry.fadeOut(BYPASS_FADE_MS); fadeWet.fadeIn(BYPASS_FADE_MS); }
  digitalWrite(PIN_LED, on ? LOW : HIGH);  // LED 켜짐 = 이펙트 켜짐
  Serial.printf("%s (LED %s)\n", on ? "바이패스" : "이펙트 켜짐", on ? "OFF" : "ON");
}

bool inputCal = true;
int curModel = 0;   // NAM_MODELS 인덱스

// 코덱 풀스케일 사인의 dBu와 모델이 학습 때 쓴 0dBFS의 dBu 차이만큼 디지털 보정
// (예: lineInLevel 0 = 3.12Vpp = +3.1dBu, 모델 14.76dBu → -11.7dB)
void applyInputCal() {
  const float fsVrms = LINE_IN_VPP[lineInLevel] / (2.0f * sqrtf(2.0f));
  const float fsDbu = 20.0f * log10f(fsVrms / 0.7746f);
  float trim = 0.0f;
  const float modelDbu = NAM_MODELS[curModel].inputLevelDbu;
  if (inputCal && !isnan(modelDbu)) trim = fsDbu - modelDbu;
  drive.setTrimDb(trim);
  Serial.printf("입력 보정 %s: 코덱 풀스케일 %+.1f dBu, 모델 %s → %+.1f dB\n", inputCal ? "켜짐" : "꺼짐", fsDbu,
                isnan(modelDbu) ? "input_level_dbu 없음(보정 안 함)" : "input_level_dbu 있음", trim);
}

// 모델 교체: 뮤트 → 오디오가 모델을 놓을 때까지 대기 → 가중치 로드 + prewarm → 정규화 → 뮤트 해제
// 교체 중 약 50ms 무음 (임시 스케치. 정식은 software-design.md 7장의 슬롯 2개 + 페이드)
void applyInputCal();
void loadModel(int idx) {
  if (idx < 0 || idx >= NAM_MODEL_COUNT) return;
  drive.muteReq = true;
  const uint32_t w0 = millis();
  while (!drive.idle && millis() - w0 < 50) {}   // 보통 1~2블록(3~6ms)
  const uint32_t t0 = millis();
  curModel = idx;
  const NamModelInfo& m = NAM_MODELS[idx];
  const bool ok = model.load(m.weights, m.weightCount);
  model.prewarm();
  const float outDb = isnan(m.loudnessDb) ? 0.0f : OUTPUT_TARGET_DB - m.loudnessDb;
  drive.setOutDb(outDb);
  drive.enabled = ok;
  applyInputCal();
  drive.muteReq = false;
  Serial.printf("모델 %d/%d \"%s\" 로드 %s, %lu ms, 출력 정규화 %+.1f dB (loudness %.1f)\n", idx + 1, NAM_MODEL_COUNT,
                m.name, ok ? "성공" : "실패", (unsigned long)(millis() - t0), outDb, m.loudnessDb);
}

void setLineIn(int lvl) {
  lineInLevel = constrain(lvl, 0, 15);
  codec.lineInLevel(lineInLevel);
  mIn.everClipped = false;
  Serial.printf("lineInLevel %d (풀스케일 %.2fVpp)\n", lineInLevel, LINE_IN_VPP[lineInLevel]);
  applyInputCal();
}

// ================= 입력 (08과 같음) =================
void buttonBegin(Button& b) {
  pinMode(b.pin, INPUT_PULLUP);
  b.raw = digitalRead(b.pin) == LOW;
  b.pressed = b.raw;
  b.rawSince = b.pressedAt = millis();
  b.longFired = b.pressed;
}

ButtonEvent buttonPoll(Button& b, unsigned long now) {
  bool r = digitalRead(b.pin) == LOW;
  if (r != b.raw) { b.raw = r; b.rawSince = now; }
  if (b.raw != b.pressed && now - b.rawSince >= DEBOUNCE_MS) {
    b.pressed = b.raw;
    if (b.pressed) { b.pressedAt = b.rawSince; b.longFired = false; }
    else if (!b.longFired) return BTN_SHORT;
  }
  if (b.pressed && !b.longFired && now - b.pressedAt >= LONG_PRESS_MS) {
    b.longFired = true;
    return BTN_LONG;
  }
  return BTN_NONE;
}

int encoderSteps() {
  long raw = enc.read();
  int steps = 0;
  while (raw - encBase >= ENC_COUNTS_PER_DETENT) { encBase += ENC_COUNTS_PER_DETENT; steps++; }
  while (encBase - raw >= ENC_COUNTS_PER_DETENT) { encBase -= ENC_COUNTS_PER_DETENT; steps--; }
  return steps;
}

void lockPots() { for (int i = 0; i < 3; i++) potLocked[i] = true; }

void loadPreset(int idx) {
  presetIdx = idx;
  for (int i = 0; i < P_COUNT; i++) { params[i] = PRESETS[idx].p[i]; applyParam(i); }
  lockPots();
  Serial.printf("프리셋 로드: [%02d] %s (포트 잠금)\n", idx + 1, PRESETS[idx].name);
}

bool potsOn = USE_POTS;

void pollPots(unsigned long now) {
  if (!potsOn) return;
  if (now - potLastReadAt < POT_INTERVAL_MS) return;
  potLastReadAt = now;
  for (int i = 0; i < 3; i++) {
    float pos = analogRead(potPins[i]) / 4095.0f;
    float prev = potPos[i];
    if (prev >= 0 && fabsf(pos - prev) < POT_HYST) continue;
    potPos[i] = pos;
    if (prev < 0) continue;

    ParamId id = PAGES[page].pot[i];
    if (potLocked[i]) {
      float v = params[id];
      if (fabsf(pos - v) <= CATCH_WINDOW || (prev - v) * (pos - v) <= 0) {
        potLocked[i] = false;
        Serial.printf("POT%d 잠금 해제 (%s)\n", i + 1, PARAM_NAME[id]);
      } else {
        continue;
      }
    }
    params[id] = pos;
    applyParam(id);
    popupParam = id;
    popupAt = now;
  }
}

void handleInputs(unsigned long now) {
  pollPots(now);

  int steps = encoderSteps();
  if (steps) {
    if (!previewing) { previewing = true; previewIdx = presetIdx; }
    previewIdx = ((previewIdx + steps) % PRESET_COUNT + PRESET_COUNT) % PRESET_COUNT;
    previewAt = now;
    popupParam = -1;
  }
  if (previewing && now - previewAt >= PREVIEW_MS) previewing = false;

  ButtonEvent e = buttonPoll(encBtn, now);
  if (e == BTN_SHORT) {
    if (previewing) { previewing = false; loadPreset(previewIdx); }
    else {
      page = (page + 1) % PAGE_COUNT;
      lockPots();
      Serial.printf("노브 페이지: %s (포트 잠금)\n", PAGES[page].name);
    }
  } else if (e == BTN_LONG) {
    Serial.println("MENU (이 스케치에는 없음)");
  }

  e = buttonPoll(footBtn, now);
  if (e == BTN_SHORT) setBypass(!bypass);
  else if (e == BTN_LONG) { previewing = false; loadPreset((presetIdx + 1) % PRESET_COUNT); }
}

void handleSerial() {
  while (Serial.available()) {
    char c = Serial.read();
    switch (c) {
      case 'o':
        screenOn = !screenOn;
        if (!screenOn) { oled.clearBuffer(); oled.sendBuffer(); }
        Serial.printf("화면 갱신 %s\n", screenOn ? "켜짐" : "꺼짐");
        break;
      case 'f':
        frameChoice = (frameChoice + 1) % 3;
        Serial.printf("프레임 %d fps\n", 1000 / FRAME_CHOICES[frameChoice]);
        break;
      case 'b': setBypass(!bypass); break;
      case 'l': setLineIn(lineInLevel - 1); break;  // 번호 내림 = 더 큰 입력 허용
      case 'L': setLineIn(lineInLevel + 1); break;  // 번호 올림 = 더 민감
      case 's':
        statsOn = !statsOn;
        Serial.printf("통계 출력 %s\n", statsOn ? "켜짐" : "꺼짐");
        break;
      case 'p':
        potsOn = !potsOn;
        for (int i = 0; i < 3; i++) { potPos[i] = -1.0f; potLocked[i] = true; }  // 다시 켤 때 캐치부터
        Serial.printf("포트 읽기 %s\n", potsOn ? "켜짐 (잠금 상태로 시작)" : "꺼짐 (프리셋 값 고정)");
        break;
      case 'n': previewing = false; loadPreset((presetIdx + 1) % PRESET_COUNT); break;
      case 'm':
        drive.enabled = !drive.enabled;
        Serial.printf("NAM %s\n", drive.enabled ? "켜짐" : "꺼짐 (게인 체인만)");
        break;
      case 'k': inputCal = !inputCal; applyInputCal(); break;
      case '1': case '2': case '3': case '4': case '5': case '6': case '7': case '8': case '9':
        loadModel(c - '1');
        break;
      case 'g': {  // 포트 없이 게이트 시험: 끔 → -70 → -60 → -50 → -40dBFS
        static const float TH[] = {-999.0f, -70.0f, -60.0f, -50.0f, -40.0f};
        static int gi = 0;
        gi = (gi + 1) % 5;
        params[P_GATE] = (gi == 0) ? 0.0f
                       : GATE_OFF_BELOW + (TH[gi] - GATE_MIN_DB) / (GATE_MAX_DB - GATE_MIN_DB) * (1.0f - GATE_OFF_BELOW);
        applyParam(P_GATE);
        popupParam = P_GATE;
        popupAt = millis();
        if (gi == 0) Serial.println("게이트 끔");
        else Serial.printf("게이트 임계값 %.0f dBFS (닫힘 %.0f dBFS)\n", TH[gi], TH[gi] - GATE_HYST_DB);
        break;
      }
      case 'c': {
        static const uint8_t CONTRASTS[] = {255, 128, 32, 1};
        static int ci = 0;
        ci = (ci + 1) % 4;
        oled.setContrast(CONTRASTS[ci]);
        Serial.printf("화면 밝기 %d\n", CONTRASTS[ci]);
        break;
      }
      default: break;
    }
  }
}

// ================= 미터 =================
void updateMeter(Meter& m, AudioAnalyzePeak& pk, unsigned long now) {
  if (!pk.available()) return;
  float p = pk.read();
  float db = p > 0.00001f ? 20.0f * log10f(p) : -100.0f;
  if (db > m.maxDb) m.maxDb = db;
  if (db >= CLIP_DB) { m.clipAt = now; m.everClipped = true; m.clips++; }
  float lv = (db - METER_FLOOR_DB) / -METER_FLOOR_DB;
  m.level = constrain(lv, 0.0f, 1.0f);
  if (m.level >= m.hold) { m.hold = m.level; m.holdAt = now; }
  else if (now - m.holdAt > PEAK_HOLD_MS) m.hold = max(m.level, m.hold - 0.02f);
}

// ================= 그리기 =================
int rightX(const char* s) {
  int w = oled.getStrWidth(s);
  return w < SCREEN_W ? SCREEN_W - w : 0;
}

void drawCentered(int colX, int colW, int y, const char* s) {
  int x = colX + (colW - oled.getStrWidth(s)) / 2;
  oled.drawStr(x < colX ? colX : x, y, s);
}

void fmtValue(char* buf, size_t n, float v, bool locked) {
  char num[6];
  if (v * 10 >= 9.95f) snprintf(num, sizeof(num), "10");
  else snprintf(num, sizeof(num), "%.1f", v * 10);
  snprintf(buf, n, locked ? "(%s)" : "%s", num);
}

// 미터 한 줄: 라벨(I/O, CLIP이면 반전) + 막대 + 피크 홀드 세로선
void drawMeterRow(const Meter& m, const char* label, int baseline, unsigned long now) {
  int top = baseline - METER_H + 1;
  if (now - m.clipAt < CLIP_SHOW_MS) {
    oled.drawBox(METER_X, top, 6, METER_H);
    oled.setDrawColor(0);
    oled.drawStr(METER_X, baseline, label);
    oled.setDrawColor(1);
  } else {
    oled.drawStr(METER_X, baseline, label);
  }
  oled.drawFrame(METER_BAR_X, top, METER_BAR_W, METER_H);
  int inner = METER_BAR_W - 2;
  int fill = (int)(inner * m.level + 0.5f);
  if (fill > 0) oled.drawBox(METER_BAR_X + 1, top + 1, fill, METER_H - 2);
  int hx = METER_BAR_X + 1 + (int)(inner * m.hold + 0.5f);
  if (hx > METER_BAR_X + inner) hx = METER_BAR_X + inner;
  oled.drawVLine(hx, top + 1, METER_H - 2);
}

void drawHome(unsigned long now) {
  oled.setFont(UI_FONT);

  int idx = previewing ? previewIdx : presetIdx;
  char buf[24];
  snprintf(buf, sizeof(buf), "[%02d] %s", idx + 1, PRESETS[idx].name);
  if (previewing) { oled.drawBox(0, 0, SCREEN_W, 9); oled.setDrawColor(0); }
  oled.drawStr(0, LINE_Y[LINE_PRESET], buf);
  if (bypass) oled.drawStr(rightX("BYP"), LINE_Y[LINE_PRESET], "BYP");
  oled.setDrawColor(1);

  const int colW = KNOB_AREA_W / 3;
  char v[8];
  for (int i = 0; i < 3; i++) {
    ParamId id = PAGES[page].pot[i];
    drawCentered(i * colW, colW, LINE_Y[LINE_LABEL], PARAM_SHORT[id]);
    fmtValue(v, sizeof(v), params[id], potLocked[i]);
    drawCentered(i * colW, colW, LINE_Y[LINE_VALUE], v);
  }

  drawMeterRow(mIn, "I", LINE_Y[LINE_LABEL], now);
  drawMeterRow(mOut, "O", LINE_Y[LINE_VALUE], now);
}

void drawPopup() {
  float v = params[popupParam];
  char buf[8];
  fmtValue(buf, sizeof(buf), v, false);
  oled.setFont(UI_FONT);
  oled.drawStr(0, 9, PARAM_NAME[popupParam]);
  if (popupParam == P_GATE) {  // 실제 임계값 표시
    char t[12];
    if (v < GATE_OFF_BELOW) snprintf(t, sizeof(t), "OFF");
    else snprintf(t, sizeof(t), "%.0fdB", GATE_MIN_DB + (v - GATE_OFF_BELOW) / (1.0f - GATE_OFF_BELOW) * (GATE_MAX_DB - GATE_MIN_DB));
    oled.drawStr(0, 21, t);
  }
  oled.setFont(POPUP_FONT);
  oled.drawStr(rightX(buf), 22, buf);
  oled.drawFrame(0, 26, SCREEN_W, 6);
  int fill = (int)((SCREEN_W - 2) * v + 0.5f);
  if (fill > 0) oled.drawBox(1, 27, fill, 4);
}

void drawScreen(unsigned long now) {
  oled.clearBuffer();
  oled.setFontMode(1);
  if (popupParam >= 0 && now - popupAt < POPUP_MS) drawPopup();
  else { popupParam = -1; drawHome(now); }
}

// ================= setup / loop =================
void setup() {
  Serial.begin(115200);
  while (!Serial && millis() < 2000) {}
  if (CrashReport) Serial.print(CrashReport);  // 직전에 하드폴트로 재부팅됐으면 원인 출력

  AudioMemory(24);
  codec.enable();
  bool fsOk = codec.setSysFs48k();
  codec.inputSelect(AUDIO_INPUT_LINEIN);
  codec.lineOutLevel(LINE_OUT_LEVEL);
  codec.volume(HEADPHONE_VOL);
  mix.gain(0, 1.0f);
  mix.gain(1, 1.0f);
  fadeDry.fadeOut(0);
  fadeWet.fadeIn(0);

  analogReadResolution(12);
  analogReadAveraging(16);
  buttonBegin(encBtn);
  buttonBegin(footBtn);
  pinMode(PIN_LED, OUTPUT);
  digitalWrite(PIN_LED, HIGH);
  oled.begin();

  Serial.println("10_nam_listen 시작");
  for (int i = 0; i < NAM_MODEL_COUNT; i++) Serial.printf("  모델 %d: %s\n", i + 1, NAM_MODELS[i].name);
  loadModel(0);
  Serial.printf("샘플레이트 %.1f Hz (SYS_FS 48k 설정 %s), 블록 %d 샘플\n",
                AUDIO_SAMPLE_RATE_EXACT, fsOk ? "성공" : "실패", AUDIO_BLOCK_SAMPLES);
  setLineIn(0);
  Serial.println("명령: 1~9 모델 | m NAM | g 게이트 | o 화면 | f fps | c 밝기 | b 바이패스 | l/L lineInLevel | k 입력 보정 | s 통계 | p 포트 | n 다음 프리셋");
  if (!potsOn) Serial.println("포트 읽기 꺼짐 (USE_POTS 0). 노브 값은 프리셋 값으로 고정");
  loadPreset(0);
  lastReportAt = millis();
}

void loop() {
  uint32_t loopStart = micros();
  unsigned long now = millis();

  handleSerial();
  handleInputs(now);

  if (now - lastFrameAt >= FRAME_CHOICES[frameChoice]) {
    lastFrameAt = now;
    updateMeter(mIn, peakIn, now);
    updateMeter(mOut, peakOut, now);
    if (screenOn) {
      drawScreen(now);
      uint32_t t0 = micros();
      oled.sendBuffer();
      uint32_t dt = micros() - t0;
      sendSumUs += dt;
      if (dt > sendMaxUs) sendMaxUs = dt;
      sendFrames++;
    }
  }

  if (now - lastReportAt >= REPORT_MS) {
    lastReportAt = now;
    if (statsOn) {
      const uint32_t namCyc = drive.cycMax;
      drive.cycMax = 0;
      const uint32_t gb = drive.gateBlocks, gc = drive.gateClosedBlocks;
      drive.gateBlocks = 0;
      drive.gateClosedBlocks = 0;
      const float namPct = namCyc * 100.0f / ((float)F_CPU_ACTUAL * AUDIO_BLOCK_SAMPLES / AUDIO_SAMPLE_RATE_EXACT);
      Serial.printf("[통계] NAM %s 최대 %.1f%% | 게이트 닫힘 %d%% | CPU %.1f%% (최대 %.1f%%), 메모리 최대 %d | IN 최대 %.1f dBFS 클립 %lu%s | "
                    "OUT 최대 %.1f dBFS 클립 %lu | 전송 평균 %lu / 최대 %lu us | 루프 최대 %lu us\n",
                    drive.enabled ? "켜짐" : "꺼짐", namPct, gb ? (int)(gc * 100 / gb) : 0, AudioProcessorUsage(), AudioProcessorUsageMax(), AudioMemoryUsageMax(),
                    mIn.maxDb, (unsigned long)mIn.clips, mIn.everClipped ? " (클립 있었음)" : "",
                    mOut.maxDb, (unsigned long)mOut.clips,
                    sendFrames ? (unsigned long)(sendSumUs / sendFrames) : 0UL, (unsigned long)sendMaxUs,
                    (unsigned long)loopMaxUs);
    }
    mIn.maxDb = mOut.maxDb = -120;
    mIn.clips = mOut.clips = 0;
    sendSumUs = sendMaxUs = sendFrames = loopMaxUs = 0;
  }

  uint32_t lt = micros() - loopStart;
  if (lt > loopMaxUs) loopMaxUs = lt;
}
