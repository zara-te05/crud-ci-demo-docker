"""Interfaz de línea de comandos para el CRUD de tareas.

Ejemplos:
    python -m crud_app add "Comprar pan"
    python -m crud_app list
    python -m crud_app update 1 --title "Comprar pan integral" --done
    python -m crud_app delete 1
"""

from __future__ import annotations

import argparse
import sys

from crud_app.repository import TaskNotFoundError, TaskRepository


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="crud_app", description="CRUD de tareas")
    parser.add_argument("--db", default="tasks.db", help="Ruta de la base SQLite")
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="Crear una tarea")
    add.add_argument("title")

    sub.add_parser("list", help="Listar tareas")

    get = sub.add_parser("get", help="Ver una tarea")
    get.add_argument("id", type=int)

    upd = sub.add_parser("update", help="Actualizar una tarea")
    upd.add_argument("id", type=int)
    upd.add_argument("--title")
    state = upd.add_mutually_exclusive_group()
    state.add_argument("--done", action="store_true", default=None)
    state.add_argument("--undone", dest="done", action="store_false")

    dele = sub.add_parser("delete", help="Eliminar una tarea")
    dele.add_argument("id", type=int)
    return parser


def fmt(task) -> str:
    return f"[{'x' if task.done else ' '}] {task.id}: {task.title}"


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    repo = TaskRepository(args.db)
    try:
        if args.command == "add":
            print(f"Creada {fmt(repo.create(args.title))}")
        elif args.command == "list":
            tasks = repo.list()
            print("\n".join(fmt(t) for t in tasks) if tasks else "Sin tareas")
        elif args.command == "get":
            print(fmt(repo.get(args.id)))
        elif args.command == "update":
            print(f"Actualizada {fmt(repo.update(args.id, args.title, args.done))}")
        elif args.command == "delete":
            repo.delete(args.id)
            print(f"Eliminada la tarea {args.id}")
    except (TaskNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    finally:
        repo.close()
    return 0
