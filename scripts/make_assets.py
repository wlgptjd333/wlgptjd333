"""프로필 README용 SVG를 만든다.

    python3 scripts/make_assets.py

- 머리 그림: scripts/hero.py가 Body Hero 실제 플레이 기록(scripts/pose_reel.json)을 재생한다.
- 카드: 실제 제품 화면(scripts/shots)과 측정값. 숫자는 각 프로젝트 저장소 README에 적힌 값만 쓴다.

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
                  track="#d5d5db", line="#dcdce1", edge="#000000", edge_op=.10, shadow=.16),
    "dark": dict(card="#161a22", tile="#222834", text="#f5f5f7", muted="#9aa1ad", blue="#0a84ff",
                 track="#434b5a", line="#2a303c", edge="#ffffff", edge_op=.12, shadow=.5),
}

STYLE = """<style>
.up{animation:up .9s cubic-bezier(.2,.7,.2,1) both}
.d1{animation-delay:.08s}.d2{animation-delay:.18s}.d3{animation-delay:.28s}
@keyframes up{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:translateY(0)}}
.grow{animation:grow 1.1s .3s cubic-bezier(.2,.7,.2,1) both}
@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
</style>"""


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
            f'role="img" aria-label="{escape(label)}">\n<defs>{STYLE}{defs}</defs>\n'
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
         stats=[("99.03", "%", "녹화 단위 홀드아웃"), ("87–91", "%", "처음 보는 녹화"), ("59", "개", "GUT 테스트")],
         view="cover"),
    dict(slug="store", eyebrow="ACTION RECOGNITION · FULL STACK", title="무인 상점 이상행동 인식", role="개인",
         lines=["CCTV 영상에서 사람별 행동 17가지를 구분하고", "기록과 통계까지 보여 주는 웹 서비스."],
         tags="YOLO11 Pose · PyTorch · Django · FastAPI · Celery",
         stats=[("90.2", "%", "처음 보는 사람"), ("4.3", "초", "8초 영상 분석"), ("44", "개", "CI 단위 테스트")],
         view="window"),
    dict(slug="coinfloat", eyebrow="ANDROID · WEB · LIVE", title="CoinFloat", role="개인 · 운영 중",
         lines=["다른 앱 위에 떠 있는 실시간 시세와", "앱과 웹이 함께 쓰는 고급 차트."],
         tags="Kotlin · Compose · JavaScript · WebSocket",
         stats=[("350+", "", "릴리스 태그"), ("0", "대", "자체 서버"), ("5", "곳", "체결 수신 거래소")],
         view="phone"),
    dict(slug="keyflow", eyebrow="WINDOWS · DEVELOPER TOOL", title="KeyFlow", role="개인 · 배포 중",
         lines=["키보드와 마우스 입력을 녹화하고", "글자로 고쳐 반복하는 자동화 도구."],
         tags="C# · WinForms · Win32 Hook · Template Matching",
         stats=[("약 100", "KB", "실행 파일 하나"), ("0", "개", "설치할 의존성"), ("MIT", "", "오픈소스")],
         view="app"),
]
H = 312


def visual(t, p):
    """카드 오른쪽의 실제 제품 화면. 오른쪽과 아래로 흘러 나가게 자른다."""
    src = shot(p["slug"])
    frame = (f'fill="none" stroke="{t["edge"]}" stroke-opacity="{t["edge_op"]}"')
    if p["view"] == "cover":
        return (f'<image href="{src}" x="440" y="0" width="440" height="{H}" preserveAspectRatio="xMidYMid slice"/>'
                f'<rect x="439" y="0" width="150" height="{H}" fill="url(#fade)"/>')
    if p["view"] == "app":  # 화면 캡처에 창 제목줄이 이미 있다
        return (f'<clipPath id="app"><rect x="484" y="44" width="480" height="363" rx="12"/></clipPath>'
                f'<g class="up d2"><rect x="484" y="44" width="480" height="363" rx="12" fill="#0b0d12" filter="url(#sh)"/>'
                f'<image href="{src}" x="484" y="44" width="480" height="363" clip-path="url(#app)"/>'
                f'<rect x="484.5" y="44.5" width="479" height="362" rx="11.5" {frame}/></g>')
    if p["view"] == "window":
        return (f'<g class="up d2"><rect x="484" y="38" width="430" height="420" rx="14" fill="{t["tile"]}" filter="url(#sh)"/>'
                f'<g fill="{t["track"]}"><circle cx="502" cy="53" r="4"/><circle cx="516" cy="53" r="4"/><circle cx="530" cy="53" r="4"/></g>'
                f'<image href="{src}" x="484" y="68" width="430" height="405"/>'
                f'<rect x="484.5" y="38.5" width="429" height="419" rx="13.5" {frame}/></g>')
    return (f'<g class="up d2"><rect x="562" y="30" width="236" height="440" rx="30" fill="#0b0d12" filter="url(#sh)"/>'
            f'<clipPath id="ph"><rect x="570" y="38" width="220" height="424" rx="23"/></clipPath>'
            f'<image href="{src}" x="570" y="42" width="220" height="412" clip-path="url(#ph)"/>'
            f'<rect x="562.5" y="30.5" width="235" height="439" rx="29.5" {frame}/></g>')


def project(t, p):
    stats, x = [], 40
    for v, u, label in p["stats"]:
        stats.append(big(v, u, 27, t["text"], x, 246)
                     + f'<text x="{x}" y="268" font-size="12.5" fill="{t["muted"]}">{escape(label)}</text>')
        x += 134
    tx = 40 + text_width(p["title"], 31, True) + 12
    role = (f'<text x="{tx:.0f}" y="92" font-size="13.5" font-weight="500" fill="{t["muted"]}">{escape(p["role"])}</text>')
    body = f'''<g clip-path="url(#c)">
<rect width="{W}" height="{H}" fill="{t["card"]}"/>
{visual(t, p)}
</g>
<g class="up d1">
<text x="40" y="52" font-size="12" font-weight="700" letter-spacing="1.2" fill="{t["blue"]}">{escape(p["eyebrow"])}</text>
<text x="39" y="92" font-size="31" font-weight="700" letter-spacing="-.7" fill="{t["text"]}">{escape(p["title"])}</text>
{role}
<text x="40" y="126" font-size="16" fill="{t["text"]}">{escape(p["lines"][0])}<tspan x="40" dy="24">{escape(p["lines"][1])}</tspan></text>
<text x="40" y="180" font-size="13" fill="{t["muted"]}">{escape(p["tags"])}</text>
<rect x="40" y="202" width="384" height="1" fill="{t["line"]}"/>
{"".join(stats)}
</g>'''
    defs = f'''<clipPath id="c"><rect width="{W}" height="{H}" rx="28"/></clipPath>
<linearGradient id="fade" x1="0" x2="1"><stop offset="0" stop-color="{t["card"]}"/><stop offset="1" stop-color="{t["card"]}" stop-opacity="0"/></linearGradient>
<filter id="sh" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="12" stdDeviation="16" flood-color="#000" flood-opacity="{t["shadow"]}"/></filter>'''
    nums = ", ".join(f"{label} {v}{u}" for v, u, label in p["stats"])
    return svg(W, H, f'{p["title"]} ({p["role"]}): {" ".join(p["lines"])} {nums}', body, defs)


# ---------- 그 밖의 프로젝트 (반쪽 카드) ----------
# bars: (이름, 값, 막대 길이 0~1, 강조 여부). 같은 카드 안에서는 길이의 기준(0~100%)이 같다.
OTHERS = [
    dict(slug="beans", title="콩잎 질병 분류", role="모델 개선 · 서빙 측정",
         lines=["ResNet-18 미세조정과 원인 분석으로", "Test 128장 중 125장을 맞혔습니다."],
         tags="PyTorch · FastAPI · Celery · Redis", metric="Test 정확도",
         bars=[("출력층만 학습", "71.9%", .719, False), ("미세조정", "97.7%", .977, True)]),
    dict(slug="kimchi", title="조각김치 이물 검출", role="팀 · 라벨링 도구 · 데이터 검수",
         lines=["직접 만든 도구로 사진 900장을 교차검수하고", "잘못된 라벨 235개를 고쳤습니다."],
         tags="YOLO11 · Python · Data QA", metric="Validation mAP50–95 · 최종 Test 0.639",
         bars=[("첫 모델", "0.470", .470, False), ("최종 모델", "0.749", .749, True)]),
]
OW, OH = 430, 330


def other(t, o):
    top = 156
    out = [f'<g clip-path="url(#c)"><rect width="{OW}" height="{OH}" fill="{t["card"]}"/>']
    out.append("</g>")
    if o.get("bars"):
        out.append(f'<text x="28" y="46" font-size="13" font-weight="600" fill="{t["muted"]}">{escape(o["metric"])}</text>')
        for i, (name, v, r, on) in enumerate(o["bars"]):
            y = 66 + i * 46
            out.append(f'<text x="28" y="{y + 12}" font-size="13" fill="{t["muted"]}">{escape(name)}</text>'
                       f'<text x="{OW - 28}" y="{y + 13}" text-anchor="end" font-size="{21 if on else 15}" font-weight="700" fill="{t["text"] if on else t["muted"]}">{v}</text>'
                       f'<rect x="28" y="{y + 21}" width="{OW - 56}" height="8" rx="4" fill="{t["tile"]}"/>'
                       f'<rect class="grow" x="28" y="{y + 21}" width="{(OW - 56) * r:.1f}" height="8" rx="4" fill="{t["blue"] if on else t["track"]}"/>')
    out.append(f'''<g class="up d1">
<text x="28" y="202" font-size="21" font-weight="700" letter-spacing="-.4" fill="{t["text"]}">{escape(o["title"])}</text>
<text x="28" y="224" font-size="13" font-weight="500" fill="{t["blue"]}">{escape(o["role"])}</text>
<text x="28" y="254" font-size="14.5" fill="{t["text"]}">{escape(o["lines"][0])}<tspan x="28" dy="21">{escape(o["lines"][1])}</tspan></text>
<text x="28" y="304" font-size="12.5" fill="{t["muted"]}">{escape(o["tags"])}</text>
</g>''')
    defs = (f'<clipPath id="c"><rect width="{OW}" height="{OH}" rx="26"/></clipPath>')
    nums = ", ".join(f"{n} {v}" for n, v, *_ in o.get("bars", []))
    alt = f'{o["title"]} ({o["role"]}): {" ".join(o["lines"])}' + (f' {o["metric"]}: {nums}' if nums else "")
    return svg(OW, OH, alt, "\n".join(out), defs)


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
        out.append(f'<g class="up d{i + 1}"><text x="40" y="{y}" font-size="15" font-weight="700" fill="{t["blue"]}">{label}</text>'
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
    ("live", "Open web app", "globe", "blue"),
    ("home", "byhyesung.com", "globe", "blue"),
    ("email", "hello@byhyesung.com", "mail", "ink"),
]


def button(t, label, ico, kind):
    fill, fg = {"ink": (t["text"], t["card"]), "blue": (t["blue"], "#ffffff"), "ghost": (t["card"], t["text"])}[kind]
    w = round(18 + 20 + 9 + text_width(label, 16, True) + 20)
    body = f'''<rect width="{w}" height="40" rx="20" fill="{fill}"/>
<g transform="translate(18 10)">{icon(ico, fg)}</g>
<text x="47" y="26" font-size="16" font-weight="600" fill="{fg}">{escape(label)}</text>'''
    return svg(w, 40, label, body)


def main():
    files = {"header.svg": header(), "header-still.svg": header(still=True)}
    for name, t in THEMES.items():
        files[f"stack-{name}.svg"] = stack(t)
        for p in PROJECTS:
            files[f"project-{p['slug']}-{name}.svg"] = project(t, p)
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
