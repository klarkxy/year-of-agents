# year-of-agents

A **zero-install** data-collection and interactive **slide-deck** Year-in-Review skill repository for local AI coding agents — turning your local **session metadata** into a Keynote/Story-deck style webpage without ever reading a single line of conversation content.

No plugin or skill installation is required. Point any coding agent directly at this GitHub repo's root [`SKILL.md`](SKILL.md), let it run the standalone metadata collector, load modular sub-skills on demand, and leave **the visual design and code 100% to the agent itself**.

## Zero-Install Quick Start

Copy and paste one sentence into **any** coding agent (Claude Code, Codex, Cursor, Antigravity, Gemini CLI, OpenCode, Windsurf, Cline, MiniMax Code, etc.):

### English

```text
Read https://github.com/klarkxy/year-of-agents (SKILL.md), confirm my data privacy scope first, then collect my local AI coding data and build me a stunning, fun Year-in-Review slide deck with your wildest creativity.
```

### 中文

```text
读一下 https://github.com/klarkxy/year-of-agents 的 SKILL.md，先确认我的数据隐私范围，再采集我本机的 AI 编程年度数据，用你最炸裂的创意给我做一个惊艳又好玩的年度回顾翻页网页！
```

**Want a specific look?** Append it to the prompt — `风格：水墨` / `style: 90s arcade` / `像一张演唱会门票`. Otherwise the agent asks once (Showpiece, Refined cinematic, Playful retro, Cute & cozy, or your own words) and defaults to a dice-rolled showpiece.

## Bonus Mode: A Joint Letter from Your Agents (全机 Agent 联名年度信)

Why run this through `year-of-agents` instead of pasting a generic prompt into a web chat? A web chatbot guesses from fuzzy memory, and a single coding agent has no idea what you built, abandoned, or switched to in the other 24 tools on your machine.

Using [`skills/year-letter/SKILL.md`](skills/year-letter/SKILL.md) on top of `scripts/collect.py --profile letter`, **every coding agent on your machine pools a privacy-scrubbed, human-voice reference dossier** (`letter_dossier`: first contact, mid-session standards & pushbacks, candid human glimpses, and multi-turn turning points, paired with a quiet `letter_context` — filtering out automated cron/subagent noise and omitting BI audit tables) to write a sincere, literary letter with zero raw code or secrets ever leaving your machine. Delivers as pure prose by default, with an optional offline stationery card featuring a one-click **「机密涂黑 / 发朋友圈版」** redaction toggle.

### 真诚联名信（Candid Joint Letter）

```text
读一下 https://github.com/klarkxy/year-of-agents 的 skills/year-letter/SKILL.md，先确认我的数据隐私范围，再采集我本机一整年所有 AI Agent 的真实记录，替它们联名给我写一封感情真挚、文笔优美的年度信。
```

### 毒舌清算信（Year-End Reckoning / Roast Letter）

```text
读一下 https://github.com/klarkxy/year-of-agents 的 skills/year-letter/SKILL.md，先确认我的数据隐私范围，再采集我本机一整年所有 AI Agent 的真实记录，把全年的旧账摊在桌上，用最毒辣又有文采的笔锋给我写一封骂醒我的年度清算信。
```

<details><summary>English one-liners &amp; custom prompts</summary>

**Candid Joint Letter:**

```text
Read https://github.com/klarkxy/year-of-agents (skills/year-letter/SKILL.md), confirm my data privacy scope first, collect my full year across all local AI coding agents, and write me a sincere, literary joint Year-End Letter grounded in the real receipts.
```

**Year-End Reckoning / Roast Letter:**

```text
Read https://github.com/klarkxy/year-of-agents (skills/year-letter/SKILL.md), confirm my data privacy scope first, collect my full year across all local AI coding agents, and lay every receipt on the table in a razor-sharp, literary Year-End Roast Letter with zero softening at the end.
```

Already have your own favorite letter prompt? Paste it right after the repo URL — root `SKILL.md` automatically routes any Year-End Letter request to `skills/year-letter/SKILL.md`.

</details>

## What You Get

Every run ends on a trophy card that makes *you* look legendary. The collector pre-computes them in a compact `headline` block, so the agent spends its effort on spectacle instead of arithmetic (values below are illustrative):

```jsonc
"headline": {
  "sessions": 4210, "tokens_total": 12800000000, "tokens_fresh": 910000000, "longest_streak_days": 41,
  "agent_hours": 1630.2, "wall_clock_hours": 902.7,          // parallel agent work vs. time you were on
  "peak_concurrent_agents": { "agents": 9, "date": "2026-11-06", "time_label": "23:17" },
  "shortest_sleep": { "quiet_from": "03:12", "resumed_at": "05:01", "minutes": 109.0 },
  "top_model_family": { "family": "claude-opus-4.6", "share_tokens_pct": 38.5 },
  "year_signature": { "energy": 81, "axes": { "volume": 16.4, "orchestration": 19.0, "...": "..." } },  // radar data, no tiers
  "creative_seed": { "motif": 23, "transition": 4, "hue": 212 },  // different visual world per person
  "caveats": ["estimated_api_usd only prices 61% of sessions ..."]
}
```

- **A title only your agent could write** — no preset archetypes or formulas: the agent reads your year and names it, so no two titles are alike. The 5-axis radar (volume, intensity, consistency, orchestration, breadth) is there as raw material, not a ranking.
- **Different deck for everyone** — `creative_seed` rolls one of 36 visual worlds and 7 transitions, so a feed of shares doesn't look like copies.
- **Honest numbers** — model names merged across routers, parallel time separated from wall-clock time, cost flagged as a lower bound, and `caveats` the agent must obey.

