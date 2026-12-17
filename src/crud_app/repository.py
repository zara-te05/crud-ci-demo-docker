"""Capa de acceso a datos: operaciones CRUD de tareas en SQLite."""

from __future__ import annotations

import sqlite3
import threading
from dataclasses import dataclass

PRIORITIES = ("low", "medium", "high")
DEFAULT_PRIORITY = "medium"


@dataclass
class Task:
    id: int
    title: str
    done: bool = False
    priority: str = DEFAULT_PRIORITY


class TaskNotFoundError(LookupError):
    """Se lanza cuando una tarea no existe."""


_COLUMNS = "id, title, done, priority"


class TaskRepository:
    def __init__(self, db_path: str = "tasks.db") -> None:
        # check_same_thread=False + lock: FastAPI atiende peticiones en varios hilos.
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.lock = threading.RLock()
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id    INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT    NOT NULL,
                done  INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        self._migrate()
        self.conn.commit()

    def _migrate(self) -> None:
        """Agrega columnas nuevas a bases creadas por versiones anteriores."""
        cols = {row[1] for row in self.conn.execute("PRAGMA table_info(tasks)")}
        if "priority" not in cols:
            self.conn.execute(
                "ALTER TABLE tasks ADD COLUMN priority TEXT NOT NULL "
                f"DEFAULT '{DEFAULT_PRIORITY}'"
            )

    @staticmethod
    def _row(row) -> Task:
        return Task(id=row[0], title=row[1], done=bool(row[2]), priority=row[3])

    # --- Create ---
    def create(self, title: str, priority: str = DEFAULT_PRIORITY) -> Task:
        title = self._validate_title(title)
        priority = self._validate_priority(priority)
        with self.lock:
            cur = self.conn.execute(
                "INSERT INTO tasks (title, priority) VALUES (?, ?)", (title, priority)
            )
            self.conn.commit()
        return Task(id=cur.lastrowid, title=title, done=False, priority=priority)

    # --- Read ---
    def get(self, task_id: int) -> Task:
        with self.lock:
            row = self.conn.execute(
                f"SELECT {_COLUMNS} FROM tasks WHERE id = ?", (task_id,)
            ).fetchone()
        if row is None:
            raise TaskNotFoundError(f"La tarea {task_id} no existe")
        return self._row(row)

    def list(
        self,
        done: bool | None = None,
        priority: str | None = None,
        search: str | None = None,
    ) -> list[Task]:
        where, params = [], []
        if done is not None:
            where.append("done = ?")
            params.append(int(done))
        if priority is not None:
            where.append("priority = ?")
            params.append(self._validate_priority(priority))
        if search:
            where.append("title LIKE ?")
            params.append(f"%{search.strip()}%")
        sql = f"SELECT {_COLUMNS} FROM tasks"
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY id"
        with self.lock:
            rows = self.conn.execute(sql, params).fetchall()
        return [self._row(r) for r in rows]

    def stats(self) -> dict:
        with self.lock:
            total, done = self.conn.execute(
                "SELECT COUNT(*), COALESCE(SUM(done), 0) FROM tasks"
            ).fetchone()
            pending_rows = self.conn.execute(
                "SELECT priority, COUNT(*) FROM tasks WHERE done = 0 GROUP BY priority"
            ).fetchall()
        by_priority = {p: 0 for p in PRIORITIES}
        by_priority.update(dict(pending_rows))
        return {
            "total": total,
            "done": done,
            "pending": total - done,
            "completion_pct": round(100 * done / total, 1) if total else 0.0,
            "pending_by_priority": by_priority,
        }

    # --- Update ---
    def update(
        self,
        task_id: int,
        title: str | None = None,
        done: bool | None = None,
        priority: str | None = None,
    ) -> Task:
        with self.lock:
            task = self.get(task_id)
            if title is not None:
                task.title = self._validate_title(title)
            if done is not None:
                task.done = done
            if priority is not None:
                task.priority = self._validate_priority(priority)
            self.conn.execute(
                "UPDATE tasks SET title = ?, done = ?, priority = ? WHERE id = ?",
                (task.title, int(task.done), task.priority, task.id),
            )
            self.conn.commit()
        return task

    # --- Delete ---
    def delete(self, task_id: int) -> None:
        with self.lock:
            cur = self.conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            self.conn.commit()
        if cur.rowcount == 0:
            raise TaskNotFoundError(f"La tarea {task_id} no existe")

    def clear_done(self) -> int:
        """Elimina todas las tareas completadas y devuelve cuántas borró."""
        with self.lock:
            cur = self.conn.execute("DELETE FROM tasks WHERE done = 1")
            self.conn.commit()
        return cur.rowcount

    def close(self) -> None:
        with self.lock:
            self.conn.close()

    @staticmethod
    def _validate_title(title: str) -> str:
        title = (title or "").strip()
        if not title:
            raise ValueError("El título no puede estar vacío")
        return title

    @staticmethod
    def _validate_priority(priority: str) -> str:
        if priority not in PRIORITIES:
            raise ValueError(f"Prioridad inválida: usa una de {', '.join(PRIORITIES)}")
        return priority
