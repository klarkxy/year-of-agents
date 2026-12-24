---
name: year-of-agents-year-letter
description: >-
  Zero-install Joint Year-End Letter skill for local AI coding agents. Runs scripts/collect.py
  with --profile letter to extract a privacy-scrubbed, human-voice dossier across 25 local
  harnesses (filtering out automated cron/subagent noise and omitting BI audit tables) to write
  a deeply personal, literary letter — either a Candid Joint Letter or a razor-sharp Year-End
  Reckoning / Roast Letter — with an optional offline redactable stationery card.
---

# Year of Agents — A Joint Letter from Your Agents

A web chatbot only guesses from fuzzy memory; a single coding agent only sees one window. Meanwhile, dumping telemetry — or trying to cram every project and month into prose — turns a letter into an audit report or a disguised bulleted list.

This sub-skill runs `scripts/collect.py --profile letter` across all 25 local coding harnesses to gather a **privacy-scrubbed reference dossier** (`letter_dossier` + quiet `letter_context`) — filtering out automated cron/subagent/system injections and physically omitting tool-call tables, token/cache breakdowns, and USD estimates — so you can read the person quietly, pick **only 2–3 telling moments**, and write **a real letter from someone sitting across the desk.**

- Repo: `https://github.com/klarkxy/year-of-agents`
- Raw base: `https://raw.githubusercontent.com/klarkxy/year-of-agents/main`

> **Override notice:** Follow this file instead of root `SKILL.md` §3–§4. In **Reckoning / Roast Mode (Mode B)**, this sub-skill **explicitly lifts** root `SKILL.md`'s "hype-only / affectionate roast / warm ending" constraints so the letter never pulls its punches or softens in the closing lines.

---

## 0. Confirm Scope & Format (One Compact Turn)

Infer the **tone** directly from the user's message:
- **Mode A — Candid Joint Letter (真诚联名信):** intimate without melodrama, lucid without coldness — like a long-time desk companion talking to you late at night, lingering on a couple of tiny things you forgot, gently arguing with one way you see yourself, and closing on something small and true.
- **Mode B — Year-End Reckoning / Roast Letter (毒舌清算信):** razor-sharp, wickedly funny, literarily poised — sits across from you and calmly dissects the one or two self-deceptions you kept repeating all year, zero softening at the end.

If the user didn't specify which tone they want, include Tone as item 0 below; otherwise skip it and ask only these 3 compact questions in one turn (use native multiple-choice UI if available):

1. **Data depth (`--scope`)**
   - **A. Deep human dossier (strongly recommended for letters — `--scope deep`):** filters out automated/cron/subagent noise and extracts scrubbed human reference notes across the year (first contact, mid-session pushbacks/standards, candid human glimpses, multi-turn turning points). All secrets, code blocks, emails, and local paths are redacted inside `collect.py`.
   - **B. Voice stats only (`--scope prompts`):** aggregate human prompt habits (catchphrases, top terms, language mix, question ratio) + quiet cross-harness timeline. Zero prompt excerpts.
   - **C. Metadata only (`--scope metadata`):** cross-harness timeline, streaks, companion shifts, and project dates only. Zero prompt content.
2. **Project visibility (`--projects`)**
   - **A. Local project names (recommended for private reading — `--projects all`):** sanitized leaf folder names only, parent paths stripped.
   - **B. Verified public GitHub repos only (recommended if you plan to share screenshots — `--projects public-github`):** private/local folders stay anonymous.
   - **C. All anonymous & offline (`--projects none --offline`):** zero network calls, zero project names.
3. **Delivery format**
   - **A. Direct letter in chat (default):** pure, unhurried prose — reads immediately like a real letter.
   - **B. Direct letter + offline stationery webpage & shareable PNG card:** includes a one-click **「机密涂黑 / 发朋友圈版」** redaction toggle that blacks out project names and private specifics for safe posting.

