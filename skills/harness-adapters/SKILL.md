---
name: year-of-agents-harness-adapters
description: >-
  On-demand reference for local coding-agent storage paths across Windows/macOS/Linux, locked
  SQLite WAL handling, Zstd fallbacks, cross-provider token deduplication, and key-only safe
  probing for unlisted harnesses. Load only when not using scripts/collect.py directly or when
  extending/debugging harness collection.
---

# Harness Adapters & Safe Collection Reference

Read this sub-skill when Python 3.9+ is unavailable, when writing a custom collector, or when a user has a local coding harness not yet covered by `scripts/collect.py`.

## 1. Supported Harnesses (25)

| Harness ID | Storage Paths (Win / macOS / Linux) | Env Overrides | Format | Capabilities |
| :--- | :--- | :--- | :--- | :--- |
| `claude_code` | `~/.claude/projects/<proj>/*.jsonl`, `~/.config/claude/projects/` | `CLAUDE_CONFIG_DIR` | JSONL | Tokens, Cache, Models, Tools, Projects |
| `codex` | `~/.codex/sessions/**/rollout-*.jsonl`, `archived_sessions/` | `CODEX_HOME` | JSONL | Tokens, Cache, Models, Tools, Projects |
| `opencode` | Win `%LOCALAPPDATA%\opencode\opencode.db`; POSIX `${XDG_DATA_HOME:-~/.local/share}/opencode/opencode.db` (+ legacy `storage/`) | `OPENCODE_DB`, `OPENCODE_DATA_DIR`, `XDG_DATA_HOME` | SQLite / JSON | Tokens, Cache, Models, Tools, Projects |
| `gemini_cli` | `~/.gemini/tmp/<proj-hash>/chats/session-*.jsonl\|.json` | `GEMINI_CLI_HOME` | JSONL / JSON | Tokens, Cache, Models, Tools, Projects |
| `copilot_cli` | `~/.copilot/session-state/<uuid>/events.jsonl` | — | JSONL + YAML | Tokens, Cache, Models, Tools, Projects |
| `vscode_copilot` | Win `%APPDATA%\Code*\User\workspaceStorage\*\chatSessions\*.jsonl\|.json`; macOS `~/Library/Application Support/Code*`; Linux `~/.config/Code*` | — | JSONL / JSON | Tokens, Models, Tools, Projects |
| `cursor` | `%APPDATA%\Cursor\User\{global,workspace}Storage\state.vscdb`, `~/.cursor/{chats,ai-tracking,projects}` | — | SQLite + JSONL | Tokens, Models, Tools, Projects |
| `kimi` | `~/.kimi/sessions/<proj-hash>/<uuid>/wire.jsonl` (+ `state.json`) | — | JSONL + JSON | Tokens, Cache, Models, Tools, Projects |
| `grok` | `~/.grok/sessions/<agent>/<uuid>/{summary,usage,signals}.json` | `GROK_HOME` | JSON + JSONL | Tokens, Cache, Models, Tools, Projects |
| `minimax` | `~/.minimax/v2/sessions/**/messages.jsonl`, `~/.minimax/sessions/{mvs_*,**/events.jsonl}`, `~/.minimax/{sqlite.db,v2/sqlite/runtime-state.sqlite}` | — | JSONL + SQLite | Tokens, Cache, Models, Tools, Projects |
| `devin` | Win `%APPDATA%\devin\cli\sessions.db`; macOS `~/Library/Application Support/devin/cli/`; Linux `~/.config/devin/cli/` | — | SQLite | Models, Tools, Projects |
| `workbuddy` | `~/.workbuddy/workbuddy.db` | — | SQLite | Models, Projects |
| `zcode` | `~/.zcode/v2/tasks-index.sqlite` | — | SQLite | Models, Projects |
| `trae_cn` | `%APPDATA%\Trae CN\User\{workspaceStorage/*/chatSessions,globalStorage/state.vscdb}` | — | JSON + SQLite | Tokens, Models, Tools, Projects |
| `dsh` | `~/.dsh/sessions/<proj>/<uuid>/session.v4.jsonl.zstd` | — | Zstd JSONL | Tokens, Cache, Models, Tools, Projects (Py 3.14+ `compression.zstd`, `zstandard`, or `zstd` CLI; falls back to mtime) |
| `antigravity` | `~/.gemini/antigravity/conversations/*.db` + `brain/*/*.metadata.json` | — | SQLite + JSON | Steps/Sessions (protobuf blobs omitted; tokens `null`) |
| `cline` | `<IDE>/User/globalStorage/saoudrizwan.claude-dev/tasks/<id>/` | — | JSON | Tokens, Cache, Models, Tools |
| `roo_code` | `<IDE>/User/globalStorage/rooveterinaryinc.roo-cline/tasks/<id>/` | — | JSON | Tokens, Cache, Models, Tools |
| `kilo_code` | `<IDE>/User/globalStorage/kilocode.kilo-code/tasks/<id>/` | — | JSON | Tokens, Cache, Models, Tools |
| `pi` | `~/.pi/agent/sessions/--<proj>--/*.jsonl` | `PI_AGENT_DIR` | JSONL | Tokens, Cache, Models, Tools, Projects |
| `droid` | `~/.factory/sessions/*.jsonl`, `~/.factory/projects/*/*.jsonl` | — | JSONL | Tokens, Cache, Models, Tools, Projects |
| `goose` | Win `%APPDATA%\Block\goose\data\sessions\sessions.db`; POSIX `~/.local/share/goose/sessions/sessions.db` (+ `.jsonl`) | `XDG_DATA_HOME` | SQLite / JSONL | Tokens, Models, Projects |
| `windsurf` | `~/.codeium/windsurf/cascade/*.pb` | — | Protobuf | Sessions/timestamps via mtime only (tokens `null`) |
| `aider` | `~/.aider.chat.history.md` | — | Markdown | Session headers & turn counts (tokens `null`) |
| `magpie_gateway` | `${XDG_CONFIG_HOME:-~/.config}/magpie/usage.jsonl` | `XDG_CONFIG_HOME` | JSONL | Tokens, Cache, Models (**disabled by default** to avoid double-counting native agents; pass `--sources magpie_gateway`) |

