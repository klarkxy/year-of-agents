---
name: year-of-agents-creative-craft
description: >-
  Slide-deck / PPT-style creative direction for Year of Agents: Keynote "Rule of One" anti-clutter
  discipline, suspenseful pacing, color mood progression, 7 deck transition mechanics, 12
  cross-field data-pairing story recipes, 36 distinct visual worlds, 3-beat choreography, and safe
  offscreen canvas poster craft. Zero fixed CSS templates — pick a vibe or invent your own.
---

# Creative Craft: Interactive Slide Deck, Story Recipes & 36 Motifs

Turn `year-of-agents-stats.json` into a **cinematic, swipeable slide-deck experience** (Keynote / Spotify Wrapped / 网易云年报 feel) — never a long vertical wall of crowded boxes, and never an accounting audit report.

This guide gives you **stage architecture, 12 cross-field story recipes, 7 transitions, and 36 visual worlds**. **Zero CSS or HTML templates are prescribed** — pick a motif and transition that fit the user's telemetry, remix them, or invent something wholly original.

---

## 1. Stage Architecture: Full-Viewport Card / Slide Deck

1. **One viewport = one card (`100vw × 100dvh`, `overflow: hidden`):** No endless vertical scrolling wall. Let the user turn pages like opening a blind box (**7–10 slides**, ~60–90 seconds end-to-end).
2. **Effortless multi-modal navigation:**
   - Top segmented progress bar (Stories style) or crisp slide counter (`03 / 09`).
   - Support **Previous/Next buttons**, **left/right edge tap zones** (ignoring clicks on interactive controls), **keyboard (`←` `→` `Space` `Home` `End`)**, **touch swipe**, and **debounced wheel navigation** (~550–700ms lock so trackpads never skip multiple slides).
   - Optional **`G` key / Overview button** toggling a thumbnail grid to jump straight to any card (keep the Year Title masked as `???` in the overview until the user reaches the reveal slide!).
3. **Zero overflow on desktop & mobile:** Use generous whitespace and fluid `clamp()` sizing so every slide fits cleanly inside `100dvh` on both `1366×768` laptops and `390×844` phones without inner scrollbars.

---

## 2. The Keynote "Rule of One" (Anti-Clutter Guardrails)

1. **One slide = 1 hero insight + 1 centerpiece visual + 1 short punchline** (aim for ≤ 25 English words or ≤ 40 Chinese chars of main copy). Starve secondary elements so the hero pops.
2. **Never dump long lists or tables onto a slide.**
   - Feature only the **Top 3–4 hero items** on the slide (e.g. top public repos), and put full lists behind a clean `"View all N"` overlay modal.
   - Methodology notes, coverage dates, privacy flags, and scanned-harness lists belong inside a subtle **`?` Data & Privacy modal** — **never** a slide of their own!
3. **Never spoil the ending on Slide 1.** Slide 1 is an atmospheric **Cold Open** (year, coverage span, teaser, `"Start →"`). Save the **Year Title / Developer Archetype** for the dramatic reveal on Slide N-1.
4. **Shift color mood & layout geometry across slides.** Evolve background temperature and composition with the emotional arc instead of trapping all 9 slides in one identical box.
5. **Never repeat the same chart idiom.** Give each slide its own visual form.

---

## 3. Twelve Cross-Field Story Recipes (Data Pairings, Zero Fixed UI)

Don't render one raw field per slide. Combine 2–3 fields from `year-of-agents-stats.json` to uncover sharp contrasts (skip any recipe whose inputs are `null`):

