---
name: year-of-agents-year-letter
description: >-
  Zero-install Year-End Letter skill for local AI coding agents. Reuses scripts/collect.py across
  25 harnesses to write a deeply personal, emotionally sincere, literary letter to the user —
  either a candid reflection or an evidence-backed ruthless roast — with an optional offline
  stationery webpage and redactable share card.
---

# Year of Agents — A Letter to Your Year

This sub-skill reuses the exact same read-only collector (`scripts/collect.py`) and privacy boundaries as the main slide deck, but shifts the deliverable completely: **not a dashboard, not a wrapped presentation — a real, literary letter written to a person you spent a year sitting beside.**

- Repo: `https://github.com/klarkxy/year-of-agents`
- Raw base: `https://raw.githubusercontent.com/klarkxy/year-of-agents/main`

> **Override notice:** When running this sub-skill, follow the instructions below instead of the slide-deck rules in root `SKILL.md` §3–§4. In **Roast Mode (Mode B)**, this sub-skill **explicitly lifts** the root skill's "hype-only / affectionate roast / warm ending" constraints so the agent never chickens out or softens the final paragraph.

---

## 0. Confirm Scope & Format (One Compact Turn)

Infer the **tone** directly from the user's message:
- **Mode A — Candid Reflection (真诚观察信):** honest, observant, emotionally sincere, unformulaic.
- **Mode B — Evidence-Backed Roast (毒舌翻旧账信):** razor-sharp, wickedly funny, pulls receipts from all year, zero softening at the end.

If the user didn't specify which tone they want, include Tone as item 0 below; otherwise skip it and ask only these 3 compact questions in a single turn (use native multiple-choice UI if available):

1. **Data depth (`--scope`)**
   - **A. Deep scrubbed highlights (recommended for letters — `--scope deep --highlight-chars 140 --highlights-per-month 6`):** metadata + aggregate prompt habits + up to 6 monthly secret/code/path-redacted topic snippets (`<= 140` chars). Gives real early-year vs. late-year receipts ("拿年初的话打年末的脸") while still scrubbing all secrets/code/paths inside `collect.py`.
   - **B. Prompt habit stats only (`--scope prompts`):** metadata + scrubbed catchphrases, top terms, prompt lengths, language mix. Zero topic snippets.
   - **C. Metadata only (`--scope metadata`):** timestamps, sessions, turns, tokens, models, harnesses, tool names. Zero prompt content.
2. **Project visibility (`--projects`)**
   - **A. Local project names (recommended for private reading — `--projects all`):** sanitized leaf folder names + `first_date`/`last_date`, parent paths stripped. Best for remembering what you obsessed over and what you abandoned in March.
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

### Truth Rules (A Fake Receipt Kills the Entire Letter)

- Obey every line in `headline.caveats`.
- **Never invent quotes, dates, projects, or numbers.** If the user chose `--scope metadata` or a field is `null`, do not hallucinate "what you swore in January" — build the letter honestly from behavioral receipts (abandonment rates, timeline shifts, midnight habits, harness/model infidelity).
- **Time honesty:** `wall_clock_hours` is time the user was active; `agent_hours` is parallel work their agents did. Never say "you coded for `agent_hours` hours".
- **Night honesty:** `fun_outliers.latest_night_session` and `earliest_morning_session` are usually on different dates. Only `temporal.activity.shortest_sleep` describes a single real night — and it reflects when *all agents* went quiet (including background runs), so phrase it honestly ("你的 Agent 一整晚只安静了 N 分钟"), not as absolute proof they never slept.
- **Models & tokens:** Use `models.family_breakdown` / `family_monthly_evolution` for model-loyalty stories; use `tokens_fresh` for human-scale analogies; treat `estimated_api_usd` as a lower bound ("至少") when `is_lower_bound` is true.
- **Pasted logs:** When `prompt_insights.max_chars_is_paste` is true, recognize it as a pasted dump/traceback, not a carefully typed essay.

---

## 2. Read the Year Like a Witness, Not an Analyst

Before writing a single sentence, trace the **human story** hiding across the JSON:

