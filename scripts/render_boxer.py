"""실제 플레이 기록(pose_reel.json)을 3D 복서로 렌더링한다.

    pip install bpy numpy          # Blender 엔진
    pip download anny --no-deps    # 인체 데이터(MakeHuman, CC0). 압축을 풀어 anny/data/mpfb2 경로를 넘긴다
    python3 scripts/render_boxer.py <mpfb2 경로> <출력 폴더> [시작 끝 간격] [--size 900] [--samples 32]

관절이 향한 방향과 타이밍은 기록에서 가져오고, 뼈 길이는 인체 모델의 것을 쓴다.
보기 좋게 다듬은 곳: 쉬는 손의 가드, 펀치가 향하는 높이, 어퍼컷의 팔꿈치 각도(arm_dirs).
얼굴은 특정 인물이 아니라 SHAPE 값으로 만든 가상의 얼굴이다. 출력은 배경이 투명한 PNG.
"""
import argparse
import gzip
import json
import math
from pathlib import Path

import bpy
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("data", type=Path)
ap.add_argument("out", type=Path)
ap.add_argument("frames", type=int, nargs="*")
ap.add_argument("--size", type=int, default=900, help="세로 픽셀")
ap.add_argument("--samples", type=int, default=32)
ap.add_argument("--shot", default="hero", choices=["hero", "face"])
A = ap.parse_args()

REEL = json.loads(Path(__file__).with_name("pose_reel.json").read_text())
RIG = {n: np.array(REEL["rig"])[:, i] for i, n in enumerate(REEL["bones"])}
N = len(REEL["rig"])
unit = lambda v: v / np.linalg.norm(v)


# ---------- 인체 ----------
# 얼굴과 체형 조형. (항목, 세기) — 짝이 있는 항목은 좌우에 같이 적용한다
SHAPE = {
    # 얼굴: 갸름하고 단정하게. 눈 크기와 입은 아래 simplify()에서 한 번 더 다듬는다
    "head/head-oval": .5, "head/head-scale-horiz-decr": .55, "head/head-fat-decr": .1,
    "chin/chin-width-decr": .45, "chin/chin-triangle": .35, "chin/chin-prominent-incr": .3, "chin/chin-bones-incr": .1,
    "cheek/l-cheek-volume-decr": .1,
    "eyes/l-eye-corner2-up": .3, "eyes/l-eye-epicanthus-out": .4, "eyes/l-eye-bag-decr": .8, "eyes/l-eye-height2-incr": .4, "eyes/l-eye-height3-incr": .3,
    "expression/units/asian/eye-left-opened-up": .35, "expression/units/asian/eye-right-opened-up": .35,
    "eyebrows/eyebrows-trans-down": .3,
    "nose/nose-scale-horiz-decr": .6, "nose/nose-volume-decr": .6, "nose/nose-point-width-decr": .5, "nose/nose-flaring-decr": .8,
    "nose/nose-width2-decr": .4, "nose/nose-scale-vert-decr": .4, "nose/nose-greek-incr": .15, "nose/nose-point-up": .2,
    "mouth/mouth-trans-backward": .5, "mouth/mouth-scale-depth-decr": .5, "mouth/mouth-angles-up": .35, "mouth/mouth-cupidsbow-incr": .3, "mouth/mouth-upperlip-height-decr": .45, "mouth/mouth-lowerlip-height-decr": .35, "mouth/mouth-lowerlip-volume-decr": .3,
    # 몸
    "neck/neck-scale-horiz-incr": .35, "neck/measure-neck-circ-incr": .2, "torso/torso-vshape-incr": .25,
    "torso/torso-muscle-pectoral-incr": .8, "torso/torso-muscle-dorsi-incr": .4, "torso/measure-shoulder-dist-incr": .35,
}


UV = {}


def load_body():
    verts, uvs, faces, group = [], [], {}, None
    for ln in open(A.data / "3dobjs/base.obj"):
        t = ln.split()
        if not t:
            continue
        if t[0] == "v":
            verts.append([float(x) for x in t[1:4]])
        elif t[0] == "vt":
            uvs.append([float(x) for x in t[1:3]])
        elif t[0] == "g":
            group = t[1]
        elif t[0] == "f":
            c = [[int(k) - 1 for k in x.split("/")[:2]] for x in t[1:]]
            faces.setdefault(group, []).append([k[0] for k in c])
            UV.update({k[0]: uvs[k[1]] for k in c})
    v = np.array(verts)

    def add(path, w):
        for ln in gzip.open(A.data / f"targets/{path}.target.gz", "rt"):
            t = ln.split()
            if len(t) == 4 and t[0] != "#":
                v[int(t[0])] += w * np.array([float(x) for x in t[1:]])

    for name, w in (("asian-male-young", 1), ("universal-male-young-maxmuscle-averageweight", 1.0),
                    ("proportions/male-young-maxmuscle-averageweight-idealproportions", .7)):
        add(f"macrodetails/{name}", w)
    for name, w in SHAPE.items():
        add(name, w)
        if "/l-" in name:
            add(name.replace("/l-", "/r-"), w)
    return v, faces


V, FACES = load_body()


BODY_IDX = np.array(sorted({i for f in FACES["body"] for i in f}))


def mask(name):
    """MakeHuman 부위 마스크(UV 이미지)를 정점 값으로 읽는다."""
    im = bpy.data.images.load(str(A.data / f"textures/mpfb_{name}.jpg"))
    w, h = im.size
    px = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)[..., 0]
    out = np.zeros(len(V))
    for i in BODY_IDX:
        u, v = UV[i]
        out[i] = px[min(h - 1, int(v * h)), min(w - 1, int(u * w))]
    return out


