---
name: year-of-agents-public-oss-privacy
description: >-
  On-demand privacy, data-scope tiers, secret-scrubbing, and fail-closed public GitHub OSS
  verification rules for year-of-agents. Load when writing a custom collector, auditing privacy
  guarantees, or verifying what metadata is safe to emit across metadata/prompts/deep scopes.
---

# Privacy Tiers, Scrubbing & Fail-Closed Public GitHub Rules

Everything emitted into `year-of-agents-stats.json` obeys explicit user consent from the pre-flight scope confirmation in root `SKILL.md`, enforced structurally inside `scripts/collect.py`.

## 1. Data Depth Tiers (`--scope`)

- **Never read raw logs into LLM context**, even in `prompts` or `deep` mode. Parse and scrub strictly inside the local read-only collector script first.
- **`--scope metadata` (default):**
  - Strictly timestamps, session/turn counts, token/cache/cost figures, model names, harness IDs, and **tool names/counts only**.
  - `prompt_insights` and `session_highlights` are `null`.
- **`--scope prompts` (opt-in):**
  - Reads user prompt text strictly in memory inside `collect.py`, passes it through the mandatory scrubber, and emits **aggregate habit stats only** (`prompt_insights`: counts, length stats, language mix, question ratio, scrubbed top terms & short catchphrase openers `<= 12` chars). Zero raw prompt sentences are emitted.
- **`--scope deep` (opt-in):**
  - Includes `prompt_insights` plus `session_highlights`: monthly stratified short topic snippets (default up to 4/month, `<= 90` chars each; configurable via `--highlights-per-month 1..12` and `--highlight-chars 30..240`), strictly scrubbed of code blocks, secrets, emails, and local paths. Never emits assistant replies or full transcripts.
- **Mandatory Scrubber (always runs for `prompts` and `deep`):**
  - Strips fenced code blocks (`` ```...``` ``) and long inline code.
  - Redacts API keys/tokens (`sk-`, `gho_`, `ghp_`, `github_pat_`, `xox*`, `AIza`, `AKIA`, JWT `eyJ...`, `Bearer ...`, PEM private keys, `api_key/token/secret/password=` assignments, URL `user:pass@`), email addresses, and local absolute paths (`C:\...`, `H:\...`, `/Users/...`, `/home/...`).
- **Honest nulls:** Missing metrics emit `null` instead of fabricated zeros.

## 2. Project Visibility Modes (`--projects`)

- **`--projects public-github` (default — fail-closed):**
  1. Walk up from existing local `cwd` directories to read `.git/config` (or worktree `gitdir:` pointers) for `[remote "..."]` URLs only (prefer `origin`, fallback to any `github.com` remote). Never read git commits, diffs, or source files.
  2. Strip embedded credentials and `.git` suffix in memory, ignore all non-`github.com` hosts, and validate slugs strictly against `^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$`.
  3. Unless `--offline` is set, verify candidate slugs (top 50 by session count) via **strictly unauthenticated** `HEAD https://github.com/<owner>/<repo>` (6s timeout, up to 2 retries on transient network timeout ONLY, **zero** `Authorization` headers, never reading `GITHUB_TOKEN`, `GH_TOKEN`, or `gh` CLI credentials).
  4. Emit in `projects.public_repos` **only** on HTTP `200` staying on `https://github.com/<owner>/<repo>` (never `/login` redirect), together with in-period aggregate counts and `first_date`/`last_date`. Optional top-10 unauthenticated `api.github.com` enrichment checks `private is False` with `null` fallback.
  5. Everything else (`404`, `403`, `/login`, timeout, deleted dir, non-git dir, non-GitHub host) **fails closed** into per-run salted in-memory hashes (anonymous counts & buckets only).
- **`--projects none` (or `--offline`):**
  - Zero outbound GitHub requests; `public_repos: []`, `local_projects: null`; all projects stay anonymous counts and distribution buckets.
- **`--projects all` (opt-in personal edition):**
  - Emits `projects.local_projects` (top 30 by sessions) using **sanitized leaf directory basenames only** plus in-period counts and `first_date`/`last_date` — parent filesystem paths are still stripped, and `meta.privacy_guarantees.private_project_names_omitted` is set to `false` so downstream pages can display a discreet reminder before public sharing.
- **Pre-computed `narrative_receipts`:**
  - Always emits anonymous cross-harness timeline aggregates (`period_span`, `harness_shifts`, `model_shifts`, and anonymous `project_lifecycles.one_session_graveyard` / `abandoned_count` / `longest_running_span_days` computed across all project hashes).
  - `project_lifecycles.named_abandoned` (max 5) and `named_longest_running` (max 3) are subsets drawn **strictly** from the already-disclosed pool: `projects.public_repos` (`owner/repo` slugs under `--projects public-github`, empty when `--offline` or no verified public repos) or `projects.local_projects` (sanitized leaf basenames under `--projects all`, even when `--offline` is set). Under `--projects none`, both stay `[]`.
