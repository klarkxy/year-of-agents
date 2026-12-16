---
name: year-of-agents
description: >-
  Zero-install data-collection and interactive slide-deck Year-in-Review skill for local AI coding
  agents. Confirms the user's data-privacy scope upfront (metadata-only by default, or opt-in
  prompt stats / scrubbed topic highlights / local project names), runs the standalone collector,
  loads modular sub-skills on demand, and leaves webpage design 100% to the agent.
---

# Year of Agents

Zero-install local telemetry collection for interactive, **slide-deck style** AI coding Year-in-Review webpages. This repo handles **data-scope consent, multi-harness collection, and privacy scrubbing**, while leaving visual style, language, and storytelling **100% up to you**.

Repo base:
- Repo: `https://github.com/klarkxy/year-of-agents`
- Raw base: `https://raw.githubusercontent.com/klarkxy/year-of-agents/main`

## 0. Confirm Data Scope First (2 Quick Questions)

Before touching any local session files, ask the user **once in a single compact turn** how far they want data collection to go (use your native multiple-choice UI if available, otherwise list the options cleanly):

1. **Data depth (`--scope`):**
   - **A. Metadata only (Default — safest for public sharing):** timestamps, sessions, turns, tokens, models, harnesses, tool names; zero prompts or chat content.
   - **B. Metadata + prompt habit stats (`--scope prompts`):** local script computes aggregate prompt stats (top catchphrases/terms, prompt lengths, language mix, question ratio) with secrets/code/paths scrubbed — never emits raw prompt sentences.
   - **C. Deep recap with scrubbed topic highlights (`--scope deep`):** includes B plus monthly stratified, secret/code/path-redacted short topic snippets (`<= 90` chars) so the report can narrate what the user worked on.
2. **Project visibility (`--projects`):**
   - **A. Public GitHub OSS repos only (Default):** unauthenticated fail-closed check surfaces only verified public GitHub repos; private/local directories stay anonymous counts.
   - **B. All projects anonymous & offline (`--projects none --offline`):** zero network calls, zero project names.
   - **C. All local project names (`--projects all`):** includes leaf folder names for private/local projects too (parent paths still stripped; mark output clearly before sharing publicly).

**Non-blocking rule:** If the user's initial prompt already stated their boundary (e.g., *"metadata only, no chat content"* or *"use defaults"*), or if you are running non-interactively/headless, **skip asking** and proceed immediately with their stated scope or the safe defaults (`--scope metadata --projects public-github`).

## 1. Collect Local Data (Fast Path)

Download and run the standalone zero-dependency collector script into a temporary location — no installation or clone required:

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

Map the user's Step 0 choices directly to flags:
- `--scope metadata|prompts|deep` (default: `metadata`)
- `--projects public-github|none|all` (default: `public-github`; add `--offline` for zero network requests)
- `--year YYYY|all` (default: current local year)
- `--sources id1,id2` (optional; pass `magpie_gateway` explicitly only if requested)

**Read ONLY the generated `year-of-agents-stats.json`.** Even when `--scope prompts` or `--scope deep` is chosen, never load raw `.jsonl`, `.json`, or `.db` session logs directly into your context window — let `collect.py` scrub secrets, code blocks, and paths first.

## 2. Sub-Skills (Progressive Disclosure)

Fetch sub-skills from `https://raw.githubusercontent.com/klarkxy/year-of-agents/main/<path>`:

**Recommended before designing the deck:**
- `skills/creative-craft/SKILL.md` — Keynote/Story-deck pacing rules, "Rule of One" anti-clutter discipline, 12 cross-field story recipes, 7 slide-transition mechanics, 36 distinct visual worlds (zero fixed CSS templates!), 3-beat choreography, and safe `<canvas>` PNG poster craft.
- `skills/viral-share/SKILL.md` — subtle, in-theme zero-install "Build Your Own" copy-prompt CTA & poster attribution pointing back to this repo.

**Load only if needed for data collection:**
- `skills/harness-adapters/SKILL.md` — 25 harness OS paths, locked-SQLite/Zstd rules, token dedup, and key-only safe probing for unlisted harnesses.
- `skills/public-oss-privacy/SKILL.md` — exact fail-closed privacy, secret-scrubbing, and unauthenticated public GitHub OSS verification rules.

## 3. Build the Slide Deck (Your Canvas — Keynote Feel, Not a Long Wall!)

Once you have `year-of-agents-stats.json`, the visual world, language, tone, transitions, and code are **100% yours**. Follow these four high-leverage craft principles:

1. **Full-viewport slide/card switching (`100vw × 100dvh`), not an endless scroll page:** Structure the experience as **7–10 crisp slides/cards** with top story progress bar, smooth deck transitions, click/tap/swipe/keyboard (`←` `→` `Space`) navigation, and optional overview grid (`G`).
2. **One idea per slide + suspenseful arc:** Keep every card clean and spacious (**1 hero insight + 1 signature visual + 1 short punchline**). **Never spoil the Year Title on Slide 1** — let early slides build clues, shift color mood across slides, unveil the **Year Title / Developer Archetype** near the finale, and end with a dynamic `<canvas>` PNG summary poster + subtle zero-install remix card.
3. **Honest numbers, hidden clutter:** Use only real values from `year-of-agents-stats.json` (skip `null`s gracefully; read poster numbers dynamically from `#stats`). Never dump 20-row lists or methodology tables onto main slides — show Top 3–5 highlights on the card and tuck full repo lists, coverage dates, and data/privacy notes into clean modals or drawers.
4. **Respect the chosen privacy boundary & deliver cleanly:** Honor `meta.privacy_guarantees` strictly (if `--scope deep` or `--projects all` was selected, add a discreet privacy reminder in the footer/modal before public sharing). Output a single offline-ready HTML file, delete your temporary script and `year-of-agents-stats.json` afterward, and open the page if possible.
