"""Platps: окно планировщика (доска в стиле Worktile). Логика берётся из service.py."""
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

from service import TaskService
from storage import DEFAULT_PATH, load_data, save_data

TEXT = {
    "ru": {'title': 'Планировщик задач', 'sub': 'Дисциплина начинается с плана на сегодня.', 'new': '+ Новая задача', 'search': 'Поиск', 'board': 'Доска', 'list': 'Все задачи', 'overdue': 'Просроченные', 'todo': 'Сделать', 'in_progress': 'В работе', 'done': 'Готово', 'high': 'высокий', 'medium': 'средний', 'low': 'низкий', 'due': 'Срок', 'none': 'нет', 'priority': 'Приоритет', 'back': '◀ Назад', 'next': 'Дальше ▶', 'edit': 'Изменить', 'delete': 'Удалить', 'save': 'Сохранить', 'task': 'Задача', 'name': 'Название', 'desc': 'Описание', 'date': 'Срок ГГГГ-ММ-ДД', 'ask': 'Удалить «{}»?', 'empty': 'Здесь пока нет задач', 'yours': 'ВАШИ ЗАДАЧИ', 'e_empty': 'Название не может быть пустым', 'e_long': 'Название длиннее 120 символов', 'e_date': 'Дата должна быть в формате ГГГГ-ММ-ДД'},
    "kk": {'title': 'Тапсырма жоспарлаушысы', 'sub': 'Тәртіп бүгінгі жоспардан басталады.', 'new': '+ Жаңа тапсырма', 'search': 'Іздеу', 'board': 'Тақта', 'list': 'Барлық тапсырмалар', 'overdue': 'Мерзімі өткен', 'todo': 'Жоспарда', 'in_progress': 'Орындалуда', 'done': 'Дайын', 'high': 'жоғары', 'medium': 'орташа', 'low': 'төмен', 'due': 'Мерзімі', 'none': 'жоқ', 'priority': 'Басымдық', 'back': '◀ Артқа', 'next': 'Алға ▶', 'edit': 'Өзгерту', 'delete': 'Жою', 'save': 'Сақтау', 'task': 'Тапсырма', 'name': 'Атауы', 'desc': 'Сипаттамасы', 'date': 'Мерзімі ЖЖЖЖ-АА-КК', 'ask': '«{}» жойылсын ба?', 'empty': 'Мұнда әзірге тапсырма жоқ', 'yours': 'СІЗДІҢ ТАПСЫРМАЛАРЫҢЫЗ', 'e_empty': 'Атауы бос болмауы керек', 'e_long': 'Атауы 120 таңбадан ұзын', 'e_date': 'Күні ЖЖЖЖ-АА-КК түрінде болуы керек'},
    "en": {'title': 'Task planner', 'sub': 'Discipline starts with a plan for today.', 'new': '+ New task', 'search': 'Search', 'board': 'Board', 'list': 'All tasks', 'overdue': 'Overdue', 'todo': 'To do', 'in_progress': 'In progress', 'done': 'Done', 'high': 'high', 'medium': 'medium', 'low': 'low', 'due': 'Due', 'none': 'none', 'priority': 'Priority', 'back': '◀ Back', 'next': 'Next ▶', 'edit': 'Edit', 'delete': 'Delete', 'save': 'Save', 'task': 'Task', 'name': 'Title', 'desc': 'Description', 'date': 'Due date YYYY-MM-DD', 'ask': 'Delete “{}”?', 'empty': 'No tasks here yet', 'yours': 'YOUR TASKS', 'e_empty': 'Title cannot be empty', 'e_long': 'Title is longer than 120 characters', 'e_date': 'Date must be YYYY-MM-DD'},
}
STATUS = ("todo", "in_progress", "done")
COLORS = {"high": "#d9485f", "medium": "#e8a020", "low": "#3a9d6e"}
FONT = "Segoe UI"
# фон, карточка, поле, текст, серый текст, алый
THEMES = {"dark": ("#1d1e20", "#2e2e33", "#3a3a40", "#e4e4e5", "#9b9ca3", "#e0243a"),
          "light": ("#f6f5f5", "#ffffff", "#ebe8e8", "#1f1f22", "#6d6d73", "#c8102e")}
