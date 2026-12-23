"""실제 플레이 기록(pose_reel.json)으로 움직이는 3D 캐릭터를 렌더링한다.

    pip install bpy numpy
    python3 scripts/render_character.py <캐릭터> <출력 폴더> [시작 끝 간격] [--size 900] [--samples 16]

캐릭터의 형태, 옷, 얼굴은 모두 이 파일과 scripts/character/*.svg에서 직접 만든다. 외부 모델이나 실존 인물, 브랜드는 쓰지 않는다.
움직임은 기록에서 뼈의 방향과 타이밍만 가져와 캐릭터 비율에 맞게 옮긴다.
보기 좋게 다듬은 곳: 쉬는 손의 가드, 펀치가 향하는 높이, 어퍼컷의 팔꿈치 각도(arm_dirs).
좌표는 y가 위, z가 카메라 쪽, +x가 보는 사람의 오른쪽(거울 화면이라 오른손).
"""
import argparse
import json
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument("who", choices=["burger", "kid", "robot", "tiger"])
ap.add_argument("out", type=Path)
ap.add_argument("frames", type=int, nargs="*")
ap.add_argument("--size", type=int, default=900, help="세로 픽셀")
ap.add_argument("--samples", type=int, default=16)
ap.add_argument("--faces", type=Path, default=HERE / "character", help="얼굴과 무늬 PNG 폴더")
A = ap.parse_args()

REEL = json.loads((HERE / "pose_reel.json").read_text())
RIG = {n: np.array(REEL["rig"])[:, i] for i, n in enumerate(REEL["bones"])}
PROBS, CLS, N = np.array(REEL["probs"]), REEL["classes"], len(REEL["rig"])
rng = np.random.default_rng(3)
unit = lambda v: v / np.linalg.norm(v)
B = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)  # y 위 → z 위
to_b = lambda v: np.asarray(v, float) @ B.T

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


# ---------- 동작 ----------
def ease(names, sigma=2.5):
    """동작 확률을 부드러운 0~1 곡선으로 바꾼다. 처음과 끝도 이어진다."""
    p = PROBS[:, [CLS.index(n) for n in names]].sum(1)
    k = np.exp(-.5 * (np.arange(-9, 10) / sigma) ** 2)
    p = np.clip((np.convolve(np.pad(p, 9, "wrap"), k / k.sum(), "valid") - .08) / .6, 0, 1)
    return p * p * (3 - 2 * p)


def slerp(a, b, t):
    u, _, vt = np.linalg.svd(a * (1 - t) + b * t)
    return u @ vt


def basis(right, up):
    """오른쪽과 위 방향으로 만든 회전. 열은 오른쪽, 위, 앞."""
    u = unit(up)
    r = unit(right - u * (right @ u))
    return np.stack([r, u, np.cross(r, u)], 1)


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


# 캐릭터 비율 (m)
HEAD = .50
SHOULDER, HIP = .150, .072
ARM1, ARM2, LEG1, LEG2 = .165, .150, .195, .190
HIP_Y, TORSO, ANKLE = .455, .315, .075


def solve(root, end, l1, l2, pole):
    """두 마디 다리와 팔의 가운데 관절."""
    v = end - root
    d = min(np.linalg.norm(v), (l1 + l2) * .998)
    x = unit(v)
    a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    return root + x * a + unit(pole - x * (pole @ x)) * math.sqrt(max(l1 * l1 - a * a, 0)), root + x * d


