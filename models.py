"""Модель задачи и валидация. Ответственный: Аскар."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date, datetime

PRIORITIES = ("low", "medium", "high")
STATUSES = ("todo", "in_progress", "done")


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


@dataclass
class Task:
    id: int
    title: str
    description: str = ""
    due_date: str = ""
    priority: str = "medium"
    status: str = "todo"
    created_at: str = field(default_factory=now)
    updated_at: str = field(default_factory=now)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "due_date": self.due_date,
            "priority": self.priority,
            "status": self.status,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Task":
        return cls(
            id=int(d["id"]),
            title=str(d.get("title", "")),
            description=str(d.get("description", "")),
            due_date=str(d.get("due_date", "")),
            priority=str(d.get("priority", "medium")),
            status=str(d.get("status", "todo")),
            created_at=str(d.get("created_at", now())),
            updated_at=str(d.get("updated_at", now())),
        )


def validate_task(title: str, due_date: str = "", priority: str = "medium",
                  status: str = "todo") -> list[str]:
    """Возвращает список ошибок; пустой список = данные корректны."""
    errors = []
    if not title or not title.strip():
        errors.append("Название не может быть пустым")
    elif len(title.strip()) > 120:
        errors.append("Название длиннее 120 символов")
    if due_date:
        try:
            date.fromisoformat(due_date)
        except ValueError:
            errors.append("Дата должна быть в формате ГГГГ-ММ-ДД")
    if priority not in PRIORITIES:
        errors.append("Приоритет: low, medium или high")
    if status not in STATUSES:
        errors.append("Статус: todo, in_progress или done")
    return errors