def simplify(v, eyes=1.32, mouth=1.06):
    """눈과 입의 크기를 다듬는다. 중심에서 멀어질수록 효과가 부드럽게 사라진다."""
    v = v.copy()

    def swell(c, r, k):
        d = np.linalg.norm((v - c) / r, axis=1)
        w = np.clip(1 - d, 0, 1)
        w = w * w * (3 - 2 * w)
        w = np.minimum(1, w * 2)
        v[:] = c + (v - c) * (1 + (k - 1) * w[:, None])

    for s_ in "lr":
        e = v[sorted({i for f in FACES[f"helper-{s_}-eye"] for i in f})]
        swell((e.max(0) + e.min(0)) / 2, np.array([.034, .030, .034]), eyes)
    lips = v[mask("lips") > .5]
    swell((lips.max(0) + lips.min(0)) / 2, np.array([.050, .034, .05]), mouth)
    return v

SKEL = json.loads((A.data / "rigs/standard/rig.game_engine.json").read_text())
SKEL = SKEL.get("bones", SKEL)
WEIGHTS = json.loads((A.data / "rigs/standard/weights.game_engine.json").read_text())["weights"]


def anchor(p):
    if p["strategy"] == "CUBE":
        return V[sorted({i for f in FACES[p["cube_name"]] for i in f})].mean(0)
    idx = p.get("vertex_indices") or [p["vertex_index"]]
    return V[idx].mean(0)


V = simplify(V * 0.1)  # m
HEAD0 = {b: anchor(d["head"]) for b, d in SKEL.items()}
TAIL0 = {b: anchor(d["tail"]) for b, d in SKEL.items()}
FLOOR = V[[i for f in FACES["body"] for i in f], 1].min()
BONES = list(SKEL)
W = np.zeros((len(V), len(BONES)))
for bone, pairs in WEIGHTS.items():
    if bone in SKEL:
        for i, w in pairs:
            W[i, BONES.index(bone)] = w
W /= np.maximum(W.sum(1, keepdims=True), 1e-9)


def frame(d, h):
    """방향 d와 굽힘 축 h로 만든 회전 틀."""
    d = unit(d)
    h = unit(h - d * (h @ d))
    return np.stack([d, h, np.cross(d, h)], 1)


def slerp(a, b, t):
    """두 회전 사이. 가까운 회전만 다루므로 선형으로 섞고 다시 직교화한다."""
    u, _, vt = np.linalg.svd(a * (1 - t) + b * t)
    return u @ vt


