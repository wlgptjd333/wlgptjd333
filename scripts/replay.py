"""실제 플레이 기록 재생 그림을 다른 저장소용 크기로 만든다. 뼈대와 확률은 머리 그림과 같다(hero.py).

사용: python3 scripts/replay.py body-hero <저장소 경로>   → docs/images/pose-replay{,-still}.svg
      python3 scripts/replay.py site <저장소 경로>        → assets/img/pose-replay{,-still}.svg
"""
import sys
from pathlib import Path

import hero as H
from make_assets import FONT, MONO


def wrap(w, h, body, label):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">
<!-- 생성 코드: github.com/wlgptjd333/wlgptjd333 scripts/replay.py -->
<defs>{H.defs(w, h)}</defs><g font-family="{FONT}" clip-path="url(#c)">
<rect width="{w}" height="{h}" fill="#07090f"/>
{body}
</g></svg>
'''


def body_hero(still):
    return wrap(880, 440, f'''<g filter="url(#blur)"><circle cx="580" cy="200" r="150" fill="#1c5fff" opacity=".36"/><circle cx="860" cy="30" r="110" fill="#8f3bff" opacity=".3"/><circle cx="10" cy="430" r="120" fill="#ff375f" opacity=".15"/></g>
{H.skeleton(H.Scene(572, 276, 38), still)}
<text x="46" y="112" font-size="56" font-weight="800" letter-spacing="-1.5" fill="{H.INK}">Body Hero</text>
<text x="48" y="156" font-size="23" font-weight="600" letter-spacing="-.3" fill="{H.INK}">당신의 주먹이 곧 조이패드.</text>
<text x="48" y="192" font-size="15.5" fill="{H.DIM}">웹캠 하나로 하는 2D 복싱 게임<tspan x="48" dy="24">GPU 없이 30 FPS 실시간 동작 인식</tspan></text>
<text x="832" y="62" text-anchor="end" font-size="12.5" fill="{H.DIM}">webcam · mirrored · 30 FPS</text>
{H.label(832, 94, 25, MONO, still, "end")}
<text x="48" y="318" font-size="12" font-weight="600" fill="{H.INK}">실제 플레이 기록<tspan dx="10" font-weight="400" fill="{H.DIM}">MediaPipe Pose → 1D-CNN → 7 classes</tspan></text>
{H.timeline(48, 331, 784, 13, MONO, still)}''', "실제 플레이 기록에서 관절 좌표와 분류 모델의 확률을 재생하는 그림")


def site(still):
    return wrap(400, 460, f'''<g filter="url(#blur)"><circle cx="210" cy="190" r="130" fill="#1c5fff" opacity=".4"/><circle cx="400" cy="10" r="90" fill="#8f3bff" opacity=".32"/></g>
{H.skeleton(H.Scene(200, 296, 38), still)}
<text x="372" y="38" text-anchor="end" font-size="12.5" fill="{H.DIM}">webcam · mirrored · 30 FPS</text>
{H.label(28, 44, 22, MONO, still)}
{H.timeline(28, 346, 344, 13, MONO, still)}''', "Recorded Body Hero gameplay: a mirrored 3D skeleton with the class probabilities from the shipped model")


if __name__ == "__main__":
    kind, root = sys.argv[1], Path(sys.argv[2])
    make, folder = {"body-hero": (body_hero, "docs/images"), "site": (site, "assets/img")}[kind]
    (root / folder).mkdir(parents=True, exist_ok=True)
    for still in (False, True):
        (root / folder / f"pose-replay{'-still' if still else ''}.svg").write_text(make(still), encoding="utf-8")
