"""Объёмная звезда-логотип.

Геометрия и раскраска считаются без Tk (функция star_scene), поэтому один и
тот же код рисует звезду и в окне (Canvas), и в статичном макете (PIL).

Звезда «гранёная»: 10 треугольных граней со светотенью, тёмный ободок,
фаска, блик и мягкое свечение — на тёмной теме добавлено свечение и подсветка
контура, чтобы звезда не сливалась с фоном.
"""
from __future__ import annotations

import math

import theme as th

_LIGHT = (-0.62, -0.78)  # направление на источник света (слева-сверху)


def _star_points(cx: float, cy: float, r_out: float, r_in: float, rot_deg: float = -90.0):
    points = []
    for i in range(10):
        angle = math.radians(rot_deg + i * 36.0)
        radius = r_out if i % 2 == 0 else r_in
        points.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    return points


def _scale(points, cx: float, cy: float, k: float):
    return [(cx + (x - cx) * k, cy + (y - cy) * k) for x, y in points]


def _flat(points) -> list[float]:
    out: list[float] = []
    for x, y in points:
        out.extend((x, y))
    return out


def star_scene(cx: float, cy: float, radius: float, pal: dict) -> list[tuple]:
    """Слои отрисовки звезды, снизу вверх.

    Формат операций:
      ("poly", flat_coords, fill|"", outline|"", width)
      ("line", flat_coords, color, width)
      ("oval", x0, y0, x1, y1, fill|"", outline|"")
    """
    ops: list[tuple] = []
    is_dark = th.luminance(pal["bg"]) < 0.4
    base = _star_points(cx, cy, radius, radius * 0.40)

    # 1. мягкое свечение (гало), смешанное с фоном
    glow = ((1.46, 0.06), (1.30, 0.11), (1.16, 0.18), (1.06, 0.26))
    for k, alpha in glow:
        pts = _scale(base, cx, cy, k)
        ops.append(("poly", _flat(pts), th.mix(pal["bg"], pal["star_glow"], alpha), "", 0))

    # 2. падающая тень
    shadow = _scale(base, cx, cy, 1.0)
    offset = radius * (0.16 if is_dark else 0.13)
    shadow = [(x + radius * 0.03, y + offset) for x, y in shadow]
    ops.append(("poly", _flat(shadow),
                th.mix(pal["bg"], pal["shadow"], 0.50 if is_dark else 0.34), "", 0))

    # 3. корпус-«толщина» звезды
    body = _scale(base, cx, cy, 0.99)
    ops.append(("poly", _flat(body),
                th.mix(pal["star_base"], pal["star_lo"], 0.50 if is_dark else 0.86), "", 0))

    # 4. гранёный кристалл: 10 треугольных граней
    ring = _scale(base, cx, cy, 0.90)
    deep = th.mix(pal["star_base"], pal["star_lo"], 0.88)
    count = len(ring)
    for i in range(count):
        p, q = ring[i], ring[(i + 1) % count]
        mx = (p[0] + q[0]) * 0.5 - cx
        my = (p[1] + q[1]) * 0.5 - cy
        dist = math.hypot(mx, my) or 1.0
        lambert = (mx / dist) * _LIGHT[0] + (my / dist) * _LIGHT[1]
        # ламберт [-1..1] -> тон [0..1]: грани различаются и в тени, и на свету
        tone = max(0.0, min(1.0, 0.5 + 0.5 * lambert))
        ops.append(("poly", _flat([(cx, cy), p, q]), th.mix(deep, pal["star_hi"], tone), "", 0))

    # 5. рёбра-фаски: светлые блики на освещённых рёбрах, тёмные — на теневых
    for p in ring:
        dx, dy = p[0] - cx, p[1] - cy
        dist = math.hypot(dx, dy) or 1.0
        facing = (dx / dist) * _LIGHT[0] + (dy / dist) * _LIGHT[1]
        if facing > 0.2:
            ops.append(("line", [cx, cy, p[0], p[1]],
                        th.mix(pal["star_hi"], "#FFFFFF", 0.34), max(1.1, radius * 0.036)))
        elif facing < -0.2:
            ops.append(("line", [cx, cy, p[0], p[1]],
                        th.mix(pal["star_lo"], "#000000", 0.28), max(1.0, radius * 0.030)))

    # 6. чёткий контур кристалла (на тёмной теме — светлее, чтобы не терялся)
    rim = th.mix(pal["star_lo"], "#000000", 0.42) if not is_dark else th.mix(pal["star_hi"], "#000000", 0.25)
    ops.append(("poly", _flat(ring), "", rim, max(1.2, radius * 0.05)))

    # 7. блик внутри верхнего луча (точка проверена на попадание в грань)
    hx, hy = cx - radius * 0.05, cy - radius * 0.44
    hr = radius * 0.07
    ops.append(("oval", hx - hr, hy - hr, hx + hr, hy + hr,
                th.mix(pal["star_hi"], "#FFFFFF", 0.62), ""))

    return ops


def draw_star(canvas, cx: float, cy: float, radius: float, pal: dict) -> None:
    """Рисует звезду на tk.Canvas (все элементы — с тегом 'star')."""
    for op in star_scene(cx, cy, radius, pal):
        kind = op[0]
        if kind == "poly":
            _, coords, fill, outline, width = op
            canvas.create_polygon(coords, fill=fill, outline=outline or "",
                                  width=width, joinstyle="round", tags="star")
        elif kind == "line":
            _, coords, color, width = op
            canvas.create_line(coords, fill=color, width=width,
                               capstyle="round", tags="star")
        elif kind == "oval":
            _, x0, y0, x1, y1, fill, outline = op
            canvas.create_oval(x0, y0, x1, y1, fill=fill,
                               outline=outline or "", width=0, tags="star")