def pose(f):
    g = {k: v[f] for k, v in RIG.items()}
    up = unit(g["chest"] - g["pelvis"])
    front = unit(g["front"])
    chest = basis(np.cross(up, front), up)
    line = unit(g["hip_r"] - g["hip_l"])
    pelvis = slerp(basis(line, up * .3 + [0, 1, 0]), chest, .35)
    look = unit(g["look"] + [0, -.04, 0])
    head = slerp(basis(np.cross([0, 1, 0], look), np.cross(look, np.cross([0, 1, 0], look))), np.eye(3), .35)
    drop = g["pelvis"][1] / np.median(RIG["pelvis"][:, 1])
    base = np.array([g["pelvis"][0] * .8, ANKLE + (HIP_Y - ANKLE) * (1 - (1 - drop) * 1.35), g["pelvis"][2] * .8])
    neck = base + up * TORSO
    q = dict(pelvis=base, neck=neck, R_pelvis=pelvis, R_chest=chest, R_head=head, up=up)
    q["head"] = neck + head @ np.array([0, HEAD * .50 + .012, .012])
    for s, sg in (("r", 1), ("l", -1)):
        d1, d2, grip, thumb = arm_dirs(f, s, chest, head)
        sh = neck + chest @ np.array([sg * SHOULDER, -.045, 0])
        # 팔이 짧은 캐릭터라 치는 순간에는 팔을 늘려 뻗는다
        hit, rise = PUNCH[s][f] * np.clip((d2[2] - .3) / .5, 0, 1), UPPER[s][f] * np.clip((d2[1] - .1) / .5, 0, 1)
        long = 1 + 1.25 * hit + .55 * rise
        d2 = unit(d2 + np.array([sg * .15, -.04, 0]) * hit)  # 얼굴을 가리지 않게 옆으로
        hand = sh + d1 * ARM1 * long + d2 * ARM2 * long + np.array([sg * .085, .085, 0]) * rise
        hand = hand + chest @ np.array([sg * .050, .022, 0]) * (1 - ACT[s][f])
        # 머리가 크므로 글러브가 얼굴을 뚫지 않게 바깥으로 민다
        fist = hand + grip * .085
        rel = head.T @ (fist - q["head"])
        rad = np.array([HEAD * .5 + .085, HEAD * .5 + .06, HEAD * .47 + .095])
        k = np.linalg.norm(rel / rad)
        if k < 1:
            out = rel / rad / max(k, .3)
            out[2] = max(out[2], .35)
            hand = hand + (q["head"] + head @ (unit(out) * rad) - fist)
        el, hand = solve(sh, hand, ARM1 * long, ARM2 * long, unit(d1 - d2 * .6 + np.array([sg * .4, -.5, 0])))
        q[s] = dict(sh=sh, el=el, hand=hand, grip=grip, thumb=thumb)
        hp = base + pelvis @ np.array([sg * HIP, -.01, 0])
        an = np.array([sg * .125, ANKLE, -.075 * sg])
        kn, an = solve(hp, an, LEG1, LEG2, np.array([sg * .45, 0, 1.0]))
        q[s].update(hip=hp, knee=kn, ankle=an, toe=sg * 20 + (4 if sg > 0 else -6))
    return q


# ---------- 재질과 도형 ----------
def material(name, color, rough=.5, sss=0.0, glow=0.0, metal=0.0, coat=0.0, image=None, uv="front"):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    n = t.nodes["Principled BSDF"]
    n.inputs["Base Color"].default_value = (*color, 1)
    n.inputs["Roughness"].default_value, n.inputs["Metallic"].default_value = rough, metal
    n.inputs["Coat Weight"].default_value = coat
    if sss:
        n.inputs["Subsurface Weight"].default_value = sss
        n.inputs["Subsurface Radius"].default_value = (.03, .012, .008)
    if glow:
        n.inputs["Emission Color"].default_value, n.inputs["Emission Strength"].default_value = (*color, 1), glow
    if image:
        img, u, mix = t.nodes.new("ShaderNodeTexImage"), t.nodes.new("ShaderNodeUVMap"), t.nodes.new("ShaderNodeMix")
        img.image, img.extension, u.uv_map, mix.data_type = bpy.data.images.load(str(A.faces / f"{image}.png")), "CLIP", uv, "RGBA"
        t.links.new(u.outputs[0], img.inputs[0])
        t.links.new(img.outputs["Alpha"], mix.inputs["Factor"])
        mix.inputs[6].default_value = (*color, 1)
        t.links.new(img.outputs["Color"], mix.inputs[7])
        t.links.new(mix.outputs[2], n.inputs["Base Color"])
        if image.startswith("robot"):
            t.links.new(img.outputs["Color"], n.inputs["Emission Color"])
            t.links.new(img.outputs["Alpha"], n.inputs["Emission Strength"])
    return m


OBJ = {}


def put(name, verts, faces, mat, uv=None, subdiv=1, solid=0.0):
    """이름이 같은 물체가 있으면 정점만 갱신한다."""
    v = to_b(verts)
    if name in OBJ:
        me = OBJ[name].data
        me.vertices.foreach_set("co", v.ravel())
        me.update()
        return OBJ[name]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v.tolist(), [], faces)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(mat)
    o = OBJ[name] = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    if uv is not None:
        layer = me.uv_layers.new(name="front")
        layer.data.foreach_set("uv", np.asarray(uv)[[l.vertex_index for l in me.loops]].ravel())
    if solid:
        md = o.modifiers.new("solid", "SOLIDIFY")
        md.thickness, md.offset = solid, 1
    if subdiv:
        md = o.modifiers.new("sub", "SUBSURF")
        md.levels = md.render_levels = subdiv
    return o


def grid(rows, cols, wrap=True, caps=True):
    f = [[r * cols + i, r * cols + (i + 1) % cols, (r + 1) * cols + (i + 1) % cols, (r + 1) * cols + i] for r in range(rows - 1) for i in range(cols if wrap else cols - 1)]
    return f + ([list(range(cols))[::-1], list(range((rows - 1) * cols, rows * cols))] if wrap and caps else [])


