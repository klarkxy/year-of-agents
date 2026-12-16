---
name: year-of-agents-creative-craft
description: >-
  Slide-deck / PPT-style creative direction for Year of Agents: Keynote "Rule of One" anti-clutter
  discipline, suspenseful pacing, color mood progression, 7 deck transition mechanics, 18 distinct
  visual worlds, 3-beat choreography, and safe offscreen canvas poster craft. Zero fixed CSS
  templates — pick a vibe or invent your own.
---

# Creative Craft: Interactive Slide Deck & Motif Roulette

Turn `year-of-agents-stats.json` into a **cinematic, swipeable slide-deck experience** (Keynote / Spotify Wrapped / 网易云年报 feel) — never a long vertical wall of crowded boxes, and never an accounting audit report.

This guide gives you **stage architecture, pacing discipline, transition ideas, and 18 visual worlds**. **Zero CSS or HTML templates are prescribed** — pick a motif and transition that fit the user's telemetry, remix them, or invent something wholly original.

---

## 1. Stage Architecture: Full-Viewport Card / Slide Deck

1. **One viewport = one card (`100vw × 100dvh`, `overflow: hidden`):** No endless vertical scrolling wall. Let the user turn pages like opening a blind box (**7–10 slides**, ~60–90 seconds end-to-end).
2. **Effortless multi-modal navigation:**
   - Top segmented progress bar (Instagram/Spotify Stories style) or crisp slide counter (`03 / 09`).
   - Support **Previous/Next buttons**, **left/right edge tap zones** (ignoring clicks on interactive controls!), **keyboard (`←` `→` `Space` `Home` `End`)**, **touch swipe**, and **debounced wheel navigation** (e.g. 550ms lock so trackpads never skip 4 slides at once).
   - Optional **`G` key / Overview button** toggling a thumbnail grid so the user can jump straight to any card.
3. **Zero overflow on desktop & mobile:** Design cards with generous whitespace and fluid `clamp()` sizing so every slide fits cleanly inside `100dvh` on both `1366×768` laptops and `390×844` phones without inner scrollbars.

---

## 2. The Keynote "Rule of One" (Anti-Clutter Guardrails)

1. **One slide = 1 hero stat/discovery + 1 centerpiece visual + 1 short punchline** (aim for ≤ 25 English words or ≤ 40 Chinese chars of main copy). Starve secondary elements so the hero pops.
2. **Never dump long lists or tables onto a slide.**
   - Have 27 public GitHub repos? Feature the **Top 3–5 hero repos** cleanly on the slide, and put a `"View all 27 repos"` button that opens a clean overlay modal.
   - Methodology notes, data gaps, and scanned-harness lists belong inside a subtle **`?` Data & Privacy modal** in the corner — **never** a slide of their own!
3. **Never spoil the ending on Slide 1.**
   - Slide 1 is an intriguing **Cold Open** (year, coverage span, subtle teaser, `"Begin / Press Space"` button). Keep the **Year Title / Developer Archetype** secret until the climactic reveal near the end!
4. **Shift color mood & layout geometry across slides (Color Mood Progression).**
   - Don't trap all 9 slides in the exact same box color and 2-column grid! Evolve the palette and composition with the emotional arc (e.g., quiet mysterious cover → bold high-contrast scale → intimate nocturnal midnight blue for `04:55 AM` → kinetic migration beat → celebratory finale).
5. **Never repeat the same chart idiom.** Give each slide its own visual form (radial 24h dial, animated stream/scrubber, constellation canvas, split-flap counter, flip cards, oversized kinetic type).

---

## 3. Suspenseful 8–9 Slide Story Arc

Adapt freely based on which fields are non-null in `year-of-agents-stats.json` (skip `null` beats honestly):

