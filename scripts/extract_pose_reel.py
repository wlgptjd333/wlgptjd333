"""Body Hero 실제 플레이 기록에서 머리 그림에 쓸 관절 좌표와 모델 출력을 뽑는다.

    pip install numpy h5py
    python3 scripts/extract_pose_reel.py <body-hero 저장소 경로>

- 좌표: 플레이 중 저장된 MediaPipe Pose 관절 33개 (experiments/realplay, 2026-10-18)
- 확률: 게임에 들어 있는 분류 모델(tools/pose_classifier_seq_len4.keras)을 같은 기록에 다시 돌린 값
- 편집: 준비 자세에서 시작해 준비 자세로 돌아오는 기록만 골라 잇고, 팔을 뻗은 채 멈춰 있는 가운데는 덜어 냈다.
- 보정: 몸통 길이로 크기를 통일하고, 두 발을 바닥에 고정하고, 정강이 길이를 바로잡고, 옆으로 쏠리는 폭과 떨림을 줄였다. 모델 입력에는 쓰지 않는다.
결과는 scripts/pose_reel.json. 그림은 make_assets.py가 이 파일로 만든다.
"""
import csv
import gzip
import io
import json
import sys
import zipfile
from pathlib import Path

import h5py
import numpy as np

CLASSES = ["none", "guard", "punch_l", "punch_r", "upper_l", "upper_r", "squat"]
# (블록, 기록 이름, 보여 줄 동작, 동작을 보여 줄 최대 길이(초))
CLIPS = [("combo", "combo-7", ("punch_l", "punch_r"), 2.0), ("angle", "angle-10", ("upper_r",), 0.45),
         ("cued", "cued-23", ("upper_l",), 0.45), ("cued", "cued-36", ("squat",), 0.9)]
JOINTS = [0, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28]
RAW, FPS = 30, 20
PAD = 0.38   # 동작 앞뒤 준비 자세(초)
BLEND = 5    # 이음매를 겹쳐 잇는 프레임 수(30 FPS 기준)
HEIGHT = 4.2  # 준비 자세에서 발목부터 코까지의 높이. 그림의 단위


def load_model(path):
    f = h5py.File(io.BytesIO(zipfile.ZipFile(path).read("model.weights.h5")), "r")["layers"]
    k, b = (f["conv1d/vars/0"][()], f["conv1d/vars/1"][()])
    gamma, beta, mean, var = (f[f"batch_normalization/vars/{i}"][()] for i in range(4))
    w, c = f["dense/vars/0"][()], f["dense/vars/1"][()]

    def predict(x):  # (4, 99) → 확률 7개
        p = np.pad(x, ((1, 1), (0, 0)))
        h = np.stack([np.tensordot(p[i:i + 3], k, axes=([0, 1], [0, 1])) + b for i in range(4)])
        h = (np.maximum(h, 0) - mean) / np.sqrt(var + 1e-3) * gamma + beta
        z = h.mean(0) @ w + c
        e = np.exp(z - z.max())
        return e / e.sum()

    return predict


def blur(a, sigma):
    r = int(3 * sigma) + 1
    w = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    pad = np.pad(a, ((r, r),) + ((0, 0),) * (a.ndim - 1), "wrap")
    return sum(k * pad[i:i + len(a)] for i, k in enumerate(w / w.sum()))


def join(parts):
    """기록을 겹쳐 가며 잇는다. 마지막과 처음도 이어서 끊김 없이 반복된다."""
    out = parts[0]
    ease = lambda n: (lambda u: u * u * (3 - 2 * u))(np.arange(1, n + 1) / (n + 1))
    for p in parts[1:]:
        w = ease(BLEND).reshape((-1,) + (1,) * (p.ndim - 1))
        out = np.concatenate([out[:-BLEND], out[-BLEND:] * (1 - w) + p[:BLEND] * w, p[BLEND:]])
    w = ease(BLEND).reshape((-1,) + (1,) * (out.ndim - 1))
    return np.concatenate([out[-BLEND:] * (1 - w) + out[:BLEND] * w, out[BLEND:-BLEND]])