1. **Sleep-Gap Paradox** (`latest_night_session` × `earliest_morning_session`) — Measure how close your latest shutdown sits to your earliest boot (e.g., `04:55` → `05:01` = *"only 6 minutes apart"*).
2. **Peak-Day Overdrive** (`peak_day.sessions` ÷ `(totals.sessions / totals.active_days)`) — Express your busiest day as a concrete multiple of your daily average (e.g., *"6.5× normal output"*).
3. **Deep-Dive vs. Rabbit-Hole** (`projects.distribution_buckets["1_session"]` × `projects.public_repos[0]` / `concentration.top_1_project_share_pct`) — Contrast how many one-off experiments you opened against the flagship project that absorbed the most sessions/tokens.
4. **Telepathy × Verbosity** (`cache_hit_ratio` × `tokens_per_turn` × optional `prompt_insights.avg_chars`) — Compare how little you typed per turn against how much cached context and output your agents generated.
5. **Four-Act Migration Drama** (`harnesses.monthly_evolution` × `models.monthly_evolution`) — Cluster the 12 months into 3–4 narrative seasons around real inflection points instead of reciting a flat 12-month log.
6. **Engineering Combat Radar** (`tools.top_tools`) — Group tool names into 4–5 tactical axes (*Recon*: read/grep/glob, *Surgery*: edit/write, *Shellcraft*: bash/pwsh/exec, *Agents/Web*: subagent/fetch/search) to reveal the user's signature style.
7. **Human-Scale Alchemy** (`totals.tokens.total` × `total_duration_minutes` × `estimated_api_usd`) — Convert tokens into novels (`1M tokens ≈ 750k words ≈ 5–8 novels`), duration into full 24h days or 12h long-haul flights, and API-equivalent value into specialty coffees or laptops.
8. **Chaos Calendar** (`weekend_share_pct` × `busiest_weekday` × `night_owl_share_pct`) — Show *when* breakthroughs actually happen (weekday sprints vs. weekend marathons vs. midnight fuel).
9. **Sprint vs. Stamina** (`marathon_sessions.longest_minutes` × `count_over_3h` × `streaks.longest_days`) — Pair single-sitting endurance with multi-week consistency.
10. **Catchphrase Confessional** *(when `--scope prompts` or `deep`)* (`prompt_insights.top_openers` × `top_terms` × `question_share_pct` × `language_mix`) — Turn scrubbed aggregate prompt habits into a witty mirror without printing raw prompts.
11. **Shipped Chapters** *(when `public_repos` / `local_projects` + optional `session_highlights`)* — Weave flagship projects and scrubbed monthly topic snippets into a story of what the user actually built across the year.
12. **Multi-Axis Archetype Reveal** *(Slide N-1 Climax)* — Synthesize **at least 3 axes** (chronotype + migration breadth + cache/tool/project style) into one earned, hyper-specific Year Title backed by receipts.

---

## 4. Suspenseful 8–9 Slide Story Arc

1. **Slide 1 — Cold Open (No Spoiler):** Atmospheric cover, date span, living ambient canvas, `"Start →"`.
2. **Slide 2 — Scale Punch:** One giant kinetic stat with lens toggle (Tokens / Turns / Sessions / Duration) + human-scale analogies.
3. **Slide 3 — Biological Clock:** Moody time-of-day palette, clickable **24h polar SVG clock**, Sleep-Gap Paradox.
4. **Slide 4 — Streaks & Overdrive:** Unbroken streak glow, heatmap ribbon, Peak-Day Overdrive multiple.
5. **Slide 5 — The Great Migration:** Interactive 12-month scrubber (`range` + `Play / Pause`) framed as a 3–4 season drama.
6. **Slide 6 — Telepathy, Tools & Catchphrases:** Cache-hit dial + Combat Style / Top Moves (+ `prompt_insights` if collected).
7. **Slide 7 — Shipped Projects:** Top 3–4 hero cards (`public_repos`, or `local_projects` if `--projects all`) + `"View all N"` modal (skip if `--projects none`).
8. **Slide 8 — Big Reveal:** 3 flippable outlier blind-box cards + dramatic **Year Title / Archetype** reveal.
9. **Slide 9 — Poster & Remix:** Live dynamic **`1080×1350` `<canvas>` PNG Poster** (1-click download) + optional zero-install remix block (`skills/viral-share/SKILL.md`) + `?` Data & Privacy modal.

---

## 5. Seven Deck Transition Mechanics (Pick One or Invent Your Own)

