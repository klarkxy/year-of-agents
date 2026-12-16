---
name: year-of-agents-creative-craft
description: >-
  Maximalist showstopper inspiration for Year of Agents slide decks: loose stage principles, 12
  cross-field roast/hype data pairings, 7 bold deck transitions, and 36 wildly distinct visual
  worlds. Zero rigid layouts or CSS templates — crank the drama and invent your own spectacle.
---

# Creative Craft: Go Loud, Go Wild, Make People Share It

Nobody screenshots a polite, well-behaved analytics page. People share the thing that makes them blurt out **"WAIT — my AI built THIS?!"**

Use this file as **rocket fuel, NOT a rigid checklist**. Zero CSS templates, zero fixed slide counts, zero timid minimalism required. Push the spectacle, drama, humor, and tactile delight as far as your imagination goes.

---

## 1. Four Loose Showstopper Principles

1. **Card/slide-deck suspense, never an endless vertical wall:** Full-viewport page turning (`100vw × 100dvh`) with smooth navigation (`←`/`→`/`Space`/click/swipe/debounced wheel + optional `G` grid overview). Keep Card 1 a dramatic **Cold Open** — save the big **Year Title / Archetype** reveal for the climax!
2. **Crank the theatrical dial to 11:** Screen-breaking kinetic typography, shameless color shocks between cards, living Canvas/WebGL/3D/particle/holographic/glitch spectacle, interactive toys people want to screen-record (physics drops, 3D foil tilt, confetti bursts, rotary knobs, flip-card blind boxes, optional muted Web Audio synth hits), and copy that mixes **ego-boosting hype with affectionate roasts**.
3. **Drama over clutter:** Every card should hit like a punchline, not a spreadsheet. Put 20-row repo lists and data/privacy footnotes inside a corner overlay modal so the main stage stays huge and electric.
4. **Built to film, flex, and forward in 1 click:** Give the finale real **bragging-rights energy** (collectible battle-card / festival-poster feel, rarity or superlative badge, friendly "beat my score" challenge). Include a **`▶ Reel Mode`** toggle (12–18s clean auto-play for instant video recording), dynamic `<canvas>` PNG exports (4:5 vertical + 16:9 wide, `measureText`-safe, live from `#stats`), and the multi-platform 1-click Share Hub from `skills/viral-share/SKILL.md`.

---

## 2. Twelve Cross-Field Roast & Hype Pairings (Pick Your Juiciest 4–6)

Raw single numbers are fine; **colliding 2–3 fields** creates instant viral screenshots (skip any pairing whose inputs are `null`):

1. **Sleep-Gap Paradox** (`latest_night_session` × `earliest_morning_session`) — *"Closed at 04:55, booted at 05:01. That's not sleep, that's a 6-minute blink."*
2. **Peak-Day Overdrive** (`peak_day.sessions` ÷ `(totals.sessions / totals.active_days)`) — *"Your wildest day ran at **6.5×** normal human speed."*
3. **Deep-Dive vs. Rabbit-Hole** (`distribution_buckets["1_session"]` × `public_repos[0]` / `top_1_project_share_pct`) — *"Opened 338 one-night-stand projects, yet poured 26% of your entire year into ONE flagship repo."*
4. **Telepathy × Verbosity** (`cache_hit_ratio` × `tokens_per_turn` × optional `prompt_insights.avg_chars`) — *"You barely typed a sentence; your agents read your mind 95.6% of the time."*
5. **Four-Act Migration Soap Opera** (`harnesses.monthly_evolution` × `models.monthly_evolution`) — Dramatize the year's betrayals, rebounds, and empire takeovers across seasons.
6. **Engineering Combat Style** (`tools.top_tools`) — Group tools into *Recon*, *Surgery*, *Shellcraft*, and *Orchestration* to diagnose their fighting class.
7. **Absurd Human-Scale Alchemy** (`tokens.total` × `total_duration_minutes` × `estimated_api_usd`) — Translate billions of tokens into tens of thousands of novels (`1M tokens ≈ 5–8 novels`), duration into transpacific flights or non-stop movie marathons, and API-equivalent value into specialty coffees or MacBooks.
8. **Chaos Calendar** (`weekend_share_pct` × `busiest_weekday` × `night_owl_share_pct`) — Expose when the real madness happens.
9. **Sprint vs. Stamina** (`marathon_sessions.longest_minutes` × `count_over_3h` × `streaks.longest_days`) — Pit their single-sitting boss fight against their longest unbroken streak.
10. **Catchphrase Confessional** *(when `--scope prompts`/`deep`)* (`prompt_insights.top_openers` × `top_terms` × `question_share_pct`) — Roast their favorite opening words and habits without exposing raw prompts.
11. **Shipped Chapters** *(when `public_repos`/`local_projects` + optional `session_highlights`)* — Turn top shipped projects and scrubbed monthly themes into a blockbuster "Season Finale" timeline.
12. **Earned Climax Title** — Fuse at least 3 axes into an unforgettable, over-the-top **Year Title / Archetype** backed by real receipts.