def egg(c, r, power=2.0, rows=28, cols=40, R=None):
    """둥근 덩어리. power가 클수록 네모에 가깝다."""
    a, b = np.meshgrid(np.linspace(0, math.pi, rows), np.linspace(0, math.tau, cols, False), indexing="ij")
    e = 2 / power
    sp = lambda x: np.sign(x) * np.abs(x)**e
    v = np.stack([sp(np.sin(a)) * sp(np.cos(b)), -sp(np.cos(a)), -sp(np.sin(a)) * sp(np.sin(b))], -1).reshape(-1, 3) * r
    return (v @ R.T if R is not None else v) + c


def limb(pts, radii, n=20, cap=True):
    """점들을 지나는 매끈한 관. 끝은 둥글게 닫는다."""
    pts, radii = np.array(pts, float), np.array(radii, float)
    if len(pts) == 3:  # 가운데 관절을 부드럽게 굽힌다
        a, m, b = pts
        t = np.linspace(0, 1, 15)[:, None]
        p1, p2 = m + (a - m) * .32, m + (b - m) * .32
        seg = np.vstack([a + (p1 - a) * np.linspace(0, 1, 6)[:-1, None], (1 - t)**2 * p1 + 2 * t * (1 - t) * m + t * t * p2, p2 + (b - p2) * np.linspace(0, 1, 6)[1:, None]])
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(seg, axis=0), axis=1))]
        radii, pts = np.interp(s / s[-1], np.linspace(0, 1, len(radii)), radii), seg
    if cap:
        th = np.linspace(0, math.pi / 2, 5)[:-1]
        d0, d1 = unit(pts[0] - pts[1]), unit(pts[-1] - pts[-2])
        pts, radii = (np.vstack([[pts[0] + d0 * radii[0] * math.cos(q) * .8 for q in th], pts, [pts[-1] + d1 * radii[-1] * math.cos(q) * .8 for q in th[::-1]]]),
                      np.r_[[max(radii[0] * math.sin(q), .002) for q in th], radii, [max(radii[-1] * math.sin(q), .002) for q in th[::-1]]])
    tan = np.gradient(pts, axis=0)
    tan /= np.linalg.norm(tan, axis=1, keepdims=True)
    side = unit(np.cross(tan[0], [.13, .2, 1]))
    out = []
    a = np.linspace(0, math.tau, n, False)
    for p, d, r in zip(pts, tan, radii):
        side = unit(side - d * (side @ d))
        out.append(p + r * (np.cos(a)[:, None] * side + np.sin(a)[:, None] * np.cross(d, side)))
    return np.vstack(out), grid(len(pts), n)


# ---------- 캐릭터 ----------
SKIN, INK, RED, WHITE, CREAM = (.95, .64, .47), (.020, .017, .020), (.70, .030, .022), (.86, .86, .84), (.88, .80, .66)
LOOK = {
    "burger": dict(skin=SKIN, shirt=CREAM, pants=(.62, .45, .27), shoe=WHITE, sole=RED, sleeve=True),
    "kid": dict(skin=SKIN, shirt=(.10, .16, .36), pants=(.10, .16, .36), shoe=WHITE, sole=RED, sleeve=False),
    "robot": dict(skin=(.80, .82, .86), shirt=(.80, .82, .86), pants=(.045, .05, .065), shoe=(.80, .82, .86), sole=(.05, .055, .07), sleeve=False),
    "tiger": dict(skin=(.90, .36, .055), shirt=(.90, .36, .055), pants=(.055, .10, .26), shoe=(.90, .36, .055), sole=CREAM, sleeve=False),
}[A.who]
ROBOT, HUMAN = A.who == "robot", A.who in ("burger", "kid")
# 모델이 그 순간 인식한 동작에 따라 표정을 바꾼다
MOOD = {"none": "none", "guard": "guard", "punch_l": "hit", "punch_r": "hit", "upper_l": "hit", "upper_r": "hit", "squat": "squat"}
SEEN = [CLS[int(p.argmax())] for p in PROBS]


def face_name(cls):
    return {"robot": f"robot_{cls}", "burger": f"burger_{MOOD[cls]}"}.get(A.who, A.who)


M = {
    "skin": material("skin", LOOK["skin"], .30 if ROBOT else .55, sss=.12 if HUMAN else 0, coat=.4 if ROBOT else 0),
    "shirt": material("shirt", LOOK["shirt"], .75, image="stripes" if A.who == "burger" else "belly" if A.who == "tiger" else None),
    "sleeve": material("sleeve", RED if A.who == "burger" else LOOK["shirt"], .75),
    "pants": material("pants", LOOK["pants"], .75),
    "band": material("band", RED if A.who != "kid" else WHITE, .6),
    "shoe": material("shoe", LOOK["shoe"], .45),
    "sole": material("sole", LOOK["sole"], .6),
    "glove": material("glove", RED, .28, coat=.6),
    "cuff": material("cuff", WHITE, .6),
    "joint": material("joint", (.05, .055, .07), .45),
    "hair": material("hair", INK, .42),
    "red": material("red", RED, .55),
    "red2": material("red2", tuple(c * .8 for c in RED), .55),
    "apron": material("apron", (.045, .05, .07), .8, image="logo"),
    "strap": material("strap", (.045, .05, .07), .8),
    "cap": material("cap", RED, .6, image="logo"),
    "face": material("face", LOOK["skin"], .50, sss=.12, image=face_name("none") if not ROBOT else None),
    "ear": material("ear", tuple(c * .88 for c in LOOK["skin"]), .55),
    "ear2": material("ear2", (.80, .42, .36), .6),
    "screen": material("screen", (.010, .012, .020), .12, coat=1, image=face_name("none") if ROBOT else None),
    "led": material("led", (.15, .85, 1), .4, glow=3),
}
FACE = M["screen" if ROBOT else "face"].node_tree.nodes["Image Texture"]
FACES = {c: bpy.data.images.load(str(A.faces / f"{face_name(c)}.png"), check_existing=True) for c in CLS}
HEADS = []  # 머리 좌표계의 물체들


