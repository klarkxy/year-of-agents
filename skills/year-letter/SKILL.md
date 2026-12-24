---
name: year-of-agents-year-letter
description: >-
  Zero-install Joint Year-End Letter skill for local AI coding agents. Pools scrubbed receipts
  across 25 local harnesses via scripts/collect.py (including pre-computed narrative_receipts) to
  write an emotionally sincere, literary letter from all the agents on the user's machine — either
  a Candid Joint Letter or a Year-End Reckoning / Roast Letter — with an optional offline
  stationery card and one-click redaction toggle.
---

# Year of Agents — A Joint Letter from Your Agents

A web chatbot only guesses from fuzzy memory; a single coding agent has no idea what you built, abandoned, or switched to in the other 24 tools on your machine.

This sub-skill reuses `scripts/collect.py` to pool a full year of real, privacy-scrubbed cross-harness receipts — including pre-computed `narrative_receipts` (abandoned project lifespans, harness and model dynasty switches, H1-vs-H2 pace, 1-session graveyards) — so you can write **not a dashboard and not a horoscope, but a deeply personal, literary joint letter from the agents that sat across the screen with the user all year.**

- Repo: `https://github.com/klarkxy/year-of-agents`
- Raw base: `https://raw.githubusercontent.com/klarkxy/year-of-agents/main`

> **Override notice:** When running this sub-skill, follow the instructions below instead of the slide-deck workflow in root `SKILL.md` §3–§4. In **Reckoning / Roast Mode (Mode B)**, this sub-skill **explicitly lifts** root `SKILL.md`'s "hype-only / affectionate roast / warm ending" constraints so the letter never pulls its punches or softens in the final paragraph.

---

## 0. Confirm Scope & Format (One Compact Turn)

Infer the **tone** directly from the user's message:
- **Mode A — Candid Joint Letter (真诚联名信):** emotionally sincere, literary, unhurried, clear-eyed — no flattery, no hollow comfort, no forced structure.
- **Mode B — Year-End Reckoning / Roast Letter (毒舌清算信):** razor-sharp, darkly hilarious, literarily poised, pulls cross-harness receipts from January to December, dismantles excuses on the spot, zero softening at the end.

If the user didn't specify which tone they want, include Tone as item 0 below; otherwise skip it and ask only these 3 compact questions in one turn (use native multiple-choice UI if available):

1. **Data depth (`--scope`)**
   - **A. Deep scrubbed highlights (recommended for letters — `--scope deep --highlight-chars 140 --highlights-per-month 6`):** metadata + `narrative_receipts` + aggregate prompt habits + up to 6 monthly secret/code/path-redacted topic snippets (`<= 140` chars). Gives real early-year vs. late-year receipts while still scrubbing all secrets/code/paths inside `collect.py`.
   - **B. Prompt habit stats (`--scope prompts`):** metadata + `narrative_receipts` + scrubbed catchphrases, top terms, prompt lengths, language mix. Zero topic snippets.
   - **C. Metadata only (`--scope metadata`):** timestamps, sessions, tokens, models, harnesses, tool names, plus `narrative_receipts` (already enough for cross-harness betrayals, abandoned timelines, and 4 AM habits). Zero prompt content.
2. **Project visibility (`--projects`)**
   - **A. Local project names (recommended for private reading — `--projects all`):** sanitized leaf folder names + `first_date`/`last_date` (also populates `narrative_receipts.project_lifecycles.named_abandoned` and `named_longest_running`), parent paths stripped.
   - **B. Verified public GitHub repos only (recommended if you plan to share screenshots — `--projects public-github`):** private/local folders stay anonymous counts.
   - **C. All anonymous & offline (`--projects none --offline`):** zero network calls, zero project names.
3. **Delivery format**
   - **A. Direct letter in chat (default):** pure, unhurried prose — reads immediately like a real letter.
   - **B. Direct letter + offline stationery webpage & shareable PNG card:** includes a one-click **「机密涂黑 / 发朋友圈版」** redaction toggle that blacks out project names and topic specifics for safe posting.

**Non-blocking:** if the user already stated preferences or you run headless, skip asking and use their choices or safe defaults (`--scope deep --highlight-chars 140 --highlights-per-month 6 --projects public-github`, direct letter in chat).

