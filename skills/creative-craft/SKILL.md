---
name: year-of-agents-creative-craft
description: >-
  Creative direction, anti-boring guardrails, 18 distinct visual motifs, human-scale storytelling
  alchemy, and zero-dependency interactive toy recipes for Year of Agents webpages. Provides
  creative fuel without locking HTML or CSS templates — pick one vibe or invent your own.
---

# Creative Craft & Motif Roulette

Your job is to turn `year-of-agents-stats.json` into a **memorable, tactile, shareable experience** — something the user grins at and sends to friends, **not** an accounting audit or dark-gray BI dashboard.

This guide gives you taste guardrails, 18 wildly different visual worlds, and interactive recipes. **No CSS or HTML templates are prescribed** — pick a motif that fits the user's real habits, remix two, or invent #19 from scratch.

---

## 1. Five Anti-Boring Guardrails

1. **Never end on a disclaimer.** Methodology notes, data gaps, and scanned-tool tables belong in a subtle collapsible footer drawer or `?` info modal — **never** a standalone chapter or finale.
2. **Never repeat the same chart idiom.** Don't stack six flat rectangular bar charts in a row. Give each beat its own visual form (radial dial, constellation, stream/ribbon, flip cards, physical artifact, canvas simulation, editorial pull-quote).
3. **Translate numbers into human scale.** Raw stats ("9.36B tokens", "92.3% cache hit", "04:55 AM") are only ingredients. Turn them into vivid metaphors and personal punchlines.
4. **Make it playable, not just scrollable.** Include at least **2 tactile interactions beyond hover tooltips** (time-lapse scrubber, 3D card flip, draggable windows, rotary dial, lens switcher, generative canvas toy, optional muted Web Audio clicks, `<canvas>` PNG poster download).
5. **Break the autopilot aesthetic.** Skip generic dark-gray SaaS cards and cliché purple-blue gradients. Commit 100% to one cohesive visual world with intentional typography, texture, and pacing.

---

## 2. Motif Roulette — 18 Distinct Visual Worlds

Pick **one** direction inspired by the user's actual telemetry (night owl? polyglot tool-hopper? marathon builder? open-source shipper?), combine two, or invent your own:

### Tactile & Physical Artifacts
1. **Thermal Convenience-Store Receipt** — Long serrated paper strip printing the year line-by-line with tear-off perforations, an hourly activity barcode, itemized harness/model totals, and an "EST. API SUBTOTAL" stamp.
2. **Airline Boarding Pass & Flight Blackbox** — Quarterly boarding passes, airport-style departure/arrival codes for harness migrations (`COP -> OPC -> DSH -> AGY`), altitude profile of monthly tokens, and a night-flight radar for 22:00–05:00 sessions.
3. **Teenage Engineering / Braun Pocket Instrument** — Matte aluminum/off-white chassis, Dieter Rams grid precision, chunky orange rotary knobs and clicky switches (with optional Web Audio synth clicks) that scrub months, isolate harnesses, and modulate live SVG/Canvas readouts.
4. **Risograph Indie Zine / Print Almanac** — Warm cream paper texture, SVG noise grain, 2–3 overprinted soy-ink spot colors (`mix-blend-mode: multiply`), halftone patterns, archival figure stamps, and slightly skewed editorial collages.
5. **Vinyl Record / Cassette Mixtape** — Spinning vinyl or dual-reel cassette whose rotation/tape progress scrubs across the 12 months; Side A = daytime rhythm, Side B = midnight marathons; liner notes = top models & public GitHub OSS releases.
6. **Vintage Broadsheet Newspaper ("The 2026 Chronicle")** — Front-page masthead headline about the user's wildest peak day, multi-column feature stories, a streak "weather forecast" box, and classified ads for top tool calls.

### Games, Fantasy & Roleplay
7. **RPG Character Sheet & Loot Inventory** — Custom character class derived from real stats (e.g. *Midnight Cache Archmage*), pentagon/radar attributes (Stamina, Night Vision, Toolcraft, Cache Telepathy, Polyglot), equipped gear (top harnesses & models), unlocked achievement badges, and public OSS "Quests Shipped".
8. **Esoteric Tarot / Major Arcana Deck** — 5–7 interactive 3D-flippable tarot cards (*The Night Owl*, *The Great Migration*, *The 62-Day Tower*, *The Nine-Billion Wheel*), each with bespoke symbolic SVG line art and a data-backed reading on the back.
9. **Retro Arcade Cabinet / Pixel Quest** — CRT scanlines, "PRESS START" boot beat, arcade high-score leaderboard of peak days and models, and a pixel/vector avatar traversing a 12-month terrain built from real daily activity.
10. **Subway / Metro Transit Atlas** — The entire year mapped as a colorful transit diagram where each line is a harness, stations are milestone dates, express loops are streaks, and transfer hubs mark tool migrations.

