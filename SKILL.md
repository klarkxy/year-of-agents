---
name: year-of-agents
description: >-
  Zero-install data-collection and creative Year-in-Review skill for local AI coding agents
  (metadata only, zero chat content). Read this root SKILL.md directly from GitHub, run the
  standalone collector script, load modular sub-skills on demand, and craft a playful, original
  interactive webpage in your own style.
---

# Year of Agents

Zero-install local telemetry collection for AI coding Year-in-Review webpages. This repo handles the **messy multi-harness data collection and privacy boundaries** and offers **optional creative fuel** — without ever locking you into fixed HTML/CSS templates.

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

**Recommended before designing the page:**
- `skills/creative-craft/SKILL.md` — anti-boring guardrails, 18 wildly distinct visual motifs (no fixed CSS templates!), human-scale storytelling alchemy, interactive toy mechanics, and offscreen `<canvas>` PNG poster recipe.
- `skills/viral-share/SKILL.md` — subtle, in-theme zero-install "Build Your Own" copy-prompt CTA & poster attribution pointing back to this repo.

**Load only if needed for data collection:**
- `skills/harness-adapters/SKILL.md` — 25 harness OS paths, locked-SQLite/Zstd rules, token dedup, and key-only safe probing for unlisted harnesses.
- `skills/public-oss-privacy/SKILL.md` — exact fail-closed privacy & unauthenticated public GitHub OSS verification rules.

## 3. Build the Webpage (Your Canvas — Not an Audit Report!)

Once you have `year-of-agents-stats.json`, the visual world and code are **100% yours**. Keep these guardrails in mind so the result feels like a delight, not a sterile spreadsheet:

1. **Honest numbers, never a dry audit page:** Use only real values from `year-of-agents-stats.json` (skip `null`s gracefully). **Never** make "Methodology / Caveats / Scanned Tools Table" a main chapter or ending — tuck coverage dates and data notes into a tiny collapsible footer drawer or info modal.
2. **Privacy intact:** Public GitHub OSS repos in `projects.public_repos` are public information and great to showcase and link. Keep private/local projects strictly anonymous (counts and distribution buckets only) and never emit local paths, secrets, or chat text.
3. **Make it alive and shareable:** Commit to **one bold, original aesthetic** (avoid repeating flat dark-gray bar charts section after section), translate big numbers into human-scale stories, award a data-backed **Year Title / Developer Archetype**, include at least two playful interactions beyond hover tooltips, and finish with a downloadable `<canvas>` PNG summary poster + subtle zero-install remix block.
4. **Self-contained delivery:** Output a single HTML file that opens directly in any browser (no build step or backend), delete your temporary script and `year-of-agents-stats.json` afterward, and open the page for the user if possible.
