"""«Астра» — графический планировщик задач (Tkinter, только стандартная библиотека).

Что здесь есть:
  * CRUD поверх TaskService (models/service/storage не тронуты);
  * две темы (светлая/тёмная) и два дизайна (комфорт/компакт), переключаемые на лету;
  * выбор шрифта интерфейса;
  * объёмная звезда-логотип, которая читается на обоих фонах;
  * тема, дизайн и шрифт запоминаются в data/settings.json.
"""
from __future__ import annotations

import sys
import tkinter as tk
from datetime import date
from pathlib import Path
from tkinter import font as tkfont
from tkinter import ttk

import logo as logo_mod
import theme as th
from models import STATUSES
from service import PRIORITY_ORDER, TaskService
from settings import load_settings, save_settings
from storage import load_data, save_data

MONTHS = ("янв", "фев", "мар", "апр", "мая", "июн",
          "июл", "авг", "сен", "окт", "ноя", "дек")


class PlaceholderEntry(tk.Entry):
    """Поле ввода с подсказкой-плейсхолдером, знающее о текущей палитре."""

    def __init__(self, master, app: "AstraApp", placeholder: str):
        super().__init__(master, relief="flat", bd=0, highlightthickness=1)
        self.app = app
        self.placeholder = placeholder
        self._showing = False
        app.palette_hooks.append(self.set_palette)
        app.skin(self, font=("input", "normal"))
        self.bind("<FocusIn>", self._on_focus_in, add="+")
        self.bind("<FocusOut>", self._on_focus_out, add="+")
        self.set_palette(app.mgr.pal)
        self._show_placeholder()

    # --- тема ---
    def set_palette(self, pal: dict) -> None:
        self.configure(
            bg=pal["surface_alt"],
            fg=pal["muted"] if self._showing else pal["text"],
            insertbackground=pal["accent"],
            highlightbackground=pal["border"],
            highlightcolor=pal["accent"],
            selectbackground=pal["selection"],
            selectforeground=pal["text"],
            disabledbackground=pal["surface_alt"],
            disabledforeground=pal["muted"],
        )

    # --- плейсхолдер ---
    def _show_placeholder(self) -> None:
        self._showing = True
        self.delete(0, "end")
        self.insert(0, self.placeholder)
        self.configure(fg=self.app.mgr.pal["muted"])

    def _on_focus_in(self, _event=None) -> None:
        if self._showing:
            self._showing = False
            self.delete(0, "end")
            self.configure(fg=self.app.mgr.pal["text"])

    def _on_focus_out(self, _event=None) -> None:
        if not self.get().strip():
            self._show_placeholder()

    def value(self) -> str:
        if self._showing and self.get() == self.placeholder:
            return ""
        return self.get().strip()

    def clear(self) -> None:
        self._showing = False
        self.delete(0, "end")


class Segmented:
    """Сегментированный переключатель (тема, дизайн)."""

    def __init__(self, app: "AstraApp", parent, options, value: str, command):
        self.app = app
        self.command = command
        self.value = value
        self.frame = tk.Frame(parent)
        self.buttons: dict[str, tk.Button] = {}
        for key, label in options:
            btn = tk.Button(self.frame, text=label, relief="flat", bd=0,
                            highlightthickness=0, cursor="hand2",
                            command=lambda k=key: self._click(k))
            btn.pack(side="left", padx=1, pady=1)
            self.buttons[key] = btn

    def _click(self, key: str) -> None:
        self.value = key
        self.paint()
        self.command(key)

    def paint(self) -> None:
        pal = self.app.mgr.pal
        self.frame.configure(bg=pal["border"])
        for key, btn in self.buttons.items():
            active = key == self.value
            btn.configure(
                bg=pal["accent_soft"] if active else pal["surface"],
                fg=pal["accent"] if active else pal["text_dim"],
                activebackground=pal["accent_soft"] if active else pal["surface_alt"],
                activeforeground=pal["accent"] if active else pal["text"],
                font=self.app.font("small", "bold" if active else "normal"),
                padx=12, pady=4,
            )


