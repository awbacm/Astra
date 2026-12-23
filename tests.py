"""Автотесты TC01–TC10. Ответственный: Аскар."""
import tempfile
import unittest
from pathlib import Path

from models import validate_task
from service import TaskService
from storage import empty_data, load_data, save_data


class TaskPlannerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "data" / "tasks.json"
        self.data = empty_data()
        self.svc = TaskService(self.data)

    def tearDown(self):
        self.tmp.cleanup()

    def test_tc01_add(self):
        t = self.svc.add("Написать ТЗ", due_date="2026-12-23", priority="high")
        self.assertEqual(t.id, 1)
        self.assertEqual(len(self.svc.tasks), 1)
        self.assertEqual(self.data["next_id"], 2)

    def test_tc02_empty_title(self):
        with self.assertRaises(ValueError):
            self.svc.add("   ")
        self.assertEqual(self.svc.tasks, [])

    def test_tc03_bad_date(self):
        self.assertIn("ГГГГ-ММ-ДД", "; ".join(validate_task("Тест", "23.12.2026")))
        with self.assertRaises(ValueError):
            self.svc.add("Тест", due_date="23.12.2026")

    def test_tc04_edit(self):
        t = self.svc.add("Старое")
        changed = self.svc.edit(t.id, title="Новое", due_date="2026-12-28")
        self.assertEqual(changed.title, "Новое")
        self.assertEqual(self.svc.get(t.id).title, "Новое")

    def test_tc05_delete(self):
        t = self.svc.add("Удалить")
        self.assertTrue(self.svc.delete(t.id))
        self.assertFalse(self.svc.delete(t.id))
        self.assertEqual(self.svc.tasks, [])

    def test_tc06_filter(self):
        self.svc.add("A")
        self.svc.set_status(1, "done")
        self.svc.add("B")
        self.assertEqual([t.title for t in self.svc.list(status="done")], ["A"])

    def test_tc07_sort(self):
        self.svc.add("Позже", due_date="2026-12-30")
        self.svc.add("Раньше", due_date="2026-12-24")
        self.svc.add("Без срока")
        self.assertEqual([t.title for t in self.svc.list()],
                         ["Раньше", "Позже", "Без срока"])

    def test_tc08_persistence(self):
        self.svc.add("Сохранить", description="Важное")
        save_data(self.data, self.path)
        loaded = load_data(self.path)
        self.assertEqual(len(TaskService(loaded).tasks), 1)
        self.assertEqual(loaded["tasks"][0]["description"], "Важное")

    def test_tc09_corrupted_file(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text("{ битый json", encoding="utf-8")
        self.assertEqual(load_data(self.path), empty_data())

    def test_tc10_search_and_status(self):
        self.svc.add("Отчёт по ТЗ", description="документация")
        self.assertEqual(len(self.svc.search("тз")), 1)
        with self.assertRaises(ValueError):
            self.svc.set_status(1, "unknown")


if __name__ == "__main__":
    unittest.main(verbosity=2)
