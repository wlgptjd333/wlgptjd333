"""카드에 넣을 그림(scripts/shots/*.webp)을 프로젝트 저장소의 원본에서 만든다. Pillow, numpy가 필요하다.

    python3 scripts/make_shots.py <body-hero 폴더> <store-anomaly-service 폴더>

- body-hero.webp: 게임에 들어 있는 배경, 몬스터, 글러브 그림을 합친 장면 (플레이 화면 캡처가 아니다)
- store-<동작>-{light,dark}.webp: 학습 영상에서 뽑은 관절 그림(actions_skeleton.png)에서 배경만 지운 것
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

SHOTS = Path(__file__).with_name("shots")
# 원본 그림에서 동작별 칸의 왼쪽 위 좌표
CELLS = {"push": (578, 262), "sit": (12, 440), "fall": (12, 973)}
CELL_W, CELL_H = 470, 140
GROUND = 131  # 이 줄부터 아래에는 바닥선이 있다


def body_hero(repo):
    tex = repo / "assets/textures"
    w, h = 1040, 624
    bg = Image.open(tex / "bg/bg_stage1_burger.png").convert("RGB")
    x = (bg.width - w) // 2 - 10
    scene = ImageEnhance.Brightness(bg.crop((x, 120, x + w, 120 + h))).enhance(.72).convert("RGBA")

    def put(path, width, cx, top, angle=0):
        im = Image.open(tex / path).convert("RGBA")
        im = im.crop(im.getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox())
        # 원본 가장자리에 남은 흰 점을 없애려고 테두리를 조금 깎는다
        im.putalpha(im.getchannel("A").filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(.8)))
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
        im = im.rotate(angle, Image.BICUBIC, expand=True)
        scene.alpha_composite(im, (cx - im.width // 2, top))

    put("characters/enemies/burger/burger_punch_l_03.png", 560, 590, 60)
    put("characters/player/left_glove.png", 190, 360, 400, -10)
    put("characters/player/right_glove.png", 190, 850, 370, 10)
    scene.convert("RGB").save(SHOTS / "body-hero.webp", quality=84, method=6)


def store(repo):
    src = np.asarray(Image.open(repo / "training/docs/images/actions_skeleton.png").convert("RGB")).astype(float) / 255
    for name, (x, y) in CELLS.items():
        c = src[y:y + CELL_H, x:x + CELL_W]
        # 흰 배경 위에 그린 선을 투명도와 색으로 나눈다. 옅은 칸 나눔선은 지운다.
        a = 1 - c.min(axis=2)
        rgb = np.where(a[..., None] > 0, (c - (1 - a[..., None])) / np.maximum(a[..., None], 1e-6), 0)
        a = np.where(a < .14, 0, a)
        sat = rgb.max(axis=2) - rgb.min(axis=2)
        line = (np.arange(CELL_H)[:, None] >= GROUND) & (sat < .3) & (a < .3)
        a = np.clip(np.where(line, 0, a) * 1.25, 0, 1)
        for theme in ("light", "dark"):
            out = rgb.copy()
            if theme == "dark":  # 어두운 카드에서는 회색·검정 선을 밝은색으로, 파랑과 주황은 조금 밝게
                k = np.clip((sat - .25) / .3, 0, 1)[..., None]
                out = (1 - k) * np.array([.90, .92, .96]) + k * (rgb * .75 + .25)
            im = Image.fromarray((np.dstack([out, a]) * 255).round().astype("uint8"), "RGBA")
            im.save(SHOTS / f"store-{name}-{theme}.webp", lossless=True, method=6)


if __name__ == "__main__":
    body_hero(Path(sys.argv[1]))
    store(Path(sys.argv[2]))