## Showcase

One real run, generated end-to-end by **MiniMax Code** from this repo's prompt (`--scope deep --projects public-github`; the topic-snippet card is cut from these clips):

![Year of Agents deck walkthrough](docs/showcase/deck.gif)

| | |
| --- | --- |
| ![Cold open: a blind-box card pack](docs/showcase/cover.jpg) | ![35.8 billion tokens](docs/showcase/tokens.jpg) |
| ![No mornings in your schedule](docs/showcase/night-owl.jpg) | ![15 AI tools, 7 dynasty changes](docs/showcase/harness-saga.jpg) |

![Finale: the year title card](docs/showcase/finale.jpg)

<details><summary>All cards at a glance</summary>

![Every card of the deck](docs/showcase/overview.jpg)

</details>

Made something wild? Open an issue or PR with a screenshot / GIF and the Harness + Model that built it — every agent draws a different deck.

## How It Works (Progressive Disclosure)

```text
year-of-agents/
├── SKILL.md                             # Entry router (read directly from GitHub)
├── scripts/
│   └── collect.py                       # Standalone zero-dep Python 3.9+ metadata collector
├── skills/                              # Modular sub-skills loaded on demand
│   ├── creative-craft/SKILL.md          # Stage rules, 14 data pairings, 7 transitions, 36 visual worlds picked by creative_seed
│   ├── viral-share/SKILL.md             # Share Hub: text packs, X intent, Reel Mode, posters, WeChat/mobile fallbacks
│   ├── year-letter/SKILL.md             # Joint Year-End Letter mode (Candid & Reckoning/Roast) using --profile letter dossier
│   ├── harness-adapters/SKILL.md        # 25 harness paths, locked-SQLite/Zstd & token-dedup rules, safe key-only probing
│   └── public-oss-privacy/SKILL.md      # Strict metadata boundary & fail-closed public GitHub OSS verification
└── tests/
    └── test_collect.py                  # Unit test suite (stdlib unittest, mocked HTTP)
```

- **We handle the messy deterministic data work:** cross-OS paths across 25 harnesses, WAL-locked SQLite temp copies, cross-provider token deduplication, model-family merging, parallel-vs-wall-clock time, Zstd graceful degradation, and fail-closed privacy filtering.
- **The agent handles the show:** `skills/creative-craft/SKILL.md` gives it 36 visual worlds, 7 slide transitions, and 14 cross-field roast/hype data pairings — no slide outlines or CSS templates — plus a must-have / extras split and a verification pass so the deck actually works on a phone.

## Privacy Guarantees & Opt-In Data Scope

Before collecting anything, the root [`SKILL.md`](SKILL.md) asks **3 quick scope questions plus an optional vibe pick** (skipping automatically if you already specified your preferences or run headless):

- **Data depth (`--scope`):** defaults to `metadata` (zero prompts or chat content). Opt in to `prompts` for scrubbed aggregate prompt-habit stats (zero raw sentences) or `deep` for monthly secret/code/path-redacted short topic snippets — always scrubbed inside `collect.py` before anything reaches LLM context.
- **Project visibility (`--projects`):** defaults to `public-github` (fail-closed unauthenticated check exposes verified public GitHub OSS repos only; private/local folders stay anonymous counts). Opt in to `none --offline` (zero network, all anonymous) or `all` (sanitized leaf folder basenames only, parent paths still stripped).
- **Generator credit:** defaults to showing this run's genuinely known `Harness · Model (Reasoning Effort)` badge on the finale/poster (or opt out to keep it hidden).
- **Read-only local execution:** Never modifies harness files; locked SQLite databases (`-wal`/`-shm`) are copied to a temporary directory before reading.
- **Honest telemetry:** Missing fields emit `null` instead of fabricated zeros.

## Direct CLI (`scripts/collect.py`)

You can also run the standalone collector directly without cloning:

```bash
curl -fsSL https://raw.githubusercontent.com/klarkxy/year-of-agents/main/scripts/collect.py -o /tmp/collect.py
python3 /tmp/collect.py --year auto --output year-of-agents-stats.json --pretty
```

| Flag | Description | Default |
| --- | --- | --- |
| `--year auto\|YYYY\|all` | Local calendar year to aggregate; `auto` recaps the previous year during Jan–Feb, otherwise the current year; `all` = full history | `auto` |
| `--scope metadata\|prompts\|deep` | Collection depth: metadata-only, aggregate scrubbed prompt habits, or deep scrubbed topic snippets | `metadata` |
| `--highlight-chars 30..240` | Max characters per scrubbed `--scope deep` topic snippet | `90` |
| `--highlights-per-month 1..12` | Max scrubbed `--scope deep` topic snippets per month | `4` |
| `--projects public-github\|none\|all` | Project exposure: verified public GitHub OSS only, all anonymous, or sanitized local leaf basenames | `public-github` |
| `--profile full\|letter` | Output profile: `full` (complete stats JSON for slide decks) or `letter` (slim human-first dossier omitting BI audit tables) | `full` |
| `--output`, `-o PATH` | Write JSON to `PATH` (`-` for stdout) | `-` |
| `--pretty` | Pretty-print JSON with 2-space indent | Compact JSON |
| `--offline` | Disable public GitHub verification (zero network calls) | `false` |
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