def yaw(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


PROBS = np.array(REEL["probs"])
CLS = REEL["classes"]


def ease(names, sigma=2.5):
    """동작 확률을 부드러운 0~1 곡선으로 바꾼다. 처음과 끝도 이어진다."""
    p = PROBS[:, [CLS.index(n) for n in names]].sum(1)
    k = np.exp(-.5 * (np.arange(-9, 10) / sigma) ** 2)
    p = np.convolve(np.pad(p, 9, "wrap"), k / k.sum(), "valid")
    p = np.clip((p - .08) / .6, 0, 1)
    return p * p * (3 - 2 * p)


PUNCH = {"r": ease(["punch_r"]), "l": ease(["punch_l"])}
UPPER = {"r": ease(["upper_r"]), "l": ease(["upper_l"])}
ACT = {"r": ease(["punch_r", "upper_r"]), "l": ease(["punch_l", "upper_l"])}


def arm_dirs(f, s, chest, head):
    """기록된 팔 방향. 치지 않는 손은 턱 앞 가드 쪽으로 끌어올린다."""
    g = {k: RIG[f"{k}_{s}"][f] for k in ("shoulder", "elbow", "wrist", "grip", "thumb")}
    sign = 1 if s == "r" else -1
    d1, d2 = unit(g["elbow"] - g["shoulder"]), unit(g["wrist"] - g["elbow"])
    w = .8 * (1 - ACT[s][f])
    lead = .12 if s == "l" else 0  # 앞손은 조금 더 앞에
    base = slerp(chest, head, .55)  # 몸이 돌아도 가드는 얼굴 앞에 남는다
    g1, g2 = base @ unit([.10 * sign, -.86, .46 + lead]), base @ unit([-.36 * sign, .80, .50 + lead])
    d1, d2 = unit(d1 * (1 - w) + g1 * w), unit(d2 * (1 - w) + g2 * w)
    # 어퍼컷은 팔꿈치를 굽힌 채 올려친다
    u = .78 * UPPER[s][f] * np.clip((d2[1] - .2) / .5, 0, 1)
    d1, d2 = unit(d1 * (1 - u) + np.array([.10 * sign, -.42, .90]) * u), unit(d2 * (1 - u) + np.array([-.22 * sign, .92, .34]) * u)
    # 뻗는 순간에는 주먹이 상대(카메라)의 얼굴 높이로 곧게 가게 모은다
    reach = np.clip(((g["wrist"] - g["shoulder"])[2] / .54 - .50) / .28, 0, 1)
    k = PUNCH[s][f] * reach * reach * (3 - 2 * reach)
    aim_at = unit(np.array([.16, 1.50, 1.45]) - g["shoulder"] - [0, 1.40 - RIG["chest"][f][1], 0])
    d1, d2 = unit(d1 * (1 - .80 * k) + aim_at * .80 * k), unit(d2 * (1 - .92 * k) + aim_at * .92 * k)
    grip = unit(d2 + (g["grip"] - unit(g["wrist"] - g["elbow"])) * .5 * (1 - w) * (1 - k))
    # 가드에서는 엄지가 얼굴 쪽, 뻗은 주먹은 손등이 위로 오게 돈다
    inward = np.array([-sign, 0, 0.0])
    guard, hit = unit(inward * .75 + [0, .1, -.65]), unit(inward + [0, .25, 0])
    up = np.clip((d2[1] - .45) / .4, 0, 1)  # 어퍼컷은 손바닥이 몸 쪽
    hit = unit(hit * (1 - up) + np.array([sign * .8, 0, .2]) * up)
    thumb = guard * w / .8 + hit * (1 - w / .8)
    return d1, d2, grip, unit(thumb - grip * (thumb @ grip))


def pose(f):
    """뼈마다 (회전, 머리 위치). 화면 오른쪽(+x)이 모델의 _l 쪽이다."""
    g = {k: v[f] for k, v in RIG.items()}
    up, front = unit(g["chest"] - g["pelvis"]), unit(g["front"])
    chest = np.stack([unit(np.cross(up, front)), up, unit(np.cross(np.cross(up, front), up))], 1)
    line = unit(g["hip_r"] - g["hip_l"])
    pelvis = slerp(np.stack([line, unit(up * .3 + [0, 1, 0]), unit(np.cross(line, up * .3 + [0, 1, 0]))], 1), chest, .35)
    pelvis = np.linalg.qr(pelvis)[0] * np.sign(np.diag(np.linalg.qr(pelvis)[1]))
    R, P = {}, {}
    leg = np.linalg.norm(HEAD0["calf_l"] - HEAD0["thigh_l"]) + np.linalg.norm(HEAD0["foot_l"] - HEAD0["calf_l"])
    rest_y = np.median(RIG["pelvis"][:, 1])
    hip_y = HEAD0["foot_l"][1] - FLOOR + leg * .955 * g["pelvis"][1] / rest_y
    P["pelvis"] = np.array([g["pelvis"][0], hip_y + (HEAD0["pelvis"] - HEAD0["thigh_l"])[1], g["pelvis"][2]])
    R["pelvis"] = pelvis
    look = unit(g["look"] + [0, -.16, 0])
    head = np.stack([unit(np.cross([0, 1, 0], look)), np.zeros(3), look], 1)
    head[:, 1] = np.cross(head[:, 2], head[:, 0])
    R |= {"spine_01": slerp(pelvis, chest, .35), "spine_02": slerp(pelvis, chest, .7), "spine_03": chest, "neck_01": slerp(chest, head, .5), "head": head}

    def place(b):
        p = SKEL[b]["parent"]
        if p and b not in P:
            if p not in P:
                place(p)
            P[b] = P[p] + R[p] @ (HEAD0[b] - HEAD0[p])

    P["Root"], R["Root"] = np.zeros(3), np.eye(3)
    for s, m, sign in (("r", "l", 1), ("l", "r", -1)):
        d1, d2, g[f"grip_{s}"], g[f"thumb_{s}"] = arm_dirs(f, s, chest, head)
        R[f"clavicle_{m}"] = slerp(chest, chest @ frame([1, 0, 0], [0, 0, 1]), 0)
        # 팔을 앞이나 위로 뻗으면 어깨뼈도 조금 따라간다
        reach = chest.T @ d1
        lift, push = .30 * max(0, reach[1] + .55), .28 * max(0, reach[2])
        c = unit(np.array([sign, lift, push]))
        axis = np.cross([sign, 0, 0], c)
        ang = math.asin(min(1, np.linalg.norm(axis)))
        if ang > 1e-4:
            k = unit(axis)
            K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
            R[f"clavicle_{m}"] = chest @ (np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K)
        u0, f0 = HEAD0[f"lowerarm_{m}"] - HEAD0[f"upperarm_{m}"], HEAD0[f"hand_{m}"] - HEAD0[f"lowerarm_{m}"]
        h0 = np.cross(u0, f0)
        h = np.cross(d1, d2)
        h = h + unit(np.cross(d1, [0, .4, 1])) * .12
        R[f"upperarm_{m}"] = frame(d1, h) @ frame(u0, h0).T
        R[f"lowerarm_{m}"] = frame(d2, h) @ frame(f0, h0).T
        R[f"hand_{m}"] = R[f"lowerarm_{m}"]
        # 다리: 발목을 바닥에 고정하고 엉덩이 위치에서 무릎을 계산한다
        place(f"thigh_{m}")
        a = np.array([sign * .19, HEAD0[f"foot_{m}"][1] - FLOOR, -.12 * sign])
        turn = yaw(sign * 16 + (6 if sign > 0 else -4))
        twist = math.degrees(math.atan2(chest[2, 0], chest[0, 0]))  # 상체가 도는 만큼 뒷발 뒤꿈치를 든다
        heel = np.clip((-twist if sign > 0 else 0) / 60, 0, .5) if sign > 0 else 0
        a = a + [0, heel * .10, heel * .04]
        root = P[f"thigh_{m}"]
        l1, l2 = np.linalg.norm(HEAD0[f"calf_{m}"] - HEAD0[f"thigh_{m}"]), np.linalg.norm(HEAD0[f"foot_{m}"] - HEAD0[f"calf_{m}"])
        v = a - root
        dist = min(np.linalg.norm(v), (l1 + l2) * .998)
        v = unit(v)
        t = (l1**2 - l2**2 + dist**2) / (2 * dist)
        pole = turn @ np.array([0, 0, 1.0])
        pole = unit(pole - v * (v @ pole))
        knee = root + v * t + pole * math.sqrt(max(l1**2 - t**2, 0))
        d1, d2 = unit(knee - root), unit(a - knee)
        hinge = np.cross(pole, v)
        t0, s0 = HEAD0[f"calf_{m}"] - HEAD0[f"thigh_{m}"], HEAD0[f"foot_{m}"] - HEAD0[f"calf_{m}"]
        R[f"thigh_{m}"] = frame(d1, hinge) @ frame(t0, np.array([1.0, 0, 0])).T
        R[f"calf_{m}"] = frame(d2, hinge) @ frame(s0, np.array([1.0, 0, 0])).T
        P[f"calf_{m}"], P[f"foot_{m}"] = knee, a
        pitch = np.array([[1, 0, 0], [0, math.cos(heel), -math.sin(heel)], [0, math.sin(heel), math.cos(heel)]])
        R[f"foot_{m}"], R[f"ball_{m}"] = turn @ pitch, turn
    for b in BONES:
        if b not in R:  # 손가락
            p = SKEL[b]["parent"]
            while p not in R:
                p = SKEL[p]["parent"]
            R[b] = R[p]
    for b in BONES:
        place(b)
    return R, P, g


def skin(R, P):
    out = np.zeros_like(V)
    for i, b in enumerate(BONES):
        m = W[:, i] > 0
        out[m] += W[m, i:i + 1] * ((V[m] - HEAD0[b]) @ R[b].T + P[b])
    return out


# ---------- Blender ----------
to_b = lambda p: np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)  # y 위 → z 위
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.preferences.addon_enable(module="cycles")
scene = bpy.context.scene