def head_put(name, v, faces, mat, **k):
    o = put(name, v, faces, mat, **k)
    HEADS.append(o)


def front_uv(v, w, y0, y1, zmin=0.0):
    u = np.c_[v[:, 0] / w + .5, (v[:, 1] - y0) / (y1 - y0)]
    u[v[:, 2] < zmin] = -1
    return u


def make_head():
    H = HEAD
    R = np.array([.245, .250, .232]) if not ROBOT else np.array([.265, .215, .215])
    rows, cols = 40, 56
    v = egg(np.zeros(3), R, 2.25 if not ROBOT else 4.2, rows, cols)
    if not ROBOT:  # 턱은 갸름하게, 볼은 통통하게
        t = np.clip(-v[:, 1] / R[1], 0, 1)
        v[:, 0] *= 1 - .24 * t**2.2 + .035 * np.exp(-((t - .35) / .22)**2)
        v[:, 2] *= 1 - .10 * t**2
    head_put("head", v, grid(rows, cols), M["face"] if not ROBOT else M["skin"], uv=front_uv(v, H, -.25, .25, .02))
    tree = BVHTree.FromPolygons([Vector(q) for q in v], grid(rows, cols))
    core = np.array([0, .02, 0])

    def on(p, lift):
        d = unit(np.asarray(p, float) - core)
        return np.array(tree.ray_cast(Vector(core + d * 2), Vector(-d))[0]) + d * lift

    def lock(name, a, b, lift, width, bend=(0, 0, 0), tip=.01, thick=.42):
        """뿌리 a에서 끝 b로 흐르는 머리 덩어리."""
        s = np.linspace(0, 1, 20)
        a, b = np.array(a, float), np.array(b, float)
        path = np.array([on(a + (b - a) * q + np.array(bend) * math.sin(math.pi * q), .006 + lift * math.sin(math.pi * q**.75) + tip * q) for q in s])
        tan = np.gradient(path, axis=0)
        tan /= np.linalg.norm(tan, axis=1, keepdims=True)
        out = path - core
        out -= tan * (out * tan).sum(1, keepdims=True)
        out /= np.linalg.norm(out, axis=1, keepdims=True)
        side = np.cross(tan, out)
        r = width * np.interp(s, [0, .25, .6, .85, 1], [.7, 1, .92, .55, .03])
        th = np.linspace(0, math.tau, 16, False)
        q = path[:, None] + (side[:, None] * np.cos(th)[None, :, None] + out[:, None] * (np.sin(th) * thick)[None, :, None]) * r[:, None, None]
        head_put(name, q.reshape(-1, 3), grid(20, 16), M["hair"])

    def shell(name, line, lift, mat):
        """헤어라인 위쪽을 부풀린 껍질. line: (얼굴에서 잰 각도, 높이)"""
        ang = np.degrees(np.arctan2(np.abs(v[:, 0]), v[:, 2]))
        edge = np.interp(ang, *np.array(line, float).T)
        up = np.clip((v[:, 1] - edge) / .05, 0, 1)
        d = v / np.linalg.norm(v, axis=1, keepdims=True)
        head_put(name, v + d * np.where(v[:, 1] > edge, lift * up**.5, -.012)[:, None], grid(rows, cols), mat)

    if HUMAN:
        for i, sx in enumerate((-1, 1)):
            head_put(f"ear{i}", egg(np.array([sx * .246, -.035, -.012]), np.array([.022, .044, .034]), rows=14, cols=18), grid(14, 18), M["ear"])
        shell("sides", [(0, .15 if A.who == 'kid' else .09), (40, .14 if A.who == 'kid' else .08), (58, .05), (72, -.01), (84, -.045), (92, .0), (104, .0), (122, -.10), (180, -.15)], .022, M["hair"])
    if A.who == "burger":
        for i, (a, b, l, w, bd) in enumerate((
            ((.055, .110, .20), (-.110, .050, .21), .006, .034, (0, .012, 0)), ((.045, .110, .21), (-.030, .062, .23), .005, .028, (-.01, .01, 0)),
            ((.02, .105, .21), (-.175, .030, .160), .008, .036, (0, .012, 0)), ((-.12, .100, .18), (-.225, -.025, .085), .006, .032, (0, .01, 0)),
            ((.07, .110, .20), (.140, .056, .185), .005, .030, (.01, .01, 0)), ((.11, .105, .18), (.212, .010, .115), .008, .036, (.01, .012, 0)),
        )):
            lock(f"lock{i}", a, b, l, w, bd)
        # 모자: 앞이 높은 캡, 챙은 앞으로 짧고 둥글게
        n, m = 18, 64
        rim = lambda a: np.interp(abs(math.degrees(a)), [0, 60, 110, 180], [.118, .112, .080, .045])
        dome = []
        for k in np.linspace(0, 1, n):
            for a in np.linspace(-math.pi, math.pi, m, False):
                base = on([math.sin(a), rim(a) * 1.0 + .02, math.cos(a)] * np.array([.24, 1, .24]), .026)
                base[1] = rim(a)
                ph = k * math.pi / 2
                q = base * [1, 0, 1] * math.cos(ph)**.55
                q[1] = base[1] + (.300 + .018 * math.cos(a) - base[1]) * math.sin(ph)
                dome.append(q)
        dome = np.array(dome)
        head_put("cap", dome, [g[::-1] for g in grid(n, m, caps=False)] + [list(range((n - 1) * m, n * m))[::-1]], M["cap"], uv=front_uv(dome, .170, .150, .286, .03), solid=.006)
        A_, L_, br = np.radians(np.linspace(-66, 66, 33)), np.linspace(-.12, 1, 10), []
        for l_ in L_:
            for a in A_:
                e = dome[int(round((a + math.pi) / math.tau * m)) % m] * 1.0
                x_ = (a + math.pi) / math.tau * m
                i0 = int(x_)
                e = dome[i0 % m] * (1 - x_ + i0) + dome[(i0 + 1) % m] * (x_ - i0)
                e = e + np.array([math.sin(a) * .2, 0, 1]) * .125 * max(0, math.cos(a * 90 / 68))**.5 * l_
                e[1] += .012 - .9 * e[0]**2 - .012 * max(l_, 0)**1.5
                br.append(e)
        nb = len(A_)
        head_put("brim", np.array(br), [f[::-1] for f in grid(len(L_), nb, wrap=False)], M["red2"], solid=.010)
        head_put("button", egg(np.array([0, .302, 0]), np.array([.022, .012, .022]), rows=10, cols=16), grid(10, 16), M["red2"])
    if A.who == "kid":
        # 위로 살짝 세워 넘긴 머리와 머리띠
        for i, q in enumerate(np.linspace(0, 1, 7)):
            lock(f"top{i}", (.07 - .02 * q, .17 + .06 * min(1, 2 * q), .165 - .30 * q), (-.20, .115 + .02 * math.sin(math.pi * q), .115 - .23 * q), .075 - .025 * q, .062, (0, .10, .02))
            lock(f"right{i}", (.07 - .02 * q, .17 + .06 * min(1, 2 * q), .165 - .30 * q), (.215, .12, .10 - .21 * q), .038, .052, (0, .05, .01))
        for i, (a, b) in enumerate((((.06, .19, .16), (-.095, .125, .205)), ((.05, .19, .16), (-.155, .110, .175)), ((.06, .19, .16), (.02, .135, .225)))):
            lock(f"fr{i}", a, b, .045, .036, (-.02, .04, .02), tip=.02)
        pts = np.array([on([math.sin(a) * .24, .085 - .03 * (1 - math.cos(a)) / 2, math.cos(a) * .24], .020) for a in np.linspace(0, math.tau, 48, False)])
        ring = np.vstack([pts * [1 + o, 1, 1 + o] + [0, h, 0] for h, o in ((-.022, 0), (-.018, .02), (.018, .02), (.022, 0))])
        head_put("headband", ring, grid(4, 48, caps=False), M["red"])
    if ROBOT:
        w = egg(np.array([0, -.005, .140]), np.array([.222, .165, .090]), 4.0, 34, 48)
        head_put("screen", w, grid(34, 48), M["screen"], uv=front_uv(w, .444, -.170, .160, .15))
        for i, sx in enumerate((-1, 1)):
            head_put(f"pod{i}", egg(np.array([sx * .272, -.01, 0]), np.array([.030, .070, .070]), 2.6, 18, 28), grid(18, 28), M["joint"])
            head_put(f"dot{i}", egg(np.array([sx * .298, -.01, 0]), np.array([.010, .034, .034]), 2.2, 14, 20), grid(14, 20), M["led"])
        p, f_ = limb([(0, .20, 0), (0, .25, 0), (0, .29, 0)], [.010, .008, .008])
        head_put("ant", p, f_, M["joint"])
        head_put("tip", egg(np.array([0, .305, 0]), np.array([.026] * 3), rows=14, cols=20), grid(14, 20), M["red"])
    if A.who == "tiger":
        for i, sx in enumerate((-1, 1)):
            tilt = np.array([[math.cos(.5), sx * math.sin(.5), 0], [-sx * math.sin(.5), math.cos(.5), 0], [0, 0, 1]])
            head_put(f"ear{i}", egg(np.array([sx * .175, .205, -.01]), np.array([.072, .080, .034]), 2.1, 18, 28, tilt), grid(18, 28), M["skin"])
            head_put(f"in{i}", egg(np.array([sx * .175, .203, .016]), np.array([.045, .052, .020]), 2.1, 16, 24, tilt), grid(16, 24), M["ear2"])
            head_put(f"muz{i}", egg(np.array([sx * .038, -.090, .205]), np.array([.056, .044, .040]), rows=18, cols=26), grid(18, 26), M["cuff"])
        head_put("nose", egg(np.array([0, -.058, .244]), np.array([.026, .018, .016]), 2.4, 14, 20), grid(14, 20), M["hair"])
        pts = [(0, -.098, .238), (0, -.112, .240), (0, -.124, .236)]


