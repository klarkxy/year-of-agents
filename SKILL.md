---
name: year-of-agents
description: >-
  Zero-install Year-in-Review skill for local AI coding agents. Confirms the user's data-privacy
  scope, runs a standalone collector over 25 harnesses, then builds a theatrical, share-worthy
  single-file slide deck from a compact `headline` block of real, pre-computed numbers.
---

# Year of Agents

This repo does the deterministic part — **consent, multi-harness collection, privacy scrubbing, and pre-computed share-ready numbers**. You do the creative part: a single offline HTML deck people want to screen-record and forward.

- Repo: `https://github.com/klarkxy/year-of-agents`
- Raw base: `https://raw.githubusercontent.com/klarkxy/year-of-agents/main`

> **Joint Year-End Letter mode (全机 Agent 联名年度信 / 毒舌清算信):** If the user asks for a **letter** about their year (Candid Joint Letter or Year-End Reckoning / Roast Letter — e.g. *"联名写一封年度信"*, *"写一封骂醒我的清算信"*) instead of a slide deck, load `skills/year-letter/SKILL.md` (`https://raw.githubusercontent.com/klarkxy/year-of-agents/main/skills/year-letter/SKILL.md`) and follow it instead of this file's deck workflow.

## 0. Confirm Scope & Vibe (One Compact Turn)

Ask once, in a single turn (use your native multiple-choice UI if available):

1. **Data depth (`--scope`)**
   - **A. Metadata only (default, safest to share publicly):** timestamps, sessions, turns, tokens, models, harnesses, tool names. Zero prompt or chat content.
   - **B. + prompt habit stats (`--scope prompts`):** scrubbed aggregate habits (top catchphrases/terms, prompt lengths, language mix, question ratio). Never raw sentences.
   - **C. + scrubbed topic highlights (`--scope deep`):** B plus monthly secret/code/path-redacted topic snippets (default `<= 90` chars, configurable via `--highlight-chars` / `--highlights-per-month`).
2. **Project visibility (`--projects`)**
   - **A. Verified public GitHub repos only (default):** fail-closed unauthenticated check; private/local folders stay anonymous counts.
   - **B. All anonymous & offline (`--projects none --offline`):** zero network calls, zero project names.
   - **C. All local project names (`--projects all`):** leaf folder names only, parent paths stripped.
