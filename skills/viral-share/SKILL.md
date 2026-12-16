---
name: year-of-agents-viral-share
description: >-
  Human-friendly 3-layer share loop for Year of Agents: built-in 15-second auto-play Reel Mode for
  effortless short-video recording, optional live URL publishing (public-safe runs only, with user
  confirmation), plus an in-theme "Challenge Your Agent" zero-install copy-prompt CTA and optional
  poster attribution pointing back to klarkxy/year-of-agents.
---

# Share Loop: Video Reel → Live Link → Zero-Install Remix

Static screenshots alone lose 80% of what makes a dynamic Year-in-Review deck jaw-dropping. Design sharing around how people actually spread cool things on X, WeChat Moments, Jike, Xiaohongshu, and group chats:

## 1. Built-In 15-Second "Reel Mode" (Best for Social Feeds)

Add a crisp **`▶ Reel / Record Mode`** button (e.g., in the top corner or finale):
- Hides navigation arrows, hints, and distracting chrome.
- Auto-advances smoothly from Card 1 through every transition and reveal (~2–3s per card, ~12–18s total), ending on the Year Title and a clean `github.com/klarkxy/year-of-agents` end card.
- Pressing `Esc` or clicking anywhere exits Reel Mode immediately.
- Result: the user can hit native screen-record (or ask an agent with Playwright to capture WebM/MP4) and get a ready-to-post short video with zero editing.

## 2. Proactive Built-In Website Publishing (Best for Hands-On Play & 1-Click Remix)

A live link lets friends actually click the toys and hit the **"Copy Prompt"** button in one tap. Many agents (MiniMax Code's Website / `网站` tool, ChatGPT/Claude web app sharing, or installed GitHub Pages / Cloudflare / Vercel CLIs) can publish directly without extra setup:

- **Proactively ask on delivery:** Right when you present the local HTML, check whether your runtime has a built-in site/web-publishing tool or deploy CLI — if so, proactively ask the user if they want you to publish it live and return a shareable URL (do not wait for the user to ask!).
- **Privacy reminder:** If the run used `--scope deep` or `--projects all`, add a one-line heads-up that private project names or topic snippets are included so the user can decide consciously.
- **Auto-publish on yes:** The moment the user says yes (or if they asked for a public link upfront), publish automatically using your built-in website tool and hand back the clickable URL. **Never deploy publicly without confirmation.**

## 3. In-Theme "Challenge Your Agent" CTA & Optional Poster Mark

On the finale card, include a bold, in-theme **"Think your AI went harder? Make yours →"** block with a one-click **"Copy Prompt"** button (`"Copied!"` feedback + optional confetti burst) and a clickable link to `https://github.com/klarkxy/year-of-agents`:

- **中文:**
  ```text
  读一下 https://github.com/klarkxy/year-of-agents 的 SKILL.md，先确认我的数据隐私范围，再采集我本机的 AI 编程年度数据，用你最炸裂的创意给我做一个浮夸又好玩的 2026 年度回顾翻页动态网页！
  ```
- **English:**
  ```text
  Read https://github.com/klarkxy/year-of-agents (SKILL.md), confirm my data privacy scope first, then collect my local AI coding data and go all-out building a jaw-dropping, theatrical 2026 Year-in-Review interactive slide deck in your wildest style!
  ```

If you also include an optional downloadable `<canvas>` PNG poster/cover, stamp a crisp footer credit (`year-of-agents · github.com/klarkxy/year-of-agents`) so static shares carry the trail back to the repo too. When the user allows generator credit (Step 0 default), pair it with a compact credit badge (`Built with <Harness> · <Model> (<Effort>)` — only include fields you genuinely know, never fabricate) on the finale / Reel end frame / poster to spark fun cross-model comparisons.