def material(name, color, rough, metal=0.0, coat=0.0, sss=0.0, bump=0.0, scale=300):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = m.node_tree.nodes["Principled BSDF"]
    n.inputs["Base Color"].default_value = (*color, 1)
    n.inputs["Roughness"].default_value = rough
    n.inputs["Metallic"].default_value = metal
    n.inputs["Coat Weight"].default_value = coat
    n.inputs["Coat Roughness"].default_value = .25
    if sss:
        n.inputs["Subsurface Weight"].default_value = sss
        n.inputs["Subsurface Radius"].default_value = (.02, .008, .004)
    if bump:
        noise, b = m.node_tree.nodes.new("ShaderNodeTexNoise"), m.node_tree.nodes.new("ShaderNodeBump")
        noise.inputs["Scale"].default_value = scale
        b.inputs["Strength"].default_value = bump
        b.inputs["Distance"].default_value = .002
        m.node_tree.links.new(noise.outputs[0], b.inputs["Height"])
        m.node_tree.links.new(b.outputs[0], n.inputs["Normal"])
    return m


def mesh(name, verts, faces, mat, subdiv=1, solid=0.0):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts.tolist(), [], faces)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    me.materials.append(mat)
    if solid:
        md = ob.modifiers.new("solid", "SOLIDIFY")
        md.thickness, md.offset = solid, 1
    if subdiv:
        md = ob.modifiers.new("sub", "SUBSURF")
        md.levels = md.render_levels = subdiv
    return ob


SKIN = material("skin", (.44, .245, .160), .50, sss=.05, bump=.10, scale=700)
SKIN.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .38
CLOTH = material("shorts", (.016, .018, .026), .80, bump=.25, scale=700)


