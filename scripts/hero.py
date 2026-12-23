"""프로필 머리 그림. Body Hero 실제 플레이 기록(pose_reel.json)을 게임처럼 정면에서 재생한다.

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
STILL = 40  # 움직임을 줄인 화면에서 보여 줄 프레임

HOT = "#ff4b33"  # 포인트 색은 하나만 쓴다. 모델이 공격으로 본 순간에만 켜진다.
PALETTES = {
    "dark": dict(INK="#f5f5f7", DIM="#9aa1ad", FAINT="#2a303c", BG="#161a22", LIT="#262e3d",
                 BODY=("#f4f6fa", "#8f9bb0"), TRACE="#161a22", REST="#434b5a"),
    "light": dict(INK="#1d1d1f", DIM="#6e6e73", FAINT="#d9dce5", BG="#f5f5f7", LIT="#ffffff",
                  BODY=("#23262f", "#59627a"), TRACE="#ffffff", REST="#c3c8d3"),
}


def use(theme):
    """아래 함수들이 쓰는 색(INK, DIM, …)을 밝은 화면용이나 어두운 화면용으로 바꾼다."""
    globals().update(PALETTES[theme])


use("dark")


class Scene:
    """고정한 정면 카메라. 몸은 흔들지 않고, 앞으로 뻗은 주먹만 커진다.

    저장된 x, y는 웹캠 화면 좌표라 원근이 이미 들어 있다. 위치는 그대로 두고 글러브 크기에만 깊이를 쓴다.
    """

    def __init__(self, cx, floor, scale):
        self.cx, self.floor, self.scale = cx, floor, scale

    def project(self, x, y):
        return self.cx + x * self.scale, self.floor + y * self.scale

    def joint(self, f, j):
        return self.project(*PTS[f % N][J[j]][:2])

    def fist(self, f, j):
        """글러브 중심(손목)과 반지름."""
        x, y = self.joint(f, j)
        zoom = 6 / (6 + .42 * PTS[f % N][J[j]][2])
        return x, y, self.scale * .18 * zoom ** 1.7


def fmt(p):
    return f"{p[0]:.1f} {p[1]:.1f}"


def line(points):
    return "M" + "L".join(fmt(p) for p in points)


def limb(*js):
    return lambda s, f: line([s.joint(f, j) for j in js])


def both(a, b):
    return lambda s, f: a(s, f) + b(s, f)


def torso(s, f):
    return limb(11, 23, 24, 12)(s, f) + "Z"


def neck(s, f):
    a, b, h = s.joint(f, 11), s.joint(f, 12), s.joint(f, 0)
    return line([((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), h])


def feet(s, f):
    """발목에서 바깥쪽 아래로 짧게."""
    k = s.scale
    return "".join(line([(x, y), (x + d * .1 * k, y + .1 * k)]) for (x, y), d in ((s.joint(f, 27), 1), (s.joint(f, 28), -1)))


# 몸을 이루는 굵은 선. (이름, 모양, 굵기) — 굵기는 그림 단위
BODY_PARTS = [("thigh", both(limb(23, 25), limb(24, 26)), .37), ("shin", both(limb(25, 27), limb(26, 28)), .3),
              ("feet", feet, .27), ("neck", neck, .24)]


def trace(s, f):
    """모델이 보는 관절을 잇는 가는 선."""
    return limb(13, 11, 12, 14)(s, f) + torso(s, f) + limb(23, 25, 27)(s, f) + limb(24, 26, 28)(s, f)


def points(s, f):
    return "".join(f"M{fmt(s.joint(f, j))}h0" for j in (11, 12, 13, 14, 23, 24, 25, 26, 27, 28))


# 글러브: 엄지 없는 단순한 덩어리와 손목 밴드
MITT_SHAPE = [(-.66, .7), (-1.0, .4, -1.06, -.5, -.8, -.82), (-.55, -1.12, .55, -1.12, .8, -.82), (1.06, -.5, 1.0, .4, .66, .7), (.3, .8, -.3, .8, -.66, .7)]
CUFF_SHAPE = [(-.62, .98), (-.3, 1.07, .3, 1.07, .62, .98), (.66, 1.1, .64, 1.3, .58, 1.38), (.3, 1.46, -.3, 1.46, -.58, 1.38), (-.64, 1.3, -.66, 1.1, -.62, .98)]


def mitt(s, f, j, grow=1.0):
    """팔이 기운 만큼만 조금 기운다."""
    x, y, r = s.fist(f, j)
    (wx, _), (ex, _) = s.joint(f, j), s.joint(f, j - 2)
    a, r = max(-.5, min(.5, (wx - ex) / s.scale * .6)), r * grow
    at = lambda u, v: fmt((x + r * (u * math.cos(a) - v * math.sin(a)), y + r * (u * math.sin(a) + v * math.cos(a))))
    path = lambda shape: "M" + at(*shape[0]) + "".join("C" + " ".join(at(*c[i:i + 2]) for i in (0, 2, 4)) for c in shape[1:]) + "Z"
    return path(MITT_SHAPE) + path(CUFF_SHAPE)


def trail(s, f, j, length=4):
    return line([s.fist(f - k, j)[:2] for k in range(length, -1, -1)])


def anim(attr, values, still, discrete=False):
    if still:
        return ""
    mode = ' calcMode="discrete"' if discrete else ""
    return f'<animate attributeName="{attr}" values="{";".join(values)}" dur="{DUR}"{mode} repeatCount="indefinite"/>'


def moving(tag_id, fn, still, extra=""):
    """프레임마다 모양이 바뀌는 선. 첫 값은 정지 화면에서도 자연스러운 프레임을 쓴다."""
    vals = [fn(f) for f in range(N)]
    return f'<path id="{tag_id}" d="{vals[STILL]}" {extra}>{anim("d", vals + vals[:1], still)}</path>'


def track(attr, vals, still):
    return anim(attr, [f"{v:.1f}" for v in vals + vals[:1]], still)


def skeleton(s, still):
    """인체 실루엣. 팔뚝과 글러브가 몸 앞을 지날 때는 가는 틈을 내어 겹친 모양을 구분한다."""
    k = s.scale
    prob = lambda f, *names: sum(PROBS[f][CLASSES.index(n)] for n in names)
    fade = lambda v: (f'opacity="{v[STILL]:.2f}"', anim("opacity", [f"{x:.2f}" for x in v + v[:1]], still))
    shape = lambda name, fn, extra="": moving(name, lambda f: fn(s, f), still, extra)
    heads = [(x, y - .1 * k) for x, y in (s.joint(f, 0) for f in range(N))]  # 머리 중심은 코보다 조금 위
    head = (f'<ellipse cx="{heads[STILL][0]:.1f}" cy="{heads[STILL][1]:.1f}" rx="{.28 * k:.1f}" ry="{.35 * k:.1f}" fill="url(#body)" stroke="none">'
            + track("cx", [p[0] for p in heads], still) + track("cy", [p[1] for p in heads], still) + "</ellipse>")
    trails, mitts, lit = "", "", ""
    for j, names in ((16, ("punch_l", "upper_l")), (15, ("punch_r", "upper_r"))):
        hit = [max(0, min(1, (prob(f, *names) - .35) / .4)) for f in range(N)]
        behind = ' mask="url(#m3)"' if j == 16 else ""
        # 두 글러브가 겹치면 뒤쪽(왼손)에 틈을 낸다
        mitts += f'<g{behind}>' + moving(f"g{j}", lambda f, j=j: mitt(s, f, j, 1 + .35 * hit[f]), still) + "</g>"
        op, change = fade(hit)
        lit += f'<g{behind}><use href="#g{j}" fill="{HOT}" {op}>{change}</use></g>'
        trails += f'<g {op}>{change}{shape(f"t{j}", lambda s, f, j=j: trail(s, f, j))}</g>'
    x, y = s.project(0, .2)
    gap = f'maskUnits="userSpaceOnUse" x="{x - 4 * k:.0f}" y="{y - 6 * k:.0f}" width="{8 * k:.0f}" height="{7 * k:.0f}"'
    white = f'<rect x="{x - 4 * k:.0f}" y="{y - 6 * k:.0f}" width="{8 * k:.0f}" height="{7 * k:.0f}" fill="#fff"/>'
    return f'''<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{1.9 * k:.0f}" ry="{.3 * k:.0f}" fill="url(#floor)"/>
<mask id="m1" {gap}>{white}<use href="#fore" fill="none" stroke="#000" stroke-width="{.36 * k:.1f}" stroke-linecap="round"/></mask>
<mask id="m2" {gap}>{white}<use href="#mitts" fill="#000" stroke="#000" stroke-width="{.12 * k:.1f}"/></mask>
<mask id="m3" {gap}>{white}<use href="#g15" fill="#000" stroke="#000" stroke-width="{.12 * k:.1f}"/></mask>
<g mask="url(#m2)" fill="none" stroke="url(#body)" stroke-linecap="round" stroke-linejoin="round">
<g mask="url(#m1)">{"".join(shape(n, fn, f'stroke-width="{w * k:.1f}"') for n, fn, w in BODY_PARTS)}
{shape("torso", torso, f'fill="url(#body)" stroke-width="{.36 * k:.1f}"')}{head}</g>
{shape("upper", both(limb(11, 13), limb(12, 14)), f'stroke-width="{.31 * k:.1f}"')}
<g stroke-width="{.25 * k:.1f}">{shape("fore", both(limb(13, 15), limb(14, 16)))}</g>
<g stroke="{TRACE}">{shape("trace", trace, 'stroke-width="1.2" opacity=".4"')}{shape("points", points, 'stroke-width="4.5" opacity=".9"')}</g>
</g>
<g fill="none" stroke="{HOT}" stroke-opacity=".2" stroke-width="{.3 * k:.1f}" stroke-linecap="round" stroke-linejoin="round">{trails}</g>
<g id="mitts">{mitts}</g><use href="#mitts" fill="url(#body)"/>{lit}'''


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
<path d="{d}" fill="{HOT}" clip-path="url(#past)"/>
<rect x="{px:.1f}" y="{y - 4}" width="2" height="{row * 7 + 6}" rx="1" fill="{INK}">{run("x", x0, x + w)}</rect>'''


def defs(w, h):
    return f'''<clipPath id="c"><rect width="{w}" height="{h}" rx="30"/></clipPath>
<linearGradient id="body" gradientUnits="userSpaceOnUse" x1="0" y1="70" x2="0" y2="{h * .68:.0f}"><stop offset="0" stop-color="{BODY[0]}"/><stop offset="1" stop-color="{BODY[1]}"/></linearGradient>
<radialGradient id="lit"><stop offset="0" stop-color="{LIT}"/><stop offset="1" stop-color="{LIT}" stop-opacity="0"/></radialGradient>
<radialGradient id="floor"><stop offset="0" stop-color="{BODY[1]}" stop-opacity=".34"/><stop offset="1" stop-color="{BODY[1]}" stop-opacity="0"/></radialGradient>'''


def backdrop(w, h, x, y, r):
    """단색 배경에 인물 뒤 조명 하나."""
    return f'<rect width="{w}" height="{h}" fill="{BG}"/><circle cx="{x}" cy="{y}" r="{r}" fill="url(#lit)"/>'
