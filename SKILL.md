---
name: year-of-agents
description: >-
  Zero-install data-collection and theatrical slide-deck Year-in-Review skill for local AI coding
  agents. Confirms the user's data-privacy scope upfront (metadata-only by default, or opt-in
  prompt stats / scrubbed topic highlights / local project names), runs the standalone collector,
  and lets the agent go all-out building a jaw-dropping interactive webpage.
---

# Year of Agents

Zero-install local data collection for **jaw-dropping, share-worthy** AI coding Year-in-Review slide decks. This repo handles **data-scope consent, multi-harness collection, and privacy scrubbing** — everything creative is yours to push as loud, theatrical, and unforgettable as you dare.

Repo base:
- Repo: `https://github.com/klarkxy/year-of-agents`
- Raw base: `https://raw.githubusercontent.com/klarkxy/year-of-agents/main`

## 0. Confirm Data Scope First (3 Quick Questions)

Before touching any local session files, ask the user **once in a single compact turn** what scope they want (use your native multiple-choice UI if available):

1. **Data depth (`--scope`):**
   - **A. Metadata only (Default — safest for public flexing):** timestamps, sessions, turns, tokens, models, harnesses, tool names; zero prompts or chat content.
   - **B. Metadata + prompt habit stats (`--scope prompts`):** local script computes scrubbed aggregate habits (top catchphrases/terms, prompt lengths, language mix, question ratio) — never emits raw prompt sentences.
   - **C. Deep recap with scrubbed topic highlights (`--scope deep`):** includes B plus monthly stratified, secret/code/path-redacted short topic snippets (`<= 90` chars).
2. **Project visibility (`--projects`):**
   - **A. Public GitHub OSS repos only (Default):** unauthenticated fail-closed check exposes only verified public GitHub repos; private/local folders stay anonymous counts.
   - **B. All projects anonymous & offline (`--projects none --offline`):** zero network calls, zero project names.
   - **C. All local project names (`--projects all`):** includes leaf folder names for private/local projects too (parent paths still stripped).
3. **Generator credit (this run's Harness + Model + Reasoning Effort):**
   - **A. Show it (Default):** display a crisp credit badge on the webpage / Reel end card / poster showing which Harness, Model, and Reasoning Effort built this page (show only fields genuinely known in your runtime — omit unknown fields, never guess).
   - **B. Hide it:** do not mention which Harness, Model, or Reasoning Effort generated the webpage.

**Non-blocking rule:** If the user already stated their preferences or you are running headless/non-interactively, **skip asking** and run immediately with their stated choices or the defaults (`--scope metadata --projects public-github`, generator credit shown if known).

## 1. Collect Local Data (Fast Path)

Download and run the standalone zero-dependency collector into a temp location — no clone or install required:

```bash
# macOS / Linux
curl -fsSL https://raw.githubusercontent.com/klarkxy/year-of-agents/main/scripts/collect.py -o /tmp/year-of-agents-collect.py
python3 /tmp/year-of-agents-collect.py --year 2026 --scope metadata --projects public-github --output /tmp/year-of-agents-stats.json --pretty
```

```powershell
# Windows (PowerShell)
Invoke-WebRequest -UseBasicParsing https://raw.githubusercontent.com/klarkxy/year-of-agents/main/scripts/collect.py -OutFile "$env:TEMP\year-of-agents-collect.py"
python "$env:TEMP\year-of-agents-collect.py" --year 2026 --scope metadata --projects public-github --output "$env:TEMP\year-of-agents-stats.json" --pretty
```

Flags: `--scope metadata|prompts|deep`, `--projects public-github|none|all`, `--year YYYY|all`, `--offline`, `--sources id1,id2`.

**Read ONLY `year-of-agents-stats.json`.** Never pull raw `.jsonl`, `.json`, or `.db` session logs directly into your context — let `collect.py` scrub secrets, code blocks, and paths first.

## 2. Optional Sub-Skills (Load On Demand)

Raw URL: `https://raw.githubusercontent.com/klarkxy/year-of-agents/main/<path>`

- `skills/creative-craft/SKILL.md` — showstopper inspiration: 36 visual worlds, 7 wild deck transitions, 12 cross-field roast/hype data pairings, and poster craft (zero CSS templates!).
- `skills/viral-share/SKILL.md` — zero-install "Challenge Your Agent" copy-prompt CTA & poster watermark pointing back to this repo.
- `skills/harness-adapters/SKILL.md` — 25 harness OS paths, locked-SQLite/Zstd rules, token dedup, and key-only probing (load only if not using `collect.py` directly).
- `skills/public-oss-privacy/SKILL.md` — full privacy, secret-scrubbing, and fail-closed GitHub verification spec (load only if auditing or writing a custom collector).

## 3. Now Go All-Out (Showpiece Mode, Not a Polite Report!)

Forget polite corporate restraint. Build a **single self-contained offline HTML** that makes the user immediately want to **screen-record it, download the poster, and brag to friends**:

- **Full-screen card/slide switching** — turn pages like opening blind boxes (`←`/`→`/click/swipe/wheel), build suspense (never spoil the final Year Title on Card 1!), and hide dry data/privacy notes in a corner modal so they never kill the vibe.
- **Unapologetically theatrical & fun** — go bold on kinetic typography, Canvas/WebGL/3D effects, physics/sound/confetti/foil toys, wild palette shifts between cards, dramatic ego-boosts & affectionate roasts, a built-in **15-second auto-play Reel Mode** (hides chrome for instant screen-recording), plus an optional downloadable `<canvas>` PNG poster and zero-install remix challenge.
- **Real numbers & chosen privacy only** — never invent missing metrics (`null` -> skip), read poster numbers dynamically from `#stats`, honor `meta.privacy_guarantees` and the user's generator-credit choice (show only genuinely known Harness/Model/Effort, or omit completely if hidden), clean up temp files, and open the local HTML if possible.

## 4. Final Reply Share Kit & Proactive Web Publishing

On desktop PCs, web pages cannot launch native apps like WeChat, Jike, or Xiaohongshu directly — so **copy-ready text + browser-native exports** are the cleanest workflow:

- **In your final reply** (right alongside the local HTML path), give the user a clean, ready-to-copy share code block (Year Title + top 3 real stats + the zero-install trigger prompt from `skills/viral-share/SKILL.md`) plus a 1-line pointer to the page's `▶ 15s Reel Mode` (for quick screen-recording) and 4:5 / 16:9 PNG poster buttons.
- **Proactively offer live publishing:** If your runtime has a built-in website/site-publishing tool (MiniMax Code's `网站` publisher, ChatGPT/Claude shareable web apps, or configured GitHub Pages / Cloudflare / Vercel CLIs), proactively ask whether they want you to publish it publicly (add a 1-line reminder if `--scope deep` or `--projects all` was enabled).
- **If the user says yes** (or already requested a live link upfront), publish it automatically and immediately reply with the clickable live URL **and** the updated copy-paste share block with the real URL filled in. Never publish publicly without user confirmation.
