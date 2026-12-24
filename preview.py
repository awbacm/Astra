"""Рендер статичного макета интерфейса «Астра» (светлая и тёмная тема) в PNG.

Нужен только для просмотра дизайна: использует ту же палитру и тот же
генератор объёмной звезды (logo.star_scene), что и настоящее окно.
"""
from __future__ import annotations

from PIL import Image, ImageDraw, ImageFont

import logo
import theme as th

FONT_DIR = "/usr/share/fonts/truetype/dejavu/"
W, H = 1080, 760


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(FONT_DIR + name, size)


def scene(draw: ImageDraw.ImageDraw, cx: float, cy: float, radius: float, pal: dict) -> None:
    for op in logo.star_scene(cx, cy, radius, pal):
        kind = op[0]
        if kind == "poly":
            _, flat, fill, outline, width = op
            pts = [(flat[i], flat[i + 1]) for i in range(0, len(flat), 2)]
            if fill:
                draw.polygon(pts, fill=fill)
            if outline:
                draw.line(pts + [pts[0]], fill=outline,
                          width=max(1, int(round(width))), joint="curve")
        elif kind == "line":
            _, flat, color, width = op
            draw.line([(flat[0], flat[1]), (flat[2], flat[3])], fill=color,
                      width=max(1, int(round(width))))
        elif kind == "oval":
            _, x0, y0, x1, y1, fill, outline = op
            draw.ellipse([x0, y0, x1, y1], fill=fill, outline=outline or None)


def spaced(draw, x, y, text, fnt, fill, spacing):
    for ch in text:
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += fnt.getlength(ch) + spacing
    return x


