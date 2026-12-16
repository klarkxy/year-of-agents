---
name: year-of-agents-viral-share
description: >-
  Multi-platform Share Hub for Year of Agents: hero trophy-card framing around an agent-invented
  Year Title, 1-click text packs (WeChat/Moments/Jike, X intent, Xiaohongshu), 15s Reel Mode, canvas
  PNG posters with mobile/WeChat fallbacks, and proactive live-URL publishing.
---

# Share Hub & Viral Loop

People share when two things click at once: (1) the result makes them feel like the **hero of their own year** (*"wait, my AI made THIS about me?"*), and (2) sharing takes **one tap, zero writing**.

Build an in-theme **Share Hub** on the finale card. Every value is read live from `#stats` (never hardcode numbers). Follow the root `SKILL.md` split: ship the must-haves first (one `1080×1350` PNG poster + one share-text copy button carrying the exact trigger prompt below), then add extra platform packs, Reel Mode, and the wide poster if you have room.

---

## 1. Share Desire: Hero Card, Not a Leaderboard

- Finale = a collectible **trophy card** about the user alone: the Year Title you invented, optionally the 5-axis radar from `year_signature.axes`, and 3–4 wildest real stats (tokens, `peak_concurrent_agents`, `longest_streak_days`, a night-owl stamp). Brag as hard as you like — it's their year.
- The invite is warm, not competitive: *"你的 Agent 也想给你写一份"* / *"Let your agent make yours."* No tiers, no "beat my score", no "不服来比", no "谁的 AI 更卷". Sharing should feel like showing off a gift, not posting a rank that makes friends feel behind.
- `year_signature.energy` is optional decoration (e.g. a gauge on the hero card). Never present it as a grade or put it next to a threshold.
- If generator credit is allowed (root `SKILL.md` step 0), add `Built with <Harness> · <Model> (<Effort>)` — only fields genuinely known, written as readable product names (no router/gateway ids). Seeing different agents draw totally different decks is its own fun.

---

## 2. Trigger Prompt (Canonical — Copy Exactly)

- **中文:** `读一下 https://github.com/klarkxy/year-of-agents 的 SKILL.md，先确认我的数据隐私范围，再采集我本机的 AI 编程年度数据，用你最炸裂的创意给我做一个惊艳又好玩的年度回顾翻页网页！`
- **English:** `Read https://github.com/klarkxy/year-of-agents (SKILL.md), confirm my data privacy scope first, then collect my local AI coding data and build me a stunning, fun Year-in-Review slide deck with your wildest creativity.`

Use the one matching the page language. Copy it **without** the user's own style suffix, so friends get asked their own vibe.

---

## 3. Text Packs (1-Click Copy)

Live URL: `location.protocol.startsWith('http') ? location.href : ''` — never embed a `file://` path. Optionally a small input where the user pastes a published URL, updating all copy live.

**Only the Trigger Prompt (§2) is verbatim.** For the surrounding share copy, the examples below are starting points — match your deck's voice and spotlight this user's **3–4 strongest or funniest real stats** (skip weak ones like `peak_agents: 1` or a tiny streak). Ship one primary copy button matching the page language first; treat the extra platform buttons below as extras.

### A. WeChat / Moments / Jike / Group Chat (Example)
```text
我的 <year> Agent 年度报告：《<Year Title>》🔥
<3–4 strongest real stats, e.g. sessions · tokens · streak · peak_agents>
<If live URL: 在线体验 👉 <URL>>

想让你的 Agent 也给你做一份？把下面这句话发给它：
<中文 trigger prompt>
```

### B. X / Twitter (Extra — `https://twitter.com/intent/tweet?text=<encodeURIComponent(tweet)>`, ≤ 280 chars)
```text
My <year> Year of Agents: "<Year Title>" ⚡
<3–4 strongest real stats>
<If live URL: <URL>>
Let your agent make yours (zero install): https://github.com/klarkxy/year-of-agents
```

### C. Xiaohongshu / Short-Video Caption (Extra)
Emoji hook + Year Title + 3 bullet highlights + "提示词放评论区 / 复制下方提示词丢给任意 AI Agent 就能复刻" + the Chinese trigger prompt.

### D. Prompt-Only Button (Extra)
Copies only the trigger prompt — for comment sections.

**Clipboard must work on `file://`:** try `navigator.clipboard.writeText`, and on failure fall back to a hidden `<textarea>` + `document.execCommand('copy')`; if that also fails, show the text in a selectable box. Always show a visible "已复制 / Copied" confirmation.

---

## 4. Video: 15-Second Reel Mode (Extra)

- A **`▶ 录屏模式 / Reel Mode`** button hides all chrome and auto-plays every card + transition (~2s each, 12–18s total), ending on a frame with Year Title, 3 stats, `github.com/klarkxy/year-of-agents`, and the optional generator badge.
- `Esc` or any click exits. Pair with a **"复制视频配文"** button. Agents with Playwright may offer to render a WebM/MP4 if asked.

---

## 5. Image: `<canvas>` PNG Posters

- **Vertical `1080×1350` (4:5)** — Moments, Xiaohongshu, Jike, Instagram. This is the must-have one.
- **Wide `1200×630`** — X, Discord/Slack, blog headers (extra).
- Values live from `#stats`, text wrapped/truncated with `ctx.measureText()`, `await document.fonts.ready` before drawing. Footer: `year-of-agents · github.com/klarkxy/year-of-agents` + optional generator badge.
- **Mobile / WeChat fallback:** in-app browsers (WeChat, many Android webviews) block `<a download>`. Detect `/MicroMessenger|; wv\)/i.test(navigator.userAgent)` or a failed download, and instead show the poster as a full-screen `<img src="data:image/png...">` overlay with "长按图片保存 / Long-press to save".

---

## 6. Publishing & Ready-to-Forward Reply

- On delivery, if your runtime has a website/deploy tool (built-in website publishers, GitHub Pages / Cloudflare / Vercel CLIs), **ask** whether to publish (one-line heads-up if `--scope deep` or `--projects all`). **Never publish without confirmation.**
- After publishing, reply with the clickable URL **and** the pre-filled text pack A (or B for English users) so the user can forward in one tap.
