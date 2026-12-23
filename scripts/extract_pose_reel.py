"""Body Hero 실제 플레이 기록에서 머리 그림에 쓸 관절 좌표와 모델 출력을 뽑는다.

    pip install numpy h5py
    python3 scripts/extract_pose_reel.py <body-hero 저장소 경로>

- 좌표: 플레이 중 저장된 MediaPipe Pose 관절 33개 (experiments/realplay, 2026-10-18)
- 확률: 게임에 들어 있는 분류 모델(tools/pose_classifier_seq_len4.keras)을 같은 기록에 다시 돌린 값
- 편집: 지시 동작 6개의 앞뒤를 잘라 잇고, 오래 멈춰 있는 가운데는 덜어 냈다. 이음매 3프레임만 보간했다.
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
CLIPS = ["cued-16", "cued-4", "cued-39", "cued-18", "cued-20", "cued-6"]
JOINTS = [0, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28]
FPS = 15
PAD, HOLD = 0.33, 0.75  # 동작 앞뒤 여유(초), 동작을 보여 줄 최대 길이(초)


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


def main():
    repo = Path(sys.argv[1])
    session = repo / "experiments/realplay/results/20261018_212037_P1"
    predict = load_model(repo / "tools/pose_classifier_seq_len4.keras")
    with gzip.open(session / "frames.jsonl.gz", "rt") as f:
        rows = [r for r in map(json.loads, f) if r["k"] == "a"]
    t = np.array([r["t"] for r in rows])
    x = np.array([r["d"] for r in rows], dtype=float)
    cues = {r["idx"]: r for r in csv.DictReader(open(session / "cues.csv"))}

    pts, probs, joins = [], [], []
    for clip in CLIPS:
        cue = cues[clip]
        k = CLASSES.index(cue["cue"])
        idx = np.where((t >= float(cue["t_cue"])) & (t < float(cue["t_end"])))[0]
        p = np.array([predict(x[i - 3:i + 1]) for i in idx])
        on = t[idx[p[:, k] > 0.8]]
        a, b = on[0], on[-1]
        times = np.arange(a - PAD, b + PAD, 1 / FPS)
        times = times[(times < a + HOLD - 0.25) | (times > b - 0.25)]
        near = [int(np.abs(t[idx] - s).argmin()) for s in times]
        lm = x[idx[near]].reshape(-1, 33, 3)[:, JOINTS]
        joins.append(len(pts))
        pts += list(lm)
        probs += list(p[near])
    pts, probs = np.array(pts), np.array(probs)

    # 저장 좌표는 어깨 중심 기준이라 스쿼트 때 다리가 올라온다. 발목을 바닥에 맞춰 몸이 내려가게 한다.
    ankle = pts[:, -2:, 1].mean(1)
    pts[:, :, 1] -= ankle[:, None]
    # 화면 떨림만 줄이는 3프레임 평균 (모델 입력에는 쓰지 않음)
    n = len(pts)
    smooth = sum(w * pts[np.arange(n) + d - n * (np.arange(n) + d >= n)] for d, w in ((-1, .25), (0, .5), (1, .25)))
    for j in joins:  # 이음매 (맨 끝과 맨 처음도 잇는다)
        a, b = smooth[(j - 2) % n], smooth[(j + 2) % n]
        for s in (-1, 0, 1):
            smooth[(j + s) % n] = a + (b - a) * (s + 2) / 4
    out = dict(fps=FPS, classes=CLASSES, joints=JOINTS,
               points=np.round(smooth, 3).tolist(), probs=np.round(probs, 3).tolist())
    path = Path(__file__).with_name("pose_reel.json")
    path.write_text(json.dumps(out, separators=(",", ":")))
    print(n, "frames", round(n / FPS, 1), "s", path.stat().st_size, "bytes",
          "y range", smooth[:, :, 1].min().round(2), smooth[:, :, 1].max().round(2),
          "x range", smooth[:, :, 0].min().round(2), smooth[:, :, 0].max().round(2),
          "z wrists", smooth[:, 5:7, 2].min().round(2), smooth[:, 5:7, 2].max().round(2))
    print([CLASSES[i] for i in probs.argmax(1)])


main()