def main():
    repo = Path(sys.argv[1])
    session = repo / "experiments/realplay/results/20261018_212037_P1"
    predict = load_model(repo / "tools/pose_classifier_seq_len4.keras")
    with gzip.open(session / "frames.jsonl.gz", "rt") as f:
        rows = [r for r in map(json.loads, f) if r["k"] == "a"]
    t = np.array([r["t"] for r in rows])
    x = np.array([r["d"] for r in rows], dtype=float)
    cues = {(r["block"], r["idx"]): r for r in csv.DictReader(open(session / "cues.csv"))}

    clips, probs = [], []
    for block, name, moves, hold in CLIPS:
        cue = cues[block, name]
        want = [CLASSES.index(m) for m in moves]
        start, end = float(cue["t_cue"]) - 0.5, float(cue["t_end"]) + 0.5
        idx = np.where((t >= start) & (t < end))[0]
        p = np.array([predict(x[i - 3:i + 1]) for i in idx])
        on = t[idx[p[:, want].max(1) > 0.8]]
        near = lambda times: [int(np.abs(t[idx] - s).argmin()) for s in times]
        a, b = on[0], on[-1]
        times = np.arange(a - PAD, b + PAD, 1 / RAW)
        pose, prob = x[idx].reshape(-1, 33, 3)[near(times)][:, JOINTS], p[near(times)]
        cut = int(round((b - a - hold) * RAW))  # 멈춰 있는 가운데에서 덜어 낼 프레임 수
        if cut > 0:
            m = int((PAD + hold * 0.55) * RAW)
            w = np.linspace(0, 1, BLEND + 2)[1:-1, None, None]
            u = w[:, :, 0]
            pose = np.concatenate([pose[:m], pose[m:m + BLEND] * (1 - w) + pose[m + cut:m + cut + BLEND] * w, pose[m + cut + BLEND:]])
            prob = np.concatenate([prob[:m], prob[m:m + BLEND] * (1 - u) + prob[m + cut:m + cut + BLEND] * u, prob[m + cut + BLEND:]])
        clips.append(pose)
        probs.append(prob)
        print(name, moves, round(b - a, 2), "s ->", len(pose), "frames")

    # 저장 좌표는 어깨너비로 나눈 값이라 몸을 틀면 온몸이 커진다. 몸통 길이가 늘 같도록 다시 맞춘다.
    for i, pose in enumerate(clips):
        torso = np.hypot(*(pose[:, 7:9].mean(1) - pose[:, 1:3].mean(1))[:, :2].T)
        torso = np.convolve(np.pad(torso, 4, "edge"), np.ones(9) / 9, "valid")
        pose = pose / torso[:, None, None]
        ankle = pose[:, -2:].mean(1, keepdims=True)
        clips[i] = pose - ankle * [1, 1, 0]
    pts, probs = join(clips), join(probs)
    pts = blur(pts, 1.1)

    # 발은 바닥에 고정하고 무릎은 그 절반만 따라간다.
    feet = np.median(pts[:, -2:], 0)
    feet[:, 1] = 0
    off = feet - pts[:, -2:]
    pts[:, -2:] += off
    pts[:, -4:-2, :2] += off[:, :, :2] * 0.5
    shin = np.median(pts[:, -4:-2, 1], 0) * 0.8  # 스쿼트에서 정강이가 지나치게 짧아지는 추정 오차를 막는다
    pts[:, -4:-2, 1] = np.minimum(pts[:, -4:-2, 1], shin)
    # 상체가 옆으로 쏠리는 폭을 반으로 줄인다. 발은 그대로, 위로 갈수록 많이 당기고 팔다리 모양은 유지한다.
    mid = pts[:, 1:3].mean(1)
    pts[:, :, 0] -= (mid[:, :1] - np.median(mid[:, 0])) * 0.5 * np.clip(pts[:, :, 1] / mid[:, 1:2], 0, 1)
    pts *= HEIGHT / -np.median(pts[probs[:, 0] > 0.9][:, 0, 1])

    n = int(len(pts) * FPS / RAW)  # 그림의 프레임 수로 줄인다
    at = np.arange(n) * len(pts) / n
    lo, w = at.astype(int), at % 1
    take = lambda v: (v[lo].T * (1 - w) + v[(lo + 1) % len(v)].T * w).T
    pts, probs = take(pts), take(probs)

    out = dict(fps=FPS, classes=CLASSES, joints=JOINTS,
               points=np.round(pts, 3).tolist(), probs=np.round(probs, 3).tolist())
    path = Path(__file__).with_name("pose_reel.json")
    path.write_text(json.dumps(out, separators=(",", ":")))
    print(n, "frames", round(n / FPS, 1), "s", path.stat().st_size, "bytes")
    print([CLASSES[i] for i in probs.argmax(1)])


main()
