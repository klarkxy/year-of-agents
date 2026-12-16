---
name: year-of-agents
description: >-
  Zero-install data-collection and interactive slide-deck Year-in-Review skill for local AI coding
  agents (metadata only, zero chat content). Read this root SKILL.md directly from GitHub, run the
  standalone collector script, load modular sub-skills on demand, and craft a Keynote/Story-deck
  style interactive webpage in your own visual style.
---

# Year of Agents

Zero-install local telemetry collection for interactive, **slide-deck style** AI coding Year-in-Review webpages. This repo handles the **messy multi-harness data collection and privacy boundaries** and offers **optional creative direction** — without ever locking you into fixed HTML/CSS templates.

Repo base:
- Repo: `https://github.com/klarkxy/year-of-agents`
- Raw base: `https://raw.githubusercontent.com/klarkxy/year-of-agents/main`

## 1. Collect Local Metadata (Fast Path)

If Python 3.9+ is available, download and run the standalone zero-dependency collector script into a temporary location — no installation or clone required:

```bash
# macOS / Linux
curl -fsSL https://raw.githubusercontent.com/klarkxy/year-of-agents/main/scripts/collect.py -o /tmp/year-of-agents-collect.py
python3 /tmp/year-of-agents-collect.py --year 2026 --output /tmp/year-of-agents-stats.json --pretty
```

```powershell
# Windows (PowerShell)
Invoke-WebRequest -UseBasicParsing https://raw.githubusercontent.com/klarkxy/year-of-agents/main/scripts/collect.py -OutFile "$env:TEMP\year-of-agents-collect.py"
python "$env:TEMP\year-of-agents-collect.py" --year 2026 --output "$env:TEMP\year-of-agents-stats.json" --pretty
```

Common flags:
- `--year YYYY|all` — local calendar year (default: current local year) or `all` for full history.
- `--offline` — zero outbound requests (keeps all projects anonymous). By default, `collect.py` performs a strictly unauthenticated fail-closed check against `github.com` so verified public open-source repos appear in `projects.public_repos` while private/local projects stay hidden.
- `--sources id1,id2` — restrict to specific harness IDs (or opt in to `magpie_gateway`, skipped by default to prevent double-counting).

**Read ONLY the generated `year-of-agents-stats.json`.** Never load raw `.jsonl`, `.json`, or `.db` session logs into your context window.

## 2. Sub-Skills (Progressive Disclosure)

Fetch sub-skills from `https://raw.githubusercontent.com/klarkxy/year-of-agents/main/<path>`:

**Recommended before designing the deck:**
- `skills/creative-craft/SKILL.md` — Keynote/Story-deck pacing rules, "Rule of One" anti-clutter discipline, 7 slide-transition mechanics, 18 wildly distinct visual motifs (zero fixed CSS templates!), 3-beat choreography, and safe `<canvas>` PNG poster craft.
- `skills/viral-share/SKILL.md` — subtle, in-theme zero-install "Build Your Own" copy-prompt CTA & poster attribution pointing back to this repo.

**Load only if needed for data collection:**
- `skills/harness-adapters/SKILL.md` — 25 harness OS paths, locked-SQLite/Zstd rules, token dedup, and key-only safe probing for unlisted harnesses.
- `skills/public-oss-privacy/SKILL.md` — exact fail-closed privacy & unauthenticated public GitHub OSS verification rules.

## 3. Build the Slide Deck (Your Canvas — Keynote Feel, Not a Long Wall!)

Once you have `year-of-agents-stats.json`, the visual world, transitions, and code are **100% yours**. Follow these four high-leverage craft principles:

1. **Full-viewport slide/card switching (`100vw × 100dvh`), not an endless scroll page:** Structure the experience as **7–10 crisp slides/cards** with top story progress bar, smooth deck transitions, click/tap/swipe/keyboard (`←` `→` `Space`) navigation, and optional overview grid (`G`).
2. **One idea per slide + suspenseful arc:** Keep every card clean and spacious (**1 hero insight + 1 signature visual + 1 short punchline**). **Never spoil the Year Title on Slide 1** — let early slides build clues, shift color mood across slides, unveil the **Year Title / Developer Archetype** near the finale, and end with a dynamic `<canvas>` PNG summary poster + subtle zero-install remix card.
3. **Honest numbers, hidden clutter:** Use only real values from `year-of-agents-stats.json` (skip `null`s gracefully; read poster numbers dynamically from `#stats`). Never dump 20-row lists or methodology tables onto main slides — show Top 3–5 highlights on the card and tuck full repo lists, coverage dates, and data/privacy notes into clean modals or drawers.
4. **Privacy & self-contained delivery:** Public GitHub OSS repos in `projects.public_repos` are safe to showcase and link; private/local projects stay anonymous counts only; never emit local paths, secrets, or chat text. Output a single offline-ready HTML file, delete your temporary script and `year-of-agents-stats.json` afterward, and open the page if possible.
