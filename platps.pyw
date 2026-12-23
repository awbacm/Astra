"""Platps: окно планировщика (доска задач). Логика берётся из service.py."""
import ctypes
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
COLORS = {"high": "#ec1d25", "medium": "#e8a020", "low": "#3a9d6e"}
FONT = "Segoe UI"
RED_A, BLUE = "#ec1d25", "#034da2"
# фон, карточка, поле, текст, серый текст, акцент, линия
THEMES = {
    ("min", "light"): ("#ffffff", "#ffffff", "#f3f3f5", "#222222", "#77777f", RED_A, "#e6e6ea"),
    ("min", "dark"): ("#1b1c1f", "#25262a", "#33343a", "#e8e8ea", "#9b9ca3", RED_A, "#3a3b42"),
    ("classic", "light"): ("#f4f9fd", "#ffffff", "#e6f1fa", "#1c2733", "#5d7185", RED_A, "#b9d3e8"),
    ("classic", "dark"): ("#111a26", "#1a2636", "#243449", "#e6eef7", "#91a5bb", RED_A, "#2f4a68")}
BG, CARD, FIELD, INK, MUTED, RED, LINE = THEMES["min", "dark"]
STAR = [(0.811, 0.994), (0.501, 0.825), (0.193, 0.996), (0.251, 0.637), (0.0, 0.384), (0.345, 0.331), (0.499, 0.004), (0.654, 0.33), (1.0, 0.381), (0.751, 0.635)]
FACETS = [[(0.751, 0.635), (0.5, 0.551), (0.654, 0.33)], [(0.345, 0.331), (0.5, 0.551), (0.501, 0.825)], [(0.499, 0.004), (0.5, 0.551), (0.251, 0.637)], [(0.0, 0.384), (0.5, 0.551), (1.0, 0.381)], [(0.193, 0.996), (0.5, 0.551), (0.811, 0.994)]]
ICON = "iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAAT1klEQVR4nN2be3xU1bXHf2vvMzOZZzJ5zWQIUUCgYhSrooIWYhUFfF4VvJ9qH9ZHgaL4BHwVaKtSrLa+AFvvp3p7e2tpr/Z1eXhtAR+A7wcaJCEgjyQk5D2TmTNzztnr/nHOhAQDJpHEz6frD0gm55y91nevvdZe6+wBvkKpra31cW2t76vU4SsRZtYYIF3XFyQzmbsZIGbWvgpdvpJBASgC+OBfXrpGBALtPuARBvirUGTIATAgSUrrPWCSe+++00xAvQeMB/DRakDOAqyh1EcM5WDdxQMsEkTwEAk3sIik5JlfgR5DCmA1IAlQNePGnZLjkjOSzKpTKc5xyStrysvHAFA8xDoN6WDODLMZb13gFUIykWIhLL8QbqO99S6y4wANpU5DBsCZWVVdWnSCS2Fmh1IMpSSUkh2s2KXUtdWx2HAMsRcMpQcQAawsuj1A5GbAIhARiBTDChL5FFu3EcAb/9UALHZmf/vw4TEJ+k6cmQHI7N8ZkHFmFsANOyOR4grAWjxEug3JIBWAIIClkflhSIiAxWyh21ongCxmK1eIXEtgLgFc8a8CgAGqAKw9ZWVhgH+QUIoB6mVcEp1KMYHn1IwcmVsBWDwEAXHQAWy0Ux+njfRNeVIWGIAF6mVcgsgAVp6QxWYycaOTEeTnrjvGMqgAsrP/QSTiZ+ZbksxMRxmTAJG048P82pISH4bACwYVwEZn9gOCr82TslRnVl8wptCZVZ6UwxNsfdvJCIPqBYMJgCoAi08/3WUx7kzbs/+Fs0kApZmZgTs/HjfOXWHXBoPmBYMGYIMz+1X1+6/KlXJMilkdzf2z4iwDlSflaFdr01UE8IZB9IJBA1Dh7OhY8QLTnv1+KWUwMzMWMiAqADU4Wg4SAHaKnqpodFpIiK8nDtv4gBlEBNWZAPl7bQjJJLMKCTF+Z6z4EgLUhkEq3Y8ZAAaIAcGA/MSu+cGCFwIAHanZoRQgjqwCA7CYFjEzFQFiA6A5Y9Cxyg79BUBZQx1lNAYkO/t8sjs9VjmQ+dCyJvoVT47bn/V7DRMgE4AKsJq4jWhyOZA5DzCdMZgA7kUP0V8wvbqV8xACQBudBx4EeBZgUdclPddlbUmJz9TMEtOkkYLEqNCyn92UWvYwc2MjyO221e0XAQKn0+Bhw7j08SdX1tw2/7fEtFMR7SLL2j+ysfEg2Tr0Gh9WA7LI0b3C1pfhgOsBwIlPEkuWAEuXMhzC6MVtGaCaSKQIQgwXgkcqS41lorEEjEpClbEpIl5NalprGzRdR86DDyFxzUxCJAqYZv8ACAkkEsK3bDlEdfWJ/nj8IQ6HkbIsWJLiO6OR+mpgDwg1grlKCqoWFj6Dy1VXtn9/yxFba8zklNsEwNKIiAEc0k5K8Kmn+vY27i0xLRoBJUYDPEYRj9kJjAAwTJIKeUGQUkIBMJlhOP8nTUshGFRtt80XsY2bRPAHc9DxzCrISKTvEDQNVsMB5N46H1puCHUL71YiHFYwTQIgNCCoCQq6gDGSaCoBMJiREgw2My3VJcV1AD4jULVkqhJENTI3d8+wSZPqiShO3eBoaeaTKdX5bw1z56b1379QrjKZUdU11WXk90e8mtRcSgHMsJhhOgMZDDaYFdCV3ghOfCBAQAghPB40zZmNyP+8BP3VTTD37QN5vXbgO+rMC3AiAffJpyA07xY0XH45hM8nSAiRvdcE2GRmHWCyN01wNllSI8rXiPJdROVSCDARDMNA5/691o7/rGraWVa633fdd6qL71kojRzfM5rS9YTaX3dS6Q/nzbK+dz06X38N8XXr0LltGzpSKSX9fkVeLyAEsVIE20h72RwmXdFHKVAggMy2beh48nEUrFiFAxdeYAPog7BhoPDpFWj/xS+Q2V75Oe+hQzGq57gADCHYJMEp02Bub2dOpyGKioTv4otlYMbFEf+4cRFXW9vpiW2fLMPJJ3/cdW9VpOgnheecc7+acXFaKz/ZxclOSr/+OiXXr0fm44/AKR3C7wf5fHbqsqwvDmyaBquhAZE//wXGRx+h5f77IGMxQCmoxkbkLlwEGYuh+dZbIKNRgAhWXR3yH3wYrpNOQuOVV0D0ZekIARICbJpQiQQ4rUPmF8BzzjnwzbgY7vJyWB0dnN640dReXu9qevvdu04EHgUAWrx4sViyZIkgInM74aE8t+ueRDhsuM+e6PJNmw73qePByRT0119DrzCIbLfuDQYR2DAgAgFEX/knmmffDH3rVsj8fFj19T0AaLFhsFqakXPWWSh45tc4cP437Y2Sy9X7s7NGW5ZtdCoFEQ4jZ+JE+KZfDPf48eBkEqlNG5Bc/zJblZ9YAcPQ2oR27zhdf5hXrnTh5ptNArrSniQSZlXZsOX5pnF3c0fcULrukgUF8Jw9EUeFEQjY7t0bDE2Dam6C77IrkPfAj1BfMRnk8UAdPIjcBQttAPNvhSwuBus6SjZuQvtDD6HzpRchCgt7zn43o7kzAZVMQeTmwnPWWfBNnwHPaaeD02nor71q67ftI7CuswwErFy/X+sQ4t7Re/Y9zIBGTuDvWgJs53x5HmBWxaJPhqWc18Yw2DJdKpEA6zp6wBg/HpxKQX91E5Jr1yBTWQlOp3uH4XLBqqtF4a+eBWkuNN10AyAlcu+8CzIWQ8sdtwNKoWDlKpDUcPCG6yFLSmzjhehactzZCZVMQgSD8EyYYBs9YQLYtKBvfgOpdeuQ+eB9qFSqu4eaYUBrsawfj61vWNzd+B4AunmCIMDaGSt+MpfkvFalDAjh6rHGdB2yoBCes8+C7+JL4D7lFKiOOPTXXkVq/XpkKj/pCSNrQDptz/Bjj6LjN88jf+kSaLEYGm+6GcFrv4W8e+/DgfOmAJoGSAko5RjdCeEPwH3aafBNmw7P2WcDIKS3bkFy3Tpk3nsXqjMB4fOD/P4uLwGzmSeE1mZZD4850HivY7yFbnucz20bjwgBcPUecNKQRUXImTgJ3unT4S4vh4rHob96GIxQCDBNeE4/A4XPPYfa005D8MYboZWWouW++1D64UdomjMb6TdeB1wuqI4OCK8X7lO/Du+0aciZNAmkaUi//TaSa9ci/c7b9jU+H8jv7wKWTZUEGLlCuLLGbwC08w4zvlcAfYLQbU1CCMAwbBiZNGRR8RFgrINRXQ2zpQ35i38E97hx0DdvhiwpgRaNwmpoQNPCRdDy8+A68UT4LpqGnG98A+TJQfq9d5Fauxb6m1uh2tshfF6QPwCSEtzN6G5i5AvhalHq0TH1DXexveW3eivKjlg49BlCNxgkBPgoMDgeh/7GG+h86UXkLbwH2qhREH4/Mjs+RduDD8J/6aW20X4/Mh98iOS6NUhv3gyrtRXk9dpL6shGZ8UMC6G1s/XUCXWNt2wAtIojGH9UAEeBYOKLavPDYRgGtEgEnokTkTOlAtrw4RCBIHImTwbIXstWUxPMvXuhb9oIfcsWqIMHAbfbNlrTvsjorBh5Qrg6HOPZ3qypIxn/hQB6gxAiOa/taJ7Q9WQChAQJu6qzWlvBGROuUSMQuulmBK6/HiIvbI/R0Y7ECy8g/uyvkamstBmGQiCvF0TUZ+PzhXC1KvXM6PqG2X0xvk8APgehJPJMnhA3t/QGgairwcG6Dk4kACHgGjsWvmnT4T3/fIjCQqRefhkiPx/+mbNAQqDzr3+BsaMK/ssuBetp6Fu3ILl2LTLvvweViNvR3ef7XKDrbnxYCFebUs+Prm/4Xl+N7zOAwyFUl0SeyxPiu10xQTplQSYDFY8DzNBGjYJ36oXwTp0KragYme2VSK1fj+TaNZCxGApXPYP0O+9ABAJwjR6N1gcegP7WVvgumArv1AvhOWMCWCnob7xu5/cPP7D3AD7fIRh2qjvceIFe6v4vDaAbBCJAZSG0GIbFiYRky4J23HHwnn8+fBdeBK10OIyanUiuXQN90yaYdXUgjwcgILZ5K9p+vBQyGoVWdhySf/srip7/LeomnQ0Vj3elTc8ZE+C75BJ7h5fJQN+yuQsGJ5OA32cV+vyyVan/Gl3f8O3+Gt9vAL1BCAaD381MnKT8M2YI18hRMPfvQ3LdWqT++U+Ye/eCpIQIBkE+H8zaWhQsfwTaiJGov/xyeyM0bBgab7wJxc+sggjno/G6b0EbNsxeQp2d9q4uHEbOmWfCO216F4zUls1KrFsrOj7d8eIJDXNmAkvRX+MHBKALArMgIqvlhf9e7y+OXtj05xet1CuvSHPXLoAIIhgE3B6AFUAE1d6OnHPORcGTT+HAhRfArK1D3qJFkCUxtNw2HxTwo+SVf6BjxQokfvs8RFGxXVZnN12dnV0Fj+f0M1TB1VcLs6Bw+y+vuKJ8KZFazCyWDqB9PuDOqtP6tnYcV/qnYFvbVW162pKhkCSPx74gWwdkawKlEN2wCW1LlyC1bg3YMJF71912LXD7fJA/ANfYsSj+3e9xYMY0WI2NoJycQwGv5w5UeTIZoXtzdn0tNvxEVFYa3XqV/ZKBtsWJ7BeXAnr6ZDMYglZURORy2YGpe69A02A1NSF/+SNIv/UmOl/8E0RBoX0N2WqzpSBCIaTffhvx/3gWhStWgpOdXX/PAmWnMhShEJlFRZA+f1lVU6LU6RAPaDIHBGCxM1hNJFIIIWKGZYEtiz5Xt2saVFMT/FddDfeEM9Gy4G7IwiLbEKdX0JU2TRMyEkH7zx8BMyP37oWwGg4Arl62G0qRsizlAzRAH+l8OnQATnIGs4Dj3UQB0w4+PRVw2tqysBDhnz6IljtuB+u6Xek5S4M7O+20lp1pZlAggOa5cxC8/vvwnHk2uL0dXWm2pygXESDpxOyIA7FlQACy/XYSPNpLBOqtBS0lVGsrCh5/Asm//w2pf7wCEQ7brp8VOkxnpUBeL8zPPkPbT3+CwqefPhRDjizjBmJDVgYEoKLrJzpRoJfIo2lQBxsR/P4NkMPL0Lb4R5DFxYBhfPHDTROiqAjx55+DsWMHwg8vg9XQ0NtSIJMZBP6a8/uAXqAONAiy/Q9/Tdk/HppKIcCpFLTjRyBv0T1ovmWevc4Pn+2jiWVBFhSg+bb58H7zm/BddjlUc3OPpUAAGQAUY1TVCSd4yH4b3e9lMFAANm2m0QZn9clqRuBEAgVPrUD8ud8g/c5boFCoL8XMIXHaaCoeR8sddyB/+XJ7+RhGd5BkMEMQRd3xTCz7WX8N6TeA7ItQ59TXcIO7eYDTBg/ddjvI5UL78p9BRqJ9c/3DxbIg8vORXL8WqTVrUPDEk7BaWrp7ASlAeYlcadZHZT/r7zD9BvBH5x7Lsso0orCRzQDOGx3P+PEIzZ6N5h/OtYuWo7w7YPu8oHnE7woYBmRxBK0P3A+trAyhm26Gamy0M4ktyv0lM0G/AWSPtJtW5gSv7Y5dvs2GgYKnVqD9sceQqd5hA+jF9RWgmJlDOTky1+/XhP3CsveXmU6J3Tx3DnIXLIBr9Gi7EOp5rmDAmWAgMSD7OnCcRs5rBZcLVkMDwvc/AKupCR2rVkIWf/6NDtuBygowi2AwSC2ffPz7hs1vPOEOBjO5zJJtf+kJQilQMIj0+++jY9UqFKxYBU4ls7HgS2eCfgPY6PxPoLEKbO/P29qQM3kyfDNnofnWeRC5uT3yvWOYmUMkcoWQBqs30l7Phcf/79pvlf78sfkqL3BGyjL/kENEASKpbFCHjHF2iR2/eAysp5B3z32wDhwAaRoZ/OUyQb8BVDgzpIjHmgCgFEHTUPDLx9G2dDGs+nq7iLHXPjNgagCFhdCYuSpp8XdH1DWcO2pf/f+tXr1a8uLF2qhd+7eNqG/8d0thSobxj5Ag4SMSyh7LBqEUKBRE09w5CFx7HXLOPReqvZ1MKSCAAWeCfjdECOCGoqJAm0SN2+0p1utqVeHTKwUFgzj4nW93vdFhuxMrc4VAklUTGI92muqp8oMHEwzQHwGRPcTAgPgjQNnfd0ejVxLx/V4hvp5iRprZBCBJ00g1HYR/1jXIvfMu1FdMATwe5RdCdBrW1LGNja9kq9S+2tTvM0IA0CblcKm5CjPNzfBdchnlTKlAy513QBYUgE3TYkCFhJAuINPJ/FRGGKeOqG9Y5hgvyTlu0+2hahZgrQbkYkCMOHDgxfX1DWd1WjxbAZ+FhdA0gNgwTFFYxInf/Q6ZbduQ/7PlUI2Nyq1pAH25mqBP4jQbURWLXVJbUsxVJREzvmMH77nsUt7u91o7SmPm/liU98aivLsk8qea4uJTsvc6h5n62oTtSvY14XDurljxA7tLIs0Nw0q4OhblT6PFZlVxIccrK3nPNTON+oCXq8tKVzr3Dt434bIP3zHy+Lvr3Ro3/eEPRsOKFapSkrGnrJTrY1HeHYu8VhMrvqC7MQOs1an72cDqWGz47lj0id0lEf1AWSlvD/jU7oummvFdNWbd8WW8oyh/A4iyX80ZHGFAAxG2A892fP97qqPyk9TOcC43Divhz0qin9ZEo9dlr13tHFs7BmP2ALEzEinfXVL8wp6yUt7nknzgsUeN+N//ZlVK2lv1+OOe7D1fdtzelWEmEGHn2DGbePdubqqYzLtC/sbPykoXfBCJ+LODrx6Es73O+cSu5+6KRifvHlbyyv6Qn4033+Ta22/TtwDHQ4jsV3SOvQLZh7e/9lpL+7KHjSrg8T0XTIp1u2bQv+DAgOgCTISdElfuPWfSe7xvH9f+fNlFAMCrVx97PZhZAoDOfLXe1PTWTr+/PFuY9CfAHStZnY0tUmImIFPvvrtEZ/51d12PqWQPfCeTyeFtzGEA4ClThtzww2UDoHX1FWtrC/t7//8DAizcDiZcoTsAAAAASUVORK5CYII="
MORE = {
    "ru": dict(min="Минимализм", classic="Классика", due_date="по сроку", pri="по приоритету", id="сначала новые", added="Задача добавлена", saved="Изменения сохранены", deleted="Задача удалена", moved="Статус изменён", late="Просроченных задач: {}"),
    "kk": dict(min="Минимализм", classic="Классика", due_date="мерзімі бойынша", pri="басымдығы бойынша", id="алдымен жаңалары", added="Тапсырма қосылды", saved="Өзгерістер сақталды", deleted="Тапсырма жойылды", moved="Күйі өзгерді", late="Мерзімі өткен тапсырмалар: {}"),
    "en": dict(min="Minimal", classic="Classic", due_date="by due date", pri="by priority", id="newest first", added="Task added", saved="Changes saved", deleted="Task deleted", moved="Status changed", late="Overdue tasks: {}")}