make_head()


def make_glove(s, m):
    """+x가 주먹 방향, +y가 엄지 쪽, +z가 손등. 여러 덩어리를 합쳐 매끈하게 만든다."""
    obs = []
    blobs = [((.095, 0, .002), (.094, .085, .080)), ((.045, 0, 0), (.070, .066, .064))]
    blobs += [((.052 + .055 * t, .066 + .012 * math.sin(math.pi * t), -.012 - .010 * t), (.034, .030, .032)) for t in np.linspace(0, 1, 5)]
    for loc, rad in blobs:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=1, location=(loc[0], loc[1] * m, loc[2]), scale=rad)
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
    md.factor, md.iterations = .5, 22
    g.data.materials.clear()
    g.data.materials.append(M["glove"])
    a = np.linspace(0, math.tau, 32, False)
    prof = [(-.052, .040), (-.052, .058), (-.044, .063), (-.004, .063), (.004, .060), (.004, .040)]
    v = np.vstack([np.c_[np.full(32, x), q * np.cos(a), q * np.sin(a)] for x, q in prof])
    me = bpy.data.meshes.new("cuff")
    me.from_pydata(v.tolist(), [], grid(len(prof), 32))
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(M["cuff"])
    c = bpy.data.objects.new("cuff", me)
    c.modifiers.new("sub", "SUBSURF").render_levels = 1
    scene.collection.objects.link(c)
    c.parent = g
    return g


