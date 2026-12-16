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

## What You Get

Every run ends on a trophy card that makes *you* look legendary. The collector pre-computes them in a compact `headline` block, so the agent spends its effort on spectacle instead of arithmetic (values below are illustrative):

```jsonc
"headline": {
  "sessions": 4210, "tokens_total": 12800000000, "tokens_fresh": 910000000, "longest_streak_days": 41,
  "agent_hours": 1630.2, "wall_clock_hours": 902.7,          // parallel agent work vs. time you were on
  "peak_concurrent_agents": { "agents": 9, "date": "2026-11-06", "time_label": "23:17" },
  "shortest_sleep": { "quiet_from": "03:12", "resumed_at": "05:01", "minutes": 109.0 },
  "top_model_family": { "family": "claude-opus-4.6", "share_tokens_pct": 38.5 },
  "year_signature": { "energy": 81, "archetype": { "en": "Agent Conductor", "zh": "Agent 指挥家" }, "axes": { "volume": 16.4, "...": "..." } },
  "creative_seed": { "motif": 23, "transition": 4, "hue": 212 },  // different visual world per person
  "caveats": ["estimated_api_usd only prices 61% of sessions ..."]
}
```

- **Your year signature, not a leaderboard** — a 5-axis radar (volume, intensity, consistency, orchestration, breadth) and an archetype taken from *your own* strongest axis, so a weekend tinkerer and a 20-agent power user both get a title worth bragging about. No tiers, no rankings.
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
| `--projects public-github\|none\|all` | Project exposure: verified public GitHub OSS only, all anonymous, or sanitized local leaf basenames | `public-github` |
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