def panel(theme_name: str) -> Image.Image:
    pal = th.PALETTES[theme_name]
    m = th.DESIGNS["comfort"]
    pad = m["pad"]
    img = Image.new("RGB", (W, H), pal["bg"])
    d = ImageDraw.Draw(img)

    f_word = font(30, True)
    f_tag = font(11, True)
    f_cap = font(11, True)
    f_small = font(14)
    f_small_b = font(14, True)
    f_body = font(16, True)
    f_meta = font(13)

    # ---------------- шапка: звезда + леттеринг ----------------
    radius = m["star_radius"]
    cx, cy = pad + radius + 10, pad + radius + 10
    scene(d, cx, cy, radius, pal)

    block = f_word.size + 6 + f_tag.size
    top = cy - block / 2
    x0 = cx + radius + 14
    spaced(d, x0, top, "АСТРА", f_word, pal["text"], 5)
    spaced(d, x0 + 1, top + f_word.size + 8, "ПЛАНИРОВЩИК ЗАДАЧ", f_tag,
           pal["muted"], 3)

    # сегменты справа
    def segmented(right_x, caption, values, active, width_each=104):
        cap_w = len(caption) * 8
        box_top = pad + 2
        d.text((right_x - cap_w, box_top), caption, font=f_cap, fill=pal["muted"])
        y = box_top + 18
        total = len(values) * width_each
        left = right_x - total
        d.rectangle([left, y, right_x, y + 30], fill=pal["border"])
        for i, val in enumerate(values):
            bx = left + 1 + i * width_each
            on = i == active
            d.rectangle([bx, y + 1, bx + width_each - 2, y + 29],
                        fill=pal["accent_soft"] if on else pal["surface"])
            tw = f_small_b.getlength(val)
            d.text((bx + (width_each - tw) / 2, y + 6), val, font=f_small_b,
                   fill=pal["accent"] if on else pal["text_dim"])
        return left

    font_right = W - pad
    d.rectangle([font_right - 150, pad + 18, font_right, pad + 48],
                fill=pal["surface_alt"], outline=pal["border"])
    d.text((font_right - 140, pad + 23), "DejaVu Sans", font=f_small, fill=pal["text"])
    d.text((font_right - 166, pad + 2), "ШРИФТ", font=f_cap, fill=pal["muted"])

    left2 = segmented(font_right - 176, "ДИЗАЙН", ["Комфорт", "Компакт"], 0)
    segmented(left2 - 16, "ТЕМА", ["Светлая", "Тёмная"],
              0 if theme_name == "light" else 1)

    # ---------------- композер ----------------
    y = pad + 2 * radius + 34
    comp_h = 84
    d.rectangle([pad, y, W - pad, y + comp_h], fill=pal["surface"], outline=pal["border"])
    inner_y = y + m["card_pad"]
    d.text((pad + m["card_pad"], inner_y), "ЗАДАЧА", font=f_cap, fill=pal["muted"])
    d.rectangle([pad + m["card_pad"], inner_y + 20, W - pad - 430, inner_y + 54],
                fill=pal["surface_alt"], outline=pal["border"])
    d.text((pad + m["card_pad"] + 10, inner_y + 28), "Например: сдать отчёт по практике",
           font=f_small, fill=pal["muted"])
    d.text((W - pad - 412, inner_y), "СРОК", font=f_cap, fill=pal["muted"])
    d.rectangle([W - pad - 412, inner_y + 20, W - pad - 290, inner_y + 54],
                fill=pal["surface_alt"], outline=pal["border"])
    d.text((W - pad - 402, inner_y + 28), "ГГГГ-ММ-ДД", font=f_small, fill=pal["muted"])
    d.text((W - pad - 272, inner_y), "ПРИОРИТЕТ", font=f_cap, fill=pal["muted"])
    d.rectangle([W - pad - 272, inner_y + 20, W - pad - 148, inner_y + 54],
                fill=pal["surface_alt"], outline=pal["border"])
    d.text((W - pad - 262, inner_y + 28), "Средний", font=f_small, fill=pal["text"])
    d.rectangle([W - pad - 136, inner_y + 20, W - pad - m["card_pad"] + 15, inner_y + 54],
                fill=pal["accent"])
    tw = f_small_b.getlength("Добавить")
    d.text((W - pad - 136 + (151 - tw) / 2, inner_y + 28), "Добавить",
           font=f_small_b, fill=pal["accent_ink"])

    # ---------------- пилюли фильтров + поиск ----------------
    y += comp_h + m["gap"] + 4
    filters = [("Все · 6", True), ("Новые · 3", False), ("В работе · 1", False),
               ("Готово · 2", False), ("Просрочено · 1", False)]
    fx = pad
    for text, active in filters:
        tw = f_small_b.getlength(text)
        d.rectangle([fx, y, fx + tw + 26, y + 32],
                    fill=pal["accent"] if active else pal["surface"],
                    outline=pal["accent"] if active else pal["border"])
        d.text((fx + 13, y + 7), text, font=f_small_b,
               fill=pal["accent_ink"] if active else pal["text_dim"])
        fx += tw + 32

    d.rectangle([W - pad - 240, y, W - pad, y + 32], fill=pal["surface_alt"],
                outline=pal["border"])
    d.text((W - pad - 230, y + 7), "Поиск по задачам", font=f_small, fill=pal["muted"])
    d.rectangle([W - pad - 386, y, W - pad - 250, y + 32], fill=pal["surface_alt"],
                outline=pal["border"])
    d.text((W - pad - 376, y + 7), "По сроку", font=f_small, fill=pal["text"])

    # ---------------- карточки задач ----------------
    y += 46
    tasks = [
        ("Сдать отчёт по практике", "27 дек", "высокий приоритет", "в работе",
         "high", "in_progress", False),
        ("Дописать техническую документацию", "28 дек", "средний приоритет", "новая",
         "medium", "todo", False),
        ("Подготовить демо для защиты проекта", "30 дек", "средний приоритет", "новая",
         "medium", "todo", False),
        ("Проверить формулу расчёта налога", "21 дек", "высокий приоритет", "новая",
         "high", "todo", True),
        ("Созвон с сокурсником по ТЗ", "", "низкий приоритет", "готова",
         "low", "done", False),
    ]
    for title, due, prio, status, priority, status_key, overdue in tasks:
        h = 72
        d.rectangle([pad, y, W - pad, y + h], fill=pal["surface"], outline=pal["border"])
        if priority == "high":
            stripe = pal["accent"]
        elif priority == "medium":
            stripe = th.mix(pal["accent"], pal["bg"], 0.55)
        else:
            stripe = pal["border_strong"]
        d.rectangle([pad + 1, y + 1, pad + 5, y + h - 1], fill=stripe)

        scx, scy = pad + 30, y + 24
        r = 10
        if status_key == "done":
            d.ellipse([scx - r, scy - r, scx + r, scy + r], fill=pal["accent"])
            d.line([(scx - 4, scy), (scx - 1, scy + 4), (scx + 5, scy - 4)],
                   fill=pal["accent_ink"], width=2, joint="curve")
        elif status_key == "in_progress":
            d.ellipse([scx - r, scy - r, scx + r, scy + r], outline=pal["accent"], width=2)
            d.pieslice([scx - r + 2, scy - r + 2, scx + r - 2, scy + r - 2],
                       start=90, end=270, fill=pal["accent"])
        else:
            d.ellipse([scx - r, scy - r, scx + r, scy + r],
                      outline=pal["border_strong"], width=2)

        tx = pad + 52
        d.text((tx, y + 14), title, font=f_body,
               fill=pal["text_dim"] if status_key == "done" else pal["text"])
        if status_key == "done":
            w = f_body.getlength(title)
            d.line([(tx, y + 25), (tx + w, y + 25)], fill=pal["text_dim"], width=1)

        mx = tx
        if due:
            d.text((mx, y + 42), due, font=f_meta,
                   fill=pal["danger"] if overdue else pal["muted"])
            mx += f_meta.getlength(due) + 16
        d.text((mx, y + 42), prio, font=f_meta,
               fill=pal["accent"] if priority == "high"
               else (th.mix(pal["accent"], pal["bg"], 0.55) if priority == "medium"
                     else pal["border_strong"]))
        mx += f_meta.getlength(prio) + 16
        d.text((mx, y + 42), status, font=f_meta, fill=pal["muted"])

        for i, label in enumerate(["Изменить", "Удалить"]):
            tw = f_small.getlength(label)
            bx = W - pad - 16 - tw - (0 if i == 0 else f_small.getlength("Изменить") + 26)
            d.text((bx, y + 14), label, font=f_small, fill=pal["text_dim"])
        y += h + m["gap"]

    # ---------------- подвал ----------------
    d.text((pad, H - 34),
           "Всего 5  ·  активных 4  ·  готово 1  ·  просрочено 1  ·  data/tasks.json",
           font=f_meta, fill=pal["muted"])
    d.text((W - pad - 190, H - 34), "Изменения сохранены", font=f_meta, fill=pal["muted"])
    return img


def main() -> None:
    light = panel("light")
    dark = panel("dark")
    gap = 24
    canvas = Image.new("RGB", (W, H * 2 + gap), "#0F0D0C")
    canvas.paste(light, (0, 0))
    canvas.paste(dark, (0, H + gap))
    canvas.save("/home/user/astra/astra_preview.png")
    print("saved /home/user/astra/astra_preview.png")


if __name__ == "__main__":
    main()
