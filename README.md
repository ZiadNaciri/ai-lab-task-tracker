# Lab task tracker

A small command-line to-do list written in Python. It needs Python 3 and no extra packages.

```bash
python3 tasks.py add "Try a local model"
python3 tasks.py list
python3 tasks.py done 1
python3 -m unittest -v
```

Tasks are saved in `~/.local/share/lab-tasks/tasks.json`. To try it without changing your real list, put `--file /tmp/lab-tasks-test.json` before the command. The app is designed for one user and one process at a time.

In VS Code, open Continue, select a local model, attach `tasks.py` using `@`, and ask it to explain the code. Review suggestions before applying them.
