# agent-wrapped

A cross-platform, privacy-first Agent Skill that turns your local AI coding-agent **session metadata** into a dynamic, interactive Year-in-Review webpage — without ever reading a single line of conversation content.

## Why a Skill?

Local coding harnesses store telemetry across completely different OS paths, JSONL event streams, and locked SQLite databases. Trying to explore those files ad-hoc inside an LLM prompt burns context, miscounts streaming tokens, and risks accidentally pulling raw prompts into context.

`agent-wrapped` splits the job cleanly:

1. **Deterministic collector (`scripts/collect.py`)** — zero-dependency Python 3.9+ stdlib script. Scans up to 25 local harnesses read-only, copies locked SQLite DBs safely, deduplicates streaming token chunks, strips all text/code/paths/private project names in memory (optionally surfacing ONLY verified public GitHub OSS repos), and outputs one clean `stats.json`.
2. **Thin creative skill (`SKILL.md`)** — no rigid HTML templates. Once the agent reads `stats.json`, it has full creative freedom to design a single-file interactive webpage (editorial scrollytelling, retro CRT terminal, thermal receipt, starfield constellation, arcade recap, and more), complete with a shareable PNG summary poster and an in-theme **"Build Your Own"** one-click copy-prompt CTA pointing back to this skill repo.

## Privacy Guarantees

- **Zero chat content:** Never extracts or emits prompts, assistant replies, code snippets, or tool arguments/outputs.
- **Public GitHub OSS only (fail-closed):** Local directories are never emitted as raw paths. Only GitHub remotes verified as **public** via a strictly unauthenticated check appear in `projects.public_repos` (great for showcasing open-source work); private GitHub repos, non-GitHub remotes, local folders, and anything unreachable fail closed and are hashed in memory into counts and distribution buckets only. Pass `--offline` for zero network requests.
- **Read-only local execution:** Never modifies harness files; locked SQLite databases (with `-wal`/`-shm`) are copied to a temporary directory before reading, and your session telemetry stays 100% local.
- **Honest telemetry:** Missing fields (such as tokens or costs for binary-only harnesses) emit `null` instead of fabricated zeros.

## Install

Install with the Agent Skills CLI:

```bash
npx skills add <owner>/agent-wrapped
```

Or copy this repository directly into your agent's skills directory:

- Global (Agent Skills standard): `~/.agents/skills/agent-wrapped`
- Claude Code: `~/.claude/skills/agent-wrapped`
- Cursor / Codex / Antigravity / OpenCode: install into your tool's configured skills folder

### One-Line Prompt (Copy & Paste to Any Agent)

```text
Install and run the agent-wrapped skill from https://github.com/<owner>/agent-wrapped (or run `npx skills add <owner>/agent-wrapped`), then generate my interactive 2026 AI Coding Year-in-Review webpage from local session metadata only.
```

## Usage

### With any Skill-compatible agent

Just ask your agent:

> Run `agent-wrapped` for 2026 and build my interactive Year in Review webpage.

### Direct CLI (`scripts/collect.py`)

```bash
python scripts/collect.py --year 2026 --output wrapped-stats.json --pretty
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

See [references/adapters.md](references/adapters.md) for per-harness OS paths, capabilities, deduplication notes, and how to safely probe new harnesses without reading message text.

## No-Install Copy-Paste Prompt

Want to try the concept in any coding agent without installing the skill? Copy and paste either prompt below:

### 中文（直接复制）

```text
帮我做个酷一点的 2026 AI 编程年度回顾动态网页吧！

先写个一次性本地只读脚本，扫一下我电脑上用过的各种 AI Coding Agent / IDE Harness（像 Claude Code、Codex、Cursor、Windsurf、Antigravity、Gemini CLI、OpenCode、Cline 这些，有啥收啥，不限于你自己），只收 2026 年的会话元数据（不够一年按实际区间标出来），聚合成统计 JSON 再做网页。别把原始日志读进上下文，也别碰对话正文、代码、密钥和本地路径；项目名只允许展示经未登录校验确认公开的 GitHub 开源仓库（可以顺便秀一秀开源作品），私有/本地项目一律匿名只算数量分布（库锁住了就读副本，别改原文件，缺的字段跳过、别编数）。

剩下的全交给你放开玩：网页文案用英文，单文件 HTML 双击就能本地打开。别做成无聊的后台报表或千篇一律的紫蓝渐变——杂志滚动、复古终端、热敏小票、星图粒子、小游戏，或者你自己脑洞的任何风格都行。从会话、热力、24h 作息、连击、Token/缓存/等效成本、模型和工具演变里挑有意思的反差来讲故事，给我封个年度称号，结尾留张好导出/截图的总结海报。弄完清掉临时脚本，帮我打开看看！
```

### English (Copy & Paste)

```text
Build me a cool, interactive 2026 AI Coding Year-in-Review webpage!

First write a throwaway read-only local script to scan all AI coding agents / IDE harnesses installed on my machine (Claude Code, Codex, Cursor, Windsurf, Antigravity, Gemini CLI, OpenCode, Cline, etc. — whatever exists locally, not just yourself). Collect ONLY 2026 session metadata (note the actual date range if shorter than a year) into a sanitized stats JSON before building the page. Never read raw logs into context, and never touch or display conversation text, prompts, replies, code, secrets, or local file paths. You may showcase and link projects ONLY if they are verified public open-source GitHub repos (via unauthenticated check); keep all private/company/local projects strictly anonymous (counts/buckets only). Copy locked DBs to temp before reading, never modify originals, and skip missing fields honestly instead of making up numbers.

The creative side is all yours: English copy, single self-contained HTML file that opens offline on double-click. Skip boring admin dashboards and generic purple-blue gradients — go for editorial scrollytelling, retro CRT terminal, thermal receipt, starfield constellation, mini-game, or any bold theme you invent. Turn sessions, heatmaps, 24h rhythm, streaks, tokens/cache/API-equivalent cost, and model/tool shifts into a punchy story with a custom Developer Title and a shareable/exportable summary poster at the end. Clean up the temp script when done and open the page for me!
```

## Development & Tests

```bash
python -m unittest discover -s tests -v
```

## License

MIT
