#!/usr/bin/env python3
"""NAM A2 모델(.nam) → 10_nam_listen용 C 헤더(src/model_data.h)

임시 도구입니다. 정식 변환기는 S1의 tools/nam2namb.py (.namb + SD 로딩)입니다.

사용법 (저장소 루트에서):
    python3 sketches/10_nam_listen/tools/nam_to_header.py 모델.nam
    python3 sketches/10_nam_listen/tools/nam_to_header.py 모델1.nam 모델2.nam ...   (최대 9개, 시리얼 1~9로 전환)
    python3 sketches/10_nam_listen/tools/nam_to_header.py "폴더/"*.nam -o 다른경로.h

받는 파일:
- A2 파일 (SlimmableContainer): channels 3 서브모델(A2-Lite)만 꺼냄
- A2-Lite 모양의 WaveNet 단독 파일
그 밖의 구조(A1, LSTM, A2-Full만 있는 파일)는 이유와 함께 거부합니다.

A2-Lite 모양 기준: NeuralAmpModelerCore NAM/wavenet/a2_fast.cpp is_a2_shape()
"""
import argparse
import json
import math
import os
import sys

KERNELS = [6] * 14 + [15, 15] + [6] * 7
DILATIONS = [1, 3, 7, 17, 41, 101, 239] * 2 + [1, 13] + [1, 3, 7, 17, 41, 101, 239]
CH = 3
# rechannel 3 + 층마다 (conv K*9 + bias 3 + mixin 3 + layer1x1 9 + bias 3) + 헤드 16*3 + bias 1 + head_scale 1
EXPECTED_WEIGHTS = CH + sum(k * CH * CH + CH + CH + CH * CH + CH for k in KERNELS) + 16 * CH + 1 + 1


def fail(msg):
    sys.exit(f"거부: {msg}")


def check_a2lite(model):
    """WaveNet 모델 dict가 A2-Lite 모양인지 확인. 아니면 이유를 돌려줌."""
    if model.get("architecture") != "WaveNet":
        return f"아키텍처가 {model.get('architecture')} (WaveNet이어야 함)"
    cfg = model["config"]
    layers = cfg.get("layers", [])
    if len(layers) != 1:
        return f"layer array {len(layers)}개 (A2는 1개)"
    L = layers[0]
    if L.get("channels") != CH:
        return f"channels {L.get('channels')} (A2-Lite는 3)"
    if L.get("bottleneck", CH) != CH:
        return f"bottleneck {L.get('bottleneck')}"
    if L.get("kernel_sizes") != KERNELS:
        return "kernel_sizes가 A2 패턴과 다름"
    if L.get("dilations") != DILATIONS:
        return "dilations가 A2 패턴과 다름"
    acts = L.get("activation")
    acts = acts if isinstance(acts, list) else [acts] * len(KERNELS)
    for a in acts:
        if not (isinstance(a, dict) and a.get("type") == "LeakyReLU" and abs(a.get("negative_slope", 0.01) - 0.01) < 1e-9):
            return f"활성화 함수 {a} (LeakyReLU 0.01이어야 함)"
    gm = L.get("gating_mode", "none")
    gm = gm if isinstance(gm, list) else [gm] * len(KERNELS)
    if any(str(g).lower() != "none" for g in gm):
        return "gating 사용 (A2는 none)"
    head = L.get("head", {})
    if head.get("kernel_size") != 16 or head.get("out_channels") != 1 or not head.get("bias"):
        return f"헤드 설정 {head} (kernel 16, out 1, bias)"
    if L.get("head1x1", {}).get("active"):
        return "head1x1 사용"
    if not L.get("layer1x1", {}).get("active", True):
        return "layer1x1 꺼짐"
    for k in ("conv_pre_film", "conv_post_film", "input_mixin_pre_film", "input_mixin_post_film",
              "activation_pre_film", "activation_post_film", "layer1x1_post_film", "head1x1_post_film"):
        if L.get(k, {}).get("active"):
            return f"FiLM({k}) 사용"
    if cfg.get("head") is not None:
        return "post-stack head 있음"
    if L.get("input_size", 1) != 1 or L.get("condition_size", 1) != 1:
        return "입력/조건 채널이 1이 아님"
    if len(model["weights"]) != EXPECTED_WEIGHTS:
        return f"가중치 {len(model['weights'])}개 (A2-Lite는 {EXPECTED_WEIGHTS}개)"
    return None


