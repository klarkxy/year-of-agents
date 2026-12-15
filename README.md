# year-of-agents

A **zero-install** data-collection skill repository for turning local AI coding-agent **session metadata** into a dynamic Year-in-Review webpage — without ever reading a single line of conversation content.

No plugin or skill installation is required. Point any coding agent directly at this GitHub repo's root [`SKILL.md`](SKILL.md), let it run the standalone metadata collector, load sub-skills only if needed, and leave **100% of the webpage design and storytelling to the agent itself**.

## Zero-Install Quick Start

Copy and paste one sentence into **any** coding agent (Claude Code, Codex, Cursor, Antigravity, Gemini CLI, OpenCode, Windsurf, Cline, etc.):

### English

```text
Read https://github.com/<owner>/year-of-agents (SKILL.md) to collect my local AI coding session metadata (no chat content), then build my interactive 2026 Year-in-Review webpage in your own style.
```

### 中文

```text
读一下 https://github.com/<owner>/year-of-agents 的 SKILL.md，按里面的方案采集我本机的 AI 编程年度元数据（不读对话正文），然后用你自己的风格给我做一个 2026 年度回顾动态网页。
```

## How It Works (Progressive Disclosure)

```text
year-of-agents/
├── SKILL.md                             # Entry router (read directly from GitHub)
├── scripts/
│   └── collect.py                       # Standalone zero-dep Python 3.9+ metadata collector
├── skills/                              # Read on demand only when needed
│   ├── harness-adapters/SKILL.md        # 25 harness paths, locked-SQLite/Zstd & token-dedup rules, safe key-only probing
│   ├── public-oss-privacy/SKILL.md      # Strict metadata boundary & fail-closed public GitHub OSS verification
│   └── viral-share/SKILL.md             # Optional zero-install "Make Your Own" copy-prompt CTA & poster mark
└── tests/
    └── test_collect.py                  # Unit test suite (stdlib unittest, mocked HTTP)
```

- **We handle the messy deterministic data work:** cross-OS paths across 25 harnesses, WAL-locked SQLite temp copies, cross-provider token deduplication, Zstd graceful degradation, and fail-closed privacy filtering.
- **Your agent owns 100% of the creativity:** no rigid HTML templates or canned aesthetics. Different agents produce wildly different interactive webpages from the same clean `year-of-agents-stats.json`.

## Privacy Guarantees

- **Zero chat content:** Raw logs never enter the LLM's context window; prompts, replies, code snippets, and tool arguments/outputs are never extracted.
- **Public GitHub OSS only (fail-closed):** Local directories are never emitted as raw paths. Only GitHub remotes verified as **public** via a strictly unauthenticated check appear in `projects.public_repos`; private GitHub repos, non-GitHub remotes, local folders, and unreachable hosts fail closed into anonymous counts and distribution buckets. Pass `--offline` for zero outbound requests.
- **Read-only local execution:** Never modifies harness files; locked SQLite databases (`-wal`/`-shm`) are copied to a temporary directory before reading.
- **Honest telemetry:** Missing fields emit `null` instead of fabricated zeros.

## Direct CLI (`scripts/collect.py`)

You can also run the standalone collector directly without cloning:

```bash
curl -fsSL https://raw.githubusercontent.com/<owner>/year-of-agents/main/scripts/collect.py -o /tmp/collect.py
python3 /tmp/collect.py --year 2026 --output year-of-agents-stats.json --pretty
```

| Flag | Description | Default |
| --- | --- | --- |
| `--year YYYY\|all` | Local calendar year to aggregate, or `all` for full history | Current local year |
| `--output`, `-o PATH` | Write JSON to `PATH` (`-` for stdout) | `-` |
| `--pretty` | Pretty-print JSON with 2-space indent | Compact JSON |
| `--offline` | Disable public GitHub verification (zero network calls; all projects anonymous) | `false` |
| `--sources id1,id2` | Restrict to comma-separated harness IDs (required to opt in to `magpie_gateway`) | All discovered native harnesses |

## Supported Harnesses (25)

Cross-platform path and schema research drew inspiration from [yetone/magpie](https://github.com/yetone/magpie):

- **CLI & Terminal Agents:** `claude_code`, `codex`, `opencode`, `gemini_cli`, `copilot_cli`, `kimi`, `grok`, `minimax`, `devin`, `dsh`, `pi`, `droid`, `goose`, `aider`
- **IDEs & Editor Agents:** `cursor`, `vscode_copilot`, `antigravity`, `trae_cn`, `workbuddy`, `zcode`, `cline`, `roo_code`, `kilo_code`, `windsurf`
- **Local Proxy (opt-in):** `magpie_gateway` (`~/.config/magpie/usage.jsonl`, skipped by default to avoid double-counting native logs; enable explicitly via `--sources magpie_gateway`)

Full per-harness paths, deduplication rules, and key-only probing live in [`skills/harness-adapters/SKILL.md`](skills/harness-adapters/SKILL.md).

## Development & Tests

```bash
python -m unittest discover -s tests -v
```

## License

MIT
