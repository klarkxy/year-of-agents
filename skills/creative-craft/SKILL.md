---
name: year-of-agents-creative-craft
description: >-
  Showstopper inspiration for Year of Agents decks: stage principles, 14 cross-field roast/hype
  data pairings, 7 transitions, and 36 distinct visual worlds (with `creative_seed` as an
  anti-convergence default, or invent your own). No rigid layouts or CSS templates.
---

# Creative Craft: Make People Share It

Nobody screenshots a polite analytics page. People share the thing that makes them say **"wait — my AI built THIS?"**

Use this file as fuel, not a checklist. No CSS templates, no fixed slide count.

---

## 1. Four Stage Principles

1. **Paced storytelling, never an analytics dump:** full-viewport slide deck (`100vw × 100dvh`, `←`/`→`/`Space`/click/swipe/debounced wheel) is the default; if the chosen visual world clearly wants a native format (a long tearable receipt, an interactive retro OS desktop, a scrollable transit/board map, a tactile synth console), commit to that instead while keeping a tight narrative arc. Open with a **cold teaser (no numbers)** and build to the **Year Title** climax.
2. **Commit to one big idea:** one visual world (from §4 or invented to fit this user's data), executed all the way — bespoke typography, world-authentic color & texture, one or two tactile toys (foil tilt, physics drop, flip-card, rotary knob), and copy that mixes hype with affectionate roasts. One committed idea beats ten half-finished effects.
3. **One clear punchline per beat:** each card or section lands one unforgettable takeaway or number collision. Long lists and data/privacy footnotes go into a corner modal.
4. **Built to forward:** a finale trophy card that makes the user the hero — Year Title as the big reveal (`year_signature.axes` make a ready radar chart if you want one), 3–4 killer stats, a warm "make your own" invite — plus the Share Hub from `skills/viral-share/SKILL.md`. Build the root `SKILL.md` must-haves first; Reel Mode and extra posters come after.

---

## 2. Fourteen Cross-Field Roast & Hype Pairings (Pick Your Juiciest 4–6)

Colliding 2–3 real fields makes screenshot moments. Skip any pairing whose inputs are `null`, and obey `headline.caveats`:

1. **Shortest Night** (`temporal.activity.shortest_sleep`) — one real night, measured across all agents: *"At 03:00 every agent finally went quiet. By 04:25 they were back. Your agents rested 85 minutes."* Never stitch `latest_night_session` and `earliest_morning_session` into one night — they are usually different dates.
2. **Peak-Day Overdrive** (`peak_day.sessions` ÷ `(totals.sessions / totals.active_days)`) — *"Your wildest day ran at **6.5×** your normal speed."*
3. **Deep-Dive vs. Rabbit-Hole** (`distribution_buckets["1_session"]` × `public_repos[0]` / `top_1_project_share_pct`) — *"338 projects you met just once, yet 26% of the year went into ONE repo."*
4. **Telepathy × Verbosity** (`cache_hit_ratio` × `tokens_per_turn` × optional `prompt_insights.avg_chars`) — *"You barely typed; your agents read your mind 95.6% of the time."*
5. **The Conductor** (`peak_concurrent_agents.agents` × `parallelism_ratio` × `agent_hours` vs `wall_clock_hours`) — *"At 23:40 on Nov 25 you were running 9 agents at once. Your agents put in 3,059 hours; you were only on for 1,180."*
6. **Model Loyalty Test** (`models.family_breakdown` top share × `model_families_used` × `family_monthly_evolution`) — loyal monogamist or serial model-hopper? Dramatize the year's betrayals and comebacks.
7. **Four-Act Harness Soap Opera** (`harnesses.monthly_evolution`) — empire takeovers across seasons.
8. **Engineering Combat Style** (`tools.top_tools`) — group tools into *Recon*, *Surgery*, *Shellcraft*, *Orchestration* to diagnose their fighting class.
9. **Absurd Human-Scale Alchemy** (`tokens.total` × `wall_clock_hours` × `estimated_api_usd`) — billions of tokens as novels (use `tokens_fresh`; `1M tokens ≈ 5–8 novels`), hours as transpacific flights, money as coffees (**"at least"** when `is_lower_bound`).
10. **Chaos Calendar** (`weekend_share_pct` × `busiest_weekday` × `night_owl_share_pct` × `nights_active_at_4am`) — when the real madness happens.
11. **Sprint vs. Stamina** (`activity.longest_continuous.minutes` × `count_over_3h` × `streaks.longest_days`) — longest single sitting vs. longest unbroken streak. Use `longest_continuous`, not `marathon_sessions.longest_minutes` (that sums a session's active stretches across days).
12. **Catchphrase Confessional** *(`--scope prompts`/`deep`)* (`prompt_insights.top_openers` × `top_terms` × `question_share_pct` × `p95_chars`) — roast their habits without exposing raw prompts. `max_chars` is usually a pasted log (`max_chars_is_paste`); joke about the pasting, not about "writing a novel".
13. **Shipped Chapters** *(`public_repos`/`local_projects` + optional `session_highlights`)* — top projects and monthly themes as a "Season Finale" timeline.
14. **The Year Title** — invent it freely from whatever in the data hits hardest (length limits in root `SKILL.md`). No formula; surprise the user.

**Roast the habits, crown the person.** Affectionate jokes about 4 AM sessions are great; anything that ranks the user against other people ("top 3%", "weaker than most", "is your AI grinding harder?") is out. Small numbers get spun as charm ("quality over quantity", "a sniper, not a machine gun"), never as a low score.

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

## 4. Motif Roulette — 36 Distinct Visual Worlds

**Anti-convergence seed, not a cage.** Agents left alone keep drifting to the same dark-purple neon dashboard, and a feed full of identical decks kills the share. Never fall back to a generic dark-mode SaaS/analytics look. Resolve the visual world in this order:

1. **The user's own words** (vibe E, or a style in their message) always win — build that world even if it is not on this list.
2. **Data-inspired pick or original invention** — if this user's stats scream a specific world (from the 36 below, or an original 37th world you invent that fits their chosen vibe), go for it.
3. **Default seed fallback** — when nothing obvious jumps out from the data, let `creative_seed` roll for you:
   - **Vibe A / default (Showpiece):** world = `creative_seed.motif` (1–36); use `alt_motif` if it clashes with anything the user said.
   - **Vibe B (Refined cinematic):** shortlist 3, 6, 15, 16, 26, 29, 33, 36 (`list[(motif - 1) % len(list)]`), or another restrained/cinematic world that fits.
   - **Vibe C (Playful retro):** shortlist 1, 2, 13, 14, 21, 22, 24, 25, 28, or another retro/toy-like world.
   - **Vibe D (Cute & cozy):** shortlist 4, 5, 8, 9, 23, 30, 31, 32, or another warm/cozy world.

Treat `creative_seed.transition` (1–7) and `creative_seed.hue` (0–359) as starting suggestions — override them whenever the world's authentic palette (e.g., Prussian-blue cyanotype, newsprint, thermal receipt) or motion language calls for something else. Commit **100%** to the world's textures, motion, typography, and attitude (fusing two worlds is welcome):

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
23. **TCG Holographic Booster Pack** — rip-open booster animation + iridescent rainbow foil CSS tilt cards, one holo card per stat, each with its own foil stamp!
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
