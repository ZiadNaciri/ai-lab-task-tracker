# AI Lab Task Tracker

Add, list, and complete tasks from the terminal. Tasks are saved between runs. The app uses Python 3's standard library.

```bash
python3 tasks.py add "Try a local model"
python3 tasks.py list
python3 tasks.py done 1
python3 -m unittest -v
```

Tasks are saved in `~/.local/share/lab-tasks/tasks.json`. To try it without changing your real list, put `--file /tmp/lab-tasks-test.json` before the command. The app is designed for one user and one process at a time.

In VS Code, open Continue, select a local model, attach `tasks.py` using `@`, and ask it to explain the code. Review suggestions before applying them.

## Local model demo

This project also serves as a sample for testing a local coding assistant. In a VS Code window connected to Ubuntu WSL, I attached `tasks.py` in Continue and asked how tasks are stored and which commands are available. Qwen2.5-Coder 3B correctly identified the JSON storage path and the `add`, `list`, and `done` commands.

### CPU benchmark

Both models ran in LM Studio on Windows on an Intel Core i7-8665U, with Q4_K_M quantization, a 4,096-token context, and GPU offload disabled. Each received the same prompt to write a Python prime-checking function and explain its time complexity.

| Model | Output tokens | Total time | Output tokens/sec |
| --- | ---: | ---: | ---: |
| Qwen2.5-Coder 3B Instruct | 216 | 35.0 s | 6.2 |
| Qwen2.5-Coder 7B Instruct | 237 | 71.8 s | 3.3 |

Rates include prompt processing and request overhead. This was one run per model, and the 3B run overlapped the 7B download. Both returned a correct solution on this prompt. The comparison measures speed on a small task.
