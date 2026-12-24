"""Сборка star.ico из объёмной звезды (нужен Pillow).

Иконка — та же звезда, что и в окне: тёмная скруглённая подложка + logo.star_scene.
Запуск: python make_icon.py
"""
from PIL import Image, ImageDraw

import logo
import theme as th
from preview import scene

SIZES = (16, 24, 32, 48, 64, 256)


def render(size: int) -> Image.Image:
    pal = th.PALETTES["dark"]
    scale = 4  # рисуем крупнее и уменьшаем — ровные края
    big = size * scale
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, big - 1, big - 1], radius=int(big * 0.22),
                        fill=pal["bg"])
    scene(d, big / 2, big / 2 + big * 0.01, big * 0.34, pal)
    return img.resize((size, size), Image.LANCZOS)


def main() -> None:
    base = render(256)
    base.save("star.ico", format="ICO", sizes=[(s, s) for s in SIZES])
    print("saved star.ico")


if __name__ == "__main__":
    main()