class AstraApp:
    FILTERS = (("all", "Все"), ("todo", "Новые"), ("in_progress", "В работе"),
               ("done", "Готово"), ("overdue", "Просрочено"))
    SORT_LABELS = {"По сроку": "due_date", "По приоритету": "priority", "По номеру": "id"}
    PRIORITY_TO_LABEL = {"high": "Высокий", "medium": "Средний", "low": "Низкий"}
    LABEL_TO_PRIORITY = {v: k for k, v in PRIORITY_TO_LABEL.items()}
    STATUS_LABELS = {"todo": "Новая", "in_progress": "В работе", "done": "Готово"}
    LABEL_TO_STATUS = {v: k for k, v in STATUS_LABELS.items()}
    STATUS_CYCLE = {"todo": "in_progress", "in_progress": "done", "done": "todo"}

    def __init__(self, root: tk.Tk):
        self.root = root
        self.settings = load_settings()
        self.mgr = th.ThemeManager(self.settings["theme"], self.settings["design"])
        self.mgr.subscribe(self._on_model_change)

        self.family = th.pick_family(sorted(set(tkfont.families(root))),
                                     self.settings.get("font", ""))
        self._font_cache: dict = {}
        self._skins: list = []
        self._palette_hooks: list = []
        self._comboboxes: list = []
        self._segments: list = []
        self._msg_token = 0
        self._wrap_labels: list = []

        self.data = load_data()
        self.svc = TaskService(self.data)
        self.filter_key = "all"

        self.style = ttk.Style(root)

        root.title("Астра — планировщик задач")
        root.geometry("1080x720")
        root.minsize(940, 600)
        root.protocol("WM_DELETE_WINDOW", self._on_close)

        self._build()
        self._apply_theme()
        self.refresh()

        root.bind("<Control-t>", lambda e: self._set_theme(th.TOGGLE[self.mgr.theme]))
        root.bind_all("<MouseWheel>", self._on_wheel)
        root.bind_all("<Button-4>", lambda e: self._scroll(-1))
        root.bind_all("<Button-5>", lambda e: self._scroll(1))

    @property
    def palette_hooks(self) -> list:
        """Хуки виджетов, которым нужна палитра целиком (а не отдельные роли)."""
        return self._palette_hooks

    # ------------------------------------------------------------------ шрифт
    def font(self, key: str, weight: str = "normal", extra: str = ""):
        size = self.mgr.m["fs"].get(key, 10)
        style = " ".join(part for part in
                         ("" if weight == "normal" else weight, extra) if part)
        return (self.family, size, style) if style else (self.family, size)

    def font_obj(self, spec) -> tkfont.Font:
        if spec not in self._font_cache:
            kwargs = {}
            style = spec[2] if len(spec) > 2 else ""
            if "bold" in style:
                kwargs["weight"] = "bold"
            if "overstrike" in style:
                kwargs["overstrike"] = 1
            if "italic" in style:
                kwargs["slant"] = "italic"
            self._font_cache[spec] = tkfont.Font(family=spec[0], size=spec[1], **kwargs)
        return self._font_cache[spec]

    # ------------------------------------------------------------ тема и скины
    def skin(self, widget, **roles):
        """Регистрирует виджет в «системе тем»: цвета берутся из палитры по ключу."""
        self._skins.append((widget, roles))
        self._configure(widget, roles)
        return widget

    def _configure(self, widget, roles: dict) -> None:
        pal = self.mgr.pal
        conf = {}
        for key, value in roles.items():
            if key == "font":
                conf["font"] = self.font(*value)
            elif isinstance(value, str) and value in pal:
                conf[key] = pal[value]
            else:
                conf[key] = value
        try:
            widget.configure(**conf)
        except tk.TclError:
            pass

    def _prune(self) -> None:
        alive = []
        for widget, roles in self._skins:
            try:
                if widget.winfo_exists():
                    alive.append((widget, roles))
            except tk.TclError:
                pass
        self._skins = alive

    def _apply_theme(self) -> None:
        pal = self.mgr.pal
        m = self.mgr.m
        self.root.configure(bg=pal["bg"])
        self.wrap.pack_configure(padx=m["pad"], pady=(max(8, m["pad"] - 6), max(10, m["pad"] - 10)))
        self._prune()
        for widget, roles in list(self._skins):
            self._configure(widget, roles)
        self._style_ttk()
        for hook in list(self._palette_hooks):
            try:
                hook(pal)
            except tk.TclError:
                pass
        for segment in self._segments:
            segment.paint()
        self._layout_padding()
        self._draw_brand()
        self.msg.configure(fg=pal["muted"])
        self.list_canvas.configure(bg=pal["bg"])
        self.list_inner.configure(bg=pal["bg"])

    def _layout_padding(self) -> None:
        gap = self.mgr.m["gap"]
        pad = self.mgr.m["card_pad"]
        self.composer.pack_configure(pady=(gap, 0))
        self.filters.pack_configure(pady=(gap, 0))
        self.list_wrap.pack_configure(pady=(gap, 0))
        self.footer.pack_configure(pady=(gap, 0))
        self.composer_inner.pack_configure(padx=pad, pady=pad)

    def _style_ttk(self) -> None:
        pal = self.mgr.pal
        style = self.style
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(
            "Astra.TCombobox",
            fieldbackground=pal["surface_alt"], background=pal["surface_alt"],
            foreground=pal["text"], arrowcolor=pal["muted"],
            bordercolor=pal["border"], lightcolor=pal["surface_alt"],
            darkcolor=pal["surface_alt"], selectbackground=pal["accent_soft"],
            selectforeground=pal["text"], padding=(8, 5), relief="flat", arrowsize=13,
        )
        style.map(
            "Astra.TCombobox",
            fieldbackground=[("readonly", pal["surface_alt"])],
            foreground=[("readonly", pal["text"])],
            selectbackground=[("readonly", pal["accent_soft"])],
            selectforeground=[("readonly", pal["text"])],
            bordercolor=[("focus", pal["accent"])],
            background=[("active", pal["surface_alt"]), ("readonly", pal["surface_alt"])],
            arrowcolor=[("active", pal["text"])],
        )
        style.configure(
            "Astra.Vertical.TScrollbar",
            troughcolor=pal["bg"], background=pal["border_strong"],
            bordercolor=pal["bg"], darkcolor=pal["border_strong"],
            lightcolor=pal["border_strong"], arrowcolor=pal["muted"],
            relief="flat", gripcount=0, arrowsize=11, width=11,
        )
        style.map(
            "Astra.Vertical.TScrollbar",
            background=[("active", pal["muted"]), ("pressed", pal["muted"])],
            arrowcolor=[("active", pal["text"])],
        )
        # Всплывающий список комбобокса не наследует стиль — задаём явно
        # и пересобираем уже созданные списки (это и была «недопереключённая» тема).
        for pattern, value in (
            ("*TCombobox*Listbox.background", pal["surface"]),
            ("*TCombobox*Listbox.foreground", pal["text"]),
            ("*TCombobox*Listbox.selectBackground", pal["accent_soft"]),
            ("*TCombobox*Listbox.selectForeground", pal["text"]),
            ("*TCombobox*Listbox.font", self.font("body")),
        ):
            try:
                self.root.option_add(pattern, value)
            except tk.TclError:
                pass
        for widget in self._comboboxes:
            try:
                self.root.tk.call("ttk::combobox::ConfigureListbox", str(widget))
            except tk.TclError:
                pass

    # ------------------------------------------------------------------- сборка
    def _build(self) -> None:
        self.wrap = tk.Frame(self.root)
        self.wrap.pack(fill="both", expand=True)
        self.skin(self.wrap, bg="bg")

        self._build_header()
        self._build_composer()
        self._build_filters()
        self._build_list()
        self._build_footer()

    def _build_header(self) -> None:
        self.header = tk.Frame(self.wrap)
        self.header.pack(fill="x")
        self.skin(self.header, bg="bg")

        self.brand = tk.Canvas(self.header, width=280, height=64, highlightthickness=0, bd=0)
        self.brand.pack(side="left")
        self.skin(self.brand, bg="bg")

        controls = tk.Frame(self.header)
        controls.pack(side="right", anchor="n")
        self.skin(controls, bg="bg")

        box = self._group(controls, "ТЕМА")
        self.theme_seg = Segmented(
            self, box, (("light", "Светлая"), ("dark", "Тёмная")),
            self.mgr.theme, lambda key: self._set_theme(key))
        self.theme_seg.frame.pack(anchor="w")

        box = self._group(controls, "ДИЗАЙН")
        self.design_seg = Segmented(
            self, box, (("comfort", "Комфорт"), ("compact", "Компакт")),
            self.mgr.design, lambda key: self._set_design(key))
        self.design_seg.frame.pack(anchor="w")

        self._segments = [self.theme_seg, self.design_seg]

        box = self._group(controls, "ШРИФТ")
        families = sorted(set(tkfont.families(self.root)))
        if self.family not in families:
            families = sorted(families + [self.family])
        self.font_box = ttk.Combobox(box, state="readonly", width=15,
                                     values=families, style="Astra.TCombobox")
        self.font_box.set(self.family)
        self.font_box.bind("<<ComboboxSelected>>", self._on_font_selected)
        self.skin(self.font_box, font=("small", "normal"))
        self._comboboxes.append(self.font_box)
        self.font_box.pack(anchor="w")

    def _group(self, parent, caption: str) -> tk.Frame:
        box = tk.Frame(parent)
        box.pack(side="left", padx=(14, 0))
        self.skin(box, bg="bg")
        cap = tk.Label(box, text=caption, anchor="w")
        cap.pack(anchor="w", pady=(1, 3))
        self.skin(cap, bg="bg", fg="muted", font=("micro", "bold"))
        return box

    def _draw_brand(self) -> None:
        pal = self.mgr.pal
        canvas = self.brand
        canvas.delete("all")

        radius = self.mgr.m["star_radius"]
        cx, cy = radius + 10, radius + 10
        logo_mod.draw_star(canvas, cx, cy, radius, pal)

        wordmark = self.font_obj(self.font("wordmark", "bold"))
        tagline = self.font_obj(self.font("tagline", "bold"))
        h_word = wordmark.metrics("linespace")
        h_tag = tagline.metrics("linespace")
        block = h_word + 2 + h_tag
        top = cy - block / 2

        x0 = cx + radius + 14
        end_word = self._spaced(canvas, x0, top, "АСТРА", wordmark, pal["text"],
                                max(2, int(round(h_word * 0.11))))
        end_tag = self._spaced(canvas, x0 + 1, top + h_word + 2, "ПЛАНИРОВЩИК ЗАДАЧ",
                               tagline, pal["muted"], max(1, int(round(h_tag * 0.28))))

        canvas.configure(width=int(max(end_word, end_tag) + 12),
                         height=int(max(2 * radius + 20, block + 10)))

    def _spaced(self, canvas, x: float, y: float, text: str, fnt, fill: str,
                spacing: int) -> float:
        cursor = x
        for char in text:
            canvas.create_text(cursor, y, text=char, fill=fill, font=fnt, anchor="nw",
                               tags="brand")
            cursor += fnt.measure(char) + spacing
        return cursor

    def _build_composer(self) -> None:
        self.composer = tk.Frame(self.wrap, bd=0, highlightthickness=1)
        self.composer.pack(fill="x")
        self.skin(self.composer, bg="surface", highlightbackground="border",
                  highlightcolor="border")

        self.composer_inner = tk.Frame(self.composer)
        self.composer_inner.pack(fill="x")
        self.skin(self.composer_inner, bg="surface")
        inner = self.composer_inner
        inner.grid_columnconfigure(0, weight=1)

        self._caption(inner, "ЗАДАЧА", 0, 0, "w")
        self.title_entry = PlaceholderEntry(inner, self, "Например: сдать отчёт по практике")
        self.title_entry.grid(row=1, column=0, sticky="ew", ipady=5, padx=(0, 10))
        self.title_entry.bind("<Return>", lambda e: self._add_task())

        self._caption(inner, "СРОК", 0, 1, "w")
        self.date_entry = PlaceholderEntry(inner, self, "ГГГГ-ММ-ДД")
        self.date_entry.configure(width=13)
        self.date_entry.grid(row=1, column=1, sticky="w", ipady=5, padx=(0, 10))
        self.date_entry.bind("<Return>", lambda e: self._add_task())

        self._caption(inner, "ПРИОРИТЕТ", 0, 2, "w")
        self.priority_box = ttk.Combobox(inner, state="readonly", width=10,
                                         values=list(self.PRIORITY_TO_LABEL.values()),
                                         style="Astra.TCombobox")
        self.priority_box.set("Средний")
        self.priority_box.grid(row=1, column=2, sticky="w", padx=(0, 10))
        self.skin(self.priority_box, font=("small", "normal"))
        self._comboboxes.append(self.priority_box)

        add_btn = tk.Button(inner, text="Добавить", relief="flat", bd=0,
                            highlightthickness=0, cursor="hand2",
                            command=self._add_task)
        add_btn.grid(row=1, column=3, sticky="e", ipadx=16, ipady=6)
        self.skin(add_btn, bg="accent", fg="accent_ink",
                  activebackground="accent_press", activeforeground="accent_ink",
                  font=("input", "bold"))
        self._hover(add_btn, "accent", "accent_hover")

    def _caption(self, parent, text: str, row: int, column: int, anchor: str) -> tk.Label:
        label = tk.Label(parent, text=text, anchor=anchor)
        label.grid(row=row, column=column, sticky=anchor, pady=(0, 2))
        self.skin(label, bg="surface", fg="muted", font=("micro", "bold"))
        return label

    def _build_filters(self) -> None:
        self.filters = tk.Frame(self.wrap)
        self.filters.pack(fill="x")
        self.skin(self.filters, bg="bg")

        self.search_entry = PlaceholderEntry(self.filters, self, "Поиск по задачам")
        self.search_entry.configure(width=22)
        self.search_entry.pack(side="right", ipady=5)
        self.search_entry.bind("<KeyRelease>", lambda e: self.refresh())

        self.sort_box = ttk.Combobox(self.filters, state="readonly", width=14,
                                     values=list(self.SORT_LABELS),
                                     style="Astra.TCombobox")
        self.sort_box.set("По сроку")
        self.sort_box.pack(side="right", padx=(0, 8))
        self.sort_box.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        self.skin(self.sort_box, font=("small", "normal"))
        self._comboboxes.append(self.sort_box)

        self.pill_buttons: dict[str, tk.Button] = {}
        for key, label in self.FILTERS:
            btn = tk.Button(self.filters, text=label, relief="flat", bd=0,
                            highlightthickness=0, cursor="hand2",
                            command=lambda k=key: self._set_filter(k))
            btn.pack(side="left", padx=(0, 6), ipadx=12, ipady=5)
            self.pill_buttons[key] = btn

    def _build_list(self) -> None:
        self.list_wrap = tk.Frame(self.wrap)
        self.list_wrap.pack(fill="both", expand=True)
        self.skin(self.list_wrap, bg="bg")

        self.scrollbar = ttk.Scrollbar(self.list_wrap, orient="vertical",
                                       command=lambda *a: self.list_canvas.yview(*a),
                                       style="Astra.Vertical.TScrollbar")
        self.scrollbar.pack(side="right", fill="y")

        self.list_canvas = tk.Canvas(self.list_wrap, highlightthickness=0, bd=0)
        self.list_canvas.pack(side="left", fill="both", expand=True)
        self.list_canvas.configure(yscrollcommand=self.scrollbar.set)

        self.list_inner = tk.Frame(self.list_canvas)
        self._list_window = self.list_canvas.create_window((0, 0), window=self.list_inner,
                                                           anchor="nw")
        self.list_inner.bind("<Configure>", lambda e: self.list_canvas.configure(
            scrollregion=self.list_canvas.bbox("all")))
        self.list_canvas.bind("<Configure>", self._on_list_resize)

    def _build_footer(self) -> None:
        self.footer = tk.Frame(self.wrap)
        self.footer.pack(fill="x")
        self.skin(self.footer, bg="bg")

        self.stats = tk.Label(self.footer, text="", anchor="w")
        self.stats.pack(side="left")
        self.skin(self.stats, bg="bg", fg="muted", font=("small", "normal"))

        self.msg = tk.Label(self.footer, text="", anchor="e")
        self.msg.pack(side="right")
        self.skin(self.msg, bg="bg", fg="muted", font=("small", "bold"))

    # -------------------------------------------------------------- переключения
    def _on_model_change(self, _mgr=None) -> None:
        self._save_prefs()
        self._apply_theme()
        self.refresh()

    def _set_theme(self, key: str) -> None:
        self.mgr.set(theme=key)

    def _set_design(self, key: str) -> None:
        self.mgr.set(design=key)

    def _on_font_selected(self, _event=None) -> None:
        family = self.font_box.get()
        if family and family != self.family:
            self.family = family
            self._font_cache.clear()
            self._on_model_change()

    def _on_wheel(self, event) -> None:
        if isinstance(event.widget, (tk.Entry, ttk.Combobox)):
            return
        if not self._can_scroll():
            return
        steps = max(1, abs(int(event.delta)) // 120) if event.delta else 1
        self.list_canvas.yview_scroll(-steps if event.delta > 0 else steps, "units")

    def _scroll(self, steps: int) -> None:
        if self._can_scroll():
            self.list_canvas.yview_scroll(steps, "units")

    def _can_scroll(self) -> bool:
        return self.list_canvas.winfo_height() < self.list_inner.winfo_reqheight()

    def _save_prefs(self) -> None:
        self.settings.update(theme=self.mgr.theme, design=self.mgr.design,
                             font=self.family)
        save_settings(self.settings)

    def _on_close(self) -> None:
        save_data(self.data)
        self._save_prefs()
        self.root.destroy()

    # ------------------------------------------------------------------- данные
    def _visible_tasks(self):
        sort_by = self.SORT_LABELS.get(self.sort_box.get(), "due_date")
        if self.filter_key == "overdue":
            tasks = self.svc.overdue()
            if sort_by == "priority":
                tasks.sort(key=lambda t: PRIORITY_ORDER.get(t.priority, 9))
            elif sort_by == "id":
                tasks.sort(key=lambda t: t.id)
            else:
                tasks.sort(key=lambda t: (t.due_date == "", t.due_date))
        elif self.filter_key in STATUSES:
            tasks = self.svc.list(status=self.filter_key, sort_by=sort_by)
        else:
            tasks = self.svc.list(sort_by=sort_by)

        query = self.search_entry.value().lower()
        if query:
            tasks = [t for t in tasks
                     if query in t.title.lower() or query in t.description.lower()]
        return tasks

    def refresh(self) -> None:
        self._wrap_labels = []
        for child in self.list_inner.winfo_children():
            child.destroy()
        items = self._visible_tasks()
        if items:
            for task in items:
                self._build_card(self.list_inner, task)
        else:
            self._build_empty_state(self.list_inner)
        self._update_pills()
        self._update_stats()
        self._apply_wraplength(self.list_canvas.winfo_width())
        self.list_canvas.update_idletasks()
        self.list_canvas.configure(scrollregion=self.list_canvas.bbox("all"))

    def _on_list_resize(self, event) -> None:
        self.list_canvas.itemconfigure(self._list_window, width=event.width)
        self._apply_wraplength(event.width)

    def _apply_wraplength(self, width: int) -> None:
        # Ширина текста в карточке зависит только от ширины списка: обратной
        # связи нет, поэтому перерисовка не зацикливается.
        limit = max(180, int(width) - 230)
        for label in self._wrap_labels:
            try:
                label.configure(wraplength=limit)
            except tk.TclError:
                pass

    def _set_filter(self, key: str) -> None:
        if self.filter_key != key:
            self.filter_key = key
            self.refresh()

    # ----------------------------------------------------------------- карточки
    def _priority_color(self, priority: str) -> str:
        pal = self.mgr.pal
        if priority == "high":
            return pal["accent"]
        if priority == "medium":
            return th.mix(pal["accent"], pal["bg"], 0.55)
        return pal["border_strong"]

    def _build_card(self, parent, task) -> None:
        pal = self.mgr.pal
        m = self.mgr.m
        today = date.today().isoformat()
        overdue = bool(task.due_date) and task.due_date < today and task.status != "done"

        card = tk.Frame(parent, bd=0, highlightthickness=1,
                        bg=pal["surface"], highlightbackground=pal["border"],
                        highlightcolor=pal["border"])
        card.pack(fill="x", anchor="w", pady=(0, m["gap"]))

        stripe = tk.Frame(card, width=5, bg=self._priority_color(task.priority))
        stripe.pack(side="left", fill="y")
        stripe.pack_propagate(False)

        status_canvas = tk.Canvas(card, width=24, height=24, highlightthickness=0,
                                  bd=0, bg=pal["surface"], cursor="hand2")
        status_canvas.pack(side="left", padx=(12, 10), pady=m["card_pad"])
        self._paint_status(status_canvas, task.status)
        status_canvas.bind("<Button-1>", lambda e, t=task: self._cycle_status(t))

        text_box = tk.Frame(card, bg=pal["surface"])
        text_box.pack(side="left", fill="x", expand=True, pady=m["card_pad"], padx=(0, 8))

        done = task.status == "done"
        title_lbl = tk.Label(text_box, text=task.title, anchor="w", justify="left",
                             bg=pal["surface"], wraplength=520,
                             fg=pal["text_dim"] if done else pal["text"],
                             font=self.font("body", "bold", "overstrike" if done else ""))
        title_lbl.pack(anchor="w", fill="x")
        self._wrap_labels.append(title_lbl)

        meta = tk.Frame(text_box, bg=pal["surface"])
        meta.pack(anchor="w", pady=(3, 0))

        pieces: list[tuple[str, str]] = []
        if task.due_date:
            pieces.append((self._format_date(task.due_date),
                           pal["danger"] if overdue else pal["muted"]))
        pieces.append((self.PRIORITY_TO_LABEL.get(task.priority, task.priority).lower()
                       + " приоритет", self._priority_color(task.priority)))
        pieces.append((self.STATUS_LABELS.get(task.status, task.status).lower(),
                       pal["muted"]))
        for index, (text, color) in enumerate(pieces):
            if index:
                tk.Label(meta, text="•", bg=pal["surface"], fg=pal["border_strong"],
                         font=self.font("small")).pack(side="left", padx=5)
            tk.Label(meta, text=text, bg=pal["surface"], fg=color,
                     font=self.font("small")).pack(side="left")

        desc_lbl = None
        if task.description:
            preview = task.description
            if len(preview) > 110:
                preview = preview[:109] + "…"
            desc_lbl = tk.Label(text_box, text=preview, anchor="w", justify="left",
                                bg=pal["surface"], fg=pal["muted"],
                                font=self.font("small"), wraplength=520)
            desc_lbl.pack(anchor="w", pady=(4, 0))
            self._wrap_labels.append(desc_lbl)

        actions = tk.Frame(card, bg=pal["surface"])
        actions.pack(side="right", anchor="n", padx=(0, 10), pady=max(2, m["card_pad"] - 3))
        self._ghost_button(actions, "Изменить",
                           lambda t=task: self._open_edit(t)).pack(side="left")
        self._ghost_button(actions, "Удалить",
                           lambda t=task: self._ask_delete(t)).pack(side="left", padx=(2, 0))


    def _ghost_button(self, parent, text: str, command) -> tk.Button:
        pal = self.mgr.pal
        btn = tk.Button(parent, text=text, command=command, relief="flat", bd=0,
                        highlightthickness=0, cursor="hand2",
                        bg=pal["surface"], fg=pal["text_dim"],
                        activebackground=pal["surface_alt"], activeforeground=pal["text"],
                        padx=8, pady=3, font=self.font("small"))
        btn.bind("<Enter>", lambda e, b=btn: b.configure(
            bg=self.mgr.pal["surface_alt"], fg=self.mgr.pal["text"]))
        btn.bind("<Leave>", lambda e, b=btn: b.configure(
            bg=self.mgr.pal["surface"], fg=self.mgr.pal["text_dim"]))
        return btn

    def _paint_status(self, canvas: tk.Canvas, status: str) -> None:
        pal = self.mgr.pal
        canvas.delete("all")
        box = (3, 3, 21, 21)
        if status == "done":
            canvas.create_oval(*box, fill=pal["accent"], outline=pal["accent"])
            canvas.create_line(7, 12, 10, 16, 17, 8, fill=pal["accent_ink"], width=2,
                               capstyle="round", joinstyle="round")
        elif status == "in_progress":
            canvas.create_oval(*box, outline=pal["accent"], width=2)
            canvas.create_arc(5, 5, 19, 19, start=90, extent=180, style="pieslice",
                              fill=pal["accent"], outline="")
        else:
            canvas.create_oval(*box, outline=pal["border_strong"], width=2)

    def _build_empty_state(self, parent) -> None:
        pal = self.mgr.pal
        has_tasks = bool(self.svc.tasks)
        box = tk.Frame(parent, bg=pal["bg"])
        box.pack(fill="both", expand=True, pady=56)
        tk.Label(box, text="Ничего не найдено" if has_tasks else "Пока пусто",
                 bg=pal["bg"], fg=pal["text_dim"],
                 font=self.font("h1", "bold")).pack()
        hint = ("Попробуйте изменить фильтр или поисковый запрос." if has_tasks
                else "Добавьте первую задачу — она появится здесь.")
        tk.Label(box, text=hint, bg=pal["bg"], fg=pal["muted"],
                 font=self.font("small")).pack(pady=(6, 0))

    # ------------------------------------------------------------- подписи/сводка
    def _format_date(self, value: str) -> str:
        try:
            parsed = date.fromisoformat(value)
        except ValueError:
            return value
        return f"{parsed.day} {MONTHS[parsed.month - 1]}"

    def _update_pills(self) -> None:
        pal = self.mgr.pal
        tasks = self.svc.tasks
        counts = {
            "all": len(tasks),
            "todo": sum(1 for t in tasks if t.status == "todo"),
            "in_progress": sum(1 for t in tasks if t.status == "in_progress"),
            "done": sum(1 for t in tasks if t.status == "done"),
            "overdue": len(self.svc.overdue()),
        }
        labels = dict(self.FILTERS)
        for key, btn in self.pill_buttons.items():
            active = key == self.filter_key
            text = labels[key] if not counts[key] else f"{labels[key]} · {counts[key]}"
            btn.configure(
                text=text,
                bg=pal["accent"] if active else pal["surface"],
                fg=pal["accent_ink"] if active else pal["text_dim"],
                activebackground=pal["accent_hover"] if active else pal["surface_alt"],
                activeforeground=pal["accent_ink"] if active else pal["text"],
                font=self.font("small", "bold" if active else "normal"),
            )

    def _update_stats(self) -> None:
        tasks = self.svc.tasks
        total = len(tasks)
        active = sum(1 for t in tasks if t.status != "done")
        done = total - active
        overdue = len(self.svc.overdue())
        self.stats.configure(
            text=f"Всего {total}  ·  активных {active}  ·  готово {done}"
                 f"  ·  просрочено {overdue}  ·  data/tasks.json")

    def _flash(self, text: str, error: bool = False) -> None:
        pal = self.mgr.pal
        self.msg.configure(text=text, fg=pal["danger"] if error else pal["muted"])
        self._msg_token += 1
        token = self._msg_token
        self.root.after(5000, lambda: self._clear_msg(token))

    def _clear_msg(self, token: int) -> None:
        if token == self._msg_token:
            self.msg.configure(text="")

    # ---------------------------------------------------------------- действия
    def _add_task(self) -> None:
        title = self.title_entry.value()
        due = self.date_entry.value()
        priority = self.LABEL_TO_PRIORITY.get(self.priority_box.get(), "medium")
        try:
            self.svc.add(title, "", due, priority)
        except ValueError as exc:
            self._flash(str(exc), error=True)
            return
        save_data(self.data)
        self.title_entry.clear()
        self.date_entry.clear()
        self.filter_key = "all"
        self.refresh()
        self.list_canvas.yview_moveto(0.0)
        self._flash("Задача добавлена")

    def _cycle_status(self, task) -> None:
        nxt = self.STATUS_CYCLE.get(task.status, "todo")
        try:
            self.svc.set_status(task.id, nxt)
        except (ValueError, KeyError) as exc:
            self._flash(str(exc), error=True)
            return
        save_data(self.data)
        self.refresh()
        self._flash("Статус: " + self.STATUS_LABELS[nxt].lower())

    # ------------------------------------------------------------- диалоги
    def _dialog(self, title: str):
        pal = self.mgr.pal
        top = tk.Toplevel(self.root)
        top.title(title)
        top.configure(bg=pal["surface"])
        top.resizable(False, False)
        top.transient(self.root)
        body = tk.Frame(top, bg=pal["surface"])
        body.pack(fill="both", expand=True, padx=22, pady=18)
        top.bind("<Escape>", lambda e: top.destroy())
        return top, body

    def _show_dialog(self, top: tk.Toplevel) -> None:
        top.update_idletasks()
        width = max(380, top.winfo_reqwidth())
        height = top.winfo_reqheight()
        x = self.root.winfo_rootx() + max(0, (self.root.winfo_width() - width) // 2)
        y = self.root.winfo_rooty() + max(30, (self.root.winfo_height() - height) // 3)
        top.geometry(f"{width}x{height}+{x}+{y}")
        top.grab_set()
        top.focus_set()

    def _dialog_entry(self, parent, value: str) -> tk.Entry:
        pal = self.mgr.pal
        entry = tk.Entry(parent, relief="flat", bd=0, highlightthickness=1,
                         bg=pal["surface_alt"], fg=pal["text"],
                         insertbackground=pal["accent"],
                         highlightbackground=pal["border"], highlightcolor=pal["accent"],
                         selectbackground=pal["selection"], selectforeground=pal["text"],
                         font=self.font("input"))
        entry.insert(0, value)
        return entry

    def _dialog_button(self, parent, text: str, command, primary: bool = True) -> tk.Button:
        pal = self.mgr.pal
        if primary:
            bg, fg, active_bg = pal["accent"], pal["accent_ink"], pal["accent_hover"]
        else:
            bg, fg, active_bg = pal["surface_alt"], pal["text_dim"], pal["border"]
        return tk.Button(parent, text=text, command=command, relief="flat", bd=0,
                         highlightthickness=0, cursor="hand2", padx=14, pady=7,
                         bg=bg, fg=fg, activebackground=active_bg, activeforeground=fg,
                         font=self.font("small", "bold" if primary else "normal"))

    def _dialog_caption(self, parent, text: str) -> tk.Label:
        pal = self.mgr.pal
        label = tk.Label(parent, text=text, bg=pal["surface"], fg=pal["muted"],
                         font=self.font("micro", "bold"))
        label.pack(anchor="w", pady=(0, 2))
        return label

    def _open_edit(self, task) -> None:
        pal = self.mgr.pal
        top, body = self._dialog(f"Задача №{task.id}")

        self._dialog_caption(body, "НАЗВАНИЕ")
        title_entry = self._dialog_entry(body, task.title)
        title_entry.pack(fill="x", ipady=5, pady=(0, 12))

        self._dialog_caption(body, "ОПИСАНИЕ")
        desc_entry = self._dialog_entry(body, task.description)
        desc_entry.pack(fill="x", ipady=5, pady=(0, 12))

        row = tk.Frame(body, bg=pal["surface"])
        row.pack(fill="x")

        col_due = tk.Frame(row, bg=pal["surface"])
        col_due.pack(side="left", fill="x", expand=True)
        self._dialog_caption(col_due, "СРОК")
        due_entry = self._dialog_entry(col_due, task.due_date)
        due_entry.pack(fill="x", ipady=5)

        col_prio = tk.Frame(row, bg=pal["surface"])
        col_prio.pack(side="left", fill="x", expand=True, padx=(10, 0))
        self._dialog_caption(col_prio, "ПРИОРИТЕТ")
        prio_box = ttk.Combobox(col_prio, state="readonly",
                                values=list(self.PRIORITY_TO_LABEL.values()),
                                style="Astra.TCombobox", font=self.font("small"))
        prio_box.set(self.PRIORITY_TO_LABEL.get(task.priority, "Средний"))
        prio_box.pack(fill="x")

        col_status = tk.Frame(row, bg=pal["surface"])
        col_status.pack(side="left", fill="x", expand=True, padx=(10, 0))
        self._dialog_caption(col_status, "СТАТУС")
        status_box = ttk.Combobox(col_status, state="readonly",
                                  values=list(self.STATUS_LABELS.values()),
                                  style="Astra.TCombobox", font=self.font("small"))
        status_box.set(self.STATUS_LABELS.get(task.status, "Новая"))
        status_box.pack(fill="x")

        error_lbl = tk.Label(body, text="", bg=pal["surface"], fg=pal["danger"],
                             font=self.font("small"), anchor="w", wraplength=420,
                             justify="left")
        error_lbl.pack(anchor="w", pady=(10, 0))

        buttons = tk.Frame(body, bg=pal["surface"])
        buttons.pack(fill="x", pady=(10, 0))

        def on_save():
            try:
                self.svc.edit(
                    task.id,
                    title=title_entry.get().strip(),
                    description=desc_entry.get().strip(),
                    due_date=due_entry.get().strip(),
                    priority=self.LABEL_TO_PRIORITY.get(prio_box.get(), "medium"),
                    status=self.LABEL_TO_STATUS.get(status_box.get(), "todo"),
                )
            except (ValueError, KeyError) as exc:
                error_lbl.configure(text=str(exc))
                return
            save_data(self.data)
            top.destroy()
            self.refresh()
            self._flash("Изменения сохранены")

        self._dialog_button(buttons, "Сохранить", on_save).pack(side="right")
        self._dialog_button(buttons, "Отмена", top.destroy,
                            primary=False).pack(side="right", padx=(0, 8))

        top.bind("<Return>", lambda e: on_save())
        self._show_dialog(top)
        title_entry.focus_set()

    def _ask_delete(self, task) -> None:
        pal = self.mgr.pal
        top, body = self._dialog("Удаление")

        tk.Label(body, text="Удалить задачу?", bg=pal["surface"], fg=pal["text"],
                 font=self.font("h1", "bold")).pack(anchor="w")
        tk.Label(body, text=task.title[:90], bg=pal["surface"], fg=pal["muted"],
                 font=self.font("small"), wraplength=360, justify="left").pack(
            anchor="w", pady=(6, 14))

        buttons = tk.Frame(body, bg=pal["surface"])
        buttons.pack(fill="x")

        def on_delete():
            self.svc.delete(task.id)
            save_data(self.data)
            top.destroy()
            self.refresh()
            self._flash("Задача удалена")

        delete_btn = self._dialog_button(buttons, "Удалить", on_delete)
        delete_btn.configure(bg=pal["danger"],
                             activebackground=th.mix(pal["danger"], pal["shadow"], 0.18))
        delete_btn.pack(side="right")
        self._dialog_button(buttons, "Отмена", top.destroy,
                            primary=False).pack(side="right", padx=(0, 8))

        self._show_dialog(top)

    # ------------------------------------------------------------------- ховеры
    def _hover(self, widget, base: str, hot: str) -> None:
        widget.bind("<Enter>", lambda e, b=widget: b.configure(bg=self.mgr.pal[hot]),
                    add="+")
        widget.bind("<Leave>", lambda e, b=widget: b.configure(bg=self.mgr.pal[base]),
                    add="+")


def _icon_path() -> Path:
    """star.ico рядом со скриптом или внутри собранного PyInstaller exe."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / "star.ico"


def main() -> None:
    if sys.platform == "win32":
        try:
            from ctypes import windll
            windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    root = tk.Tk()
    try:
        icon = _icon_path()
        if icon.exists():
            root.iconbitmap(default=str(icon))
    except tk.TclError:
        pass
    AstraApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
