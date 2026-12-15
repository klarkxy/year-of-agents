---
name: year-of-agents-public-oss-privacy
description: >-
  On-demand privacy and fail-closed public GitHub OSS verification rules for year-of-agents. Load
  when writing a custom collector, auditing privacy guarantees, or checking what project metadata
  is safe to surface in a shareable Year-in-Review webpage.
---

# Privacy & Fail-Closed Public GitHub OSS Rules

Everything emitted into `year-of-agents-stats.json` (and the resulting webpage) follows one rule: **public information is welcome to celebrate; private information never leaves raw logs**.

## 1. Strict Metadata-Only Boundary

- **Never read raw logs into LLM context.** Parse session files strictly inside a local read-only script and hand the agent only the compact aggregated JSON.
- **Never extract or emit:**
  - Conversation prompts, assistant replies, thinking traces, or code snippets.
  - Tool call arguments or outputs (collect **tool names and counts only**).
  - API keys, tokens, cookies, environment variables, or local filesystem paths (`C:\Users\...`, `/Users/...`, `/home/...`).
  - Unverified or private project/directory names.
- **Honest nulls:** When a harness does not record tokens, models, or costs, emit `null` instead of guessing or emitting misleading zeros.

## 2. Fail-Closed Public GitHub OSS Verification

Public open-source GitHub repositories are public information and great to showcase in a Year-in-Review. To guarantee private, company, or local-only repos can never leak:

1. **Read-only `.git/config` walk-up:**
   - Given an existing local working directory `cwd`, walk upward to `.git/config` (supporting worktree `.git` `gitdir:` pointers) and read `[remote "..."]` URLs only. Never inspect git commits, diffs, or source files.
   - Prefer `origin`, falling back to any `github.com` remote.
   - Strip any embedded URL userinfo/credentials (`https://token@github.com/...`) and `.git` suffix in memory. Ignore all non-`github.com` hosts. Validate slugs strictly against `^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$`.
2. **Strictly unauthenticated verification:**
   - With `--offline`, make **zero** outbound requests and treat all projects as anonymous (`projects.public_repos: []`).
   - Otherwise, check candidate `owner/repo` slugs (top 50 by session count) via **unauthenticated** `HEAD https://github.com/<owner>/<repo>` (~3s timeout, **zero** `Authorization` headers, never reading `GITHUB_TOKEN`, `GH_TOKEN`, or `gh` CLI credentials).
   - Emit a repo in `projects.public_repos` **only** when HTTP status is `200` and the final URL stays on `https://github.com/<owner>/<repo>` (not redirected to `/login`).
   - Optional enrichment (top 10 verified repos) uses unauthenticated `GET https://api.github.com/repos/<owner>/<repo>` verifying `private is False` for `language` and `stars`, falling back to `null` on rate limits or errors.
3. **Fail closed on everything else:**
   - Any `404`, `403`, `/login` redirect, timeout, DNS failure, deleted directory, non-git folder, or non-GitHub host stays hashed with a per-run random salt in memory and appears only in `projects` totals, distribution buckets, and concentration percentages.