1. **Slide 1 — Cold Open (Hook, No Spoiler):** Bold atmospheric title (*"2026: Your Year of Agents"*), date span, ambient living background, and a single `"Start →"` trigger.
2. **Slide 2 — The Scale Punch:** ONE jaw-dropping number (`totals.tokens.total` or `totals.sessions` / `totals.turns`) rendered with kinetic count-up or split-flap animation + 1–2 vivid **human-scale analogies** (`1M tokens ≈ 750k words ≈ 5–8 novels`, duration in full 24h days or long-haul flights, `estimated_api_usd` in specialty coffees if non-null).
3. **Slide 3 — Biological Clock (Nocturnal Beat):** Shift to a moody time-of-day palette. Interactive **24-hour polar/radial SVG clock** (`temporal.hourly_24h`, click spokes to inspect hours) + `latest_night_hour` vs `earliest_morning_session` contrast.
4. **Slide 4 — Streaks & Unbroken Momentum:** Highlight `streaks.longest_days`, `active_days`, and `peak_day` with a tactile streak visual or glowing calendar ribbon.
5. **Slide 5 — The Great Migration (Plot Twist):** Interactive **12-month Time-Lapse Scrubber** (`<input type="range">` + `Play / Pause`) showing how `harnesses.monthly_evolution` and top models shifted across seasons — tell it as a 4-season drama, not a spreadsheet!
6. **Slide 6 — Cache Telepathy & Signature Moves:** Pair `cache_hit_ratio` ("your agents finished your sentences X% of the time") with the user's top 4–5 tool moves (`tools.top_tools`, names only) in a crisp visual composition.
7. **Slide 7 — Shipped in Public (Open-Source Spotlight):** Only if `projects.public_repos` is non-empty! Showcase the **Top 3–4 verified public GitHub repos** as hero artifact cards (clickable links, sessions/tokens/harnesses) + a `"Browse all N public repos"` modal button (private/local projects mentioned only as an anonymous count).
8. **Slide 8 — The Big Reveal (Developer Archetype & Wildest Outliers):** Build suspense (e.g. click-to-reveal or 3D flip cards for 3 wildest `fun_outliers`), then unveil a witty, hyper-specific **Year Title / Developer Archetype** synthesized from all the clues above!
9. **Slide 9 — Takeaway Poster & Zero-Install Remix:** Live preview + **1-click Download PNG (`1080×1350`)** drawn via offscreen `<canvas>`, paired with the sleek in-theme zero-install copy-prompt CTA from `skills/viral-share/SKILL.md` and a tiny `?` Data & Privacy modal button.

---

## 4. Seven Deck Transition Mechanics (Pick One or Invent Your Own)

1. **Card Stack Fly-Away (Tarot / Tinder Deck):** Inactive upcoming slides sit visibly stacked behind the active card (`scale` + `translateY` + subtle rotation); advancing peels or flings the top card away smoothly.
2. **Keynote Match-Cut / Spatial Push:** Full-bleed horizontal or vertical push where the background hue cross-fades first and foreground typography enters on staggered timing.
3. **Split-Flap Departure Board (Solari Board):** Inspired by vintage airport boards — headline characters and hero numbers mechanically flip vertically (`rotateX`) into place on slide arrival.
4. **3D Flipbook / Perspective Hinge:** `perspective: 1200px` 3D card turn or page-flip transition with realistic depth shading.
5. **Clip-Path Iris / Shutter Wipe:** Expanding `clip-path: circle()` or diagonal curtain wipe revealing the next slide's fresh color mood dramatically.
6. **3D Coverflow / Depth Carousel:** Active card stays centered and crisp while previous/next cards tilt in angled 3D perspective on the edges.
7. **35mm Filmstrip / Cinema Gate:** Sprocket-framed viewport advancing like film frames with a crisp frame-counter tick and brief exposure flash.

---

## 5. Choreography, Living Background & Poster Craft

- **3-Beat Inner Choreography:** Whenever a slide becomes active, re-trigger staggered entrances:
  - `0ms`: Background mood & ambient `<canvas>` palette/velocity shift.
  - `140ms`: Hero number count-up / centerpiece SVG or Canvas visual animates in.
  - `360ms`: Short punchline & interactive control hint land softly.
  (Respect `prefers-reduced-motion: reduce` by showing content immediately without motion.)
