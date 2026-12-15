---
name: year-of-agents
description: >-
  Zero-install data-collection skill for building an interactive AI coding Year-in-Review webpage
  from local harness session metadata (no chat content). Read this root SKILL.md directly from
  GitHub, run the standalone collector script, load sub-skills only when needed, and handle all
  webpage design and storytelling in your own style.
---

# Year of Agents

Zero-install local telemetry collection for AI coding Year-in-Review webpages. This repo provides the **data collection pipeline and privacy boundaries**; everything about visual design, storytelling, and interactivity is **100% up to you**.

Repo base (replace `<owner>` if forked):
- Repo: `https://github.com/<owner>/year-of-agents`
- Raw base: `https://raw.githubusercontent.com/<owner>/year-of-agents/main`

## 1. Collect Local Metadata (Fast Path)

If Python 3.9+ is available, download and run the standalone zero-dependency collector script into a temporary location — no installation or clone required:

```bash
# macOS / Linux
curl -fsSL https://raw.githubusercontent.com/<owner>/year-of-agents/main/scripts/collect.py -o /tmp/year-of-agents-collect.py
python3 /tmp/year-of-agents-collect.py --year 2026 --output /tmp/year-of-agents-stats.json --pretty
```

```powershell
# Windows (PowerShell)
Invoke-WebRequest -UseBasicParsing https://raw.githubusercontent.com/<owner>/year-of-agents/main/scripts/collect.py -OutFile "$env:TEMP\year-of-agents-collect.py"
python "$env:TEMP\year-of-agents-collect.py" --year 2026 --output "$env:TEMP\year-of-agents-stats.json" --pretty
```

Common flags:
- `--year YYYY|all` — local calendar year (default: current local year) or `all` for full history.
- `--offline` — zero outbound requests (keeps all projects anonymous). By default, `collect.py` performs a strictly unauthenticated fail-closed check against `github.com` so verified public open-source repos appear in `projects.public_repos` while private/local projects stay hidden.
- `--sources id1,id2` — restrict to specific harness IDs (or opt in to `magpie_gateway`, skipped by default to prevent double-counting).

**Read ONLY the generated `year-of-agents-stats.json`.** Never load raw `.jsonl`, `.json`, or `.db` session logs into your context window.

## 2. Read Sub-Skills Only If Needed

Do not load everything upfront. Fetch a sub-skill from `skills/` only when your situation calls for it:

| Situation | Sub-skill to read |
| --- | --- |
| No Python 3.9+, need exact OS paths / SQLite-lock / token-dedup rules, or want to safely probe an unlisted local harness | `skills/harness-adapters/SKILL.md` |
| Building a custom collector or auditing the fail-closed privacy & public GitHub OSS rules | `skills/public-oss-privacy/SKILL.md` |
| Adding an optional "Make Your Own" copy-prompt link & poster attribution pointing back to this repo | `skills/viral-share/SKILL.md` |

Raw URL pattern: `https://raw.githubusercontent.com/<owner>/year-of-agents/main/<path>`.

## 3. Build the Webpage (Your Canvas)

Once you have `year-of-agents-stats.json`, the creative side is completely yours — pick whatever aesthetic, layout, motion, narrative, and language fit best. Only keep these three boundaries:

1. **Honest numbers:** Use only real values from `year-of-agents-stats.json`. Skip or adapt `null`/missing fields honestly instead of fabricating metrics, and note the actual `meta.coverage` date range and discovered harnesses.
2. **Privacy intact:** Public GitHub OSS repos in `projects.public_repos` are public information and safe to showcase and link. Keep all private/local projects strictly anonymous (counts and distribution buckets only) and never emit local paths, secrets, or chat text.
3. **Self-contained output:** Deliver a single HTML file that opens directly in a browser (no build step or backend), delete your temporary script and `year-of-agents-stats.json` afterward, and open the page for the user if possible.
