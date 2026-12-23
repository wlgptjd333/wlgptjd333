"""프로필 머리 그림. Body Hero 실제 플레이 기록(pose_reel.json)을 3D로 돌려 가며 재생한다.

뼈대는 저장된 관절 좌표, 아래 그래프는 게임에 들어 있는 모델이 같은 순간에 낸 확률이다. 손으로 그린 동작이 아니다.
좌표가 거울 화면(좌우반전) 기준이라 오른손이 보는 사람의 오른쪽에 있다. 그래서 "mirrored"라고 적는다.
"""
import json
import math
from pathlib import Path

REEL = json.loads(Path(__file__).with_name("pose_reel.json").read_text())
CLASSES, PTS, PROBS = REEL["classes"], REEL["points"], REEL["probs"]
N, DUR = len(PTS), f'{len(PTS) / REEL["fps"]:.2f}s'
J = {j: i for i, j in enumerate(REEL["joints"])}
STILL = 9  # 움직임을 줄인 화면에서 보여 줄 프레임

HOT = "#ff4d6d"
PALETTES = {
    "dark": dict(INK="#f5f5f7", DIM="#8e95a3", FAINT="#2b3140", CYAN="#4cc2ff", BG="#07090f", HEAD="#0b0e16",
                 JOINT="#ffffff", BONE="#e8f7ff", REST="#46506a", GLOW=(.36, .30, .15)),
    "light": dict(INK="#1d1d1f", DIM="#6e6e73", FAINT="#d9dce5", CYAN="#0066cc", BG="#f5f5f7", HEAD="#ffffff",
                  JOINT="#12306e", BONE="#1b4fd6", REST="#b9c0d0", GLOW=(.20, .16, .10)),
}


def use(theme):
    """아래 함수들이 쓰는 색(INK, DIM, …)을 밝은 화면용이나 어두운 화면용으로 바꾼다."""
    globals().update(PALETTES[theme])


use("dark")


class Scene:
    """몸을 세로축으로 돌려 보는 카메라. 여섯 동작마다 번갈아 좌우로 돌아, 앞으로 뻗은 팔이 잘 보인다."""

    def __init__(self, cx, floor, scale, yaw=26, pitch=9, depth=0.42):
        self.cx, self.floor, self.scale, self.depth = cx, floor, scale, depth
        self.yaw, self.pitch = math.radians(yaw), math.radians(pitch)

    def project(self, f, x, y, z):
        a = -self.yaw * math.sin(2 * math.pi * 3 * f / N)
        z *= self.depth
        x, z = x * math.cos(a) + z * math.sin(a), -x * math.sin(a) + z * math.cos(a)
        y, z = y * math.cos(self.pitch) - z * math.sin(self.pitch), y * math.sin(self.pitch) + z * math.cos(self.pitch)
        k = self.scale * 14 / (14 + z)
        return self.cx + x * k, self.floor + y * k

    def joint(self, f, j, at=None):
        return self.project(at if at is not None else f, *PTS[f % N][J[j]])


def fmt(p):
    return f"{p[0]:.1f} {p[1]:.1f}"


def line(points):
    return "M" + "L".join(fmt(p) for p in points)


def bones(s, f):
    p = lambda j: s.joint(f, j)
    neck = tuple((a + b) / 2 for a, b in zip(p(11), p(12)))
    head = p(0)
    chin = tuple(n + (h - n) * 0.42 for n, h in zip(neck, head))
    return "".join(line(x) for x in (
        [p(j) for j in (15, 13, 11, 12, 14, 16)], [p(j) for j in (11, 23, 24, 12)],
        [p(j) for j in (23, 25, 27)], [p(j) for j in (24, 26, 28)], [neck, chin]))


def joints(s, f):
    return "".join(f"M{fmt(s.joint(f, j))}h0" for j in REEL["joints"] if j)


def trail(s, f, j, length=6):
    return line([s.joint(f - k, j, at=f) for k in range(length, -1, -1)])


def spokes(s, f):
    out = []
    for i in range(12):
        a = math.pi * i / 6
        out.append(line([s.project(f, r * math.cos(a), 0, r * math.sin(a) / s.depth) for r in (1.2, 3.6)]))
    return "".join(out)


def ring(s, r):
    return line([s.project(0, r * math.cos(a), 0, r * math.sin(a) / s.depth)
                 for a in (math.tau * i / 48 for i in range(48))]) + "Z"


def anim(attr, values, still, discrete=False):
    if still:
        return ""
    mode = ' calcMode="discrete"' if discrete else ""
    return f'<animate attributeName="{attr}" values="{";".join(values)}" dur="{DUR}"{mode} repeatCount="indefinite"/>'


def moving(tag_id, fn, still, extra=""):
    """프레임마다 모양이 바뀌는 선. 첫 값은 정지 화면에서도 자연스러운 프레임을 쓴다."""
    vals = [fn(f) for f in range(N)]
    return f'<path id="{tag_id}" d="{vals[STILL]}" {extra}>{anim("d", vals + vals[:1], still)}</path>'


