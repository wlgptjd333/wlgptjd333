"""Body Hero 실제 플레이 기록에서 머리 그림에 쓸 관절 좌표와 모델 출력을 뽑는다.

    pip install numpy h5py
    python3 scripts/extract_pose_reel.py <body-hero 저장소 경로>

- 좌표: 플레이 중 저장된 MediaPipe Pose 관절 33개 (experiments/realplay, 2026-10-18)
- 확률: 게임에 들어 있는 분류 모델(tools/pose_classifier_seq_len4.keras)을 같은 기록에 다시 돌린 값
- 편집: 준비 자세에서 시작해 준비 자세로 돌아오는 기록만 골라 잇고, 팔을 뻗은 채 멈춰 있는 가운데는 덜어 냈다.
- 3D: 관절이 향한 방향(x, y, 깊이)만 가져와 비율이 일정한 사람 골격에 옮긴다. 모션 캡처에서 쓰는 방식과 같다.
  발은 바닥에 고정하고 무릎은 엉덩이와 발목 위치로 계산한다. 옆으로 쏠리는 폭과 떨림은 줄였다. 모델 입력에는 쓰지 않는다.
결과는 scripts/pose_reel.json. 그림은 render_hero.py가 이 파일로 만든다.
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
# 모델이 앞뒤로 다른 동작과 헷갈리지 않았고 게임도 맞게 판정한 기록만 쓴다
CLIPS = [("combo", "combo-4", ("punch_l", "punch_r"), 2.0), ("cued", "cued-44", ("upper_r",), 0.45),
         ("cued", "cued-20", ("guard",), 0.6), ("cued", "cued-18", ("upper_l",), 0.45), ("cued", "cued-36", ("squat",), 0.9)]
RAW = 30
PAD = 0.38   # 동작 앞뒤 준비 자세(초)
BLEND = 5    # 이음매를 겹쳐 잇는 프레임 수(30 FPS 기준)
DEPTH = 0.42  # MediaPipe 깊이 배율. 이 값에서 팔 길이가 모든 프레임에서 가장 일정하다
# 골격 치수(m)
SPINE, SHOULDER, HIP, UPPER, FORE, THIGH, SHIN, ANKLE = 0.47, 0.185, 0.095, 0.285, 0.255, 0.43, 0.42, 0.085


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


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def retarget(fast, slow, rest):
    """관절 방향을 일정한 골격에 옮긴다. 팔은 fast(빠른 움직임 유지), 몸통은 slow(떨림 제거)."""
    n = len(fast)
    hip, sho = slow[:, 23:25].mean(1), slow[:, 11:13].mean(1)
    leg = THIGH + SHIN
    x = (hip[:, 0] - np.median(hip[rest, 0])) * SPINE * 0.7
    y = ANKLE + leg * 0.965 * np.minimum(hip[:, 1] / np.median(hip[rest, 1]), 1.02)
    squat = np.clip(1 - y / np.median(y), 0, 1)
    pelvis = np.stack([x, y, -0.35 * squat], 1)
    up = sho - hip
    up = unit(np.stack([(up[:, 0] - np.median(up[rest, 0])) * 0.7, up[:, 1], 0.12 + 1.1 * squat], 1))
    chest = pelvis + up * SPINE
    across = slow[:, 11] - slow[:, 12]  # 화면 오른쪽이 +x
    across = unit(across - np.median(across[rest], 0) * [0, 1, 0.5])
    line = unit((slow[:, 23] - slow[:, 24]) * [1, 1, 0.5] + across * 0.3)
    front = unit(np.cross(across, up))
    look = unit(front * 0.45 + [0, 0, 1])  # 시선은 상대(카메라)에 둔다
    out = dict(pelvis=pelvis, chest=chest, head=chest + up * 0.13 + np.array([0, 0.09, 0]) + look * 0.035, look=look, front=front)
    for side, s, e, w, i, k, h, a, sign in (("r", 11, 13, 15, 19, 17, 23, 27, 1), ("l", 12, 14, 16, 20, 18, 24, 28, -1)):
        shoulder = chest + across * SHOULDER * sign - up * 0.045
        d1, d2 = unit(fast[:, e] - fast[:, s]), unit(fast[:, w] - fast[:, e])
        elbow = shoulder + d1 * UPPER
        wrist = elbow + d2 * FORE
        grip = unit(d2 + unit(slow[:, i] - slow[:, w]) * 0.25)  # 글러브가 향하는 쪽: 팔뚝 방향에 손 방향을 조금 섞는다
        thumb = slow[:, i] - slow[:, k] + np.array([-0.05 * sign, 0.06, 0])
        thumb = unit(thumb - grip * (thumb * grip).sum(1, keepdims=True))
        out |= {f"shoulder_{side}": shoulder, f"elbow_{side}": elbow, f"wrist_{side}": wrist, f"grip_{side}": grip, f"thumb_{side}": thumb}
        foot = np.median(slow[:, a], 0)
        ankle = np.tile([foot[0] * SPINE * 1.15, ANKLE, 0.07 * -sign], (n, 1))
        root = pelvis + line * HIP * sign - [0, 0.03, 0]
        # 두 마디 IK: 무릎은 앞쪽, 조금 바깥쪽으로 굽는다
        v = ankle - root
        d = np.minimum(np.linalg.norm(v, axis=1, keepdims=True), leg * 0.999)
        t = (THIGH**2 - SHIN**2 + d**2) / (2 * d)
        v = unit(v)
        pole = np.array([0.45 * sign, 0, 1.0])
        pole = unit(pole - v * (v @ pole)[:, None])
        knee = root + v * t + pole * np.sqrt(np.maximum(THIGH**2 - t**2, 0))
        out |= {f"hip_{side}": root, f"knee_{side}": knee, f"ankle_{side}": ankle}
    return out


def main():
    repo = Path(sys.argv[1])
    session = repo / "experiments/realplay/results/20261018_212037_P1"
    predict = load_model(repo / "tools/pose_classifier_seq_len4.keras")
    with gzip.open(session / "frames.jsonl.gz", "rt") as f:
        rows = [r for r in map(json.loads, f) if r["k"] == "a"]
    t = np.array([r["t"] for r in rows])
    x = np.array([r["d"] for r in rows], dtype=float)
    cues = {(r["block"], r["idx"]): r for r in csv.DictReader(open(session / "cues.csv"))}

    clips, probs, acts = [], [], []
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
        pose, prob = x[idx].reshape(-1, 33, 3)[near(times)], p[near(times)]
        cut = int(round((b - a - hold) * RAW))  # 멈춰 있는 가운데에서 덜어 낼 프레임 수
        if cut > 0:
            m = int((PAD + hold * 0.55) * RAW)
            w = np.linspace(0, 1, BLEND + 2)[1:-1, None, None]
            u = w[:, :, 0]
            pose = np.concatenate([pose[:m], pose[m:m + BLEND] * (1 - w) + pose[m + cut:m + cut + BLEND] * w, pose[m + cut + BLEND:]])
            prob = np.concatenate([prob[:m], prob[m:m + BLEND] * (1 - u) + prob[m + cut:m + cut + BLEND] * u, prob[m + cut + BLEND:]])
        clips.append(pose)
        probs.append(prob)
        acts.append(prob * np.isin(np.arange(len(CLASSES)), want))  # 이 기록에서 실제로 한 동작만 남긴 확률
        print(name, moves, round(b - a, 2), "s ->", len(pose), "frames")

    # 저장 좌표는 어깨너비로 나눈 값이라 몸을 틀면 온몸이 커진다. 몸통 길이가 늘 1이 되게 다시 맞춘다.
    for i, pose in enumerate(clips):
        torso = np.hypot(*(pose[:, 23:25].mean(1) - pose[:, 11:13].mean(1))[:, :2].T)
        torso = np.convolve(np.pad(torso, 4, "edge"), np.ones(9) / 9, "valid")
        pose = pose / torso[:, None, None] * [1, -1, -DEPTH]  # 위가 +y, 카메라 쪽이 +z
        clips[i] = pose - pose[:, 27:29].mean(1, keepdims=True) * [1, 1, 0]
    pts, probs, acts = join(clips), join(probs), join(acts)
    rest = probs[:, 0] > 0.9
    rig = retarget(blur(pts, 1.0), blur(pts, 2.2), rest)

    out = dict(fps=RAW, classes=CLASSES, probs=np.round(probs, 3).tolist(), acts=np.round(acts, 3).tolist(),
               bones=list(rig), rig=np.round(np.stack(list(rig.values()), 1), 4).tolist())
    path = Path(__file__).with_name("pose_reel.json")
    path.write_text(json.dumps(out, separators=(",", ":")))
    print(len(pts), "frames", round(len(pts) / RAW, 1), "s", path.stat().st_size, "bytes")
    print([CLASSES[i] for i in probs.argmax(1)])


main()
