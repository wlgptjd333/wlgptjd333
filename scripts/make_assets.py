"""프로필 README용 SVG를 만든다.

    python3 scripts/make_assets.py

- 머리 그림: scripts/hero.py가 Body Hero 실제 플레이 기록(scripts/pose_reel.json)을 재생한다.
- 카드: scripts/make_shots.py가 프로젝트 원본에서 만든 그림(scripts/shots)과 측정값. 숫자는 각 프로젝트 저장소 README에 적힌 값만 쓴다.

assets/<내용 해시>/ 아래에 이미지마다 -light.svg, -dark.svg 두 개씩 만들고 README의 이미지 경로도 함께 바꾼다.
SVG를 직접 고치지 말고 이 파일의 문구와 숫자를 고친다.
"""
import base64
import hashlib
import re
import shutil
from pathlib import Path
from xml.sax.saxutils import escape

import hero

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
SHOTS = Path(__file__).with_name("shots")
W = 880
FONT = ("-apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Pretendard Variable', Pretendard, "
        "'Segoe UI', 'Apple SD Gothic Neo', 'Noto Sans KR', 'Malgun Gothic', sans-serif")
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

THEMES = {
    "light": dict(card="#f5f5f7", tile="#ffffff", text="#1d1d1f", muted="#6e6e73", blue="#0071e3",
                  track="#d5d5db", line="#dcdce1"),
    "dark": dict(card="#161a22", tile="#222834", text="#f5f5f7", muted="#9aa1ad", blue="#0a84ff",
                 track="#434b5a", line="#2a303c"),
}


def text_width(s, size, bold=False):
    """글자 폭 어림값. 한글 음절은 글자 크기의 0.93, 다른 CJK는 글자 크기만큼, 영문은 대략 절반으로 친다."""
    w = 0.0
    for ch in s:
        if 0xAC00 <= ord(ch) <= 0xD7A3:
            w += 0.93
        elif ord(ch) > 0x2E80:
            w += 1.0
        elif ch in " il.,:;'|·":
            w += 0.28
        elif ch.isupper() or ch.isdigit() or ch in "mw@%":
            w += 0.64
        else:
            w += 0.54
    return w * size * (1.06 if bold else 1.0)


def svg(w, h, label, body, defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'role="img" aria-label="{escape(label)}">\n<defs>{defs}</defs>\n'
            f'<g font-family="{FONT}">\n{body}\n</g>\n</svg>\n')


def shot(name):
    return "data:image/webp;base64," + base64.b64encode((SHOTS / f"{name}.webp").read_bytes()).decode()


def big(value, unit, size, color, x, y):
    """큰 숫자. 단위(%, ms)는 작게 붙인다."""
    tail = ""
    if unit:
        us = round(size * .58)
        tail = f'<tspan dx="{2 if unit == "%" else 4}" font-size="{us}" font-weight="600" letter-spacing="0">{escape(unit)}</tspan>'
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="700" letter-spacing="{-size * .03:.1f}" '
            f'fill="{color}">{escape(value)}{tail}</text>')


# ---------- 머리 그림 ----------
HEAD = dict(
    name="지혜성", en="HYESUNG JI",
    lines=["카메라 속 움직임을 읽는", "AI를 만듭니다."],
    sub=["데이터 수집과 모델 학습부터", "서빙과 배포까지 직접 합니다."],
    source="Body Hero 실제 플레이 기록", spec="19,783 params · 약 11 ms/frame · CPU only",
)


