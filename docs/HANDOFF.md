# Handoff: context that lived only in chat

Written 11 Dec 2026, before the old chat history was deleted. Read this with `CLAUDE.md` at the start of a new session.

## "Quais flores?" / "which flower now?" (fast path)
- Answer in the chat right away: `python run.py --farm-only --force --no-open` (or `--offline` if the farm was read minutes ago), read the flower plan from `results/results.json`, reply. No report republish, no commit, no PR. The user found the full flow too slow for this question.

## Daily run (only when the user asks for the report: "relatório", "roda aí", "sup")
1. `git switch main && git pull --ff-only`
2. `python run.py --prices --no-open` (2 official API calls: farm + market report). Add `--nft` only when the user asks about NFT values; `--info` only for the flower book / delivery catalog. To rebuild without calling the API (same day), use `--offline`.
3. Branch `data/YYYY-MM-DD-snapshot`, commit `Data: D Mon snapshot`, PR, `gh pr merge --merge --delete-branch`. The user allows commit, PR and merge in this personal repo. There is no `develop` branch: branches come from `main`.
4. Republish the report page (`report/index.html`) to the one "Barnyard Monte Carlo" artifact (see Report page). Phone and PC sessions update the same artifact. Keep it private: the user does not want it public.
5. Reply in Portuguese, short (caveman style). Daily summary: open weekly board items (crafting grid + FLOWER cost, crustaceans, flowers, exotic), the flower plan (seed + cross item + alternatives, times in Brasília), flower orders. Never show seed stock or seed cost. Skip the faction pet unless asked or near a feed week. Lead with flowers, then animals when something changed, then only the cheap open board items. Never mention API requests, PRs or merges: the user does not care.

## Report page
- Live artifact (current account): https://claude.ai/artifact/GhHVFyzGyJR2gWhVMmonYf, slug `7f18fdc6-3257-41e6-8dc2-c7a7877592f0`. Every session (phone or PC) republishes this slug: `get_artifact` for the live version, then `publish_files` with `slug` + `base_version`, `index.html` from `report/index.html`. Never create a new one, never share it publicly.
- The old link from the work account (CwuNpNH49q4gMtdesbSmMv) is dead: do not use it.

## Cloud sessions (phone)
- Use the cloud environment "MonteCarloAnalysisSunflowerLand": its network allows `api.sunflower-land.com`.
- The container has no `.env`. Copy it from the user's Google Drive (ask the user where) into the repo root, never print it. Or the user saves the key as a Network secret on that environment.
- `git push` needs the Claude GitHub App on this repo.

## Only on this computer (not in git)
- `.env` with `SFL_API_KEY` (gitignored). Never print, commit or paste it.
- A clone of the game code (sunflower-land repo) was in a temp scratchpad. Clone it again when game rules need checking: https://github.com/sunflower-land/sunflower-land (rules are in `src/features/game`).
- Claude memory notes in `~/.claude/projects/...MonteCarloAnalysisSunflowerLand/memory/`. Their content is copied below.

## User rules (from memory notes)
- Data: daily = farm + prices (2 official requests). Never refresh-everything runs; the user was rate-limited once by sfl-manager and was upset.
- Sources: game code first; sfl.world for crafting grids and flower recipes (WebFetch gets 403 there: open it in the browser). Epic flowers have fixed recipes. Never use other third-party sites or guess mechanics from UI text.
- Weekly reset: board, season week and chores turn Monday 00:00 UTC = Sunday 21:00 Brasília. Board items not delivered by then are lost; warn when a harvest lands after it.
- Faction pet: not in the daily reply.
- Never give investment advice; give game costs only.

## Game facts the user stated (server-side, not in the code)
- Their helmet doubles base marine-map odds; the full moon adds +100% more. White Shark map piece: 90% at full moon; Horse Mackerel: capped at 100%.
- 45 fishing casts a day.
- A future wearable, the Luminous Anglerfish topper, gives x1.5 fish XP.
- Miranda's Fruit Picker Apron (+0.1 on 4 fruits) is owned. Old Salty's Pirate Potion (500 friendship) is next.

## Plans in progress
- **Marine maps** (21 Dec, from farm activity "X Map Piece Found"; 9 pieces make the marvel):
  - Starlight Tuna and Twilight Anglerfish done (9/9).
  - Gilded Swordfish 5/9: Crab Stick (guaranteed White Shark, 90% at full moon) — 5 sticks ≈ 92%, 6 ≈ 98% for the 4 missing. User has 6.
  - Phantom Barracuda 4/9: Fish Flake on Squid, ~15% a cast at full moon (5% base × helmet × moon). Summer flake = 4 Anchovy + 2 Butterflyfish + 2 Sea Horse (1 h). Finishing needs ~31 flakes for 50%: progress only, one moon at a time.
  - Radiant Ray 0/9, Betta 1/9, Macropinna/Manatee 0/9: not realistic.
- **Faction pet:** fed for 7–13 Dec, so the x1.5 food XP week is 14–20 Dec (streak 8).
- **Chapter goals** (Cave Dwellers, ends 1 Feb 2027):
  - 9,000 Duende Caps: on pace for ~10,770, reached about 18 Jan.
  - 60,000 track points: ~460 short at this pace. 3 Obsidian bounties (~190 points each) close the gap.
  - Auction week 4 Jan 2027: no board caps and no weekly bonus; deliveries go on.
  - The report section "Chapter goals" tracks this.
- **Flower plan:** tier 2 is a delivery stock (2 each of Blue Cosmos, Purple Cosmos, Purple Daffodil, Red Balloon, Blue Balloon, Red Pansy, Yellow Pansy) so Raven, Guria, Miranda and goblin orders go out the day they open. If Raven asks for a hard seasonal flower, the user accepts losing that delivery day.
- **User choices:**
  - XP food: only Pizza Margherita and Creamy Truffle Risotto (best XP per FLOWER), other dishes only for tasks. No budget for a big feast; the 60k track points come first.
  - Board dolls: decides by FLOWER cost. Week 14–20 Dec: made the Sizzle Doll, skipped the Ember Doll (~16.5 FLOWER, too expensive).
  - Fine with the current Finley orders.
- **Mutant:** Beetle Sheep won 8 Dec. Tradeable from 1 Feb 2027, withdrawable from 1 Mar 2027; sheep produce x0.925 time. The model counts it once placed.