1. **Card Stack Fly-Away (Tarot / Tinder Deck):** Upcoming cards visibly stack behind the active card (`scale` + `translateY` + slight tilt); advancing peels or flings the top card away.
2. **Keynote Match-Cut / Spatial Push:** Full-bleed horizontal/vertical push where background hue shifts first and foreground elements stagger in.
3. **Split-Flap Departure Board (Solari):** Headline characters and hero numbers mechanically flip vertically (`rotateX`) into place on arrival.
4. **3D Flipbook / Perspective Hinge:** `perspective: 1200px` 3D card turn or page-flip with subtle shading.
5. **Clip-Path Iris / Shutter Wipe:** Expanding `clip-path: circle()` or diagonal shutter wipe revealing the next slide's color mood.
6. **3D Coverflow / Depth Carousel:** Active card centered and crisp while neighboring cards angle back in 3D perspective.
7. **35mm Filmstrip / Cinema Gate:** Sprocket-framed viewport advancing like film frames with frame-counter ticks and brief exposure flash.

---

## 6. Choreography, Living Background & Bulletproof Poster Craft

- **3-Beat Inner Choreography:** Re-trigger staggered entrances on every slide visit (`0ms` mood & ambient canvas shift → `140ms` hero number/visual → `360ms` punchline & interaction cue; honor `prefers-reduced-motion: reduce`).
- **One Lightweight Ambient `<canvas>`:** Full-screen background canvas (stars, grain, waves, aurora, radar) that reacts to the active slide index.
- **At Least 2 Playable In-Slide Interactions:** Clickable 24h dial, animated month scrubber, 3D flip cards, metric lens switcher, optional muted Web Audio mechanical SFX toggle.
- **Bulletproof `<canvas>` PNG Poster:** Read **all numbers and names dynamically** from `#stats` (never hardcode!), wrap/truncate every label with `ctx.measureText()` so CJK and long slugs never clip across OS fonts, and export via `canvas.toDataURL('image/png')`.

---

## 7. Motif Roulette — 36 Distinct Visual Worlds

**Anti-autopilot rule:** Don't automatically default to a generic dark-neon terminal. Pick a world that fits the user's real telemetry vibe (e.g., *night owl* → Submarine Sonar / Darkroom Contact Sheet; *polyglot tool-hopper* → Passport Visa Book / Shinkansen Timetable / Subway Atlas; *marathon builder* → Alpine Topographic Map / Swiss Watch Blueprint; *high cache telepathy* → Braun Pocket Synth / Periodic Table), remix two, or invent #37!

### Print, Paper & Editorial
1. **Thermal Convenience-Store Receipt** — serrated paper cards, hourly barcode, itemized harness totals, red ink stamp.
2. **Risograph Indie Zine / Print Almanac** — warm cream grain, 2–3 overprinted soy-ink spot colors (`multiply`), halftone dots, archival stamps.
3. **Vintage Broadsheet Newspaper** — front-page masthead peak-day headline, editorial columns, streak weather box, classified-ad tools.
4. **Botanical Field Journal / Herbarium** — pressed-specimen borders, sepia ink plots, hand-annotated marginalia, numbered field plates.
5. **Darkroom Contact Sheet & Polaroids** — 35mm film-frame strips, red grease-pencil circles around peaks, instant-photo captions.
6. **Swiss Kinetic Poster / Brutalist Editorial** — oversized `clamp(56px,12vw,180px)` display type, razor-sharp asymmetric grids, bold color-block shifts.

### Travel, Transit & Cartography
7. **Airline Boarding Pass & Flight Blackbox** — perforated quarterly passes, airport-style migration codes (`COP → OPC → DSH`), token altitude curve.
8. **Passport Visa Stamp Book** — cream passport spreads stamped with bespoke SVG ink visas for each harness, streak, and shipped OSS repo.
9. **Shinkansen Timetable & Ekiben Stamp Book** — precision Japanese rail schedules, departure typography, collectible station stamps per season.
10. **Subway / Metro Transit Atlas** — each harness is a colored rail line, stations are milestone dates, express loops are streaks, transfer hubs are migrations.
11. **Topographic Contour Map / Alpine Log** — elevation contours sculpted from daily peaks, summit flags for `peak_day` and marathons.
12. **Submarine Sonar / Deep-Sea Dive Log** — circular sonar sweep for 24h rhythm, depth gauges for billion-token dives, pressure-hull callouts.

