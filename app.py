"""Точка входа и консольное меню. Ответственный: Алибек."""
from models import STATUSES
from service import TaskService
from storage import load_data, save_data


def read_int(prompt: str) -> int | None:
    try:
        return int(input(prompt).strip())
    except ValueError:
        print("Ожидается целое число.")
        return None


def print_tasks(tasks) -> None:
    if not tasks:
        print("Список задач пуст.")
        return
    print(f"{'ID':<4} {'Название':<32} {'Срок':<12} {'Приоритет':<10} {'Статус':<12}")
    print("-" * 74)
    for t in tasks:
        print(f"{t.id:<4} {t.title[:32]:<32} {t.due_date or '—':<12} "
              f"{t.priority:<10} {t.status:<12}")
    print(f"Всего задач: {len(tasks)}")


def ask_fields():
    title = input("Название: ").strip()
    description = input("Описание (необязательно): ").strip()
    due_date = input("Срок ГГГГ-ММ-ДД (необязательно): ").strip()
    priority = input("Приоритет low/medium/high [medium]: ").strip() or "medium"
    return title, description, due_date, priority


def menu():
    print("\n=== Планировщик задач (проект №4) ===")
    print("1 Добавить   2 Редактировать  3 Удалить  4 Показать все")
    print("5 Фильтр/сортировка  6 Сменить статус  7 Поиск 8 Просроченные  0 Выход")


def main():
    data = load_data()
    svc = TaskService(data)
    print("Планировщик задач. Авторы: Аскар, Алибек.")
    while True:
        menu()
        cmd = input("Выберите пункт: ").strip()
        try:
            if cmd == "1":
                task = svc.add(*ask_fields())
                save_data(data)
                print(f"Задача добавлена, id={task.id}.")
            elif cmd == "2":
                tid = read_int("id задачи: ")
                if tid is None:
                    continue
                print("Оставьте поле пустым, чтобы не менять его.")
                fields = {
                    "title": input("Новое название: ").strip() or None,
                    "description": input("Новое описание: ").strip() or None,
                    "due_date": input("Новый срок: ").strip() or None,
                    "priority": input("Новый приоритет: ").strip() or None,
                }
                svc.edit(tid, **fields)
                save_data(data)
                print("Задача обновлена.")
            elif cmd == "3":
                tid = read_int("id задачи: ")
                if tid is not None:
                    print("Задача удалена." if svc.delete(tid)
                          else "Задача с таким id не найдена.")
                    save_data(data)
            elif cmd == "4":
                print_tasks(svc.list())
            elif cmd == "5":
                status = input("Статус (todo/in_progress/done или пусто): ").strip() or None
                if status and status not in STATUSES:
                    print("Неизвестный статус.")
                    continue
                sort_by = input("Сортировка due_date/priority/id [due_date]: ").strip() or "due_date"
                print_tasks(svc.list(status=status, sort_by=sort_by))
            elif cmd == "6":
                tid = read_int("id задачи: ")
                if tid is None:
                    continue
                svc.set_status(tid, input("Новый статус todo/in_progress/done: ").strip())
                save_data(data)
                print("Статус обновлён.")
            elif cmd == "7":
                print_tasks(svc.search(input("Поисковый запрос: ")))
            elif cmd == "8":
                print_tasks(svc.overdue())
            elif cmd == "0":
                save_data(data)
                print("До встречи!")
                break
            else:
                print("Неизвестная команда.")
        except (ValueError, KeyError) as exc:
            print(f"Ошибка: {exc}")


if __name__ == "__main__":
    main()