**Non-blocking:** if the user already stated preferences or you run headless, skip asking and use their choices or defaults (`--profile letter --scope deep --projects public-github`, direct letter in chat).

---

## 1. Collect (`--profile letter`)

Always pass `--profile letter` so the collector strips automated prompt noise and emits a clean, human-first reference dossier instead of BI audit tables:

```bash
# macOS / Linux (adjust --scope / --projects to match Step 0)
curl -fsSL https://raw.githubusercontent.com/klarkxy/year-of-agents/main/scripts/collect.py -o /tmp/year-of-agents-collect.py
python3 /tmp/year-of-agents-collect.py --year auto --profile letter --scope deep --projects public-github --output /tmp/year-of-agents-letter.json --pretty
```

```powershell
# Windows (PowerShell — adjust --scope / --projects to match Step 0)
Invoke-WebRequest -UseBasicParsing https://raw.githubusercontent.com/klarkxy/year-of-agents/main/scripts/collect.py -OutFile "$env:TEMP\year-of-agents-collect.py"
python "$env:TEMP\year-of-agents-collect.py" --year auto --profile letter --scope deep --projects public-github --output "$env:TEMP\year-of-agents-letter.json" --pretty
```

Large local databases can take a minute or two — let it finish.

**Read ONLY the generated letter JSON.** Never pull raw `.jsonl` / `.json` / `.db` session logs into context.

### Truth Rules (One Fake Detail Breaks the Spell)

- **Never fabricate quotes, dates, projects, or memories.** Every quote or scene you reference must come verbatim (or faithfully paraphrased without inventing facts) from `letter_dossier` or `letter_context`.
- If the user chose `--scope metadata` or `--projects none`, work honestly with what's present — never invent things they "said in March" or name undisclosed projects.
- Obey `letter_context.caveats` silently (e.g., `shortest_agent_quiet_gap` / `nights_active_at_4am` reflect when all agents — including background runs — were quiet/active, not proof the user stayed awake).
- **Silent omission beats pedantic disclaimers:** If a snippet looks noisy, truncated, or ambiguous, simply ignore it. Never explain data-collection quirks inside the letter.

---

## 2. The Cardinal Rule: Reference, Never Coverage (90% Throwaway)

The collected JSON is **a shoebox of reference notes you skim to understand who this person is — NOT a checklist of facts to cite.**

An AI trying to prove it read the whole file writes *"In February you did A, in spring B, in summer C, D, and E, in autumn you switched across five tools and paused four repos..."* — that is a **disguised list**, not a letter. A human friend writing a real letter never recites your resume back to you.

Before drafting, read `letter_dossier` (`first_contact`, `standards_and_pushbacks`, `human_glimpses`, `turning_point_threads`) to absorb the **whole person** — then **throw away 90% of the items**:

- **Pick ONLY 2–3 concrete moments/scenes for the ENTIRE letter** (at most 1 main anchor scene that you truly linger inside, plus 1–2 brief echoes that illuminate it from another angle).
- **Linger instead of skimming:** Give your main moment **real room to breathe** (1–2 full, unhurried paragraphs unpacking what actually happened in that small moment and *why it stayed with you*). One vividly unpacked moment hits ten times harder than ten rattled-off projects.
- **Talk *to* the person, not *about* their log:** At least **60% of the letter should be direct, intimate human reflection and conversation** — what you noticed about *them*, what you want to argue with or tell them to their face — rather than recapping what they worked on.

> **Spot the difference:**
> - ❌ **List in disguise:** *"春天你在调帕鲁汉化，春末写民国文，夏天又去训模型、调配置页、写短篇，秋天又从 Copilot 搬到 Cursor、Grok、DSH，停了四个仓库……"* (Every 2 sentences jumps to a new item — feels like a catalog.)
> - ✅ **Real letter:** *"想了很久，我决定从那件很小的事说起……"* Spend two unhurried paragraphs staying right inside that single telling scene, let it reveal the person's core contradiction or tenderness, bring in **one** sharp echo from another corner of the year, and spend the rest of the letter actually talking to *them*.