GLOVES = {"r": make_glove("r", 1), "l": make_glove("l", -1)}


def torso(q, v0, v1, grow, rows=22, cols=48, arc=None):
    """몸통 표면. v는 골반 아래 -.12 ~ 목 1. arc를 주면 앞쪽 일부만 만든다."""
    v = np.linspace(v0, v1, rows)
    a = np.linspace(0, math.tau, cols, False) if arc is None else np.linspace(-arc, arc, cols)
    w = curve(v, [(-.14, .060), (-.08, .115), (0, .142), (.25, .138), (.5, .137), (.72, .140), (.86, .128), (.95, .085), (1.02, .050)]) + grow
    d = curve(v, [(-.14, .055), (-.08, .098), (0, .115), (.25, .114), (.5, .110), (.72, .106), (.86, .092), (.95, .066), (1.02, .048)]) + grow
    out = []
    for vi, wi, di in zip(v, w, d):
        R = slerp(q["R_pelvis"], q["R_chest"], np.clip(vi * 1.2, 0, 1))
        c = q["pelvis"] + (q["neck"] - q["pelvis"]) * vi
        s_, c_ = np.sin(a), np.cos(a)
        loc = np.c_[np.sign(s_) * np.abs(s_)**.9 * wi, np.zeros(len(a)), np.sign(c_) * np.abs(c_)**.9 * di]
        out.append(c + loc @ R.T)
    uv = np.array([[(ai / math.tau + .5) if arc is None else (ai / arc * .5 + .5), vi] for vi in v for ai in (((a + math.pi) % math.tau - math.pi) if arc is None else a)])
    return np.vstack(out), uv


def curve(t, keys):
    x, y = np.array(keys, float).T
    d = np.diff(y) / np.diff(x)
    m = np.concatenate([[d[0]], np.where(d[1:] * d[:-1] > 0, 2 * d[1:] * d[:-1] / (d[1:] + d[:-1] + 1e-12), 0), [d[-1]]])
    i = np.clip(np.searchsorted(x, t) - 1, 0, len(x) - 2)
    h = x[i + 1] - x[i]
    s = (t - x[i]) / h
    return y[i] * (1 + 2 * s) * (1 - s)**2 + h * m[i] * s * (1 - s)**2 + y[i + 1] * s * s * (3 - 2 * s) + h * m[i + 1] * s * s * (s - 1)


