# Connect an MCP client

The optional server runs over stdio on your machine, with one project root and no network listener. The regular skill works without this dependency. Use a recent Python 3.12 or 3.13 environment for the SDK.

## Setup

From a stable clone or extracted release, run these commands with an existing project path. Keep the environment available to your client.

```bash
python3 -m venv .venv-mcp
.venv-mcp/bin/python -m pip install -r plugins/ipa-builder/skills/ipa-builder/requirements-mcp.txt
.venv-mcp/bin/python ipa.py mcp-config cursor --root ~/Projects/MyApp
```

Replace `cursor` with the client you use. Merge the printed snippet into the indicated settings. The command never edits these files. If the file already contains an MCP section, add only the new entry. Restart the client, then ask it to call `ipa_doctor`.

| Argument | Configuration |
| --- | --- |
| `cursor` | `.cursor/mcp.json`, JSON `mcpServers` |
| `claude` | Claude Code project `.mcp.json`, JSON `mcpServers` |
| `gemini` | Gemini CLI `.gemini/settings.json`, JSON `mcpServers` |
| `opencode` | `opencode.json`, JSON `mcp` |
| `codex` | `~/.codex/config.toml`, TOML `mcp_servers` |

For a different stdio client, set the executable to the virtual environment's Python and use the absolute path to `ipa.py`, followed by `mcp --root /absolute/path/to/project`. The standalone skill has its own `scripts/ipa.py` and `requirements-mcp.txt`.

## Permissions

| Tool | Enabled by default | Purpose |
| --- | --- | --- |
| `ipa_doctor` | Yes | Check executable versions and local SDK availability |
| `ipa_inspect` | Yes | Read an IPA under the selected root |
| `ipa_pack` | No | Package an existing iPhoneOS .app under dist |
| `ipa_build` | No | Run a SwiftPM or Xcode build under the selected root |

Append `--allow-build` when generating the configuration to expose the last two tools. The server rejects paths that resolve outside the project, linked output directories and existing IPA destinations. These path checks do not sandbox builds. Trusted SwiftPM manifests, build plugins and Xcode build phases can execute arbitrary code with the server's environment and OS permissions. Keep the server environment free of unrelated secrets. Use a trusted PATH for diagnostic tools.

The server does not expose signing, dependency installation, remote execution or GitHub uploads. Use the CLI for those explicit operations. Review all build logs before sharing them with an agent. The integration tests use the official Python SDK as a client against the live subprocess. Individual third-party clients can have their own approval and timeout settings.

## По-русски

Запускайте команды из раздела Setup в распакованном архиве. Вместо `~/Projects/MyApp` укажите существующую папку приложения. Команда `mcp-config` выводит фрагмент настроек для выбранного клиента. Добавьте его к существующей конфигурации из таблицы, сохраните виртуальное окружение и перезапустите агент.

По умолчанию доступны диагностика и проверка IPA. Для сборки и упаковки доверенного проекта добавьте `--allow-build` к команде генерации настроек. Сборка может выполнять код с правами вашего пользователя. Для подписи и удалённого запуска используйте отдельные команды CLI.