---

## 3. Seven Wild Deck Transitions (Pick One, Combine, or Invent!)

1. **Card Stack Fly-Away** — Stacked depth cards visibly waiting underneath; advancing flings or peels the top card off screen with spring tilt.
2. **Keynote Match-Cut / Smash Push** — Background mood slams in first; oversized typography and visuals whip in on staggered beats.
3. **Split-Flap Departure Board (Solari)** — Characters and numbers mechanically clatter-flip (`rotateX`) into place like a grand station board.
4. **3D Flipbook / Hinge Turn** — Dramatic `perspective: 1200px` 3D page turn or cube rotation.
5. **Clip-Path Iris / Diagonal Shutter Wipe** — Expanding circle, starburst, or razor-sharp curtain slice revealing the next palette explosion.
6. **3D Coverflow / Holo Carousel** — Active card pops forward in sharp focus while adjacent cards angle back in deep 3D perspective.
7. **35mm Filmstrip / Projector Gate** — Sprocket-framed slide advance with frame-counter jump and brief exposure flash.

---

## 4. Motif Roulette — 36 Wildly Distinct Visual Worlds

Don't play it safe with generic dark SaaS UI. Grab a wild world below (or fuse two / invent #37!) and commit **100%** to its textures, motion, typography, and attitude:

### Print, Paper & Editorial
1. **Thermal Convenience-Store Receipt** — long serrated paper strip, hourly barcode, itemized totals, loud red ink stamp.
2. **Risograph Indie Zine / Print Almanac** — grainy cream paper, neon soy-ink overprints (`multiply`), chunky halftones, punk collage stamps.
3. **Vintage Broadsheet Newspaper** — tabloid front-page shock headline for `peak_day`, multi-column drama, streak weather box, classified-ad tools.
4. **Botanical Field Journal / Herbarium** — pressed-specimen plates, sepia ink charts, hand-annotated marginalia, gold-leaf specimen tags.
5. **Darkroom Contact Sheet & Polaroids** — 35mm film strips, grease-pencil red circles around peaks, scattered tiltable Polaroids.
6. **Swiss Kinetic Poster / Hyper-Brutalist Zine** — colossal screen-breaking type (`clamp(64px,14vw,200px)`), violent color-block shifts per card.

### Travel, Transit & Cartography
7. **Airline Boarding Pass & Flight Blackbox** — perforated boarding passes, airport-style migration codes (`COP → OPC → DSH`), token altitude climb.
8. **Passport Visa Stamp Book** — passport spreads slammed with oversized colorful SVG ink visas for every harness, streak, and OSS repo.
9. **Shinkansen Timetable & Ekiben Stamp Book** — electric Japanese rail boards, departure chimes, collectible station stamps per season.
10. **Subway / Metro Transit Atlas** — glowing neon rail lines per harness, milestone stations, express streak loops, chaotic transfer hubs.
11. **Topographic Contour Map / Alpine Expedition** — dramatic elevation ridges sculpted from daily peaks, glowing summit beacons.
12. **Submarine Sonar / Deep-Sea Abyss Log** — sweeping green sonar beam for 24h activity, abyssal depth gauge for billion-token dives.