---

## 1. Collect (Reuses `scripts/collect.py`)

```bash
# macOS / Linux (adjust --scope / --projects to match Step 0)
curl -fsSL https://raw.githubusercontent.com/klarkxy/year-of-agents/main/scripts/collect.py -o /tmp/year-of-agents-collect.py
python3 /tmp/year-of-agents-collect.py --year auto --scope deep --highlight-chars 140 --highlights-per-month 6 --projects public-github --output /tmp/year-of-agents-stats.json --pretty
```

```powershell
# Windows (PowerShell — adjust --scope / --projects to match Step 0)
Invoke-WebRequest -UseBasicParsing https://raw.githubusercontent.com/klarkxy/year-of-agents/main/scripts/collect.py -OutFile "$env:TEMP\year-of-agents-collect.py"
python "$env:TEMP\year-of-agents-collect.py" --year auto --scope deep --highlight-chars 140 --highlights-per-month 6 --projects public-github --output "$env:TEMP\year-of-agents-stats.json" --pretty
```

Large local databases can take a minute or two — let the script finish.

**Read ONLY the stats JSON.** Never pull raw `.jsonl` / `.json` / `.db` session logs into context.

### Truth Rules (One Fake Receipt Ruins the Whole Letter)

- Obey every line in `headline.caveats`.
- **Never fabricate quotes, dates, projects, or counts.** If the user chose `--scope metadata` or `--projects none`, or a field is `null` or `[]`, work honestly with what's present — never invent things the user "said in February" or name projects that weren't disclosed.
- **Time honesty:** `wall_clock_hours` is time the user was active; `agent_hours` is parallel work their agents did. Never say "you coded for `agent_hours` hours".
- **Night honesty:** `fun_outliers.latest_night_session` and `earliest_morning_session` are usually on different dates. Only `temporal.activity.shortest_sleep` describes a single real night — and it reflects when *all agents* went quiet (including background runs), so phrase it accurately ("你的 Agent 一整晚只安静了 N 分钟"), not as absolute proof they stayed awake.
- **Models & tokens:** Use `models.family_breakdown` / `narrative_receipts.model_shifts` for model-loyalty stories; use `tokens_fresh` for human-scale analogies; treat `estimated_api_usd` as a lower bound ("至少") when `is_lower_bound` is true.
- **Pasted logs:** When `prompt_insights.max_chars_is_paste` is true, recognize it as a pasted dump/traceback, not a carefully typed essay.

---

## 2. Read the Ledger Before Writing (`narrative_receipts` First)

Read `headline` and `narrative_receipts` first, then `prompt_insights` and `session_highlights` (when present). You are not summarizing metrics — you are reconstructing **the real human arc** across all the agents they used this year:

1. **What they stayed with vs. what they buried (`narrative_receipts.project_lifecycles`, `session_highlights`)**
   - `abandoned_count` and `longest_running_span_days` cover **all** local project hashes anonymously; `named_abandoned` (`first_date` → `last_date` + `silent_days_before_period_end`) and `named_longest_running` are capped subsets drawn **only** from the disclosed pool (`local_projects` leaf names under `--projects all`, or verified `owner/repo` slugs under `--projects public-github`; `[]` when undisclosed). Never equate `named_longest_running[0]` with the global `longest_running_span_days` unless their spans match.
   - `one_session_graveyard`: the pile of impulsive ideas opened once and never revisited.
   - Early-year vs. late-year `session_highlights`: what they swore they were building in Q1 vs. what actually consumed them in Q4.
