"""프로필 머리 그림, Body Hero README 배너, 사이트 카드를 만든다. 프로필과 사이트는 로봇, Body Hero는 버거집 직원.

    node scripts/character/to_png.js <PNG 폴더>
    python3 scripts/render_character.py robot <프레임 폴더>/robot --faces <PNG 폴더>
    python3 scripts/render_character.py burger <프레임 폴더>/burger --faces <PNG 폴더>
    python3 scripts/render_hero.py <프레임 폴더> [profile|body-hero|site …] [--root 저장소들이 있는 폴더]

캐릭터의 움직임은 실제 플레이 기록, 그래프와 로봇 얼굴에 뜨는 이름은 게임에 들어 있는 모델이 같은 순간에 낸 확률이다(pose_reel.json).
좌표가 거울 화면(좌우반전) 기준이라 오른손이 보는 사람의 오른쪽에 있다. 그래서 "mirrored"라고 적는다.
합성은 Playwright(node), 저장은 Pillow로 한다. 움직이는 WebP와 멈춘 WebP(움직임 줄이기 설정용)를 만든다.
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

from make_assets import FONT, MONO, ROOT

REEL = json.loads(Path(__file__).with_name("pose_reel.json").read_text())
CLASSES, PROBS = REEL["classes"], REEL["probs"]
N, DUR = len(PROBS), f'{len(PROBS) / REEL["fps"]:.3f}s'
STILL = 32  # 움직임을 줄인 화면에서 보여 줄 프레임: 오른손 스트레이트

HOT = "#ff3b2f"
PALETTES = {
    "dark": dict(INK="#f5f5f7", DIM="#9aa1ad", FAINT="#2a303c", BG="#161a22", LIT="#2b3445", REST="#434b5a", FLOOR="#0c0f15"),
    "light": dict(INK="#1d1d1f", DIM="#6e6e73", FAINT="#d9dce5", BG="#f5f5f7", LIT="#ffffff", REST="#c3c8d3", FLOOR="#dfe2ea"),
}


def use(theme):
    """아래 함수들이 쓰는 색(INK, DIM, …)을 밝은 화면용이나 어두운 화면용으로 바꾼다."""
    globals().update(PALETTES[theme])


def fmt(p):
    return f"{p[0]:.1f} {p[1]:.1f}"


def anim(attr, values, still, discrete=False):
    if still:
        return ""
    mode = ' calcMode="discrete"' if discrete else ""
    return f'<animate attributeName="{attr}" values="{";".join(values)}" dur="{DUR}"{mode} repeatCount="indefinite"/>'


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


def text(x, y, size, body, fill, weight=400, extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" {extra}>{body}</text>'


END = 'text-anchor="end"'
CAM = "webcam · mirrored · 30 FPS"
PIPE = "MediaPipe Pose → 1D-CNN → 7 classes"


REC = "Body Hero 실제 플레이 기록"


# 그림마다: 크기, 캐릭터 상자(가운데 x, 위 y, 높이), 글자
def profile():
    return (880, 480), (672, -4, 474), "".join((
        text(48, 62, 13, "HYESUNG JI", DIM, 600, 'letter-spacing="3"'),
        text(45, 126, 60, "지혜성", INK, 800, 'letter-spacing="-1.5"'),
        text(48, 176, 25, '카메라 속 움직임을 읽는<tspan x="48" dy="34">AI를 만듭니다.</tspan>', INK, 600, 'letter-spacing="-.5"'),
        text(48, 244, 15.5, '데이터 수집과 모델 학습부터 서빙과 배포까지 직접 합니다.', DIM),
        label(48, 312, 23, MONO, False), text(478, 312, 12, CAM, DIM, 400, END),
        timeline(48, 328, 430, 12.5, MONO, False),
        text(48, 440, 11.5, REC + f'<tspan dx="8" font-weight="400" fill="{DIM}">{PIPE}</tspan>', INK, 600)))


def body_hero():
    return (880, 440), (672, -4, 434), "".join((
        text(46, 96, 56, "Body Hero", INK, 800, 'letter-spacing="-1.5"'),
        text(48, 140, 23, "당신의 주먹이 곧 컨트롤러.", INK, 600, 'letter-spacing="-.3"'),
        text(48, 175, 15.5, '웹캠 하나로 하는 2D 복싱 게임<tspan x="48" dy="24">GPU 없이 30 FPS 실시간 동작 인식</tspan>', DIM),
        label(48, 272, 23, MONO, False), text(478, 272, 12, CAM, DIM, 400, END),
        timeline(48, 288, 430, 12.5, MONO, False),
        text(48, 400, 11.5, "실제 플레이 기록" + f'<tspan dx="8" font-weight="400" fill="{DIM}">{PIPE}</tspan>', INK, 600)))


def site():
    return (400, 540), (200, 34, 388), "".join((
        text(372, 40, 12, CAM, DIM, 400, END), label(28, 46, 22, MONO, False), timeline(28, 434, 344, 12, MONO, False)))


def page(layout, theme, frames):
    use(theme)
    (w, h), (cx, y, s), overlay = layout()
    fw = s * .8
    shade = ".20" if theme == "light" else ".55"
    return f'''<!doctype html><meta charset="utf-8"><style>body{{margin:0;background:transparent}}#c{{position:relative;width:{w}px;height:{h}px;overflow:hidden;border-radius:30px;
background:radial-gradient(circle {s * .8:.0f}px at {cx}px {y + s * .45:.0f}px,{LIT},{BG})}}svg,img,i{{position:absolute;left:0;top:0}}
img{{left:{cx - fw / 2}px;top:{y}px;width:{fw}px;height:{s}px}}
i{{left:{cx - s * .22}px;top:{y + s * .915}px;width:{s * .44}px;height:{s * .075}px;background:radial-gradient(closest-side,rgba(0,0,0,{shade}),transparent)}}</style>
<div id="c"><i></i><img src="{Path(frames).as_uri()}/{STILL:03}.png"/><svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="{FONT}">{overlay}</svg></div>''', (w, h)


SHOOT = """const {chromium}=require('playwright');const {pathToFileURL}=require('url');const [,,html,frames,out,w,h,n,fps,from,step]=process.argv;(async()=>{
const b=await chromium.launch();const p=await b.newPage({viewport:{width:+w,height:+h},deviceScaleFactor:2});await p.goto(pathToFileURL(html).href);
const fbase=pathToFileURL(frames).href;
for(let i=+from;i<+n;i+=+step){const f=String(i).padStart(3,'0');await p.evaluate(async([src,t])=>{const m=document.querySelector('img');m.src=src;await m.decode();
const s=document.querySelector('svg');s.pauseAnimations();s.setCurrentTime(t)},[fbase+'/'+f+'.png',(i+.01)/fps]);
await p.screenshot({path:out+'/'+f+'.png',omitBackground:true})}await b.close()})()"""


def build(layout, theme, frames, target, still, step=1):
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        html, (w, h) = page(layout, theme, frames)
        (tmp / "p.html").write_text(html, encoding="utf-8")
        (tmp / "s.js").write_text(SHOOT)
        jobs = [subprocess.Popen(["node", tmp / "s.js", tmp / "p.html", frames, tmp, *map(str, (w, h, N, REEL["fps"], k * step, 2 * step))]) for k in (0, 1)]
        if any(j.wait() for j in jobs):
            raise SystemExit("합성 실패")
        ims = [Image.open(tmp / f"{f:03}.png").convert("RGBA") for f in range(0, N, step)]
        ims[STILL // step].save(still, quality=90, method=6)
        # 100/3 ms를 정수로 나눠 담아 정확히 30 FPS로 맞춘다
        ims[0].save(target, save_all=True, append_images=ims[1:], duration=[(100 * (i + 1) * step) // 3 - (100 * i * step) // 3 for i in range(len(ims))], loop=0, quality=QUALITY, method=4,
                    minimize_size=False, kmax=60)
        print(target, target.stat().st_size // 1024, "KB")


def share():
    """사이트 링크를 공유할 때 뜨는 미리보기 그림. 움직이지 않는다."""
    return (1200, 630), (905, 4, 610), "".join((
        text(84, 250, 82, "Hyesung Ji", INK, 800, 'letter-spacing="-2.5"'),
        text(88, 322, 33, 'I build AI that reads human<tspan x="88" dy="45">motion on camera.</tspan>', INK, 600, 'letter-spacing="-.6"'),
        text(88, 440, 24, "Pose Estimation · Action Recognition", DIM),
        text(88, 480, 24, "byhyesung.com", DIM)))


def build_share(frames, target):
    html, (w, h) = page(share, "dark", frames)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "p.html").write_text(html.replace("border-radius:30px", "border-radius:0"), encoding="utf-8")
        (tmp / "s.js").write_text(SHOOT.replace("deviceScaleFactor:2", "deviceScaleFactor:1"))
        subprocess.run(["node", tmp / "s.js", tmp / "p.html", frames, tmp, str(w), str(h), str(STILL + 1), str(REEL["fps"]), str(STILL), "1"], check=True)
        Image.open(tmp / f"{STILL:03}.png").convert("RGB").save(target, optimize=True)


QUALITY = 82
WHO = {"profile": "robot", "site": "robot", "body-hero": "burger"}


def digest(files):
    return hashlib.sha256(b"".join(p.read_bytes() for p in sorted(files))).hexdigest()[:8]


def rewrite(path, pattern, new):
    t = path.read_text(encoding="utf-8")
    t, n = re.subn(pattern, new, t)
    if not n:
        raise SystemExit(f"{path}에서 그림 경로를 찾지 못함")
    path.write_text(t, encoding="utf-8")


def stamp(folder, page):
    """그림 이름에 내용의 해시를 넣고 쓰는 쪽의 경로도 바꾼다. 이름이 같으면 브라우저가 예전 그림을 계속 보여 준다."""
    new = [p for p in folder.glob("pose-replay-*.webp") if re.fullmatch(r"pose-replay-(still-)?(dark|light)", p.stem)]
    version = digest(new)
    for old in folder.glob("pose-replay-*.webp"):
        if old not in new:
            old.unlink()
    for p in new:
        p.rename(folder / p.name.replace("pose-replay-", f"pose-replay-{version}-"))
    rewrite(page, r"pose-replay-(?:[0-9a-f]{8}-)?(?=still-|dark|light|')", f"pose-replay-{version}-")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("frames", type=Path)
    ap.add_argument("kinds", nargs="*", default=["profile", "body-hero", "site"])
    ap.add_argument("--root", type=Path, default=ROOT.parent)
    a = ap.parse_args()
    frames = a.frames.resolve()
    for kind in a.kinds:
        if kind == "profile":
            # 내용이 바뀌면 폴더 이름도 바뀌게 해서 예전 그림이 캐시에 남지 않게 한다
            out = ROOT / "hero" / "new"
            layout = profile
        else:
            layout, out = {"body-hero": (body_hero, a.root / "body-hero/docs/images"), "site": (site, a.root / "wlgptjd333.github.io/assets/img")}[kind]
        out.mkdir(parents=True, exist_ok=True)
        stem = "header" if kind == "profile" else "pose-replay"
        for theme in PALETTES:
            build(layout, theme, frames / WHO[kind], out / f"{stem}-{theme}.webp", out / f"{stem}-still-{theme}.webp")
        if kind == "profile":
            version = digest(out.iterdir())
            for old in out.parent.iterdir():
                if old != out:
                    shutil.rmtree(old)
            out.rename(out.parent / version)
            rewrite(ROOT / "README.md", r"hero/[0-9a-f]{8}/(?=header)", f"hero/{version}/")
        else:
            if kind == "site":
                build_share(frames / WHO[kind], out / "share.png")
            stamp(out, a.root / {"body-hero": "body-hero/README.md", "site": "wlgptjd333.github.io/_includes/pose-card.html"}[kind])


if __name__ == "__main__":
    main()
