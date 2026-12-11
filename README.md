# Agent Refresh

[한국어](README.ko.md) · [Privacy](PRIVACY.md) · [Support](https://github.com/taejunoh/agent-refresh/issues)

Changed a project's instructions or a worker's model halfway through a task? Check what the current Codex session can verify before continuing. Agent Refresh compares saved preferences with available runtime evidence and identifies gaps. It cannot switch the active model or restart running workers.

## Install from GitHub

Use a local Codex environment with plugin support. Review the [skill](plugins/agent-refresh/skills/agent-refresh/SKILL.md) and the [settings reader](plugins/agent-refresh/skills/agent-refresh/scripts/read_settings.py) first.

```sh
codex plugin marketplace add taejunoh/agent-refresh
codex plugin add agent-refresh@taejunoh-plugins
```

Select **Agent Refresh** in the skill picker. If another skill shares the short name, select this plugin's entry. Do not overwrite an existing personal skill. If the entry is missing, check the installed plugin list in a fresh conversation.

## Use it in an existing session

| Request | Behavior |
| --- | --- |
| `$agent-refresh` | Refresh applicable guidance and report. Stop before resuming. |
| `$agent-refresh check` | Inspect only. |
| `$agent-refresh diff` | Compare with verified prior observations from this conversation. |
| `$agent-refresh resume` | Check first, then continue only authorized unfinished work when safe. |

For example, if your saved worker effort is high but the registered role still shows medium, expect **Mismatch**. A role registration cannot prove what a running worker uses. Missing evidence is **Unverified**. **Matched** requires both values. **Applied** refers to guidance adopted for future work.

All checks are read-only. An explicit resume can perform previously authorized work, including edits. Pending approvals, stops, active jobs and user constraints remain in force. These are agent instructions, not an access-control system.

## Scope and limitations

- Local execution is required. The optional settings reader uses the Python 3.11+ standard library on macOS or Linux. Unsupported systems can still report host-visible evidence. Windows file inspection is unsupported.
- The reader checks direct fields in config.toml and agents/*.toml under the trusted Codex home and explicitly passed project .codex directories. Use physical absolute paths. Symlinks, nonregular files and files over 256 KiB are skipped. A layer is limited to 128 agent files and 1,024 directory entries.
- Profiles, indirect settings, unfamiliar model identifiers and other unsupported values can produce partial results. The reader does not resolve all Codex precedence rules. Check the host for effective settings.
- No background service, MCP server, API key or persistent snapshots. See [privacy](PRIVACY.md) before sharing reports.

## Verify and build

From a checkout with Python 3.11+ on macOS or Linux:

```sh
python3 -B -m unittest discover -s tests -v
python3 -B scripts/package.py
```

The build writes `dist/agent-refresh.zip` from an explicit list of five files. See [behavioral checks](tests/scenarios.md) for the separate session tests. Report bugs with synthetic examples and redact local paths, credentials, prompts and project details.
