"""A small persistent task list for the AI lab."""

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path


DEFAULT_FILE = Path.home() / ".local" / "share" / "lab-tasks" / "tasks.json"


def load_tasks(path):
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as source:
        tasks = json.load(source)
    if not isinstance(tasks, list) or not all(
        isinstance(task, dict)
        and type(task.get("id")) is int
        and isinstance(task.get("title"), str)
        and type(task.get("done")) is bool
        for task in tasks
    ):
        raise ValueError("Task file has an invalid format")
    return tasks


def save_tasks(path, tasks):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as target:
            temporary = Path(target.name)
            json.dump(tasks, target, indent=2, ensure_ascii=False)
            target.write("\n")
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Keep a small local task list.")
    parser.add_argument("--file", type=Path, default=DEFAULT_FILE, help="Use a different task file")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="Show tasks")
    add = commands.add_parser("add", help="Add a task")
    add.add_argument("title", help="Task description")
    done = commands.add_parser("done", help="Mark a task complete")
    done.add_argument("id", type=int, help="Task number")
    args = parser.parse_args(argv)
    try:
        tasks = load_tasks(args.file)
        if args.command == "list":
            if not tasks:
                print("No tasks yet. Add one with: python3 tasks.py add 'Your task'")
            for task in tasks:
                marker = "x" if task["done"] else " "
                print(f"{task['id']}. [{marker}] {task['title']}")
        elif args.command == "add":
            title = args.title.strip()
            if not title:
                raise ValueError("Task description cannot be empty")
            task = {"id": max((item["id"] for item in tasks), default=0) + 1, "title": title, "done": False}
            tasks.append(task)
            save_tasks(args.file, tasks)
            print(f"Added task {task['id']}: {title}")
        else:
            task = next((item for item in tasks if item["id"] == args.id), None)
            if task is None:
                raise ValueError(f"Task {args.id} was not found")
            task["done"] = True
            save_tasks(args.file, tasks)
            print(f"Completed task {task['id']}: {task['title']}")
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