for code in TEXT:
    TEXT[code].update(MORE[code])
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


def draw_star(canvas, x, y, size):
    place = lambda pts: [v for px, py in pts for v in (x + px * size, y + py * size)]
    canvas.create_polygon(place(STAR), fill="#da1917", outline="")
    for line in FACETS:
        canvas.create_line(place(line), fill="#f7f8f8")


def draw_header(canvas, style, dark, title):
    canvas.delete("all")
    width, height = canvas.winfo_width(), int(canvas["height"])
    if style == "classic":
        top, low = ((8, 24, 52), (38, 70, 108)) if dark else ((73, 160, 224), (222, 240, 252))
        for y in range(height):
            rgb = [int(a + (b - a) * y / height) for a, b in zip(top, low)]
            canvas.create_line(0, y, width, y, fill="#%02x%02x%02x" % tuple(rgb))
        cloud = "#35557a" if dark else "#ffffff"
        for cx in range(330, width, 260):
            for dx, dy, r in ((0, 70, 16), (24, 60, 24), (52, 72, 18)):
                canvas.create_oval(cx + dx - r * 2, dy - r, cx + dx + r * 2, dy + r, fill=cloud, outline="")
        color = "#ffffff" if dark else "#d5141c"
    else:
        canvas.create_rectangle(0, 0, width, height, fill=RED_A, outline="")
        color = "#ffffff"
    canvas.create_rectangle(0, height - 5, width, height, fill=BLUE, outline="")
    draw_star(canvas, 30, 14, 62)
    canvas.create_text(106, 38, text="Platps", anchor="w", fill=color, font=("Segoe UI Black", 30, "italic"))
    canvas.create_text(110, 72, text=title, anchor="w", fill=color, font=(FONT, 10))