def header(still=False):
    h = 480
    s = hero.Scene(572, 316, 43)
    body = f'''<g clip-path="url(#c)">
<rect width="{W}" height="{h}" fill="#07090f"/>
<g filter="url(#blur)"><circle cx="580" cy="230" r="150" fill="#1c5fff" opacity=".36"/><circle cx="860" cy="30" r="110" fill="#8f3bff" opacity=".3"/><circle cx="10" cy="470" r="120" fill="#ff375f" opacity=".15"/></g>
{hero.skeleton(s, still)}
<text x="48" y="70" font-size="13" font-weight="600" letter-spacing="3" fill="{hero.CYAN}">{HEAD["en"]}</text>
<text x="45" y="140" font-size="64" font-weight="800" letter-spacing="-1.5" fill="{hero.INK}">{HEAD["name"]}</text>
<text x="48" y="198" font-size="27" font-weight="600" letter-spacing="-.5" fill="{hero.INK}">{HEAD["lines"][0]}<tspan x="48" dy="37">{HEAD["lines"][1]}</tspan></text>
<text x="48" y="275" font-size="16" fill="{hero.DIM}">{HEAD["sub"][0]}<tspan x="48" dy="24">{HEAD["sub"][1]}</tspan></text>
<text x="832" y="70" text-anchor="end" font-size="12.5" fill="{hero.DIM}">webcam · mirrored · 30 FPS</text>
{hero.label(832, 102, 25, MONO, still, "end")}
<text x="48" y="356" font-size="12" font-weight="600" fill="{hero.INK}">{HEAD["source"]}<tspan dx="10" font-weight="400" fill="{hero.DIM}">MediaPipe Pose → 1D-CNN → 7 classes</tspan></text>
<text x="832" y="356" text-anchor="end" font-size="12" fill="{hero.DIM}">{HEAD["spec"]}</text>
{hero.timeline(48, 370, 784, 13, MONO, still)}
</g>'''
    label = f'{HEAD["name"]} {HEAD["en"]}. {" ".join(HEAD["lines"])} {" ".join(HEAD["sub"])}'
    return svg(W, h, label, body, hero.defs(W, h))


# ---------- 대표 프로젝트 ----------
PROJECTS = [
    dict(slug="body-hero", eyebrow="POSE ESTIMATION · REAL-TIME", title="Body Hero", role="팀장 · 3인 팀",
         lines=["웹캠 하나로 하는 2D 복싱 게임.", "주먹을 뻗으면 화면 속 글러브가 나갑니다."],
         tags="MediaPipe · TensorFlow · Godot 4.6 · UDP",
         stats=[("99.03", "%", "녹화 단위 홀드아웃"), ("87–91", "%", "처음 보는 녹화 묶음"), ("59", "개", "GUT 테스트")],
         view="cover"),
    dict(slug="kimchi", eyebrow="OBJECT DETECTION · QUALITY INSPECTION", title="조각김치 이물 검출", role="6인 팀 · 진행 중",
         lines=["김치 사진에서 이물을 찾아 합격·불량을 가리고", "교대별 품질까지 집계하는 검사 시스템."],
         tags="YOLO11 · Django · FastAPI · Celery · PostgreSQL",
         stats=[("87.3", "%", "이물 5종 Test mAP"), ("73.7", "%", "갈변 포함 6종 mAP"), ("403/431", "", "찾아낸 이물")],
         view="classes"),
    dict(slug="store", eyebrow="ACTION RECOGNITION · FULL STACK", title="무인 상점 이상행동 인식", role="개인 · 진행 중",
         lines=["카메라 영상에서 사람별 행동 17가지를 구분하고", "기록과 통계까지 보여 주는 웹 서비스."],
         tags="YOLO11 Pose · PyTorch · Django · FastAPI · Celery",
         stats=[("90.2", "%", "처음 보는 사람"), ("4.3", "초", "8초 영상 분석"), ("44", "개", "CI 단위 테스트")],
         view="poses"),
]
H = 312


POSES = [("push", "밀치기", "폭력"), ("sit", "바닥에 앉기", "장시간 머묾"), ("fall", "뒤로 넘어지기", "응급")]
# 최종 모델 ens_v10_2의 Test 81장 mAP50-95 (팀 저장소 docs/15_이물검출성능정리.md)
CLASSES = [("플라스틱", 93.8), ("파·고추", 92.9), ("잎·종이", 92.5), ("벌레", 91.9), ("나뭇가지", 65.2), ("갈변", 5.6)]