def skeleton(s, still):
    """바닥, 뼈대, 손 궤적."""
    top = [max(range(7), key=lambda k: PROBS[f][k]) for f in range(N)]
    heads = [s.joint(f, 0) for f in range(N)]
    hands = []
    for j, names in ((15, ("punch_r", "upper_r")), (16, ("punch_l", "upper_l"))):
        on = [CLASSES[top[f]] in names for f in range(N)]
        op = ["1" if o else "0" for o in on]
        at = [s.joint(f, j) for f in range(N)]
        hands.append(
            f'<g opacity="{op[STILL]}">{anim("opacity", op, still, True)}'
            + moving(f"t{j}", lambda f, j=j: trail(s, f, j), still,
                     f'fill="none" stroke="{HOT}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" opacity=".55"')
            + "".join(f'<circle cx="{at[STILL][0]:.1f}" cy="{at[STILL][1]:.1f}" r="{r}" fill="{HOT}" opacity="{o}">'
                      + anim("cx", [f"{p[0]:.1f}" for p in at + at[:1]], still)
                      + anim("cy", [f"{p[1]:.1f}" for p in at + at[:1]], still) + "</circle>"
                      for r, o in ((17, .22), (7, 1)))
            + "</g>")
    head = (f'<circle cx="{heads[STILL][0]:.1f}" cy="{heads[STILL][1]:.1f}" r="{s.scale * .42:.1f}" fill="{HEAD}" '
            f'stroke="url(#bone)" stroke-width="4">'
            + anim("cx", [f"{p[0]:.1f}" for p in heads + heads[:1]], still)
            + anim("cy", [f"{p[1]:.1f}" for p in heads + heads[:1]], still) + "</circle>")
    return f'''<g fill="none" stroke="{CYAN}">
<path d="{ring(s, 1.2)}" opacity=".5"/><path d="{ring(s, 2.4)}" opacity=".28"/><path d="{ring(s, 3.6)}" opacity=".16"/>
{moving("sp", lambda f: spokes(s, f), still, 'opacity=".2"')}
</g>
<g fill="none" stroke-linecap="round" stroke-linejoin="round">
<use href="#bn" stroke="{CYAN}" stroke-width="17" opacity=".13"/>
<g stroke="url(#bone)" stroke-width="5">{moving("bn", lambda f: bones(s, f), still)}</g>
<g stroke="{JOINT}" stroke-width="7.5">{moving("jt", lambda f: joints(s, f), still)}</g>
</g>
{head}
{"".join(hands)}'''


def label(x, y, size, mono, still, anchor="start"):
    """지금 모델이 고른 동작 이름."""
    top = [max(range(7), key=lambda k: PROBS[f][k]) for f in range(N)]
    out = []
    for k, name in enumerate(CLASSES):
        vis = ["1" if top[f] == k else "0" for f in range(N)]
        if still and vis[STILL] == "0":
            continue
        out.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="700" font-family="{mono}" '
                   f'fill="{DIM if k == 0 else INK}" opacity="{vis[STILL]}">{name}{anim("opacity", vis, still, True)}</text>')
    return "".join(out)


def timeline(x, y, w, row, mono, still):
    """동작 7개의 확률이 시간에 따라 바뀌는 모습. 재생 위치까지 밝게 칠한다."""
    x0 = x + 74
    span = x + w - x0
    names, areas, rest = [], [], ""
    for k, name in enumerate(CLASSES):
        base = y + row * (k + 1) - 3
        names.append(f'<text x="{x}" y="{base}" font-size="11" font-family="{mono}" fill="{DIM}">{name}</text>'
                     f'<path d="M{x0} {base}H{x + w}" stroke="{FAINT}"/>')
        pts = [(x0 + span * f / N, base - (row - 4) * PROBS[f % N][k]) for f in range(N + 1)]
        area = f"M{x0} {base}L" + "L".join(fmt(p) for p in pts) + f"L{x + w} {base}Z"
        if k:
            areas.append(area)
        else:
            rest = area
    d = "".join(areas)
    px = x0 + span * STILL / N
    run = lambda attr, a, b: "" if still else (
        f'<animate attributeName="{attr}" values="{a};{b}" dur="{DUR}" repeatCount="indefinite"/>')
    return f'''{"".join(names)}
<path d="{rest}{d}" fill="{REST}" opacity=".6"/>
<clipPath id="past"><rect x="{x0}" y="{y - 4}" width="{px - x0:.1f}" height="{row * 7 + 8}">{run("width", 0, span)}</rect></clipPath>
<path d="{d}" fill="url(#prob)" clip-path="url(#past)"/>
<rect x="{px:.1f}" y="{y - 4}" width="2" height="{row * 7 + 6}" rx="1" fill="{INK}">{run("x", x0, x + w)}</rect>'''


def defs(w, h):
    return f'''<clipPath id="c"><rect width="{w}" height="{h}" rx="30"/></clipPath>
<filter id="blur" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="60"/></filter>
<linearGradient id="bone" gradientUnits="userSpaceOnUse" x1="0" y1="40" x2="0" y2="320"><stop offset="0" stop-color="{BONE}"/><stop offset="1" stop-color="{CYAN}"/></linearGradient>
<linearGradient id="prob" gradientUnits="userSpaceOnUse" x1="120" y1="0" x2="{w - 40}" y2="0"><stop offset="0" stop-color="#2997ff"/><stop offset=".55" stop-color="#8f6bff"/><stop offset="1" stop-color="{HOT}"/></linearGradient>'''


def backdrop(w, h, spots):
    """배경과 번지는 빛. spots: 파랑, 보라, 빨강 순서의 (x, y, 반지름)."""
    glow = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" opacity="{o}"/>'
                   for (x, y, r), c, o in zip(spots, ("#1c5fff", "#8f3bff", "#ff375f"), GLOW))
    return f'<rect width="{w}" height="{h}" fill="{BG}"/><g filter="url(#blur)">{glow}</g>'
