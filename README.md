# AI Lab Task Tracker

Add, filter, complete, and reopen tasks from the terminal. Tasks are saved between runs. The app uses Python 3's standard library.

```bash
python3 tasks.py add "Try a local model"
python3 tasks.py list --pending
python3 tasks.py done 1
python3 tasks.py list --done
python3 tasks.py reopen 1
python3 -m unittest -v
```

Run `python3 tasks.py list` to see all tasks.

Tasks are saved in `~/.local/share/lab-tasks/tasks.json`. To try it without changing your real list, put `--file /tmp/lab-tasks-test.json` before the command. The app is designed for one user and one process at a time.

### Project labels

Give a task a project label when you add it, or assign one to an existing task. Combine a project with `--pending` or `--done` to narrow the list. Project filters match regardless of capitalization.

```bash
python3 tasks.py add "Check the monitor" --project "AI Lab"
python3 tasks.py list --project "AI Lab" --pending
python3 tasks.py project 1 "AI Lab"
python3 tasks.py project 1 --clear
```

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

## Use the lab model remotely

The model runs on the host laptop. Contributors connect from their own editor over Tailscale using the private API URL, model ID, and individual API token supplied by the lab owner. Start with `qwen2.5-coder-3b-instruct` for short code questions and snippets.

### Host setup

1. On the host, start LM Studio's server bound to `127.0.0.1:1234` and load the 3B model. In **Model Server → Server Settings**, turn on **Require Authentication**. Create one [API token](https://lmstudio.ai/docs/developer/core/authentication) per contributor and leave both MCP permissions set to **Deny**. LM Studio tokens grant general API access, so limit the paths at the proxy.
2. On this lab's Windows + WSL NAT setup, run the [loopback bridge](scripts/lm-studio-wsl-bridge.py) in Ubuntu with `python3 scripts/lm-studio-wsl-bridge.py`. It forwards Ubuntu `127.0.0.1:1235` to Windows `127.0.0.1:1234` through WSL interop. Keep the bridge running while serving the model. If LM Studio and Tailscale run in the same OS, Serve can target the LM Studio loopback listener directly.
3. In the [Tailscale access policy](https://tailscale.com/docs/features/sharing), allow each approved identity to reach only the lab endpoint on TCP port `8443`. If sharing the node with an external Tailscale user, check existing grants for broader access before sending the invitation. Then configure [Tailscale Serve](https://tailscale.com/docs/features/tailscale-serve) in Ubuntu after enabling tailnet HTTPS if required.

   ```bash
   for api_path in /v1/models /v1/chat/completions /v1/responses; do
     sudo tailscale serve --bg --https=8443 --set-path="$api_path" \
       "http://127.0.0.1:1235$api_path"
   done
   tailscale serve status
   ```

4. From an approved second device, verify that a missing token gets an authentication error, a valid token lists the model, and a short prompt returns a response. Verify that `/api/v1/models` is unreachable through Serve and that the collaborator identity has access only to the API port. Send connection details and tokens privately.

To stop sharing the API, run `sudo tailscale serve --bg --https=8443 --set-path="$api_path" off` for each of the three paths above. To remove one person's access, revoke their token and remove their Tailscale grant or device share.

### Contributor setup

Connect to Tailscale and replace the example URL with the one the lab owner gives you. Test it first from a Bash shell using a token obtained privately.

```bash
read -rsp 'Lab API token: ' AI_LAB_MODEL_TOKEN
echo
export AI_LAB_MODEL_TOKEN
curl --fail-with-body --silent --show-error \
  -H "Authorization: Bearer $AI_LAB_MODEL_TOKEN" \
  https://lab.example.ts.net:8443/v1/models
```

**VS Code with Continue.** Add this model to the `models` list in your private Continue configuration. Replace the URL and set `AI_LAB_MODEL_TOKEN` in your user-level `~/.continue/.env`, then select **AI Lab Qwen 3B** in Chat.

```yaml
- name: AI Lab Qwen 3B
  provider: openai
  model: qwen2.5-coder-3b-instruct
  apiBase: https://lab.example.ts.net:8443/v1
  apiKey: ${{ secrets.AI_LAB_MODEL_TOKEN }}
  roles:
    - chat
```

**Codex CLI.** Add this provider to your user-level `~/.codex/config.toml`, using the actual URL and the token environment variable from the test above.

```toml
[model_providers.ai_lab]
name = "AI Lab"
base_url = "https://lab.example.ts.net:8443/v1"
env_key = "AI_LAB_MODEL_TOKEN"
wire_api = "responses"
```

Start a session with `codex -c 'model_provider="ai_lab"' -m qwen2.5-coder-3b-instruct`. A host-side test streamed responses from both inference endpoints through the bridge and temporary private Tailscale Serve routes. Verify your client's connection from a second device with a short chat prompt before trying Codex agent tasks.