def visual(t, p, theme):
    """카드 오른쪽 그림."""
    if p["view"] == "cover":
        return (f'<image href="{shot(p["slug"])}" x="400" y="0" width="480" height="{H}" preserveAspectRatio="xMidYMid slice"/>'
                f'<rect x="399" y="0" width="170" height="{H}" fill="url(#fade)"/>')
    if p["view"] == "classes":
        out = [f'<text x="488" y="50" font-size="13" font-weight="600" fill="{t["muted"]}">종류별 Test mAP50–95</text>']
        for i, (name, v) in enumerate(CLASSES):
            y = 86 + i * 37
            on = v >= 50
            out.append(f'<text x="488" y="{y}" font-size="13.5" fill="{t["text"]}">{name}</text>'
                       f'<rect x="556" y="{y - 10}" width="236" height="10" rx="5" fill="{t["tile"]}"/>'
                       f'<rect x="556" y="{y - 10}" width="{236 * v / 100:.1f}" height="10" rx="5" fill="{t["blue"] if on else t["muted"]}"/>'
                       f'<text x="840" y="{y}" text-anchor="end" font-size="13.5" font-weight="600" fill="{t["text"] if on else t["muted"]}">{v}%</text>')
        return "".join(out)
    out = []  # 동작마다 왼쪽에서 오른쪽으로 시간 순서인 관절 그림 네 개
    for i, (name, action, kind) in enumerate(POSES):
        y = 24 + i * 90
        out.append(f'<text x="488" y="{y + 14}" font-size="12.5" font-weight="600" fill="{t["text"]}">{action}'
                   f'<tspan x="488" dy="18" font-weight="400" fill="{t["muted"]}">{kind}</tspan></text>'
                   f'<image href="{shot(f"store-{name}-{theme}")}" x="556" y="{y - 5}" width="284" height="85"/>')
        if i:
            out.append(f'<rect x="488" y="{y - 8}" width="352" height="1" fill="{t["line"]}"/>')
    return "".join(out)


def project(t, p, theme):
    stats, x = [], 40
    for v, u, label in p["stats"]:
        stats.append(big(v, u, 27, t["text"], x, 246)
                     + f'<text x="{x}" y="268" font-size="12.5" fill="{t["muted"]}">{escape(label)}</text>')
        x += 134
    tx = 40 + text_width(p["title"], 31, True) + 12
    role = (f'<text x="{tx:.0f}" y="92" font-size="13.5" font-weight="500" fill="{t["muted"]}">{escape(p["role"])}</text>')
    body = f'''<g clip-path="url(#c)">
<rect width="{W}" height="{H}" fill="{t["card"]}"/>
{visual(t, p, theme)}
</g>
<g>
<text x="40" y="52" font-size="12" font-weight="700" letter-spacing="1.2" fill="{t["blue"]}">{escape(p["eyebrow"])}</text>
<text x="39" y="92" font-size="31" font-weight="700" letter-spacing="-.7" fill="{t["text"]}">{escape(p["title"])}</text>
{role}
<text x="40" y="126" font-size="16" fill="{t["text"]}">{escape(p["lines"][0])}<tspan x="40" dy="24">{escape(p["lines"][1])}</tspan></text>
<text x="40" y="180" font-size="13" fill="{t["muted"]}">{escape(p["tags"])}</text>
<rect x="40" y="202" width="384" height="1" fill="{t["line"]}"/>
{"".join(stats)}
</g>'''
    defs = f'''<clipPath id="c"><rect width="{W}" height="{H}" rx="28"/></clipPath>
<linearGradient id="fade" x1="0" x2="1"><stop offset="0" stop-color="{t["card"]}"/><stop offset="1" stop-color="{t["card"]}" stop-opacity="0"/></linearGradient>'''
    nums = ", ".join(f"{label} {v}{u}" for v, u, label in p["stats"])
    return svg(W, H, f'{p["title"]} ({p["role"]}): {" ".join(p["lines"])} {nums}', body, defs)