### Industrial Hardware & Analog Instruments
13. **Teenage Engineering / Braun Pocket Synth** — matte aluminum chassis, tactile orange rotary knobs, clicky switches & optional Web Audio blips.
14. **Vinyl Gatefold / Cassette Mixtape** — spinning LP or dual-reel cassette scrubbing across 12 months; Side A daylight, Side B midnight.
15. **Swiss Watchmaking Exploded Tourbillon** — intricate rotating gears synced to 24h rhythm, sapphire-blue blueprint lines, ruby callouts.
16. **Architectural Blueprint / Cyanotype** — electric Prussian blue grid, stark white dimension lines, glowing technical stamps.
17. **Mad-Scientist Periodic Table & Lab Notebook** — harnesses/models as glowing chemical elements (`Cl`, `Cx`, `Ds`, `Ag`), explosive reaction cards.
18. **Vintage Hi-Fi Radio Tuner / Neon Jukebox** — glowing analog frequency dial tuning through 12 months, bouncing VU meters.

### Games, Fantasy & Roleplay
19. **RPG Boss-Raid Character Sheet** — dramatic class reveal, glowing stat pentagon, legendary loot gear (harnesses/models), OSS quests cleared.
20. **Esoteric Tarot / Major Arcana Deck** — gold-foil 3D-flippable tarot cards (*The 4:55 AM Hermit*, *The 62-Day Tower*) with ornate SVG art.
21. **Neon Arcade Cabinet / Pixel Boss Rush** — CRT scanlines, `"INSERT COIN"` Card 1, flashing high scores, pixel terrain from streaks.
22. **Comic Book / Shonen Manga Action Panels** — jagged action frames, screaming speed lines on peak days, punchy speech-bubble roasts.
23. **TCG Holographic Booster Pack** — rip-open booster animation + iridescent rainbow foil CSS tilt cards with `SR`/`SSR`/`UR` rarity stamps!
24. **Expedition Board Game / Snakes & Ladders** — vibrant winding Jan–Dec game board with dice-roll event tiles and marathon boss squares.

### Retro & Avant-Garde Computing
25. **Retro OS Desktop (Win95 / Classic Mac / NeXT)** — popping beveled windows, cheeky fake error dialogs (`Error 04:55: Sleep.exe not found`), taskbar clock.
26. **Phosphor Oscilloscope / Orbital Mission Control** — live Canvas waveforms, sweeping radar, launch-countdown drama.
27. **Wall Street Trading Floor / Solari Ticker** — frantic split-flap boards, soaring candlestick surges, neon green/red ticker tape.
28. **Retro BBS / Teletext Broadcast** — punchy 8-color block art, `P101`–`P109` broadcast headers, crunchy ASCII/ANSI flair.
29. **Avant-Garde Museum Exhibition** — spotlighted gallery plaques (`EXHIBIT 01 / 2026`), dramatic curatorial roast framing marathons as art.
30. **Origami / Pop-Up Paper Theater** — dramatic 3D folded-paper pop-up cards unfolding with crisp lighting shadows.

### Living Generative Canvas & Cinema
31. **Interactive Starfield / Supernova Constellation** — stars sized by sessions, glowing streak constellations, warp-speed jump on slide advance!
32. **Physics Marble / Pinball Dropper** — Canvas 2D gravity marbles/blocks smashing into bins with bouncy collisions and click-to-shake chaos!
33. **Astronomical Orrery / Solar System** — harnesses orbiting your coding sun at speeds driven by real session counts, 24h eclipse sweep.
34. **Generative Audio-Reactive Waveforms** — wild glowing ribbon waves pulsing to hourly/monthly intensity + optional Web Audio synth toggle.
35. **Storm Chaser / Weather Radar Atlas** — swirling hurricane radar over peak days, lightning-flash accents, dawn-to-midnight sky shifts.
36. **Blockbuster Movie Trailer / Film Festival Credits** — theatrical title cards, dramatic countdown beats, film-burn transitions, awards laurels!