- **One Lightweight Ambient `<canvas>` Layer:** Render a subtle, full-viewport background canvas behind the deck (drifting constellation stars, fine film/paper grain, soft gradient aurora blobs, or slow oscilloscope waves) that shifts color and speed per slide — instant life with minimal CPU cost.
- **Tactile Play Beyond Switching Slides:** Include at least **2 playable in-slide interactions** (e.g., clickable 24h polar clock, animated month scrubber, 3D flip outlier cards, metric lens switcher, optional muted Web Audio mechanical click SFX toggle).
- **Bulletproof `<canvas>` PNG Poster:**
  - Read **every single number and repo name dynamically** from the embedded `#stats` JSON — never hardcode stale numbers in `drawPoster()`!
  - Measure text width with `ctx.measureText()` and truncate/wrap gracefully so CJK and long repo/model names never collide or clip across Windows/macOS/Linux system fonts.
  - Export cleanly via `canvas.toDataURL('image/png')` with zero external libraries.

---

## 6. Motif Roulette — 18 Distinct Visual Worlds

Pick **one** cohesive aesthetic world (or remix two / invent #19) to dress your slide deck — **no fixed CSS templates**:

### Tactile & Physical Artifacts
1. **Thermal Convenience-Store Receipt** — Serrated paper cards, monospace itemized layout, barcode drawn from hourly activity, red ink stamps.
2. **Airline Boarding Pass & Flight Blackbox** — Perforated boarding-pass cards, airport-style migration codes (`COP → OPC → DSH → AGY`), altitude token curve, night-flight radar.
3. **Teenage Engineering / Braun Pocket Instrument** — Matte aluminum/off-white chassis, Dieter Rams grid precision, chunky orange rotary dials & tactile switches (optional Web Audio clicks).
4. **Risograph Indie Zine / Print Almanac** — Warm cream grain, 2–3 overprinted soy-ink spot colors (`mix-blend-mode: multiply`), halftone dots, skewed editorial stamps.
5. **Vinyl Record / Cassette Mixtape** — Spinning vinyl or dual-reel cassette scrubbing through the 12 months; Side A = daylight, Side B = midnight marathons; liner-note tracklist.
6. **Vintage Broadsheet Newspaper ("The 2026 Chronicle")** — Front-page masthead headline on Slide 1, crisp column cards, streak weather box, classified-ad tool moves.

### Games, Fantasy & Roleplay
7. **RPG Character Sheet & Loot Deck** — Character class revealed on Slide 8, pentagon attribute radar, equipped weapons (harnesses/models), achievement badges, public OSS "Quests Cleared".
8. **Esoteric Tarot / Major Arcana Deck** — Flippable ornate tarot cards (*The Night Owl*, *The Great Migration*, *The 62-Day Tower*) with bespoke geometric SVG line art.
9. **Retro Arcade Cabinet / Pixel Quest** — CRT scanlines, `"PRESS START"` Slide 1, arcade high-score tables, pixel horizon sculpted from daily streaks.
10. **Subway / Metro Transit Atlas** — Each harness is a colored transit line, stations are milestone dates, express loops are streaks, transfer hubs are migrations.

### Retro & Avant-Garde Computing
11. **Retro OS Desktop Cards (System 7 / Win95 / NeXTSTEP)** — Crisp beveled app-window slides (`rhythm.exe`, `migration.log`, `oss_shipped/`), taskbar progress bar, retro dialog reveal.
12. **Phosphor Oscilloscope / Mission Control** — Live vector waveforms, sweeping 24h polar radar, amber/emerald phosphor glow, crisp flight-telemetry callouts.
13. **Swiss Kinetic Poster / Brutalist Editorial** — Oversized `clamp(56px, 12vw, 180px)` typography, stark asymmetric gridlines, bold high-contrast color blocking per slide.
14. **Museum Exhibition Catalog** — Numbered gallery plaques (`PLATE 01 / 2026`), generous archival margins, curatorial captions framing your coding marathons like modern art.

### Living Canvas & Cinema Worlds
15. **Starfield / Data Constellation** — Night sky where active days are stars (brightness = sessions, color = dominant harness, constellation lines = streaks), zooming between chapters.
16. **Physics Marble / Particle Sandbox** — Canvas 2D gravity marbles dropping into harness/month bins and bouncing on slide transitions or clicks.
17. **Topographic Elevation / Sky Atlas** — Contour mountain ranges sculpted from daily peaks, shifting sky palette from dawn to 04:55 AM.
18. **Kinetic Cinema Reel** — Bold full-bleed theatrical typography slides with film-grain canvas, dramatic pauses, and punchy one-liner reveals.