# ---------- 그 밖의 프로젝트 (얇은 카드) ----------
# bars: (이름, 값, 막대 길이 0~1, 강조 여부). 막대 길이의 기준은 0~100%다.
OTHERS = [
    dict(slug="beans", title="콩잎 질병 분류", line="ResNet-18 미세조정. Test 128장 중 125장을 맞혔습니다.",
         tags="PyTorch · FastAPI · Celery · Redis", metric="Test 정확도",
         bars=[("출력층만 학습", "71.9%", .719, False), ("미세조정", "97.7%", .977, True)]),
]
OH = 152


def other(t, o):
    out = [f'<rect width="{W}" height="{OH}" rx="28" fill="{t["card"]}"/>',
           f'<text x="40" y="58" font-size="22" font-weight="700" letter-spacing="-.4" fill="{t["text"]}">{escape(o["title"])}</text>'
           f'<text x="40" y="88" font-size="15" fill="{t["text"]}">{escape(o["line"])}</text>'
           f'<text x="40" y="114" font-size="13" fill="{t["muted"]}">{escape(o["tags"])}</text>',
           f'<text x="488" y="44" font-size="13" font-weight="600" fill="{t["muted"]}">{escape(o["metric"])}</text>']
    for i, (name, v, r, on) in enumerate(o["bars"]):
        y = 78 + i * 34
        out.append(f'<text x="488" y="{y}" font-size="13.5" fill="{t["text"]}">{escape(name)}</text>'
                   f'<rect x="584" y="{y - 10}" width="208" height="10" rx="5" fill="{t["tile"]}"/>'
                   f'<rect x="584" y="{y - 10}" width="{208 * r:.1f}" height="10" rx="5" fill="{t["blue"] if on else t["track"]}"/>'
                   f'<text x="840" y="{y}" text-anchor="end" font-size="13.5" font-weight="600" fill="{t["text"] if on else t["muted"]}">{v}</text>')
    nums = ", ".join(f"{n} {v}" for n, v, *_ in o["bars"])
    return svg(W, OH, f'{o["title"]}: {o["line"]} {o["metric"]}: {nums}', "\n".join(out))


# ---------- 기술 스택 (프로젝트에서 실제로 쓴 것만) ----------
STACK = [
    ("Vision", "Python · PyTorch · TensorFlow · MediaPipe · YOLO · OpenCV"),
    ("Backend", "FastAPI · Django · Celery · Redis · PostgreSQL · Docker"),
    ("Client", "Kotlin · JavaScript · Godot 4 · C# · WebSocket"),
]


def stack(t):
    h = 168
    out = [f'<rect width="{W}" height="{h}" rx="28" fill="{t["card"]}"/>']
    for i, (label, items) in enumerate(STACK):
        y = 47 + i * 42
        out.append(f'<g><text x="40" y="{y}" font-size="15" font-weight="700" fill="{t["blue"]}">{label}</text>'
                   f'<text x="160" y="{y}" font-size="16" font-weight="500" fill="{t["text"]}">{escape(items)}</text></g>')
    return svg(W, h, " / ".join(f"{a}: {b}" for a, b in STACK), "\n".join(out))


