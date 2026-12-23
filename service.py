"""Бизнес-логика планировщика. Ответственный: Аскар."""
from __future__ import annotations
from datetime import date

from models import Task, STATUSES, validate_task, now

PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}


class TaskService:
    def __init__(self, data: dict):
        self.data = data

    @property
    def tasks(self) -> list[Task]:
        return [Task.from_dict(d) for d in self.data["tasks"]]

    def get(self, task_id: int) -> Task | None:
        for d in self.data["tasks"]:
            if int(d["id"]) == task_id:
                return Task.from_dict(d)
        return None

    def _replace(self, task: Task) -> None:
        for i, d in enumerate(self.data["tasks"]):
            if int(d["id"]) == task.id:
                self.data["tasks"][i] = task.to_dict()
                return

    def add(self, title: str, description: str = "", due_date: str = "",
            priority: str = "medium") -> Task:
        errors = validate_task(title, due_date, priority)
        if errors:
            raise ValueError("; ".join(errors))
        task = Task(id=int(self.data["next_id"]), title=title.strip(),
                    description=description.strip(), due_date=due_date.strip(),
                    priority=priority)
        self.data["tasks"].append(task.to_dict())
        self.data["next_id"] += 1
        return task

    def edit(self, task_id: int, **fields) -> Task:
        task = self.get(task_id)
        if task is None:
            raise KeyError(f"Задача с id={task_id} не найдена")
        allowed = ("title", "description", "due_date", "priority", "status")
        for key, value in fields.items():
            if key in allowed and value is not None:
                setattr(task, key, str(value))
        task.title = task.title.strip()
        task.due_date = task.due_date.strip()
        errors = validate_task(task.title, task.due_date, task.priority, task.status)
        if errors:
            raise ValueError("; ".join(errors))
        task.updated_at = now()
        self._replace(task)
        return task

    def delete(self, task_id: int) -> bool:
        before = len(self.data["tasks"])
        self.data["tasks"] = [d for d in self.data["tasks"] if int(d["id"]) != task_id]
        return len(self.data["tasks"]) < before

    def set_status(self, task_id: int, status: str) -> Task:
        if status not in STATUSES:
            raise ValueError("Статус: todo, in_progress или done")
        return self.edit(task_id, status=status)

    def list(self, status: str | None = None, sort_by: str = "due_date") -> list[Task]:
        items = self.tasks
        if status:
            items = [t for t in items if t.status == status]
        if sort_by == "priority":
            items.sort(key=lambda t: PRIORITY_ORDER.get(t.priority, 9))
        elif sort_by == "id":
            items.sort(key=lambda t: t.id)
        else:
            items.sort(key=lambda t: (t.due_date == "", t.due_date))
        return items

    def search(self, query: str) -> list[Task]:
        q = query.lower().strip()
        return [t for t in self.tasks
                if q in t.title.lower() or q in t.description.lower()]

    def overdue(self) -> list[Task]:
        today = date.today().isoformat()
        return [t for t in self.tasks
                if t.due_date and t.due_date < today and t.status != "done"]