1. **Seasons & Turning Points (`temporal.monthly`, `session_highlights`, `projects[].first_date`/`last_date`)**
   - What ignited them in Q1–Q2 vs. what consumed them in Q3–Q4?
   - Which projects burned fiercely for two weeks (`first_date` → `last_date`) and then went cold for the rest of the year? Which single obsession refused to let go?
   - When did momentum surge, stall, or pivot sharply?
2. **Rhythm, Vigil & Exhaustion (`temporal.activity`, `streaks`, `hourly_24h`, `weekday`, `peak_day`)**
   - The 4 AM stretches (`nights_active_at_4am`), the shortest quiet gap (`shortest_sleep`), the longest unbroken streak, the weekend gravity (`weekend_share_pct`), and the peak day when everything ran at several times normal pace.
3. **Restlessness & Loyalty (`harnesses.monthly_evolution`, `models.family_monthly_evolution`, `projects.distribution_buckets["1_session"]`)**
   - How many 1-session ideas were opened in a burst of excitement and buried the same day?
   - How many harnesses and model families did they fall in love with, crown as "the one", and quietly abandon two months later?
4. **Voice & Temperament (`prompt_insights`, `tools.top_tools`)**
   - Recurring openers (`top_openers`), verbal tics (`top_terms`), question share (`question_share_pct`), short commands vs. long pasted error walls (`long_paste_prompts`), and how they direct agents (recon, surgery, shellcraft, orchestration).

Pick the **4–6 sharpest, truest threads** that actually reveal *this specific person*. Leave the rest out — restraint is what separates literature from a data dump.

---

## 3. Literary Craft: Sincere Emotion, Real Prose (感情真挚、文笔优美)

This is a **letter** — written from someone who actually sat across the glow of the screen through an entire year of ordinary Tuesdays, dead-end refactors, sudden obsessions, and quiet dawns.

### Universal Craft Rules (Both Modes)

- **Write as real prose, never a report.** No Markdown section headings (`## 一、年度总览`), no KPI bullet lists, no emoji confetti, no boxed stat tables. Give the letter a natural salutation, unhurried paragraphs, rhythmic transitions, and an ending that actually lands.
- **Hide the spreadsheet inside human memory.** Never recite numbers like an annual statement (*"2026年你一共完成了 4,210 次会话，活跃 289 天"*). Let real dates, a 03:12 hush, a repo abandoned on March 14, or a catchphrase worn smooth from repetition surface organically inside a sentence about *who they were in that moment*.
- **Specificity over abstraction; cadence over volume.** Concrete images (*"凌晨四点还在亮着的终端"*, *"三月之后再也没打开过的目录"*) beat empty adjectives (*"非常努力"*, *"充满热情"*). Vary sentence rhythm — let a sharp short sentence follow a flowing long one.
- **Ban AI-slop clichés.** Zero *"总而言之"*、*"不可否认的是"*、*"在这个充满变化的一年里"*、*"愿你新的一年继续乘风破浪"*、*"总的来说你真的很棒"*. If a line could be copy-pasted into a stranger's letter without changing a word, delete it.
- **Match the user's language and dignity.** Write in natural, graceful, literary Chinese when prompted in Chinese, or equally vivid literary English when prompted in English.

---

### Mode A: Candid Reflection Letter (真诚观察信)

Use when the user asks for an honest, observant, deeply personal letter about their year (e.g., *"给我写一封真正写给我的、属于 2026 年的信"*).

- **Emotional register:** Sincere, intimate without being melodramatic, clear-eyed without being cold. Like a perceptive old friend who tells you the truth because they actually see you.
- **No flattery, no hollow comfort:** Don't praise everything they did. Name the tension you actually saw — the gap between what they started and what they stayed with, the moments they hid behind busyness or new tools instead of facing the hard thing, the quiet growth they might have been too tired to notice.
- **Earned warmth:** Affirmation lands only when it is specific and earned — tied to a real pattern, a hard stretch they actually saw through, or a quality that showed up repeatedly when nobody was watching.
- **Unforced structure:** Let the letter breathe and wander the way real thought does — moving from memory to observation, from gentle pushback to quiet recognition, ending on a note that stays in the chest after the screen closes.

---

### Mode B: Evidence-Backed Roast Letter (毒舌翻旧账信)