def folds(m):
    """천이 세로로 접힌 주름."""
    t = m.node_tree
    tc, mp, nz, b = (t.nodes.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeBump"))
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 1, 2
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = .9, .012
    t.links.new(tc.outputs["Generated"], mp.inputs[0])
    mp.inputs["Scale"].default_value = (13, 9, 1.6)
    t.links.new(mp.outputs[0], nz.inputs["Vector"])
    t.links.new(nz.outputs[0], b.inputs["Height"])
    t.links.new(b.outputs[0], t.nodes["Bump"].inputs["Normal"])


folds(CLOTH)
BAND = material("band", (.75, .03, .02), .5)
LEATHER = material("glove", (.62, .016, .012), .30, coat=.5, bump=.10, scale=160)
CUFF = material("cuff", (.80, .80, .78), .55)
BOOT = material("boot", (.022, .024, .032), .62, bump=.15, scale=500)
SOLE = material("sole", (.75, .75, .73), .6)


class Part:
    """몸에서 떼어 낸 면. 자세가 바뀔 때마다 정점만 갱신한다."""

    def __init__(self, name, faces, mat, push=None, **kw):
        self.idx = np.array(sorted({i for f in faces for i in f}))
        lut = {v: i for i, v in enumerate(self.idx)}
        self.push = push
        self.ob = mesh(name, to_b(V[self.idx]), [[lut[i] for i in f] for f in faces], mat, **kw)

    def update(self, verts, normals):
        p = verts[self.idx]
        if self.push is not None:
            p = p + normals[self.idx] * self.push[self.idx][:, None]
        self.ob.data.vertices.foreach_set("co", to_b(p).ravel())
        self.ob.data.update()


def normals_of(verts, faces):
    n = np.zeros_like(verts)
    q = np.array([f if len(f) == 4 else f + f[-1:] for f in faces])
    fn = np.cross(verts[q[:, 2]] - verts[q[:, 0]], verts[q[:, 3]] - verts[q[:, 1]])
    for k in range(4):
        np.add.at(n, q[:, k], fn)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


BODY, TIGHTS = FACES["body"], FACES["helper-tights"]
handy = W[:, [i for i, b in enumerate(BONES) if any(k in b for k in ("hand", "thumb", "index", "middle", "ring", "pinky"))]].sum(1)
y = V[:, 1] - FLOOR
knee_y, waist_y = HEAD0["calf_l"][1] - FLOOR, HEAD0["spine_01"][1] - FLOOR + .035
hem_y = knee_y + .085
flare = np.interp(y, [hem_y, HEAD0["thigh_l"][1] - FLOOR, waist_y], [.030, .016, .006])
between = lambda faces, lo, hi: [f for f in faces if lo < y[f].mean() < hi and abs(V[f][:, 0]).max() < .30]
armless = lambda faces: [f for f in faces if W[f][:, [BONES.index(b) for b in ("upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r")]].sum() + handy[f].sum() < .5]


def drape(v, w):
    """반바지 통: 허벅지 축에서 수평으로 벌려 밑단으로 갈수록 넓어지는 일자 핏을 만든다."""
    for s_ in "lr":
        a, b = HEAD0[f"thigh_{s_}"], HEAD0[f"calf_{s_}"]
        sg = np.sign(a[0])
        me = v[:, 0] * sg > 0
        t = np.clip((a[1] - .02 - v[:, 1]) / (a[1] - .02 - (hem_y + FLOOR)), 0, 1)
        k = np.clip((a[1] - v[:, 1]) / (a[1] - b[1]), 0, 1)[:, None]
        axis = a + (b - a) * k
        d = v - axis
        d[:, 1] = 0
        rad = np.linalg.norm(d, axis=1, keepdims=True)
        want = .098 + .022 * t[:, None]  # 원통에 가까운 통
        out = axis + d / np.maximum(rad, 1e-6) * np.maximum(rad * 1.04, want)
        m = (t * t * (3 - 2 * t))[:, None] ** .6 * me[:, None]
        nx = v * (1 - m) + out * m
        nx[:, 1] = v[:, 1]
        nx[me, 0] = sg * np.maximum(nx[me, 0] * sg, .003)
        v[me] = nx[me]
        # 밑단은 허벅지만 따라간다
        ti, ci = BONES.index(f"thigh_{s_}"), BONES.index(f"calf_{s_}")
        w[me, ti] += w[me, ci]
        w[me, ci] = 0


def cut(faces, lo, hi, loose=False):
    """면을 복사해 위아래 경계를 lo, hi 높이로 반듯하게 맞춘다."""
    global V, W, y, flare
    pick = [f for f in armless(faces) if y[f].max() > lo and y[f].min() < hi and abs(V[f][:, 0]).max() < .32]
    idx = sorted({i for f in pick for i in f})
    lut = {v: len(V) + i for i, v in enumerate(idx)}
    nv = V[idx].copy()
    nv[:, 1] = np.clip(nv[:, 1], lo + FLOOR, hi + FLOOR)
    nw = W[idx].copy()
    if loose:
        drape(nv, nw)
    V, W = np.vstack([V, nv]), np.vstack([W, nw])
    y = V[:, 1] - FLOOR
    out = [[lut[i] for i in f] for f in pick]
    ALL_FACES.extend(out)
    return out


ALL_FACES = BODY + TIGHTS
shorts, band = cut(TIGHTS, hem_y, waist_y - .02, True), cut(TIGHTS, waist_y - .025, waist_y + .022)
boots, sole = cut(TIGHTS, .012, knee_y * .46), cut(TIGHTS, -.02, .016)
trim = cut(TIGHTS, hem_y - .002, hem_y + .020, True)
flare = np.interp(y, [hem_y, HEAD0["thigh_l"][1] - FLOOR, waist_y], [.004, .012, .006])
PARTS = [
    Part("body", [f for f in BODY if handy[f].mean() < .75], SKIN, subdiv=1),
    Part("shorts", shorts, CLOTH, push=flare, subdiv=2, solid=.004),
    Part("trim", trim, BAND, push=flare + .003, subdiv=2, solid=.004),
    Part("band", band, BAND, push=np.full(len(V), .006), subdiv=2, solid=.005),
    Part("boots", boots, BOOT, push=np.full(len(V), .006), subdiv=2, solid=.004),
    Part("sole", sole, SOLE, push=np.full(len(V), .010), subdiv=1, solid=.004),
]
# ---------- 얼굴 ----------
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

rng = np.random.default_rng(3)


HEAD_V = BODY_IDX[W[BODY_IDX, BONES.index("head")] > .7]
crown = V[HEAD_V, 1].max()
eye = {s: V[sorted({i for f in FACES[f"helper-{s}-eye"] for i in f})] for s in "lr"}
eye_c = {s: (v.max(0) + v.min(0)) / 2 for s, v in eye.items()}
eye_r = {s: (v[:, 0].max() - v[:, 0].min()) / 2 for s, v in eye.items()}
eye_y = eye_c["l"][1]
skull = np.array([0, (crown + eye_y) / 2 - .012, V[HEAD_V, 2].mean()])
LIPS, EARS, MOUTH = mask("lips"), mask("ears"), mask("inside-mouth")


def scalp(p):
    """머리카락이 나는 자리면 0~1. 각도마다 헤어라인 높이가 다르다."""
    d = p - skull
    ang = np.degrees(np.arctan2(np.abs(d[..., 0]), d[..., 2]))
    h = (p[..., 1] - eye_y) / (crown - eye_y)
    line = np.interp(ang, [0, 28, 42, 56, 70, 84, 96, 112, 140, 180], [.56, .57, .50, .40, .14, -.12, .16, .02, -.45, -.55])
    return np.clip((h - line) / .06, 0, 1)


col = np.tile([1.0, 1, 1], (len(V), 1))
hairy = scalp(V) * (EARS < .3) * (W[:, BONES.index("head")] > .5)
col = col * (1 - LIPS[:, None] * [.12, .32, .28])
col = col * (1 - hairy[:, None] * .975) * (1 - MOUTH[:, None] * .93)
inner = np.zeros(len(V))
TREE = BVHTree.FromPolygons([Vector(p) for p in V], BODY)
mouth_y = V[BODY_IDX[LIPS[BODY_IDX] > .5], 1].mean()
for i in HEAD_V:
    x, y_, z = V[i]
    if abs(x) < .034 and abs(y_ - mouth_y) < .022 and z > skull[2]:  # 앞이 입술에 가린 정점만
        inner[i] = TREE.ray_cast(Vector((x, y_, z + .0008)), Vector((0, 0, 1)), .05)[0] is not None
col = col * (1 - inner[:, None] * .95)
body = PARTS[0]
attr = body.ob.data.color_attributes.new("tint", "FLOAT_COLOR", "POINT")
attr.data.foreach_set("color", np.c_[col[body.idx], (1 - np.maximum(inner, MOUTH))[body.idx]].ravel())
nt = SKIN.node_tree
a_, mix = nt.nodes.new("ShaderNodeVertexColor"), nt.nodes.new("ShaderNodeVectorMath")
a_.layer_name, mix.operation = "tint", "MULTIPLY"
bsdf = nt.nodes["Principled BSDF"]
mix.inputs[1].default_value = bsdf.inputs["Base Color"].default_value[:3]
nt.links.new(a_.outputs["Color"], mix.inputs[0])
nt.links.new(mix.outputs[0], bsdf.inputs["Base Color"])
spec = nt.nodes.new("ShaderNodeMath")
spec.operation, spec.inputs[1].default_value = "MULTIPLY", .38
nt.links.new(a_.outputs["Alpha"], spec.inputs[0])
nt.links.new(spec.outputs[0], bsdf.inputs["Specular IOR Level"])

RIGID = []  # 머리에 붙어 같이 움직이는 것들


def on_head(o):
    RIGID.append(o)
    return o


def eye_material():
    m = material("eye", (1, 1, 1), .08, coat=1)
    t = m.node_tree
    tc, nrm, sep, ramp = (t.nodes.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeVectorMath", "ShaderNodeSeparateXYZ", "ShaderNodeValToRGB"))
    nrm.operation = "NORMALIZE"
    t.links.new(tc.outputs["Object"], nrm.inputs[0])
    t.links.new(nrm.outputs[0], sep.inputs[0])
    inv = t.nodes.new("ShaderNodeMath")
    inv.operation, inv.inputs[1].default_value = "MULTIPLY", -1
    t.links.new(sep.outputs["Y"], inv.inputs[0])
    t.links.new(inv.outputs[0], ramp.inputs[0])
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0, (.62, .58, .55, 1)
    e[1].position, e[1].color = 1, (.002, .002, .002, 1)
    for pos, c in ((.868, (.62, .58, .55, 1)), (.880, (.010, .006, .004, 1)), (.925, (.028, .014, .008, 1)), (.968, (.030, .013, .006, 1)), (.973, (.002, .002, .002, 1))):
        k = e.new(pos)
        k.color = c
    t.links.new(ramp.outputs[0], t.nodes["Principled BSDF"].inputs["Base Color"])
    return m


EYE = eye_material()
for s_, c_ in eye_c.items():
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=eye_r[s_], location=(0, 0, 0))
    o = bpy.context.object
    o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    o.data.materials.append(EYE)
    o["offset"] = to_b(c_).tolist()
    on_head(o)

HAIR = material("hair", (.010, .008, .007), .50)
HAIR.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .22

def strands(name, pts, radius):
    """pts: (가닥, 점, 3). 끝으로 갈수록 가늘어진다."""
    n, k, _ = pts.shape
    c = bpy.data.hair_curves.new(name)
    c.add_curves([k] * n)
    c.attributes["position"].data.foreach_set("vector", to_b(pts).ravel().astype(np.float32))
    rad = c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT")
    rad.data.foreach_set("value", np.tile(radius * np.linspace(1, .25, k) ** .7, n).astype(np.float32))
    c.materials.append(HAIR)
    ob = bpy.data.objects.new(name, c)
    scene.collection.objects.link(ob)
    return on_head(ob)


def surface_samples(n):
    """두피에서 고르게 뽑은 뿌리 위치와 법선."""
    tri = np.array([t for f in BODY if W[f, BONES.index("head")].min() > .5 for t in ((f[0], f[1], f[2]), (f[0], f[2], f[-1]))])
    a, b, c = V[tri[:, 0]], V[tri[:, 1]], V[tri[:, 2]]
    cr = np.cross(b - a, c - a)
    area = np.linalg.norm(cr, axis=1)
    keep = (area > 1e-9) & (EARS[tri].max(1) < .3) & (scalp((a + b + c) / 3) > .02)
    a, b, c, cr, area = a[keep], b[keep], c[keep], cr[keep], area[keep]
    i = rng.choice(len(a), n, p=area / area.sum())
    u, v = rng.random((2, n, 1))
    f = u + v > 1
    u, v = np.where(f, 1 - u, u), np.where(f, 1 - v, v)
    p = a[i] + (b[i] - a[i]) * u + (c[i] - a[i]) * v
    ok = rng.random(n) < scalp(p)
    return p[ok], (cr[i] / area[i][:, None])[ok]


def hairdo(n=15000, k=12):
    """옆은 짧게 붙이고, 윗머리는 옆가르마에서 한쪽으로 넘겨 이마를 드러낸 머리."""
    root, nor = surface_samples(n)
    d = root - skull
    edge = np.clip((np.abs(d[:, :1]) - .030) / .035, 0, 1)  # 옆으로 갈수록 짧고 눕는다
    h = np.clip((root[:, 1] - eye_y) / (crown - eye_y), -1, 1)
    top = np.clip((h - .52) / .22, 0, 1)[:, None]
    front = np.clip(d[:, 2:3] / .085, -1, 1)
    side = np.where(root[:, :1] > .034, 1.0, -1.0)  # 가르마는 한쪽으로 치우쳐 있다
    f_ = np.clip(front, 0, 1)
    flow_top = np.c_[side * .9, .15 + .35 * f_, -.25 + .50 * f_]
    flow_side = np.c_[np.zeros(len(root)), np.full(len(root), -.8), np.full(len(root), -.55)]
    flow = flow_top * top + flow_side * (1 - top)
    clump = rng.integers(0, 520, len(root))
    # 가까운 뿌리끼리 한 다발이 되도록 기준점에 배정한다
    seeds = root[rng.choice(len(root), 520, replace=False)]
    clump = np.argmin(((root[:, None] - seeds[None]) ** 2).sum(-1), 1)
    jit = rng.normal(0, .15, (520, 3))[clump] * top + rng.normal(0, .07, (len(root), 3))
    flow = flow + jit
    flow -= nor * (flow * nor).sum(1, keepdims=True)
    flow /= np.linalg.norm(flow, axis=1, keepdims=True)
    length = (.009 + (.044 + .018 * f_) * np.where(side > 0, .55, 1) * top) * (rng.uniform(.8, 1.1, (len(root), 1)) * rng.uniform(.85, 1.15, (520, 1))[clump]) * (1 - .35 * edge * top)
    lift = (.05 + (.75 + .75 * f_) * np.where(side > 0, .35, 1) * top) * rng.uniform(.85, 1.15, (520, 1))[clump] * (1 - .55 * edge * top)
    pts = np.zeros((len(root), k, 3))
    pts[:, 0] = root - nor * .001
    for j in range(1, k):
        t = j / (k - 1)
        dirn = flow * (.35 + t) + nor * lift * (1 - 1.6 * t) + (np.array([0, -.95, 0]) - side * np.array([.45, 0, 0]) * edge) * t**1.6 * top
        dirn /= np.linalg.norm(dirn, axis=1, keepdims=True)
        p = pts[:, j - 1] + dirn * length / (k - 1)
        pts[:, j] = p
    # 다발 끝을 모은다
    centre = np.stack([np.stack([np.bincount(clump, pts[:, j, a], 520) for a in range(3)], 1) / np.maximum(np.bincount(clump, minlength=520), 1)[:, None] for j in range(k)], 1)
    w = (np.linspace(0, 1, k) ** 1.6 * .62)[None, :, None] * top[:, None]
    pts = pts * (1 - w) + centre[clump] * w
    # 두피 속으로 들어간 점을 밀어낸다
    for i in range(len(pts)):
        for j in range(2, k):
            loc, nn, _, dist = TREE.find_nearest(Vector(pts[i, j]))
            if loc is not None:
                q, nn = np.array(loc), np.array(nn)
                g = (pts[i, j] - q) @ nn
                if g < .0015:
                    pts[i, j] += nn * (.0015 - g)
    return strands("hair", pts, .00030)


def front_of(x, y):
    hit = TREE.ray_cast(Vector((x, y, skull[2] + .3)), Vector((0, 0, -1)))
    return (np.array(hit[0]), np.array(hit[1])) if hit[0] is not None else (None, None)


def brows(n=420):
    """눈썹: 곧게 올라가다 끝에서만 살짝 꺾인다."""
    out = []
    for s_ in "lr":
        c = eye_c[s_]
        sg = np.sign(c[0])
        for _ in range(n):
            t = rng.random()
            x = abs(c[0]) - .0165 + .040 * t
            y0 = c[1] + .0172 + .0060 * min(1, t / .70) - .0045 * max(0, t - .70) / .30
            half = .0031 * (1 - .75 * t**1.8) * min(1, .55 + t * 4)
            p, nn = front_of(sg * x, y0 + rng.uniform(-half, half))
            if p is None:
                continue
            up = .75 * (1 - t) ** 2 + .12 - .55 * max(0, t - .65)
            d = unit(np.array([sg * 1.0, up + rng.normal(0, .12), 0]))
            d = unit(d - nn * (d @ nn))
            L = rng.uniform(.0050, .0078) * (1 - .35 * t)
            out.append([p + nn * (.0002 + .0010 * math.sin(math.pi * q * .8)) + d * L * q for q in np.linspace(0, 1, 5)])
    return strands("brows", np.array(out), .00022)


def lashes(n=70):
    """윗눈꺼풀 선을 따라 짧은 속눈썹. 눈매가 또렷해진다."""
    out = []
    for s_ in "lr":
        lid = V[sorted({i for g in FACES if g.startswith(f"helper-{s_}-eyelashes-2") for f in FACES[g] for i in f})]
        up = lid[lid[:, 1] > eye_c[s_][1] + .002]
        base = up[np.argsort(up[:, 0])]
        for _ in range(n):
            q = base[rng.integers(len(base))] + rng.normal(0, .0004, 3)
            o = unit(q - eye_c[s_])
            d = unit(o + np.array([0, .35, .2]))
            out.append([q + d * .0011 * t + np.array([0, .0016 * t * t, 0]) for t in np.linspace(0, 1, 5)])
    return strands("lashes", np.array(out), .00016)


hairdo()
brows()
lashes()


def glove(name, mirror):
    """덩어리를 합쳐 다듬은 복싱 글러브. +x가 주먹 방향, +y가 엄지 쪽, +z가 손등."""
    blobs = [((.125, 0, .004), (.082, .070, .066)), ((.150, -.004, -.014), (.060, .066, .060)), ((.075, 0, .004), (.085, .060, .056)),
             ((.020, 0, .002), (.070, .052, .050))]
    blobs += [((.036 + .080 * t, .044 + .006 * t, -.022 - .012 * t), (.036, .027, .030)) for t in np.linspace(0, 1, 6)]  # 엄지
    obs = []
    for loc, rad in blobs:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=1, location=(loc[0], loc[1] * mirror, loc[2]), scale=rad)
        obs.append(bpy.context.object)
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    g = bpy.context.object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    md = g.modifiers.new("remesh", "REMESH")
    md.mode, md.voxel_size, md.use_smooth_shade = "VOXEL", .004, True
    md = g.modifiers.new("smooth", "SMOOTH")
    md.factor, md.iterations = .5, 34
    g.data.materials.clear()
    g.data.materials.append(LEATHER)

    def tube(x0, r0, x1, r1, mat, squash=.94):
        n = 40
        rings = [(x0, r0 * .8), (x0, r0 * .97), (x0 + .004, r0), ((x0 + x1) / 2, (r0 + r1) / 2 * 1.01), (x1 - .004, r1), (x1, r1 * .97), (x1, r1 * .8)]
        vs = np.array([[x, q * math.cos(t), q * squash * math.sin(t)] for x, q in rings for t in np.linspace(0, math.tau, n, False)])
        fs = [[a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i] for a in range(len(rings) - 1) for i in range(n)]
        o = mesh(name + mat.name, vs, fs, mat, subdiv=1)
        o.parent = g

    tube(-.085, .053, .030, .052, LEATHER)
    tube(-.066, .0555, -.012, .0550, CUFF)
    return g


