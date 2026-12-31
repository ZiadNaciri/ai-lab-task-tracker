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
        and ("project" not in task or isinstance(task["project"], str))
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


def project_label(value):
    label = value.strip()
    if not label or not label.isprintable():
        raise argparse.ArgumentTypeError("Project label must be nonempty and printable")
    return label


def main(argv=None):
    parser = argparse.ArgumentParser(description="Keep a small local task list.")
    parser.add_argument("--file", type=Path, default=DEFAULT_FILE, help="Use a different task file")
    commands = parser.add_subparsers(dest="command", required=True)
    list_tasks = commands.add_parser("list", help="Show tasks")
    filters = list_tasks.add_mutually_exclusive_group()
    filters.add_argument("--pending", dest="done_filter", action="store_const", const=False,
                         help="Show unfinished tasks")
    filters.add_argument("--done", dest="done_filter", action="store_const", const=True,
                         help="Show completed tasks")
    list_tasks.add_argument("--project", type=project_label, help="Show tasks for this project")
    add = commands.add_parser("add", help="Add a task")
    add.add_argument("title", help="Task description")
    add.add_argument("--project", type=project_label, help="Assign this task to a project")
    done = commands.add_parser("done", help="Mark a task complete")
    done.add_argument("id", type=int, help="Task number")
    reopen = commands.add_parser("reopen", help="Mark a task unfinished")
    reopen.add_argument("id", type=int, help="Task number")
    project = commands.add_parser("project", help="Set or clear a task's project label")
    project.add_argument("id", type=int, help="Task number")
    label_change = project.add_mutually_exclusive_group(required=True)
    label_change.add_argument("label", nargs="?", type=project_label, help="Project label to set")
    label_change.add_argument("--clear", action="store_true", help="Remove the project label")
    args = parser.parse_args(argv)
    try:
        tasks = load_tasks(args.file)
        if args.command == "list":
            visible_tasks = tasks
            if args.done_filter is not None:
                visible_tasks = [task for task in tasks if task["done"] == args.done_filter]
            if args.project is not None:
                requested_project = args.project.casefold()
                visible_tasks = [task for task in visible_tasks
                                 if task.get("project", "").casefold() == requested_project]
            if not visible_tasks:
                if args.done_filter is None and args.project is None:
                    print("No tasks yet. Add one with: python3 tasks.py add 'Your task'")
                else:
                    status = {None: "", True: " completed", False: " pending"}[args.done_filter]
                    project_detail = f" for project '{args.project}'" if args.project is not None else ""
                    print(f"No{status} tasks{project_detail}.")
            for task in visible_tasks:
                marker = "x" if task["done"] else " "
                label = f"[{task['project']}] " if task.get("project") else ""
                print(f"{task['id']}. [{marker}] {label}{task['title']}")
        elif args.command == "add":
            title = args.title.strip()
            if not title:
                raise ValueError("Task description cannot be empty")
            task = {"id": max((item["id"] for item in tasks), default=0) + 1, "title": title, "done": False}
            if args.project is not None:
                task["project"] = args.project
            tasks.append(task)
            save_tasks(args.file, tasks)
            print(f"Added task {task['id']}: {title}")
        else:
            task = next((item for item in tasks if item["id"] == args.id), None)
            if task is None:
                raise ValueError(f"Task {args.id} was not found")
            if args.command == "project":
                if args.clear:
                    task.pop("project", None)
                    message = f"Cleared project for task {task['id']}"
                else:
                    task["project"] = args.label
                    message = f"Set project for task {task['id']}: {args.label}"
            else:
                task["done"] = args.command == "done"
                action = "Completed" if task["done"] else "Reopened"
                message = f"{action} task {task['id']}: {task['title']}"
            save_tasks(args.file, tasks)
            print(message)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