def show(f):
    q = pose(f)
    FACE.image = FACES[SEEN[f]]
    fwd = [g[::-1] for g in grid(22, 48)]
    bare = A.who in ("tiger", "robot")
    v, uv = torso(q, -.14, 1.02, 0)
    put("torso", v, [g[::-1] for g in grid(22, 48)], M["shirt" if A.who in ("burger", "tiger") else "skin"], uv=uv)
    if A.who == "kid":
        v, uv = torso(q, -.05, .90, .008)
        put("tank", v, [g[::-1] for g in grid(22, 48, caps=False)], M["shirt"], solid=.004)
    v, _ = torso(q, -.145, .16, .012, 12)
    put("hips", v, [g[::-1] for g in grid(12, 48)], M["pants"])
    v, _ = torso(q, .10, .20, .017, 5)
    put("belt", v, [g[::-1] for g in grid(5, 48, caps=False)], M["band" if A.who != "burger" else "pants"], solid=.004)
    legs = []
    for s, sg in (("r", 1), ("l", -1)):
        p = q[s]
        arm_r = [.050, .044, .038] if not ROBOT else [.036, .034, .032]
        v, fc = limb([p["sh"], p["el"], p["hand"]], arm_r)
        put(f"arm{s}", v, fc, M["skin" if not ROBOT else "joint"])
        if ROBOT:
            put(f"shp{s}", egg(p["sh"], np.array([.058] * 3), rows=16, cols=24), grid(16, 24), M["skin"])
            a, b = p["el"] + (p["hand"] - p["el"]) * .25, p["el"] + (p["hand"] - p["el"]) * .9
            v, fc = limb([a, b], [.046, .052])
            put(f"fore{s}", v, fc, M["skin"])
        if LOOK["sleeve"]:
            d = unit(p["el"] - p["sh"])
            v, fc = limb([p["sh"] - d * .012, p["sh"] + d * .05, p["sh"] + d * .10], [.054, .060, .064])
            put(f"slv{s}", v, fc, M["sleeve"])
        # 다리
        long = A.who == "burger"
        v, fc = limb([p["hip"], p["knee"], p["ankle"]], [.070, .062, .050] if not ROBOT else [.046, .042, .040])
        put(f"leg{s}", v, fc, M["pants" if long else "joint" if ROBOT else "skin"])
        legs.append((v, fc))
        d = p["knee"] - p["hip"]
        if long:
            v, fc = limb([p["hip"], p["knee"], p["ankle"] + unit(p["knee"] - p["ankle"]) * .012], [.082, .074, .066], cap=False)
            put(f"trs{s}", v, fc, M["pants"], solid=.004)
        else:
            v, fc = limb([p["hip"] - d * .05, p["hip"] + d * .45, p["hip"] + d * .92], [.080, .092, .104], cap=False)
            put(f"trs{s}", v, fc, M["pants"], solid=.005)
            v, fc = limb([p["hip"] + d * .86, p["hip"] + d * .93], [.1035, .1055], cap=False)
            put(f"hem{s}", v, fc, M["band"], solid=.005)
        if ROBOT:
            a, b = p["knee"] + (p["ankle"] - p["knee"]) * .25, p["knee"] + (p["ankle"] - p["knee"]) * .95
            v, fc = limb([a, b], [.052, .060])
            put(f"shin{s}", v, fc, M["skin"])
        elif A.who == "kid":
            v, fc = limb([p["ankle"] + (p["knee"] - p["ankle"]) * x for x in (0, .15, .30)], [.060, .060, .061], cap=False)
            put(f"sock{s}", v, fc, M["cuff"], solid=.004)
        t = math.radians(p["toe"])
        R = np.array([[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]])
        c = np.array([p["ankle"][0], 0, p["ankle"][2]])
        v = egg(np.zeros(3), np.array([.064, .056, .108]), 2.5, 20, 32)
        v[:, 1] = np.maximum(v[:, 1] * np.where(v[:, 2] > 0, .92, 1.08), -.045)
        put(f"shoe{s}", (v + [0, .060, .032]) @ R.T + c, grid(20, 32), M["shoe"])
        v = egg(np.array([0, .018, .032]), np.array([.064, .018, .108]), 2.6, 12, 32)
        put(f"sole{s}", v @ R.T + c, grid(12, 32), M["sole"])
        # 글러브
        x = unit(p["grip"])
        th = unit(p["thumb"] - x * (p["thumb"] @ x))
        ax = np.stack([to_b(x), to_b(th) * sg, np.cross(to_b(x), to_b(th) * sg)], 1)
        T = np.eye(4)
        T[:3, :3], T[:3, 3] = ax, to_b(p["hand"])
        GLOVES[s].matrix_world = Matrix(T.tolist())
    if A.who == "burger":
        # 앞치마: 가슴받이는 몸통을 따라가고, 치마는 다리 앞으로 늘어진다
        n = 25
        bib, uv = torso(q, .12, .80, .016, 14, n, arc=.78)
        put("bib", bib, [g[::-1] for g in grid(14, n, wrap=False)], M["apron"], uv=np.c_[(uv[:, 0] - .5) * 1.30 + .5, (uv[:, 1] - .30) / .44], solid=.005)
        skirt, _ = torso(q, .20, -.10, .022, 6, 33, arc=1.35)
        tree = BVHTree.FromPolygons([Vector(p) for v, _ in legs for p in v], [[i + k * len(legs[0][0]) for i in g] for k, (_, fc) in enumerate(legs) for g in fc])
        rows = [skirt[i * 33:(i + 1) * 33] for i in range(6)]
        last = rows[-1]
        drop = np.zeros(33)
        z = last[:, 2].copy()
        for k in range(1, 10):
            y_ = last[:, 1] - .021 * k
            x_ = last[:, 0] * (1 + .018 * k)
            hit = [tree.ray_cast(Vector((a, b, 1)), Vector((0, 0, -1)))[0] for a, b in zip(x_, y_)]
            zz = np.array([h[2] + .026 if h is not None else -1 for h in hit])
            zz = np.array([max(zz[max(0, i - 7):i + 8]) for i in range(33)])
            zz = np.convolve(np.pad(zz, 4, "edge"), np.ones(9) / 9, "valid") - .10 * (np.abs(np.linspace(-1, 1, 33))**3)
            z = np.maximum(zz, z - .010)
            rows.append(np.c_[x_, y_, z])
        put("skirt", np.vstack(rows), grid(len(rows), 33, wrap=False), M["strap"], solid=.005)
        for i, sg in enumerate((-1, 1)):
            top, _ = torso(q, .78, .97, .014, 6, 3, arc=.60)
            c = top.reshape(6, 3, 3)[:, 0 if sg < 0 else 2]
            v, fc = limb(c, [.012] * 6, n=10, cap=False)
            put(f"strap{i}", v, fc, M["strap"])
        v, _ = torso(q, .93, 1.0, .010, 4)
        put("collar", v, [g[::-1] for g in grid(4, 48, caps=False)], M["sleeve"], solid=.006)
    if A.who == "tiger":
        b = q["pelvis"] + q["R_pelvis"] @ np.array([0, .0, -.11])
        v, fc = limb(np.array([b, b + [.10, -.06, -.08], b + [.20, .0, -.10], b + [.26, .12, -.08], b + [.24, .20, -.06]]), [.026, .028, .028, .028, .028])
        put("tail", v, fc, M["skin"])
        put("tailtip", egg(b + np.array([.236, .215, -.056]), np.array([.034, .042, .034]), rows=14, cols=20), grid(14, 20), M["hair"])
    T = np.eye(4)
    T[:3, :3], T[:3, 3] = B @ q["R_head"] @ B.T, to_b(q["head"])
    for o in HEADS:
        o.matrix_world = Matrix(T.tolist())