## 2. Locked SQLite & Zstd Handling

1. **Locked SQLite databases:** Desktop/IDE harnesses (`opencode.db`, `state.vscdb`, `sessions.db`, `workbuddy.db`, `tasks-index.sqlite`, `goose/sessions.db`, `antigravity/*.db`) hold WAL/write locks while running. Copy the `.db` file together with any `-wal` and `-shm` sidecars into a temporary directory before opening read-only. Never modify original files, and never use `?immutable=1` when a `-wal` sidecar exists (it drops uncommitted WAL frames).
2. **Zstandard logs (`dsh`):** Python 3.9–3.13 has no stdlib `zstd` module (`compression.zstd` arrived in Python 3.14). Try `compression.zstd`, then the `zstandard` package, then `zstd -dc`, and otherwise fall back to file `mtime` session counting with `tokens: null`.

## 3. Token Deduplication & Normalization Rules

- **Cross-provider input normalization:**
  - Anthropic, Kimi, OpenCode, Cline, Pi, DSH, and MiniMax v2 (`messages.jsonl` / `sqlite.db`) report **uncached** input separately from cache tokens (`total = input + output + cache_read + cache_write`).
  - OpenAI/Codex, Gemini, Grok, legacy MiniMax (`events.jsonl` `turn.completed`), Copilot CLI, and Magpie Gateway report `input` **inclusive** of `cache_read` (`input >= cache_read`). Compute `uncached_input = max(0, raw_input - cache_read)` so `total` never double-counts cached tokens and `cache_hit_ratio = cache_read / (input + cache_read)` stays comparable across harnesses.
- **Claude Code:** Multiple `type == "assistant"` lines share one `message.id` (one line per content block). Deduplicate tokens by `(sessionId, message.id)` keeping max counts, while counting `tool_use` names across all blocks.
- **Codex:** Prefer `token_usage_record` (deduplicated by `payload.response_id`) over `event_msg:token_count` (deduplicate consecutive identical `total_token_usage` snapshots). Deduplicate `session_id` across `sessions/` and `archived_sessions/`.
- **OpenCode:** `message.data.tokens` already aggregates its child `part` steps. Only fall back to `part` `step-finish` tokens when the parent `message` lacks `tokens`.
- **Copilot CLI:** Prefer `session.usage_record` (deduplicated by `accounting.usageId`) over `assistant.message.data.outputTokens`; prefer `tool.execution_start` over `toolRequests`.
- **VS Code Copilot / Trae CN:** Deduplicate incremental `.jsonl` patches by `(sessionId, requestId)` or `modelMessageId`.
- **Kimi:** Deduplicate multiple `StatusUpdate` events sharing a `message_id` by keeping max counts.
- **DSH (v4 nested events):** Extract `cwd` and `id` from `session`; model from `model/selection`, `request/context`, `request/header`, or `assistant/message`; deduplicate `user/message` by `data.id`, `tool/call` by `data.callId`, `assistant/message` usage by `message.id` (keeping max), and prefer `assistant/message` usage over `assistant/chunk` for the same `(turn, step)`.
- **MiniMax (v2 + legacy):** Scan `~/.minimax/v2/sessions/**/messages.jsonl` (skipping `snapshots/`, `reports/`, `workspace/`, `.history-mutation-*`), direct `~/.minimax/sessions/mvs_*/messages.jsonl`, legacy `events.jsonl` (skipping `workspace/`), and `sqlite.db`; deduplicate `messages.jsonl` by `message_id`/`responseId`, tool calls by `id`/`toolCallId`, and skip migrated legacy sessions via `v2/sqlite/runtime-state.sqlite` (`local_runtime_legacy_migrations`).
- **Magpie Gateway:** Excluded from default runs (`status: "skipped_overlap"`) because it proxies native harnesses already scanned (`codex`, `grok`, `vscode-insiders`, `dsh`).

## 4. Key-Only Safe Probing for Unlisted Harnesses

When adding or reading an unlisted harness, inspect **only structural keys, column names, and value types** — never print raw text, prompts, file paths, or tool arguments:

```python
import json, pathlib
keys = {}
for line in pathlib.Path("sample.jsonl").open(encoding="utf-8", errors="ignore"):
    obj = json.loads(line)
    for k, v in obj.items():
        keys[k] = type(v).__name__
print(sorted(keys.items()))
```

For SQLite databases, copy `.db`/`-wal`/`-shm` into a temp directory and inspect `SELECT name FROM sqlite_master WHERE type='table'` and `PRAGMA table_info(<table>)` before selecting only timestamp, model, numeric token, and role columns.