GLOVES = {"r": glove("glove_r", 1), "l": glove("glove_l", -1)}


def show(f):
    R, P, g = pose(f)
    verts = skin(R, P)
    verts_n = normals_of(verts, ALL_FACES)
    for p in PARTS:
        p.update(verts, verts_n)
    M = np.eye(4)
    B = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)  # y 위 → z 위
    M[:3, :3] = B @ R["head"] @ B.T
    M[:3, 3] = to_b(P["head"] - R["head"] @ HEAD0["head"])
    for o in RIGID:
        T = np.eye(4)
        T[:3, 3] = o.get("offset", (0, 0, 0))
        o.matrix_world = Matrix((M @ T).tolist())
    for s, m in (("r", "l"), ("l", "r")):
        x = unit(g[f"grip_{s}"])
        th = unit(g[f"thumb_{s}"] - x * (g[f"thumb_{s}"] @ x))
        sign = 1 if s == "r" else -1
        ax = np.stack([to_b(x), to_b(th) * sign, np.cross(to_b(x), to_b(th) * sign)], 1)
        M = np.eye(4)
        M[:3, :3], M[:3, 3] = ax, to_b(P[f"hand_{m}"])
        GLOVES[s].matrix_world = Matrix(M.tolist())


# ---------- 조명과 카메라 ----------
def light(loc, target, power, size, color=(1, 1, 1), shadow=True):
    d = bpy.data.lights.new("area", "AREA")
    d.energy, d.size, d.color, d.use_shadow = power, size, color, shadow
    o = bpy.data.objects.new("area", d)
    o.location = loc
    aim(o, target)
    scene.collection.objects.link(o)