def extract(path):
    """.nam 하나 → (이름, 가중치, loudness, input_dbu, output_dbu). 지원 안 하면 종료."""
    with open(path, encoding="utf-8") as f:
        top = json.load(f)
    if top.get("architecture") == "SlimmableContainer":
        subs = top["config"]["submodels"]
        lite = [s["model"] for s in subs if s["model"].get("config", {}).get("layers", [{}])[0].get("channels") == CH]
        if not lite:
            fail(f"{path}: SlimmableContainer 안에 channels 3 서브모델이 없음")
        model = lite[0]
    else:
        model = top
    why = check_a2lite(model)
    if why:
        fail(f"{path}: {why}")
    sr = model.get("sample_rate", top.get("sample_rate"))
    if sr not in (None, 48000, 48000.0):
        fail(f"{path}: 샘플레이트 {sr} (48000이어야 함)")
    meta_sub = model.get("metadata") or {}
    meta_top = top.get("metadata") or {}
    get = lambda k: meta_sub.get(k, meta_top.get(k))
    name = meta_top.get("name") or meta_sub.get("name") or os.path.splitext(os.path.basename(path))[0]
    name = name.replace("\\", "/").replace('"', "'")[:40]
    w = model["weights"]
    if not all(math.isfinite(v) for v in w):
        fail(f"{path}: 가중치에 NaN/Inf가 있음")
    return name, w, get("loudness"), get("input_level_dbu"), get("output_level_dbu")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("nam", nargs="+")
    ap.add_argument("-o", "--out", default=os.path.join(os.path.dirname(__file__), "..", "src", "model_data.h"))
    args = ap.parse_args()
    if len(args.nam) > 9:
        fail("모델은 최대 9개 (시리얼 1~9)")

    models = [extract(p) for p in args.nam]

    def opt(v):
        return "NAN" if v is None else f"{float(v):.6f}f"

    lines = [
        "#pragma once",
        "// 자동 생성: sketches/10_nam_listen/tools/nam_to_header.py (직접 고치지 말 것)",
        "// A2-Lite (channels 3) 가중치. 순서는 공식 코어 NAM/wavenet/a2_fast.cpp _load_weights()와 같음",
        "// 원본: " + ", ".join(os.path.basename(p) for p in args.nam),
        "",
        "#include <Arduino.h>",
        "",
        "struct NamModelInfo {",
        "  const char* name;",
        "  const float* weights;",
        "  int weightCount;",
        "  float loudnessDb;      // 메타데이터 loudness (NAN이면 없음)",
        "  float inputLevelDbu;   // 0dBFS 사인에 해당하는 입력 레벨 (NAN이면 없음)",
        "  float outputLevelDbu;",
        "};",
        "",
    ]
    for i, (name, w, *_rest) in enumerate(models):
        lines.append(f"const float MODEL_W{i}[{len(w)}] PROGMEM = {{")
        for j in range(0, len(w), 6):
            lines.append("  " + ", ".join(f"{float(v):.9g}f" for v in w[j:j + 6]) + ",")
        lines.append("};")
        lines.append("")
    lines.append("const NamModelInfo NAM_MODELS[] = {")
    for i, (name, w, loud, ind, outd) in enumerate(models):
        lines.append(f'  {{"{name}", MODEL_W{i}, {len(w)}, {opt(loud)}, {opt(ind)}, {opt(outd)}}},')
    lines.append("};")
    lines.append(f"const int NAM_MODEL_COUNT = {len(models)};")

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    for i, (name, w, loud, ind, _o) in enumerate(models):
        print(f"{i + 1}: {name}: 가중치 {len(w)}개, loudness {loud}, input_level_dbu {ind}")
    print(f"→ {os.path.normpath(args.out)}")


if __name__ == "__main__":
    main()