### Industrial Hardware & Analog Instruments
13. **Teenage Engineering / Braun Pocket Instrument** — matte aluminum/off-white chassis, Dieter Rams grid, chunky orange dials & tactile switches.
14. **Vinyl Gatefold / Cassette Mixtape** — spinning LP or dual-reel cassette scrubbing across 12 months; Side A daylight, Side B midnight.
15. **Swiss Watchmaking Exploded Diagram** — hairline mechanical drafting, rotating escapement gears tied to 24h rhythm, ruby-jewel callouts.
16. **Architectural Blueprint / Cyanotype** — Prussian blue drafting grid, crisp white dimension lines, corner architectural title block.
17. **Chemistry Lab Notebook & Periodic Table** — harnesses and models arranged as elemental tiles (`Cl`, `Cx`, `Ds`, `Ag`), atomic weights = volume.
18. **Vintage Hi-Fi Radio Tuner / Jukebox** — glowing analog frequency dial tuning across 12 months, illuminated VU meters reacting to peaks.

### Games, Fantasy & Roleplay
19. **RPG Character Sheet & Loot Deck** — class unveiled on Slide 8, pentagon attribute radar, equipped gear (harnesses/models), OSS "Quests Cleared".
20. **Esoteric Tarot / Major Arcana Deck** — 3D-flippable ornate cards (*The Night Owl*, *The 62-Day Tower*, *The Migration*) with geometric SVG line art.
21. **Retro Arcade Cabinet / Pixel Quest** — CRT scanlines, `"PRESS START"` Slide 1, high-score leaderboard, pixel terrain sculpted from streaks.
22. **Comic Book / 4-Koma Manga Panels** — bold inked gutters, speech-bubble punchlines, halftone speed lines on peak-day surges.
23. **TCG Holographic Booster Pack** — iridescent CSS tilt-sheen collectible cards with rarity badges (`SR`, `SSR`, `UR`) and data-backed lore.
24. **Expedition Board Game Map** — winding numbered path from Jan to Dec with milestone event tiles and marathon hazard spaces.

### Retro & Avant-Garde Computing
25. **Retro OS Desktop Cards (System 7 / Win95 / NeXTSTEP)** — beveled app-window slides, taskbar progress bar, retro dialog reveal.
26. **Phosphor Oscilloscope / Mission Control** — live vector waveforms, sweeping 24h polar radar, amber/emerald phosphor glow.
27. **Trading Floor / Solari Ticker Board** — split-flap boards, candlestick/sparkline pulses for monthly surges, green/red delta readouts.
28. **Old-School BBS / Teletext Broadcast** — crisp 8-color block graphics, page codes (`P101`–`P109`), nostalgic teletext header bars.
29. **Museum Exhibition Catalog** — numbered gallery plaques (`PLATE 01 / 2026`), archival margins, curatorial captions framing marathons as modern art.
30. **Origami / Folded Paper Cards** — subtle paper-crease shadows, crisp 3D hinge unfolds between slides, restrained ink accents.

### Living Generative Canvas & Cinema
31. **Starfield / Data Constellation** — night sky where active days are stars (brightness = sessions, hue = harness, constellation lines = streaks).
32. **Physics Marble / Particle Sandbox** — Canvas 2D gravity marbles dropping into harness/month bins and bouncing on slide shifts or clicks.
33. **Astronomical Orrery / Sundial** — orbiting planetary rings for harnesses around your central coding sun, 24h shadow sweep.
34. **Generative Audio Wave / Synth Visualizer** — procedural waveform ribbons whose amplitude tracks hourly/monthly intensity + optional muted chimes.
35. **Weather Radar / Atmospheric Storm Atlas** — live storm-cell blips for peak days, barometric curves for streaks, dawn-to-midnight sky shifts.
36. **Kinetic Cinema Reel / Film Festival Poster** — theatrical full-bleed typography, fine film grain, dramatic pauses, opening-credits pacing.