### Retro & Avant-Garde Computing
11. **Retro OS Desktop (Classic Mac / Win95 / NeXTSTEP)** — Draggable floating windows (`rhythm.exe`, `migration.log`, `oss_shipped/`, `poster.png`), clickable desktop icons, taskbar clock set to `latest_night_hour`, and playful retro alert dialogs for extreme outliers.
12. **Phosphor Oscilloscope / Mission Control Telemetry** — Live Canvas vector waveforms, sweeping 24-hour polar radar, crisp monospace readouts, amber or emerald phosphor glow, and mission-log callouts.
13. **Swiss Kinetic Poster / Brutalist Magazine** — Oversized display typography (`clamp(56px, 12vw, 180px)`), stark asymmetric gridlines, bold high-contrast color blocking, and scroll-linked kinetic headlines.
14. **Museum Exhibition Catalog** — Numbered gallery plaques (`ARTIFACT 01 / 2026`), clean archival margins, interactive catalog drawers, and witty curatorial wall text framing the user's longest coding marathon as modern art.

### Living Canvas & Story Formats
15. **Interactive Starfield / Data Constellation** — Night sky on `<canvas>` where every active day is a star (brightness = sessions, hue = dominant harness, constellation lines = streaks), with pan/hover inspection and a "Play Year" time-lapse button.
16. **Physics Marble / Particle Sandbox** — Native Canvas 2D gravity toy where colored marbles representing harnesses or monthly bursts cascade into bins and bounce when clicked or shaken.
17. **Topographic Elevation / Sky Atlas** — Contour lines and mountain ridges sculpted from daily peaks, paired with a 24-hour sky slider transitioning smoothly from dawn to midnight.
18. **Full-Viewport Story Deck / Cinema Reel** — Swipeable & keyboard-navigable (`←` / `→` / `Space`) full-screen chapters with top progress bars, tight punchlines, and a climactic finale card (especially crisp on mobile).

---

## 3. Narrative Arc & Human-Scale Alchemy

Structure the journey as a **5–6 beat story** (roughly 60–90 seconds to explore, with room to tinker):

1. **Cold Open (The Hook):** Open with ONE arresting visual + headline contrast (not a 12-box KPI grid).
2. **Biological Clock & Rituals:** Visualize `temporal.hourly_24h`, `daily_heatmap`, `streaks`, and `latest_night_hour` as a personality portrait (night owl vs. early bird, longest unbroken streak, wildest single day).
3. **The Great Migration (Plot Twist):** Turn `harnesses.monthly_evolution` and `models.breakdown` into drama — show how the user's stack evolved across seasons instead of just dumping a raw table.
4. **Scale & Human Analogies:** Anchor big numbers in tangible reality (always grounded in real `totals` values — skip any `null` metric honestly):
   - **Tokens:** ~750k words per 1M tokens ≈ 5–8 novels per 1M tokens (e.g. billions of tokens = tens of thousands of books).
   - **Cache Hit Ratio:** Frame high `cache_hit_ratio` as your agents' "telepathy / déjà vu score".
   - **Duration:** Convert `total_duration_minutes` into full 24h days, feature films, or long-haul flights.
   - **API-Equivalent Value:** If `estimated_api_usd` is non-null, frame it playfully (cups of specialty coffee, laptops, etc.) while quietly noting coverage in the info drawer.
5. **Shipped OSS & Signature Moves:** Spotlight verified `projects.public_repos` as real public work (with clickable links, stars, language, and session badges) alongside `tools.top_tools` as the user's "signature moves".
6. **The Climax (Archetype + Exportable Poster + Remix):**
   - Award a hyper-specific, witty **Year Title / Developer Archetype** strictly derived from their real patterns (e.g. *The 4:55 AM Polyglot Conductor*, *Cache-Powered Marathon Architect*).
   - Render a **1-click Download PNG Summary Poster** drawn on an offscreen `<canvas>` (high-DPI 1080×1350 or 1200×630, zero external servers) so users can share cleanly anywhere.
   - Pair the finale with the subtle zero-install remix block from `skills/viral-share/SKILL.md`.
   - Tuck exact coverage dates, missing-field notes, and scanned-harness counts into a small, clean **"Data & Privacy Notes"** collapsible drawer in the footer.

---

## 4. Zero-Dependency Interactive Mechanics (Pick 2–4)

All of these work in a single offline HTML file with pure HTML/CSS/SVG/Canvas:

- **24-Hour Polar / Radial SVG Clock:** 24 radial spokes/arcs around a dial; clicking or hovering any hour illuminates its session count and time-of-day vibe.
- **Interactive Month Time-Lapse Scrubber:** A `<input type="range" min="0" max="11">` + `Play / Pause` toggle that animates harness/model dominance month by month across the year.
- **3D Flip / Scratch-Off Reveal Cards:** CSS `transform-style: preserve-3d` cards users click to reveal their wildest outlier, longest marathon, or Year Archetype.
- **Lens / Mode Switcher:** Let users toggle metrics (e.g. *Sessions* vs. *Tokens*), or switch visual lenses (*Interactive Mode* vs. *Print / Poster Mode*).
- **Optional Muted Web Audio Micro-SFX:** A tiny `Sound: Off / On` toggle using native `AudioContext` oscillators for tactile clicks or chimes (never autoplay sound!).
- **Offscreen `<canvas>` High-DPI PNG Exporter:** Draw the poster onto a `2x` canvas with crisp typography and subtle graphic motifs, then trigger download via `canvas.toDataURL('image/png')`.