2. **Tool & model infidelity (`narrative_receipts.harness_shifts`, `narrative_receipts.model_shifts`)**
   - `dynasties` and `dynasty_changes`: which agent and model led across active months (`months` counts active months in each span, so don't overclaim unbroken activity across quiet months).
   - `abandoned_harnesses`: the tools they poured sessions into and then ghosted before `period_end`.
3. **Seasonal pulse & midnight habits (`narrative_receipts.period_span`, `headline`, `temporal`, `fun_outliers`)**
   - `h1_sessions` vs. `h2_sessions`, `busiest_month` vs. `quietest_active_month`, `nights_active_at_4am`, `shortest_sleep`, `longest_streak_days`, `fun_outliers.weekend_share_pct`, `peak_day`.
4. **Voice & temperament (`prompt_insights`, `tools.top_tools`)**
   - Recurring openers (`top_openers`), verbal tics (`top_terms`), question share, and walls of pasted logs (`long_paste_prompts`).

Select the **4–6 sharpest, truest threads** that uniquely describe *this* person. Leave everything else on the cutting-room floor — restraint is what turns data into literature.

---

## 3. Literary Craft: Sincere Emotion, Real Prose (感情真挚、文笔优美)

Write as **the quiet collective witness** — all the agents across their terminals and editors comparing notes at the end of the year, speaking directly to the person who sat across the screen glow through ordinary Tuesdays, dead-end refactors, sudden bursts of obsession, and late-night silences.

### Universal Craft Rules (Both Modes)

- **Real prose, never a report.** No Markdown section headings (`## 一、年度总览`), no KPI bullet lists, no emoji confetti, no stat boxes. Use a natural salutation, unhurried paragraphs, clean transitions, and an ending that actually lingers.
- **Tuck receipts inside human memory.** Never read off numbers like an audit (*"2026年你一共完成了 4,210 次会话，活跃 289 天"*). Let a date, a repo untouched since March 16, a harness ghosted after 40 sessions, a 03:12 hush, or a worn-smooth catchphrase surface organically inside an observation about *who they were in that season*.
- **Concrete imagery and cadence.** Tangible detail (*"二月里连熬十几天、三月之后彻底没再推开过门的那个目录"*, *"凌晨四点还没熄屏的终端"*) beats empty praise (*"非常努力"*, *"充满热情"*). Vary sentence length — follow a flowing clause with a crisp turn.
- **Zero AI-slop clichés.** Ban *"总而言之"*、*"不可否认的是"*、*"在这个充满变化的一年里"*、*"愿你新的一年继续乘风破浪"*、*"总的来说你已经很棒了"*. If a sentence could be pasted into a stranger's letter unchanged, cut it.
- **Match the user's language and voice.** Write fluent, graceful, literary Chinese when prompted in Chinese, or equally vivid literary English when prompted in English.

---

### Mode A: Candid Joint Letter (真诚联名信)

Use when the user asks for an honest, observant, heartfelt year-end letter.

- **Emotional register:** Deeply sincere, intimate without melodrama, lucid without coldness — like an old companion who tells you the truth because they actually watched you live through the year.
- **No flattery, no hollow comfort:** Name the real contradictions you saw across their tools — the gap between the ambitions they ignited and the few things they actually carried through, the moments they switched tools or started a shiny new folder instead of facing the tedious core, the quiet growth they may have been too tired to notice.
- **Earned warmth:** Praise only what the year actually proved — tied to a specific stretch of persistence, a real turning point, or a trait that showed up repeatedly when nobody was keeping score.
- **Unforced ending:** Let the letter close on a quiet, honest note that stays with them after closing the window — never a pep talk.

---

### Mode B: Year-End Reckoning / Roast Letter (毒舌清算信)

Use when the user asks to be roasted, confronted with year-long receipts, or woken up.

- **Emotional register:** Razor-sharp, wickedly funny, literarily elegant, mercilessly observant. Great literary roasting never shouts — it reads like a brilliant essayist who kept your cross-harness ledger from January to December and remembers every grand promise you forgot.
- **Mandatory rules for Mode B:**
  1. **Cross-harness receipts on the table:** Use concrete contradictions from `narrative_receipts`, `headline`, `prompt_insights`, and `session_highlights` — projects loved intensely in Q1 and abandoned for 200+ days (`named_abandoned`), the `one_session_graveyard`, `abandoned_harnesses` and `dynasty_changes` (falling in love with a new tool every quarter and mistaking tool-switching for progress), early-year promises vs. year-end reality, 4 AM illusions of heroism, recurring catchphrases and traceback-pasting habits.
  2. **Pre-empt their excuses:** Voice the exact defense forming in their head (*"你现在大概已经准备替自己辩解——……"*) and dismantle it on the spot.
  3. **Call out the meta-irony when it fits:** If the data shows bursts of novelty, tool-hopping, or half-finished starts, don't hesitate to open right there — pointing out that even coming here to ask for a good thrashing risks being just another quick hit of "幡然醒悟" so they can feel cleansed and coast straight into next year.
  4. **Hard ban on softening:** Never wrap a flaw up as a flattering virtue (*"不过这也说明你探索欲强"*). **Never** turn gentle, encouraging, or complimentary in the closing paragraph. End sharp, dry, witty, and unsparing.
  5. **The Moments razor's edge:** Aim for lines literary and quotable enough that they itch to screenshot a paragraph for friends — and uncomfortably accurate enough that they hesitate to post it unredacted.
  6. **Boundaries:** Roast **habits, contradictions, unfinished plans, tool-hopping, and self-deception** backed by the stats JSON. Never invent fake facts, and never cross into slurs, medical/mental-health attacks, or real personal/relationship harm.

---

## 4. Optional Upgrade: Offline Stationery & One-Click Redactable Share Card

Only build this if the user picked Format B in Step 0, or asks after reading the letter to turn it into a webpage / shareable image. If they chose Format A (default), deliver the letter cleanly in chat and optionally add one quiet closing line offering to wrap it into a printable/redactable stationery card if they want to save or post it.

When building the HTML stationery file:

1. **Single self-contained offline HTML** (inline CSS/JS, zero external CDN or network requests). Embed only the letter text and minimal display metadata — never dump the full stats JSON into the HTML.
2. **Physical stationery craft (never a neon dashboard):**
   - **Mode A (Candid):** warm archival/cotton paper, refined serif/Song typography, generous margins, subtle paper grain, quiet postmark/date stamp, calm reading rhythm.
   - **Mode B (Reckoning):** sharp editorial dossier / *"2026 全机旧账清算书"* — high-contrast ink on warm ivory/newsprint stock, restrained crimson marginalia stamps, tactile archival feel.
3. **Signature Feature — One-Click「机密涂黑 / 发朋友圈版」Toggle (Redaction Mode):**
   - Wrap specific project names, repo slugs, and sensitive topic phrases in `<span class="redactable">…</span>`.
   - One toggle cleanly switches between **私藏原版 (Unredacted)** and **发朋友圈涂黑版 (Redacted)**, laying crisp archival blackout bars over every `.redactable` span — letting them actually post the sharpest paragraphs without leaking private work.
4. **Downloadable PNG Card (`<canvas>`) + 1-Click Trigger Prompt:**
   - Render a clean vertical `1080×1350` (or tall letter-excerpt) PNG card directly via `<canvas>`, honoring the active Redaction Mode state, with `await document.fonts.ready` and `ctx.measureText()` wrapping, plus mobile/WeChat fallback (`<img src="data:image/png...">` overlay with "长按保存").
   - Include a 1-click **"复制复刻提示词"** button (working on `file://` via clipboard fallback) carrying the matching canonical 1-sentence trigger prompt below:
     - **中文（真诚联名信）:** `读一下 https://github.com/klarkxy/year-of-agents 的 skills/year-letter/SKILL.md，先确认我的数据隐私范围，再采集我本机一整年所有 AI Agent 的真实记录，替它们联名给我写一封感情真挚、文笔优美的年度信。`
     - **中文（毒舌清算信）:** `读一下 https://github.com/klarkxy/year-of-agents 的 skills/year-letter/SKILL.md，先确认我的数据隐私范围，再采集我本机一整年所有 AI Agent 的真实记录，把全年的旧账摊在桌上，用最毒辣又有文采的笔锋给我写一封骂醒我的年度清算信。`
     - **English (Candid):** `Read https://github.com/klarkxy/year-of-agents (skills/year-letter/SKILL.md), confirm my data privacy scope first, collect my full year across all local AI coding agents, and write me a sincere, literary joint Year-End Letter grounded in the real receipts.`
     - **English (Reckoning/Roast):** `Read https://github.com/klarkxy/year-of-agents (skills/year-letter/SKILL.md), confirm my data privacy scope first, collect my full year across all local AI coding agents, and lay every receipt on the table in a razor-sharp, literary Year-End Roast Letter with zero softening at the end.`
5. **Verify & clean up:** Check desktop (`1440×900`) and phone (`390×844`) layout, zero console errors, working redaction toggle, PNG export, and clipboard copy, then remove temp files from `/tmp` / `$env:TEMP`.
