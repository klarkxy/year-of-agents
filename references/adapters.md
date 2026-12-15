# Harness Adapters Reference

This document summarizes all coding-agent adapters implemented in [`scripts/collect.py`](../scripts/collect.py), their cross-platform storage paths, deduplication rules, and how to safely probe new harnesses without exposing private content.

---

## 1. Supported Harnesses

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
| `minimax` | `~/.minimax/sessions/**/events.jsonl` | — | JSONL | Tokens, Cache |
| `devin` | Win `%APPDATA%\devin\cli\sessions.db`; macOS `~/Library/Application Support/devin/cli/`; Linux `~/.config/devin/cli/` | — | SQLite | Models, Tools, Projects |
| `workbuddy` | `~/.workbuddy/workbuddy.db` | — | SQLite | Models, Projects |
| `zcode` | `~/.zcode/v2/tasks-index.sqlite` | — | SQLite | Models, Projects |
| `trae_cn` | `%APPDATA%\Trae CN\User\{workspaceStorage/*/chatSessions,globalStorage/state.vscdb}` | — | JSON + SQLite | Tokens, Models, Tools, Projects |
| `dsh` | `~/.dsh/sessions/<proj>/<uuid>/session.v4.jsonl.zstd` | — | Zstd JSONL | Tokens, Cache, Models, Tools, Projects (requires Py 3.14+ `compression.zstd` or `zstd` CLI; falls back to mtime) |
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

---

## 2. Locked SQLite & Zstd Handling

1. **Locked SQLite databases (`open_sqlite_copy`)**:
   Desktop/IDE harnesses (`opencode.db`, `state.vscdb`, `sessions.db`, `workbuddy.db`, `tasks-index.sqlite`, `goose/sessions.db`, `antigravity/*.db`) hold WAL/write locks while running. Always copy the `.db` file along with any `-wal` and `-shm` sidecar files into a `tempfile.TemporaryDirectory()` before opening `sqlite3.connect(...)`. Never query live DB files directly and never use `?immutable=1` when a `-wal` sidecar exists (that ignores uncommitted WAL frames).
2. **Zstandard logs (`dsh`)**:
   Python 3.9–3.13 has no stdlib `zstd` module (`compression.zstd` arrived in Python 3.14). `collect.py` tries `compression.zstd`, then `shutil.which("zstd")`, and otherwise falls back to file `mtime` session counting with `status: "partial_missing_zstd"` and `tokens: null`.

---

## 3. Token Deduplication & Normalization Rules

- **Cross-provider input token normalization**:
  - Anthropic/Kimi/OpenCode/Cline/Pi report **uncached** input separately from cache tokens (`total = input + output + cache_read + cache_write`).
  - OpenAI/Codex/Gemini/Grok/MiniMax/Copilot CLI/Magpie Gateway report `input` **inclusive** of `cache_read` (`input >= cache_read`). `collect.py` sets `uncached_input = max(0, raw_input - cache_read)` so `total` never double-counts cached tokens and `cache_hit_ratio = cache_read / (input + cache_read)` stays consistent across every harness.
- **Claude Code**: Multiple `type == "assistant"` lines are emitted per API response (one per content block) sharing the same `message.id`. Deduplicate by `(sessionId, message.id)` keeping max token counts, while collecting `tool_use` names across all blocks.
- **Codex**: Modern rollout files emit both `token_usage_record` and `event_msg:token_count`. Prefer `token_usage_record` (deduplicated by `payload.response_id`) when present; otherwise use `event_msg:token_count` (deduplicating consecutive identical `total_token_usage` snapshots). Deduplicate `session_id` across `sessions/` and `archived_sessions/`.
- **OpenCode**: `message.data.tokens` already aggregates its child `part` steps. Only read `part` `step-finish` tokens if the parent `message` lacked `tokens`.
- **Copilot CLI**: Prefer `session.usage_record` (deduplicated by `accounting.usageId`) over `assistant.message.data.outputTokens`; prefer `tool.execution_start` over `toolRequests` when present.
- **VS Code Copilot / Trae CN**: Deduplicate incremental `.jsonl` patches by `(sessionId, requestId)` or `modelMessageId`.
- **Kimi**: Multiple `StatusUpdate` events can share a `message_id`; deduplicate by `message_id` keeping max counts.
- **Magpie Gateway**: Excluded from default runs (`status: "skipped_overlap"`) because it proxies calls for native harnesses already scanned (`codex`, `grok`, `vscode-insiders`, `dsh`).

---

## 4. Key-Only Safe Probing for Future Harnesses

When adding a new adapter, inspect **only structural keys, column names, and value types**—never print raw text, prompts, file paths, or tool arguments:

```python
# Safe JSONL key probe (prints key names and types only, never values)
import json, pathlib
keys = {}
for line in pathlib.Path("sample.jsonl").open(encoding="utf-8", errors="ignore"):
    obj = json.loads(line)
    for k, v in obj.items():
        keys[k] = type(v).__name__
print(sorted(keys.items()))
```

For SQLite databases, copy `.db`/`-wal`/`-shm` to a temp directory and run `SELECT name FROM sqlite_master WHERE type='table'` and `PRAGMA table_info(<table>)` before writing any `SELECT` query, selecting only timestamp, model, numeric token, and role columns.

---

## 5. Public GitHub Repository Discovery & Fail-Closed Verification

When a session records a local working directory (`cwd` / `directory` / `working_dir`), `collect.py` may optionally surface **public open-source GitHub repositories** while keeping all private, company, or local-only projects strictly hidden:

1. **Read-only `.git/config` walk-up (`GitRemoteResolver`)**:
   - Walks up from an existing `cwd` directory (supporting `.git/config` and worktree `.git` `gitdir:` pointers) and parses `[remote "..."]` URLs only (never reads commits, diffs, or source files).
   - Prefers `origin`, falling back to any `github.com` remote.
   - Strips embedded URL credentials/userinfo and `.git` suffix in memory, ignores all non-`github.com` hosts, and validates slugs strictly against `^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$`.
2. **Fail-closed unauthenticated verification**:
   - With `--offline`, zero network requests are made and `projects.public_repos` is always `[]` (`meta.privacy_guarantees.offline_mode: true`).
   - Otherwise, top 50 candidate slugs (by session count) are checked via unauthenticated `HEAD https://github.com/<owner>/<repo>` (3s timeout, **zero** `Authorization` headers, never reading `GITHUB_TOKEN`, `GH_TOKEN`, or `gh` CLI credentials).
   - A repo is emitted in `projects.public_repos` **only** if HTTP status is `200` and the final URL remains on `https://github.com/<owner>/<repo>` (not redirected to `/login`).
   - Top 10 verified repos are optionally enriched via unauthenticated `GET https://api.github.com/repos/<owner>/<repo>` (`private is False`) for `language` and `stars`, falling back to `null` if rate-limited or unreachable.
   - Any 404, 403, `/login` redirect, timeout, DNS error, deleted directory, or non-GitHub host **fails closed** and never leaves `stats.json`.