def aim(o, target):
    o.rotation_euler = (Vector(target) - Vector(o.location)).to_track_quat("-Z", "Y").to_euler()


light((-.9, -2.4, 2.7), (0, 0, 1.35), 165, .8, (1, .95, .90))         # 주광: 왼쪽 위에서 내려와 근육 결을 살린다
light((2.2, -2.0, 1.5), (0, 0, 1.3), 26, 2.0, (.86, .92, 1))          # 보조광: 그림자를 조금만 연다
light((1.5, 1.6, 2.1), (0, 0, 1.4), 150, .6, (.72, .85, 1))    # 윤곽광
light((-1.7, 1.5, 1.8), (0, 0, 1.3), 120, .6, (1, .70, .55))
scene.world = bpy.data.worlds.new("w")
scene.world.color = (.05, .058, .07)

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam)
cam.location = (.36, -3.35, 1.12)
aim(cam, (0, 0, 1.005))
cam.data.lens, cam.data.sensor_width = 57, 36
scene.camera = cam
if A.shot == "face":
    show(A.frames[0])
    c = np.array(RIGID[0].matrix_world.translation + RIGID[1].matrix_world.translation) / 2
    cam.location = c + [.10, -1.5, .0]
    aim(cam, c + [0, 0, -.005])
    cam.data.lens = 150

r = scene.render
r.engine = "CYCLES"
r.resolution_x, r.resolution_y = (A.size if A.shot == 'face' else round(A.size * .72)), A.size
r.film_transparent = True
r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"
r.use_persistent_data = True
scene.cycles.samples = A.samples
scene.cycles.use_denoising = True
scene.cycles.use_adaptive_sampling, scene.cycles.adaptive_threshold = True, .04
scene.cycles.max_bounces = 4
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"

A.out.mkdir(parents=True, exist_ok=True)
start, end, step = (A.frames + [0, N, 1][len(A.frames):])[:3]
for f in range(start, min(end, N), step):
    show(f)
    r.filepath = str(A.out / f"{f:03}.png")
    bpy.ops.render.render(write_still=True)