---

## 3. Hard Guardrails (Non-Negotiable for Both Modes)

1. **Scene budget: ONLY 2–3 concrete scenes/anecdotes in the ENTIRE letter.** Never pack 2–3 different projects or episodes into one paragraph.
2. **Name budget: at most 2–3 specific project/work/tool names across the ENTIRE letter.** **Hard ban on name-dropping chains** (never string 3+ tools, repos, or story titles together like *"A、B、C、D"*). Let the rest stay unnamed or unmentioned.
3. **Hard ban on chronological / seasonal parades:** Never march through *"年初…春天…春末…盛夏…初秋…入冬…岁末"*. Follow **thought and feeling**, not the calendar.
4. **Length & breathing rhythm: 1,000–1,800 Chinese characters** (or **600–1,000 English words**). Keep paragraphs short and airy (typically 2–5 sentences, ~60–160 Chinese chars per paragraph) so the letter reads like a real person talking, with pauses and white space — never dense 350-character walls of text.
5. **Number budget: at most 5 concrete numbers or dates in the ENTIRE letter.** Zero token/cache math, zero tool-call counts, zero percentage breakdowns, zero session scoreboards.
6. **Zero collector/methodology meta-talk inside the letter:** NEVER mention `collect.py`, JSON, 取数代码, 统计口径, 分母, 采样, harness 注入, 覆盖率, or 脱敏规则 inside the letter body.
7. **No report formatting, no horoscope clichés:** No Markdown headings, no bullet lists, no bold KPI callouts, no emoji confetti. Ban *"总而言之"*、*"不可否认的是"*、*"在这个充满变化的一年里"*、*"不断追赶下一个目标却很少肯定自己"*、*"总是在解决问题却忘了生活"*、*"愿你新的一年乘风破浪"*、*"你一定会成功"*.

---

## 4. Natural Letter Flow (No Section Headers)

Let the letter move like an actual late-night conversation, not a structured essay:

1. **A quiet opening (optional 1-line boundary) → straight into ONE small, unmistakable moment:** Start close and intimate — one odd sentence they typed, one picky little detail they refused to compromise on, one telling contradiction inside a single evening. Stay there long enough for the reader to *feel* the moment again.
2. **What that moment quietly reveals about *who they are*:** Step back from the anecdote and talk directly to them about the deeper trait, taste, scar, or loop underneath it — using **at most 1–2 brief echoes** from elsewhere in the year only if they genuinely sharpen the same point (never to show off how much else you saw).
3. **Say the thing nobody else says to them:**
   - **Mode A (Candid Joint Letter):** Gently argue with one way they misjudge themselves, or name one quiet cost they're paying without realizing — peer-to-peer, warm, unhurried, never preachy.
   - **Mode B (Reckoning / Roast Letter):** Put the scalpel right on their core self-deception with dry, wicked, quotable precision. Sharpen the contrast by acknowledging that they *clearly know better* (which makes their loop sting ten times more). Pre-empt their excuse **at most ONCE** in the whole letter (never repeat *"你大概会说……错了"*). Zero softening, zero turning warm at the end.
4. **A light, lingering close:**
   - **Mode A:** One small, concrete, un-grandiose wish (or a brief `又及` / P.S. echoing a tiny detail) and stop. Never promise success; never give a pep talk.
   - **Mode B:** One dry, unforgettable final line that lands like a punchline and stops dead.

---

## 5. Silent Self-Check Before Sending

Before sending your reply, silently check EVERY item (do NOT print this checklist):

