"""실제 플레이 기록 재생 그림을 다른 저장소용 크기로 만든다. 뼈대와 확률은 머리 그림과 같다(hero.py).

사용: python3 scripts/replay.py body-hero <저장소 경로>   → docs/images/pose-replay{,-still}-{light,dark}.svg
      python3 scripts/replay.py site <저장소 경로>        → assets/img/pose-replay{,-still}-{light,dark}.svg
"""
import sys
from pathlib import Path

import hero as H
from make_assets import FONT, MONO


def wrap(w, h, body, label):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">
<!-- 생성 코드: github.com/wlgptjd333/wlgptjd333 scripts/replay.py -->
<defs>{H.defs(w, h)}</defs><g font-family="{FONT}" clip-path="url(#c)">
{body}
</g></svg>
'''


def body_hero(still):
    return wrap(880, 440, f'''{H.backdrop(880, 440, [(580, 200, 150), (860, 30, 110), (10, 430, 120)])}
{H.skeleton(H.Scene(572, 276, 38), still)}
<text x="46" y="112" font-size="56" font-weight="800" letter-spacing="-1.5" fill="{H.INK}">Body Hero</text>
<text x="48" y="156" font-size="23" font-weight="600" letter-spacing="-.3" fill="{H.INK}">당신의 주먹이 곧 조이패드.</text>
<text x="48" y="192" font-size="15.5" fill="{H.DIM}">웹캠 하나로 하는 2D 복싱 게임<tspan x="48" dy="24">GPU 없이 30 FPS 실시간 동작 인식</tspan></text>
<text x="832" y="62" text-anchor="end" font-size="12.5" fill="{H.DIM}">webcam · mirrored · 30 FPS</text>
{H.label(832, 94, 25, MONO, still, "end")}
<text x="48" y="318" font-size="12" font-weight="600" fill="{H.INK}">실제 플레이 기록<tspan dx="10" font-weight="400" fill="{H.DIM}">MediaPipe Pose → 1D-CNN → 7 classes</tspan></text>
{H.timeline(48, 331, 784, 13, MONO, still)}''', "실제 플레이 기록에서 관절 좌표와 분류 모델의 확률을 재생하는 그림")


def site(still):
    return wrap(400, 460, f'''{H.backdrop(400, 460, [(210, 190, 130), (400, 10, 90)])}
{H.skeleton(H.Scene(200, 296, 38), still)}
<text x="372" y="38" text-anchor="end" font-size="12.5" fill="{H.DIM}">webcam · mirrored · 30 FPS</text>
{H.label(28, 44, 22, MONO, still)}
{H.timeline(28, 346, 344, 13, MONO, still)}''', "Recorded Body Hero gameplay: a mirrored 3D skeleton with the class probabilities from the shipped model")


if __name__ == "__main__":
    kind, root = sys.argv[1], Path(sys.argv[2])
    make, folder = {"body-hero": (body_hero, "docs/images"), "site": (site, "assets/img")}[kind]
    (root / folder).mkdir(parents=True, exist_ok=True)
    for theme in H.PALETTES:
        H.use(theme)
        for still in (False, True):
            name = f"pose-replay{'-still' if still else ''}-{theme}.svg"
            (root / folder / name).write_text(make(still), encoding="utf-8")