def fade_in(win, alpha=0.0):
    if win.winfo_exists():
        win.attributes("-alpha", min(alpha, 1.0))
        if alpha < 1:
            win.after(18, fade_in, win, alpha + 0.1)


def button(parent, text, command, color=None, size=9):
    color = color or FIELD
    return tk.Button(parent, text=text, command=command, bg=color,
                     fg="white" if color == RED else INK, activebackground=RED,
                     activeforeground="white", relief="flat", bd=0, padx=10, pady=4,
                     cursor="hand2", font=(FONT, size, "bold"))


class Panel(tk.Frame):
    """Карточка задачи: обычный блок, высота подстраивается сама."""
    def __init__(self, parent):
        super().__init__(parent, bg=CARD, padx=8, pady=6)
        self.inner = self


# установленная программа хранит задачи в %APPDATA%\\Platps, иначе в data/
DATA_PATH = (Path(os.getenv("APPDATA", Path.home())) / "Platps" / "tasks.json"
             if getattr(sys, "frozen", False) else DEFAULT_PATH)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Platps")
        self.geometry("1100x760")
        self.icon = tk.PhotoImage(data=ICON)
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
        fade_in(self)
        self.after(600, self.greet)
        self.after(3000, self.watch_theme)

    def greet(self):
        if self.svc.overdue():
            self.toast(self.t("late").format(len(self.svc.overdue())))

    def toast(self, text):
        if getattr(self, "note", None) and self.note.winfo_exists():
            self.note.destroy()
        note = self.note = tk.Label(self, text="  " + text + "  ", bg=BLUE, fg="white",
                                    font=(FONT, 11, "bold"), padx=14, pady=10)

        def slide(x=320):
            if note.winfo_exists():
                note.place(relx=1, rely=1, x=x - 24, y=-24, anchor="se")
                if x > 0:
                    self.after(15, slide, max(0, x - 32))

        slide()
        self.after(2600, note.destroy)

    def cycle(self, key, values):
        now = self.data.get(key, values[0])
        self.data[key] = values[(values.index(now) + 1) % len(values)] if now in values else values[0]
        self.redraw()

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
        global BG, CARD, FIELD, INK, MUTED, RED, LINE
        self.shown = self.theme()
        style = self.data.get("style", "min")
        style = style if style in ("min", "classic") else "min"
        BG, CARD, FIELD, INK, MUTED, RED, LINE = THEMES[style, self.shown]
        self.configure(bg=BG)
        lang = self.data.get("lang", "ru")
        head = tk.Canvas(self, height=96, highlightthickness=0, bg=BG)
        head.pack(fill="x")
        head.bind("<Configure>", lambda e: draw_header(head, style, self.shown == "dark", self.t("title")))

        nav = tk.Frame(self, bg=BG)
        nav.pack(fill="x", padx=30, pady=(12, 4))
        button(nav, self.t(style), lambda: self.cycle("style", ["min", "classic"]), BLUE).pack(side="left")
        order = self.data.get("sort", "due_date")
        order = order if order in ("due_date", "pri", "id") else "due_date"
        button(nav, "⇅ " + self.t(order), lambda: self.cycle("sort", ["due_date", "pri", "id"])).pack(side="left", padx=8)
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
                 highlightbackground=FIELD, highlightcolor=BLUE).pack(side="right", ipady=4)
        tk.Label(row, text=self.t("search"), bg=BG, fg=MUTED).pack(side="right", padx=8)

        tk.Frame(self, bg=RED if style == "classic" else LINE, height=2).pack(fill="x", padx=30)
        if style == "classic":
            tk.Label(self, text="«" + self.t("sub") + "»", bg=CARD, fg=INK, font=(FONT, 11, "italic"), pady=8,
                     highlightthickness=1, highlightbackground=RED).pack(fill="x", padx=36, pady=(10, 2))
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
        order = self.data.get("sort", "due_date")
        if order == "pri":
            tasks.sort(key=lambda t: ("high", "medium", "low").index(t.priority) if t.priority in COLORS else 3)
        elif order == "id":
            tasks.sort(key=lambda t: -t.id)
        else:
            tasks.sort(key=lambda t: (t.due_date == "", t.due_date))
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
        panel.configure(highlightthickness=1, highlightbackground=LINE, padx=10, pady=8)
        panel.bind("<Enter>", lambda e: panel.configure(highlightbackground=BLUE))
        panel.bind("<Leave>", lambda e: panel.configure(highlightbackground=LINE))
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
        self.toast(self.t("moved"))

    def remove(self, task):
        if messagebox.askyesno("Platps", self.t("ask").format(task.title)):
            self.svc.delete(task.id)
            self.save()
            self.toast(self.t("deleted"))

    def form(self, task=None):
        win = tk.Toplevel(self)
        win.title(self.t("task"))
        win.configure(bg=CARD)
        win.transient(self)
        win.grab_set()
        fade_in(win)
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
            self.toast(self.t("saved" if task else "added"))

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
    win.configure(bg="white")
    icon = tk.PhotoImage(data=ICON)
    win.iconphoto(True, icon)
    head = tk.Canvas(win, width=460, height=150, bg=RED_A, highlightthickness=0)
    head.pack()
    draw_star(head, 195, 12, 70)
    head.create_text(230, 112, text="Platps", fill="white", font=("Segoe UI Black", 24, "italic"))
    head.create_rectangle(0, 144, 460, 150, fill=BLUE, outline="")
    tk.Label(win, text="Добро пожаловать!\nПрограмма установится для вашего пользователя,\n"
             "ярлыки появятся на рабочем столе и в меню «Пуск».", bg="white",
             font=(FONT, 11), pady=14).pack()
    fade_in(win)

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
            # не даём новой копии занять временную папку установщика
            ctypes.windll.kernel32.SetDllDirectoryW(None)
            subprocess.Popen([str(target)], cwd=target.parent,
                             env={**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"})
            done.append(True)
            win.destroy()
        except (OSError, subprocess.CalledProcessError) as error:
            messagebox.showerror("Platps", f"Не получилось установить. Закройте Platps "
                                 f"и попробуйте ещё раз.\n{error}", parent=win)

    tk.Button(win, text="Установить", command=install, bg=RED_A, fg="white", relief="flat", cursor="hand2", pady=6,
              font=(FONT, 11, "bold"), padx=20).pack(pady=(16, 6))
    closed = []
    tk.Button(win, text="Запустить без установки",
              relief="flat", bg="white", fg=BLUE, cursor="hand2",
              command=lambda: (closed.append(1), win.destroy())).pack(pady=(0, 16))
    win.mainloop()
    return not closed


if __name__ == "__main__":
    # чтобы data/tasks.json находился и при запуске двойным щелчком
    if not getattr(sys, "frozen", False):
        os.chdir(os.path.dirname(os.path.abspath(__file__)))
    if not offer_install():
        App().mainloop()
