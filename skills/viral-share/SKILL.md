---
name: year-of-agents-viral-share
description: >-
  High-conversion multi-platform Share Hub for Year of Agents: boosts share desire with bragging-
  rights battle-card copy, 1-click text packs (WeChat/Moments/Jike, X/Twitter intent, Xiaohongshu),
  15s auto-play video Reel Mode + video captions, dual-ratio (4:5 & 16:9) canvas PNG posters, and
  proactive live-URL publishing with ready-to-forward copy.
---

# Multi-Platform Share Hub & Viral Growth Loop

People only share when **two things click at once**: (1) the result gives them **irresistible bragging rights** (*"my AI built THIS — bet yours can't beat it"*), and (2) sharing to their favorite platform takes **one click with zero writer's block**.

Build a cohesive, in-theme **Share Hub** on the finale card supporting all four share formats — **Web Link, Text, Video, and Image** — all dynamically filled from `#stats` (never hardcode stale numbers!).

---

## 1. Boost Share Desire (Flex + Challenge Framing)

- Treat the finale like a **collectible trophy / battle card**: pair the user's **Year Title**, **3–4 wildest real stats** (e.g., total tokens, sessions, longest streak, `04:55` night-owl stamp), and a playful challenge (*"看看你的 AI 能不能卷赢我？"* / *"Think your AI went harder in 2026?"*).
- When the user allows generator credit (Step 0 default), stamp a crisp **`Built with <Harness> · <Model> (<Effort>)`** badge (only fields genuinely known, never guessed) — cross-model comparisons naturally ignite comment-section debates and shares!

---

## 2. Text & Platform Share Pack (PC-Realistic, Zero Writer's Block)

On desktop PCs, never fake broken native app URL schemes (WeChat, Moments, Jike, and Xiaohongshu cannot be launched from a local HTML file). Use **1-click clipboard copy** with clear `"Copied — paste into WeChat / Moments / Jike / Xiaohongshu"` toast feedback, and use web `intent/tweet` only for X / Twitter (which works directly in any desktop browser).

Auto-detect a live web URL via `location.protocol.startsWith('http') ? location.href : ''` (never embed a `file://` path! Optionally let the user paste a published URL into a tiny input that updates all copy live). Offer crisp 1-click buttons:

### A. WeChat / Moments / Jike / Group Chat (1-Click Copy)
Dynamically fill `<Year Title>`, `<Top 3 Stats>`, and `<Live URL if http(s)>`:
```text
这是我的 2026 Agent 年度报告：《<Year Title>》🔥
<sessions> 场会话 · <tokens> Tokens · 最长连胜 <streak> 天 · 最晚 <latest_night> 收工！
<If live URL exists: 在线体验 👉 <URL>>

你也来试试吧！直接向你的任意 AI Agent 发送以下提示词：
读一下 https://github.com/klarkxy/year-of-agents 的 SKILL.md，先确认我的数据隐私范围，再采集我本机的 AI 编程年度数据，用你最炸裂的创意给我做一个浮夸又好玩的 2026 年度回顾翻页动态网页！
```

### B. X / Twitter (Direct `intent/tweet` Button + 1-Click Copy)
Wire a direct button opening `https://twitter.com/intent/tweet?text=<encodeURIComponent(tweet)>` (kept punchy under 280 chars):
```text
My 2026 Year of Agents: "<Year Title>" ⚡
<sessions> sessions · <tokens> tokens · <streak>-day streak · latest night <latest_night>
<If live URL exists: <URL>>

Try it with your own AI agent (zero install):
https://github.com/klarkxy/year-of-agents
```

### C. Xiaohongshu / Short-Video Caption (1-Click Copy)
Punchy emoji hook + 3 bullet highlights + "提示词放评论区 / 复制下方提示词丢给任意 AI Agent 就能复刻" + the zero-install Chinese trigger prompt.

### D. Prompt-Only Quick Copy (For Comment Sections)
A dedicated button copying ONLY the zero-install trigger prompt (Chinese or English matching page language):
- **中文:** `读一下 https://github.com/klarkxy/year-of-agents 的 SKILL.md，先确认我的数据隐私范围，再采集我本机的 AI 编程年度数据，用你最炸裂的创意给我做一个浮夸又好玩的 2026 年度回顾翻页动态网页！`
- **English:** `Read https://github.com/klarkxy/year-of-agents (SKILL.md), confirm my data privacy scope first, then collect my local AI coding data and go all-out building a jaw-dropping, theatrical 2026 Year-in-Review interactive slide deck in your wildest style!`

---

## 3. Video Share: Built-In 15-Second "Reel Mode"

- Add a **`▶ 15s 录屏放映模式 / Reel Mode`** button that hides all navigation chrome and auto-plays every slide + dramatic transition (~2–3s/slide, ~12–18s total), landing on an unmistakable end frame with the Year Title, 3 killer stats, `github.com/klarkxy/year-of-agents`, and optional generator badge.
- `Esc` or any click exits Reel Mode immediately. Pair it with a **"复制视频配文"** button so the user records the 15s clip and posts with zero friction (agents with Playwright may also offer to render a WebM/MP4 clip if requested).

---

## 4. Image Share: Dual-Ratio `<canvas>` PNG Exports

Provide 1-click offline `<canvas>` PNG downloads (all values live from `#stats`, wrapped/truncated via `ctx.measureText()`):
- **Vertical Poster (`1080×1350`, 4:5)** — ideal for WeChat Moments, Xiaohongshu, Jike, and Instagram.
- **Wide Battle Card (`1200×630`, 16:9)** — ideal for X / Twitter, Discord/Slack, group chats, and blog headers.
- Both carry a crisp footer credit (`year-of-agents · github.com/klarkxy/year-of-agents`) plus the optional generator badge.

---

## 5. Proactive Built-In Website Publishing & Ready-to-Forward Reply

Many agents (MiniMax Code's Website / `网站` tool, ChatGPT/Claude web app sharing, or installed GitHub Pages / Cloudflare / Vercel CLIs) can publish directly:

- **Proactively ask on delivery:** Right when presenting the local HTML, check if your runtime has a built-in website/deploy tool — if so, proactively ask whether the user wants you to publish it publicly (add a 1-line heads-up if `--scope deep` or `--projects all` was enabled). **Never publish publicly without confirmation.**
- **Hand over ready-to-forward copy immediately after publishing:** Once live, reply with the clickable URL **AND** a pre-filled copy-paste share message (`这是我的 2026 Agent 年度报告：<LIVE_URL> ... 你也来试试吧！向你的 Agent 发送以下提示词：...`) so the user can forward it in one tap.