BG, CARD, FIELD, INK, MUTED, RED = THEMES["dark"]
ACCENT = RED
THEME_NAMES = {"ru": {"system": "как в системе", "light": "светлая", "dark": "тёмная"},
               "kk": {"system": "жүйедегідей", "light": "ашық", "dark": "қараңғы"},
               "en": {"system": "system", "light": "light", "dark": "dark"}}


def windows_value(key, name):
    """Читает настройку Windows; на других системах возвращает None."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as handle:
            return winreg.QueryValueEx(handle, name)[0]
    except (ImportError, OSError):
        return None


def system_theme():
    light = windows_value(r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
                          "AppsUseLightTheme")
    return "light" if light == 1 else "dark"


def system_accent():
    value = windows_value(r"Software\Microsoft\Windows\DWM", "AccentColor")
    if value is None:
        return None
    return f"#{value & 255:02x}{value >> 8 & 255:02x}{value >> 16 & 255:02x}"


def star_icon():
    """Алая пятиконечная звезда на прозрачном фоне."""
    points = [(32 + r * math.sin(i * math.pi / 5), 34 - r * math.cos(i * math.pi / 5))
              for i, r in enumerate([31, 12] * 5)]
    image = tk.PhotoImage(width=64, height=64)
    for y in range(64):
        for x in range(64):
            inside = False
            for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
                if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                    inside = not inside
            if inside:
                image.put("#d7141f", (x, y))
    return image


def button(parent, text, command, color=None, size=9):
    color = color or FIELD
    return tk.Button(parent, text=text, command=command, bg=color,
                     fg="white" if color == RED else INK, activebackground=RED,
                     activeforeground="white", relief="flat", bd=0, padx=10, pady=4,
                     cursor="hand2", font=(FONT, size, "bold"))


class Panel(tk.Canvas):
    """Блок со скруглёнными углами; содержимое кладётся в self.inner."""
    def __init__(self, parent):
        super().__init__(parent, bg=parent["bg"], highlightthickness=0, width=1, height=1)
        self.inner = tk.Frame(self, bg=CARD)
        self.win = self.create_window(12, 10, window=self.inner, anchor="nw")
        self.inner.bind("<Configure>",
                        lambda e: self.configure(height=e.height + 20))
        self.bind("<Configure>", self.draw)

    def draw(self, e):
        w, h, r = e.width - 1, e.height - 1, 18
        self.delete("back")
        self.create_polygon(
            r, 0, r, 0, w - r, 0, w - r, 0, w, 0, w, r, w, r, w, h - r, w, h - r, w, h,
            w - r, h, w - r, h, r, h, r, h, 0, h, 0, h - r, 0, h - r, 0, r, 0, r, 0, 0,
            smooth=True, fill=CARD, tags="back")
        self.tag_lower("back")
        self.itemconfigure(self.win, width=w - 23)


# установленная программа хранит задачи в %APPDATA%\\Platps, иначе в data/
DATA_PATH = (Path(os.getenv("APPDATA", Path.home())) / "Platps" / "tasks.json"
             if getattr(sys, "frozen", False) else DEFAULT_PATH)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Platps")
        self.geometry("1100x760")
        self.icon = star_icon()
        self.iconphoto(True, self.icon)
        self.data = load_data(DATA_PATH)
        self.svc = TaskService(self.data)
        self.view = "board"
        self.query = tk.StringVar()
        self.query.trace_add("write", lambda *_: self.refresh())
        self.bind_all("<MouseWheel>", lambda e: self.canvas.yview_scroll(
            -1 if e.delta > 0 else 1, "units"))
        self.bind("<Control-n>", lambda e: self.form())
        self.bind_all("<Control-KeyPress>", self.hotkeys)
        self.build()
        self.after(3000, self.watch_theme)

    def theme(self):
        choice = self.data.get("theme", "system")
        return choice if choice in THEMES else system_theme()

    def next_theme(self):
        order = ["system", "light", "dark"]
        now = self.data.get("theme", "system")
        self.data["theme"] = order[(order.index(now) + 1) % 3] if now in order else "system"
        self.redraw()

    def watch_theme(self):
        # в режиме «как в системе» перекрашиваемся вслед за Windows
        if self.theme() != self.shown and not self.grab_current():
            self.redraw()
        self.after(3000, self.watch_theme)

    def redraw(self):
        save_data(self.data, DATA_PATH)
        for widget in self.winfo_children():
            widget.destroy()
        self.build()

    def t(self, key):
        return TEXT.get(self.data.get("lang"), TEXT["ru"])[key]

    def set_lang(self, lang):
        self.data["lang"] = lang
        self.redraw()

    def hotkeys(self, event):
        """Ctrl+C/V/X при русской или казахской раскладке (Windows)."""
        action = {67: "<<Copy>>", 86: "<<Paste>>", 88: "<<Cut>>"}.get(event.keycode)
        if os.name == "nt" and action and event.keysym.lower() not in ("c", "v", "x"):
            event.widget.event_generate(action)

    def build(self):
        global BG, CARD, FIELD, INK, MUTED, RED, ACCENT
        self.shown = self.theme()
        BG, CARD, FIELD, INK, MUTED, RED = THEMES[self.shown]
        ACCENT = system_accent() or RED  # главный цвет алый, системный только в деталях
        self.configure(bg=BG)
        lang = self.data.get("lang", "ru")

        nav = tk.Frame(self, bg=BG)
        nav.pack(fill="x", padx=30, pady=(12, 4))
        tk.Label(nav, text="★ Platps", bg=BG, fg=RED,
                 font=(FONT, 18, "bold")).pack(side="left")
        for code, text in (("en", "EN"), ("kk", "ҚАЗ"), ("ru", "RU")):
            button(nav, text, lambda c=code: self.set_lang(c),
                   RED if lang == code else FIELD).pack(side="right", padx=2)
        names = THEME_NAMES.get(lang, THEME_NAMES["ru"])
        button(nav, "◐ " + names[self.data.get("theme", "system")],
               self.next_theme).pack(side="right", padx=12)

        row = tk.Frame(self, bg=BG)
        row.pack(fill="x", padx=30, pady=8)
        button(row, self.t("new"), self.form, RED, 11).pack(side="left", padx=(0, 16))
        for key in ("board", "list", "overdue"):
            button(row, self.t(key), lambda k=key: self.show(k), BG, 10).pack(side="left")
        tk.Entry(row, textvariable=self.query, width=24, bg=FIELD, fg=INK, relief="flat",
                 insertbackground=INK, font=(FONT, 11), highlightthickness=1,
                 highlightbackground=FIELD, highlightcolor=ACCENT).pack(side="right", ipady=4)
        tk.Label(row, text=self.t("search"), bg=BG, fg=MUTED).pack(side="right", padx=8)

        tk.Frame(self, bg=ACCENT, height=2).pack(fill="x", padx=30)
        self.heading = tk.Label(self, bg=BG, fg=INK, font=(FONT, 16, "bold"))
        self.heading.pack(anchor="w", padx=30, pady=4)

        area = tk.Frame(self, bg=BG)
        area.pack(fill="both", expand=True, padx=34, pady=(4, 12))
        self.canvas = tk.Canvas(area, bg=BG, highlightthickness=0)
        bar = ttk.Scrollbar(area, command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.body = tk.Frame(self.canvas, bg=BG)
        win = self.canvas.create_window(0, 0, window=self.body, anchor="nw")
        self.canvas.bind("<Configure>",
                         lambda e: self.canvas.itemconfig(win, width=e.width))
        self.body.bind("<Configure>", lambda e: self.canvas.configure(
            scrollregion=self.canvas.bbox("all")))
        self.refresh()

    def show(self, view):
        self.view = view
        self.canvas.yview_moveto(0)
        self.refresh()

    def refresh(self):
        for widget in self.body.winfo_children():
            widget.destroy()
        self.heading.config(text=self.t(self.view))
        tasks = self.svc.overdue() if self.view == "overdue" else self.svc.list()
        found = {t.id for t in self.svc.search(self.query.get())}
        tasks = [t for t in tasks if t.id in found]
        if self.view == "board":
            for i, status in enumerate(STATUS):
                column = tk.Frame(self.body, bg=BG)
                column.grid(row=0, column=i, sticky="new", padx=5)
                self.body.columnconfigure(i, weight=1, uniform="col")
                items = [t for t in tasks if t.status == status]
                tk.Label(column, text=f"{self.t(status)}  {len(items)}", bg=BG, fg=INK,
                         font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=8, pady=6)
                for task in items:
                    self.card(column, task)
        else:
            self.body.columnconfigure(0, weight=1, uniform="")
            self.body.columnconfigure((1, 2), weight=0, uniform="")
            for row, task in enumerate(tasks):
                holder = tk.Frame(self.body, bg=BG)
                holder.grid(row=row, column=0, sticky="ew")
                self.card(holder, task)
            if not tasks:
                tk.Label(self.body, text=self.t("empty"), bg=BG,
                         fg=INK).grid(row=0, column=0, pady=30)

    def card(self, parent, task):
        panel = Panel(parent)
        panel.pack(fill="x", padx=6, pady=5)
        box = panel.inner
        tk.Frame(box, bg=COLORS.get(task.priority, "gray"), height=3,
                 width=36).pack(anchor="w", padx=8, pady=(2, 4))
        info = (f"{self.t('due')}: {task.due_date or self.t('none')}, "
                f"{self.t('priority').lower()}: {self.t(task.priority)}")
        if self.view != "board":
            info += f", {self.t(task.status)}"
        lines = ((task.title, INK, 11), (task.description, INK, 9), (info, MUTED, 8))
        for text, color, size in lines:
            if text:
                tk.Label(box, text=text, bg=CARD, fg=color, anchor="w", justify="left",
                         wraplength=250, font=(FONT, size)).pack(fill="x", padx=8, pady=1)
        row = tk.Frame(box, bg=CARD)
        row.pack(fill="x", padx=8, pady=4)
        pos = STATUS.index(task.status) if task.status in STATUS else 0
        moves = tk.Frame(box, bg=CARD)
        moves.pack(fill="x", padx=8)
        if pos > 0:
            button(moves, self.t("back"), lambda: self.move(task.id, STATUS[pos - 1])).pack(side="left")
        if pos < 2:
            button(moves, self.t("next"), lambda: self.move(task.id, STATUS[pos + 1]),
                   RED).pack(side="right")
        button(row, self.t("delete"), lambda: self.remove(task)).pack(side="right")
        button(row, self.t("edit"), lambda: self.form(task)).pack(side="right", padx=4)

    def save(self):
        save_data(self.data, DATA_PATH)
        self.refresh()

    def move(self, task_id, status):
        self.svc.set_status(task_id, status)
        self.save()

    def remove(self, task):
        if messagebox.askyesno("Platps", self.t("ask").format(task.title)):
            self.svc.delete(task.id)
            self.save()

    def form(self, task=None):
        win = tk.Toplevel(self)
        win.title(self.t("task"))
        win.configure(bg=CARD)
        win.transient(self)
        win.grab_set()
        fields = {}
        names = {p: self.t(p) for p in COLORS}
        labels = (("title", "name"), ("description", "desc"),
                  ("due_date", "date"), ("priority", "priority"))
        for row, (key, label) in enumerate(labels):
            tk.Label(win, text=self.t(label), bg=CARD, fg=INK).grid(
                row=row, column=0, sticky="w", padx=10, pady=5)
            if key == "priority":
                widget = ttk.Combobox(win, values=list(names.values()), state="readonly", width=37)
                widget.set(names[task.priority if task else "medium"])
            else:
                widget = tk.Entry(win, width=40, bg=FIELD, fg=INK, relief="flat",
                                  insertbackground=INK)
                widget.insert(0, getattr(task, key) if task else "")
            widget.grid(row=row, column=1, padx=10, pady=5, ipady=3)
            fields[key] = widget
        fields["title"].focus_set()

        def submit():
            values = {key: widget.get() for key, widget in fields.items()}
            values["priority"] = next(p for p in names if names[p] == values["priority"])
            try:
                if task:
                    self.svc.edit(task.id, **values)
                else:
                    self.svc.add(**values)
            except (ValueError, KeyError) as error:
                text = str(error)
                for key in ("e_empty", "e_long", "e_date"):
                    text = text.replace(TEXT["ru"][key], self.t(key))
                messagebox.showerror("Platps", text, parent=win)
                return
            win.destroy()
            self.save()

        win.bind("<Return>", lambda e: submit())
        win.bind("<Escape>", lambda e: win.destroy())
        button(win, self.t("save"), submit, RED).grid(row=4, column=1,
                                                               sticky="e", padx=10, pady=10)


def offer_install():
    """Свой установщик на русском: копирует exe и делает ярлыки. True = выйти."""
    if not (getattr(sys, "frozen", False) and os.name == "nt"):
        return False
    source = Path(sys.executable)
    target = Path(os.environ["LOCALAPPDATA"]) / "Programs" / "Platps" / "Platps.exe"
    if source.resolve() == target.resolve():
        return False
    win = tk.Tk()
    win.title("Установка Platps")
    win.resizable(False, False)
    done = []
    tk.Label(win, text="★", fg="#d7141f", font=(FONT, 40)).pack()
    tk.Label(win, text="Добро пожаловать в Platps!\nПрограмма установится для вашего "
             "пользователя,\nярлыки появятся на рабочем столе и в меню «Пуск».",
             font=(FONT, 11), padx=30).pack()

    def install():
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            script = ("$s = New-Object -ComObject WScript.Shell; "
                      "foreach ($f in 'Desktop','Programs') { "
                      "$l = $s.CreateShortcut([Environment]::GetFolderPath($f) + '\\Platps.lnk'); "
                      "$l.TargetPath = $env:PLATPS_EXE; $l.Save() }")
            subprocess.run(["powershell", "-NoProfile", "-Command", script], check=True,
                           env={**os.environ, "PLATPS_EXE": str(target)},
                           creationflags=subprocess.CREATE_NO_WINDOW)
            messagebox.showinfo("Platps", "Готово! Platps установлен.", parent=win)
            subprocess.Popen([str(target)],
                             env={**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"})
            done.append(True)
            win.destroy()
        except (OSError, subprocess.CalledProcessError) as error:
            messagebox.showerror("Platps", f"Не получилось установить. Закройте Platps "
                                 f"и попробуйте ещё раз.\n{error}", parent=win)

    tk.Button(win, text="Установить", command=install, bg="#c8102e", fg="white",
              font=(FONT, 11, "bold"), padx=20).pack(pady=(16, 6))
    closed = []
    tk.Button(win, text="Запустить без установки",
              command=lambda: (closed.append(1), win.destroy())).pack(pady=(0, 16))
    win.mainloop()
    return not closed


if __name__ == "__main__":
    # чтобы data/tasks.json находился и при запуске двойным щелчком
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    if not offer_install():
        App().mainloop()