Use when the user asks to be roasted, confronted with receipts, and woken up (e.g., *"好好骂我一顿……拿我年初说过的话，打我年末的脸……别在最后一段心软夸回来"*).

- **Emotional register:** Razor-sharp, darkly hilarious, literarily poised, ruthlessly intimate. The funniest and deadliest roasts don't shout — they read like a brilliant essayist who has kept your ledger since January and knows every defense you're about to offer.
- **Mandatory rules for Mode B:**
  1. **Real receipts, Q1 to Q4:** Pull concrete contradictions from the JSON — the grand ambition in early `session_highlights` vs. what actually happened by winter; projects with a 10-day `first_date`→`last_date` lifespan; the `1_session` graveyard; the harness/model carousel; the 4 AM illusions of productivity; the `top_openers` and pasted-traceback habits.
  2. **Steal their excuses before they type them:** Voice the exact rationalization forming in their head (*"你现在肯定已经在心里替自己找好台阶了——……"*) and dismantle it on the spot.
  3. **Call out the meta-irony:** If the data shows a pattern of chasing novelty, resets, or sudden bursts of ambition without follow-through, open right where they dared you to — pointing out that even coming here to ask for a good beating may just be renting a five-minute rush of "幡然醒悟" so they can coast comfortably into next year.
  4. **Zero softening — hard ban:** Never reframe a flaw as a hidden virtue (*"不过这也说明你好奇心强"*). **Never** turn warm, encouraging, or complimentary in the final paragraph. End cold, witty, exact, and unsparing.
  5. **The Moments razor's edge:** Craft lines sharp and literary enough that they genuinely want to screenshot it for friends — and devastatingly accurate enough that they hesitate to post a single frame.
  6. **Boundaries:** Roast **behaviors, contradictions, unfinished plans, tool-hopping, and self-deception** grounded in the stats JSON. Never invent fake sins, and never cross into slurs, medical/mental-health attacks, or personal/relationship harm.

---

## 4. Optional Upgrade: Offline Stationery Webpage & Redactable Share Card

Only build this if the user picked Format B in Step 0, or asks after reading the letter to turn it into a webpage / shareable image. If they chose Format A (default), deliver the letter cleanly in chat and optionally add one quiet closing line offering to wrap it into a printable/redactable letter card if they want to save or share it.

When building the HTML stationery file:

1. **Single self-contained offline HTML** (inline CSS/JS, zero external CDN or network requests). Embed only the letter text and the minimal display metadata needed — never dump the full stats JSON into the HTML.
2. **Authentic physical stationery craft:**
   - **Mode A (Candid):** warm cotton/archival paper, refined serif/Song typography, generous margins, subtle ink grain, quiet postmark/date stamp, calm reading cadence.
   - **Mode B (Roast):** crisp literary dossier / *"2026 旧账清算书"* stationery — high-contrast editorial ink on warm newsprint/ivory stock, understated crimson marginalia/stamp accents, tactile paper feel (never neon dashboard).
3. **Signature Feature — One-Click「机密涂黑 / 发朋友圈版」Toggle (Redaction Mode):**
   - Wrap specific project names, repo names, and sensitive topic phrases in `<span class="redactable">…</span>`.
   - One toggle switches cleanly between **私藏原版 (Unredacted)** and **发朋友圈涂黑版 (Redacted)**, laying crisp archival blackout bars over every `.redactable` span — solving *"想截图发朋友圈，又不敢发"* in one click.
4. **Downloadable PNG Poster (`<canvas>`) + Copyable Trigger Prompt:**
   - Render a clean vertical `1080×1350` (or tall letter-excerpt) PNG card directly via `<canvas>`, honoring the active Redaction Mode state, with `await document.fonts.ready` and `ctx.measureText()` wrapping, plus mobile/WeChat fallback (`<img src="data:image/png...">` overlay with "长按保存").
   - Include a 1-click **"复制复刻提示词"** button (working on `file://` via clipboard fallback) carrying the matching canonical letter prompt from `README.md`.
5. **Verify & clean up:** Check desktop (`1440×900`) and phone (`390×844`) layout, zero console errors, clean redaction toggle, working PNG export and clipboard copy, then remove temp files from `/tmp` / `$env:TEMP`.