3. **Generator credit (this run's Harness + Model + Reasoning Effort)**
   - **A. Show it (default):** a small `Built with <Harness> · <Model> (<Effort>)` badge on the finale/poster. Only fields you genuinely know — omit unknown ones, never guess. Use human-readable product names (`MiniMax M4`, `Claude Opus 4.6`), never raw router/gateway ids like `remote-magpie~group~minimax-m4`.
   - **B. Hide it.**
4. **Vibe (the deck's overall style)**
   - **A. Surprise me — Showpiece (default):** theatrical and bold, visual world chosen from your data or rolled via `creative_seed`.
   - **B. Refined cinematic:** keynote / film-title elegance — restrained palette, huge type, slow confident motion.
   - **C. Playful retro:** games, arcade, old OS, zines — cheeky and toy-like.
   - **D. Cute & cozy:** soft colors, rounded shapes, warm jokes, gentle bounce.
   - **E. In your own words:** anything ("赛博朋克", "水墨风", "像一张演唱会门票", "Wes Anderson") — it overrides the dice.

   If the user's message already describes a style (e.g. a trailing `风格：…` / `style: …`), use it and don't ask.

**Non-blocking:** if the user already stated preferences, or you run headless, skip the question and use their choices or the defaults (`--scope metadata --projects public-github`, credit shown if known, Showpiece vibe).

## 1. Collect

```bash
# macOS / Linux
curl -fsSL https://raw.githubusercontent.com/klarkxy/year-of-agents/main/scripts/collect.py -o /tmp/year-of-agents-collect.py
python3 /tmp/year-of-agents-collect.py --year auto --scope metadata --projects public-github --output /tmp/year-of-agents-stats.json --pretty
```

```powershell
# Windows (PowerShell)
Invoke-WebRequest -UseBasicParsing https://raw.githubusercontent.com/klarkxy/year-of-agents/main/scripts/collect.py -OutFile "$env:TEMP\year-of-agents-collect.py"
python "$env:TEMP\year-of-agents-collect.py" --year auto --scope metadata --projects public-github --output "$env:TEMP\year-of-agents-stats.json" --pretty
```

Flags: `--scope metadata|prompts|deep`, `--highlight-chars 30..240`, `--highlights-per-month 1..12`, `--projects public-github|none|all`, `--year auto|YYYY|all` (`auto` = previous year during Jan–Feb, otherwise current year), `--offline`, `--sources id1,id2`. Large local databases can take a minute or two — let it finish.

**Read ONLY the stats JSON.** Never pull raw `.jsonl` / `.json` / `.db` session logs into context.

**Read `headline` first** — it sits right after `meta` and holds the numbers you will actually put on stage: sessions, `tokens_total` and `tokens_fresh`, `agent_hours` vs `wall_clock_hours`, `peak_concurrent_agents`, `longest_streak_days`, `shortest_sleep`, `nights_active_at_4am`, `top_model_family`, `estimated_api_usd` (with coverage), a `year_signature` (5-axis radar values, no titles), a `creative_seed`, and `caveats`. Dig into the rest of the file only for charts (`temporal.daily_heatmap`, `hourly_24h`, `monthly`, `models.family_breakdown`, `tools.top_tools`).

### Truth rules (a wrong number kills the share)

- Obey every line in `headline.caveats`.
- **Hype, never rank.** Brag as loudly as you like about the user's own year, but no tiers/grades, no "beat my score", no "is your AI grinding harder than mine", no comparisons with other people, models, or tools that put anyone down. That includes decoration: no `N`/`R`/`SR`/`SSR`/`UR`-style rarity badges that make one stat card look "lower" than another. Every user should feel like the protagonist; nobody should feel like the bottom of a ladder.
- `null` → skip the metric. Never invent, extrapolate, or round up to a nicer number.
- Human-scale conversions (novels, books, flights) use `tokens_fresh`; `tokens_total` is mostly cache re-reads and is only for the giant raw counter.
- Every derived claim must add up on screen: if you show parts and a total, the parts must sum to that total from the same field family.
- Keep copy share-safe: playful roasts about coding habits in the data (4 AM sprints, weekend streaks, model-hopping) are welcome; sexual innuendo and digs about medical/mental health or personal/relationship life are not — strangers will see this page.
- Money: `estimated_api_usd` is a **lower bound** when `is_lower_bound` is true — say "at least \$X".
- Time: `wall_clock_hours` = time the user was on; `agent_hours` = parallel work their agents did. Never call `agent_hours` "hours you coded".
- Models: use `models.family_breakdown` (router prefixes, casing, and preview/date suffixes merged) for "favorite model" claims, not the raw `models.breakdown`.
- Night-owl jokes: `latest_night_session` and `earliest_morning_session` are normally on **different days**. Only `temporal.activity.shortest_sleep` describes one real night.

## 2. Sub-Skills (Load On Demand)

Raw URL: `https://raw.githubusercontent.com/klarkxy/year-of-agents/main/<path>`

- `skills/creative-craft/SKILL.md` — stage principles, 14 data pairings, 7 transitions, 36 visual worlds (using `creative_seed` as an anti-convergence default, or invent your own).
- `skills/viral-share/SKILL.md` — Share Hub: copy-paste text packs, Reel Mode, PNG posters, mobile/WeChat fallbacks, the zero-install trigger prompt.
- `skills/year-letter/SKILL.md` — Joint Year-End Letter mode (Candid & Reckoning/Roast) powered by `collect.py --profile letter` (`letter_dossier` + quiet `letter_context`), with an optional redactable stationery card.
- `skills/harness-adapters/SKILL.md` — harness paths and parsing rules (only if not using `collect.py`).
- `skills/public-oss-privacy/SKILL.md` — full privacy spec (only if auditing or writing a custom collector).

## 3. Build the Deck — Must-Haves First, Then Extras

Output: **one self-contained offline HTML file** (inline CSS/JS, no CDN, no network), data embedded as `<script type="application/json" id="stats">`.

**Embed only what you render.** The embedded JSON is readable via view-source by anyone the page is shared with. Build a trimmed object holding just the fields your cards, poster, and share texts use — never paste the full stats file. In particular, include only the `session_highlights` snippets actually shown, and drop raw `models.breakdown` names and `meta.sources_discovered` unless a card needs them.

**Must-have (ship these before anything else):**

1. Full-viewport slide deck (`100vw × 100dvh`, `←`/`→`/`Space`/click/swipe navigation, progress indicator) as the default — or a world-native format (long tearable receipt, interactive retro OS desktop, scrollable map/board, tactile synth console) when the chosen visual world clearly demands it.
2. A tight narrative arc (~6–9 beats is the sweet spot, no fixed count). Open with a cold teaser (**no numbers** on screen one — tease, don't spoil); each beat lands a clear punchline backed by real numbers or pairings.
3. A finale "trophy card" (or reveal view): the Year Title, 3–4 killer stats, generator badge (if allowed), and a warm invite ("make your own").

   **Year Title — entirely yours to invent.** No formula, no preset list, no required axes: read the data, find what makes this user's year theirs, and name it. The only limits are length — main title ≤ 12 Chinese characters or ≤ 6 English words (it must sit on one poster line), optional subtitle / English line ≤ 40 characters — plus the general hype-never-rank and share-safe rules above.
4. One downloadable PNG poster (`<canvas>`, values read live from `#stats`).
5. A share text copy button carrying the exact zero-install trigger prompt (see `viral-share`).

**Extras (only after must-haves work):** Reel Mode, second poster ratio, per-platform text packs, `G` grid overview, sound toggle, physics/WebGL toys, corner data/privacy modal.

Match the chosen vibe with full commitment: this is a celebration, not a dashboard. Commit to one visual world (see `creative-craft` §4 — `creative_seed` is an anti-convergence default, not a cage), sharp punchlines, and affectionate roasts.

### Taste bar: distinctive, *never* cluttered

Whether the vibe is maximal showpiece, quiet cinema, playful retro, or cozy charm, craft beats noise:

- **Clear visual hierarchy.** Every beat has an unmistakable focal point — a giant numeral, an interactive centerpiece, or a tight artifact layout where secondary details stay visibly subordinate.
- **Typography & numerals with craft.** Intentional font pairing (system or inline only), strong scale contrast, `font-variant-numeric: tabular-nums` for counters, and readable body contrast (≥ 4.5:1).
- **Cohesive world palette.** Honor the world's authentic materials — bold color shifts between beats when the vibe is theatrical, or a unified paper/blueprint/cinematic surface when consistency is the point.
- **Motion with intent.** Purposeful pacing matched to the world (snappy arcade, mechanical clatter, or slow cinematic drift); ambient loops stay subtle behind text. Respect `prefers-reduced-motion`.
- **Texture over gimmicks.** Commit to the materials the world calls for (grain, foil, newsprint, scanlines, paper folds) instead of stacking unrelated effects.
- **Breathing room.** Let key moments breathe; never cram a screen edge to edge with analytics tables.

## 4. Verify Before Delivering

A broken share is worse than no share. If you have a browser/Playwright/screenshot tool, open the file and check; otherwise re-read your code for each point:

- Zero console errors; every card/view renders at **1440×900** and **390×844** (phone portrait) without overflow or clipped text.
- Every number on screen matches `#stats` (spot-check 5).
- Navigation and primary interactions work on desktop and touch; the poster downloads and its text fits (`measureText`).
- Copy buttons work on `file://` (clipboard fallback, see `viral-share`).

Then clean up temp files and open the HTML locally if possible.

## 5. Offer One-Click Publishing

If your runtime has a site-publishing tool or a configured deploy CLI (GitHub Pages, Cloudflare, Vercel, built-in website publishers):

- On delivery, **ask** whether to publish for a live link. If `--scope deep` or `--projects all` was used, add one line noting private project names / topic snippets are inside. **Never publish without confirmation.**
- If yes, publish and reply with the live URL **plus** a ready-to-forward block: Year Title + 3 real stats + URL + the zero-install trigger prompt from `skills/viral-share/SKILL.md`.