# ---------- 알약 버튼 ----------
GH = ("M8 0c4.42 0 8 3.58 8 8a8.013 8.013 0 0 1-5.45 7.59c-.4.08-.55-.17-.55-.38 0-.27.01-1.13.01-2.2 "
      "0-.75-.25-1.23-.54-1.48 1.78-.2 3.65-.88 3.65-3.95 0-.88-.31-1.59-.82-2.15.08-.2.36-1.02-.08-2.12 0 0-.67-.22-2.2.82"
      "-.64-.18-1.32-.27-2-.27-.68 0-1.36.09-2 .27-1.53-1.03-2.2-.82-2.2-.82-.44 1.1-.16 1.92-.08 2.12-.51.56-.82 1.28-.82 2.15 "
      "0 3.06 1.86 3.75 3.64 3.95-.23.2-.44.55-.51 1.07-.46.21-1.61.55-2.33-.66-.15-.24-.6-.83-1.23-.82-.67.01-.27.38.01.53"
      ".34.19.73.9.82 1.13.16.45.68 1.31 2.69.94 0 .67.01 1.3.01 1.49 0 .21-.15.45-.55.38A7.995 7.995 0 0 1 0 8c0-4.42 3.58-8 8-8Z")


def icon(kind, color):
    if kind == "github":
        return f'<path transform="scale(1.25)" fill="{color}" d="{GH}"/>'
    s = f'fill="none" stroke="{color}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"'
    if kind == "download":
        return f'<path {s} d="M10 2.5v10.5M5.5 9l4.5 4.5L14.5 9M3.5 17.5h13"/>'
    if kind == "globe":
        return (f'<circle {s} cx="10" cy="10" r="8"/><ellipse {s} cx="10" cy="10" rx="3.4" ry="8"/>'
                f'<path {s} d="M2 10h16"/>')
    if kind == "mail":
        return (f'<rect {s} x="2" y="4" width="16" height="12" rx="2.5"/>'
                f'<path {s} d="M2.8 5.2 10 10.8l7.2-5.6"/>')
    raise ValueError(kind)


BUTTONS = [  # 파일 이름, 글자, 아이콘, 종류 (ink 검정 · blue 파랑 · ghost 연회색)
    ("code", "Code", "github", "ghost"),
    ("download", "Download", "download", "blue"),
    ("home", "byhyesung.com", "globe", "blue"),
    ("email", "hello@byhyesung.com", "mail", "ink"),
]


def button(t, label, ico, kind):
    fill, fg = {"ink": (t["text"], t["card"]), "blue": (t["blue"], "#ffffff"), "ghost": (t["card"], t["text"])}[kind]
    w = round(18 + 20 + 9 + text_width(label, 16, True) + 26)
    body = f'''<rect width="{w}" height="40" rx="20" fill="{fill}"/>
<g transform="translate(18 10)">{icon(ico, fg)}</g>
<text x="47" y="26" font-size="16" font-weight="600" fill="{fg}">{escape(label)}</text>'''
    return svg(w, 40, label, body)


def main():
    files = {"header.svg": header(), "header-still.svg": header(still=True)}
    for name, t in THEMES.items():
        files[f"stack-{name}.svg"] = stack(t)
        for p in PROJECTS:
            files[f"project-{p['slug']}-{name}.svg"] = project(t, p, name)
        for o in OTHERS:
            files[f"other-{o['slug']}-{name}.svg"] = other(t, o)
        for slug, *rest in BUTTONS:
            files[f"btn-{slug}-{name}.svg"] = button(t, *rest)

    # 브라우저가 예전 이미지를 계속 보여 주지 않도록, 내용이 바뀌면 폴더 이름(해시)도 바뀌게 한다.
    version = hashlib.sha256("".join(files[k] for k in sorted(files)).encode()).hexdigest()[:8]
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / version).mkdir(parents=True)
    for fname, content in files.items():
        (OUT / version / fname).write_text(content, encoding="utf-8")

    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    text = re.sub(r"assets/(?:[0-9a-f]{8}/)?([a-z-]+\.svg)", rf"assets/{version}/\1", text)
    readme.write_text(text, encoding="utf-8")
    missing = sorted(set(re.findall(rf"assets/{version}/([a-z-]+\.svg)", text)) - set(files))
    if missing:
        raise SystemExit(f"README에 있는데 만들지 않은 이미지: {missing}")
    print(len(files), "files in", OUT / version)


if __name__ == "__main__":
    main()