# ---------- 조명, 카메라, 렌더링 ----------
def aim(o, target):
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = (Vector(to_b(target)) - o.location).to_track_quat("-Z", "Y")


def light(loc, target, power, size, color=(1, 1, 1)):
    d = bpy.data.lights.new("area", "AREA")
    d.energy, d.size, d.color = power, size, color
    o = bpy.data.objects.new("area", d)
    scene.collection.objects.link(o)
    o.location = Vector(to_b(loc))
    aim(o, target)


light((-1.1, 2.4, 2.2), (0, .7, 0), 48, 1.3, (1, .96, .92))   # 주광
light((2.0, 1.2, 1.9), (0, .7, 0), 15, 2.0, (.88, .93, 1))    # 보조광
light((1.3, 1.9, -1.6), (0, .9, 0), 42, .8, (.80, .90, 1))    # 윤곽광
light((-1.5, 1.5, -1.5), (0, .8, 0), 26, .8, (1, .84, .74))
scene.world = bpy.data.worlds.new("w")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.9, .93, 1, 1)
scene.world.node_tree.nodes["Background"].inputs[1].default_value = .42
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam)
cam.location = Vector(to_b((.24, .98, 2.7)))
aim(cam, (0, .755, 0))
cam.data.lens, cam.data.sensor_width = 58, 36
scene.camera = cam

r = scene.render
r.engine = "CYCLES"
r.resolution_x, r.resolution_y = round(A.size * .8), A.size
r.film_transparent, r.use_persistent_data = True, True
r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"
scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces = A.samples, True, 4
scene.cycles.use_adaptive_sampling, scene.cycles.adaptive_threshold = True, .04
scene.view_settings.view_transform, scene.view_settings.look = "Standard", "None"

A.out.mkdir(parents=True, exist_ok=True)
start, end, step = (A.frames + [0, N, 1][len(A.frames):])[:3]
for f in range(start, min(end, N), step):
    show(f)
    r.filepath = str(A.out / f"{f:03}.png")
    bpy.ops.render.render(write_still=True)
