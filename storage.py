"""Чтение и запись JSON-файла. Ответственный: Алибек."""
import json
import os
import tempfile
from pathlib import Path

DEFAULT_PATH = Path("data/tasks.json")


def empty_data() -> dict:
    return {"version": 1, "next_id": 1, "tasks": []}


def load_data(path: Path = DEFAULT_PATH) -> dict:
    path = Path(path)
    if not path.exists():
        return empty_data()
    try:
        with path.open(encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict) or not isinstance(data.get("tasks"), list):
            raise ValueError("Неверная структура файла")
        data.setdefault("version", 1)
        ids = [int(t.get("id", 0)) for t in data["tasks"]]
        data.setdefault("next_id", (max(ids) if ids else 0) + 1)
        return data
    except (OSError, json.JSONDecodeError, ValueError, TypeError, AttributeError):
        print("Внимание: файл данных повреждён, начинаем с пустого списка.")
        return empty_data()


def save_data(data: dict, path: Path = DEFAULT_PATH) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix="tasks_", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(tmp, path)
    except OSError as exc:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        print(f"Не удалось сохранить данные: {exc}")