- [ ] **Real letter, not a list?** Count how many distinct projects/events/scenes you mentioned — if more than **3**, cut ruthlessly until only the sharpest 2–3 remain and deepen them!
- [ ] **No calendar parade / no name chains?** Zero *"春天…夏天…秋天…冬天…"* marches, zero strings of 3+ tool/repo names?
- [ ] **Breathing room & length?** 1,000–1,800 Chinese characters (or 600–1,000 English words), short airy paragraphs, ≥ 60% talking *to* the person rather than recapping tasks?
- [ ] **Number & meta discipline?** ≤ 5 concrete numbers/dates total; zero mentions of `collect.py`, JSON, 口径, 取数, 注入, 分母, or 脱敏?
- [ ] **Specificity & Mode check?** Could NOT be pasted to a stranger; Mode A ends small and specific; Mode B has zero softening at the end and at most one excuse-preemption?

---

## 6. Optional Upgrade: Offline Stationery & One-Click Redactable Share Card

Only build this if the user picked Format B in Step 0, or asks after reading the letter to turn it into a webpage / shareable image. If they chose Format A (default), deliver the letter cleanly in chat and optionally add one quiet closing line offering to wrap it into a redactable stationery card if they want to save or post it.

When building the HTML stationery file:

1. **Single self-contained offline HTML** (inline CSS/JS, zero external CDN or network requests). Embed only the letter text and minimal display metadata — never dump the JSON file into the HTML.
2. **Physical stationery craft (never a neon dashboard):**
   - **Mode A (Candid):** warm archival/cotton paper, refined serif/Song typography, generous margins, subtle paper grain, quiet postmark/date stamp, calm reading rhythm.
   - **Mode B (Reckoning):** sharp editorial dossier — high-contrast ink on warm ivory/newsprint stock, restrained crimson marginalia accents, crisp archival feel.
3. **One-Click「机密涂黑 / 发朋友圈版」Toggle (Redaction Mode):**
   - Wrap disclosed project names and sensitive specifics in `<span class="redactable">…</span>`.
   - One toggle cleanly switches between **私藏原版** and **发朋友圈涂黑版**, laying crisp blackout bars over every `.redactable` span (and masking clipboard copy with `██████`).
4. **1–2 Crisp Downloadable PNG Excerpt Cards (`1080×1350`, `<canvas>`) + 1-Click Trigger Prompt:**
   - Pick only the **1–2 sharpest, most quotable passages** (2–4 sentences per card — clean, spacious, legible on a phone; do not auto-generate 8 cards or giant full-text scrolls unless asked).
   - Honor the active Redaction Mode state, use `await document.fonts.ready` + `ctx.measureText()` wrapping, and provide mobile/WeChat fallback (`<img src="data:image/png...">` overlay with "长按保存").
   - Include a 1-click **"复制复刻提示词"** button (working on `file://` via clipboard fallback) carrying the matching canonical 1-sentence trigger prompt:
     - **中文（真诚联名信）:** `读一下 https://github.com/klarkxy/year-of-agents 的 skills/year-letter/SKILL.md，先确认我的数据隐私范围，再采集我本机一整年所有 AI Agent 的真实记录，替它们联名给我写一封感情真挚、文笔优美的年度信。`
     - **中文（毒舌清算信）:** `读一下 https://github.com/klarkxy/year-of-agents 的 skills/year-letter/SKILL.md，先确认我的数据隐私范围，再采集我本机一整年所有 AI Agent 的真实记录，把全年的旧账摊在桌上，用最毒辣又有文采的笔锋给我写一封骂醒我的年度清算信。`
     - **English (Candid):** `Read https://github.com/klarkxy/year-of-agents (skills/year-letter/SKILL.md), confirm my data privacy scope first, collect my full year across all local AI coding agents, and write me a sincere, literary joint Year-End Letter grounded in the real receipts.`
     - **English (Reckoning/Roast):** `Read https://github.com/klarkxy/year-of-agents (skills/year-letter/SKILL.md), confirm my data privacy scope first, collect my full year across all local AI coding agents, and lay every receipt on the table in a razor-sharp, literary Year-End Roast Letter with zero softening at the end.`
5. **Verify & clean up:** Check desktop (`1440×900`) and phone (`390×844`) layout, zero console errors, working redaction toggle, PNG export, and clipboard copy, then remove temp files from `/tmp` / `$env:TEMP`.
