# assets

| Path | What |
|---|---|
| `self_tag.npy`, `self_tag_gray.npy` | our own name tag (JenkinsJob), cropped from live frames. Which picture perception looks for is the character's profile's `tag` (`profiles/<character>.toml`): JenkinsJob's points here, another character's lies beside its profile |
| `mcw/` | MapleStory **Classic World** game data: maps and mob sprites, built from the game's client files (below) |

## `mcw/`: Classic World maps and mobs - from the game's own client files

**Single source of game data: the Classic World client** (since 2026-11-03; before that a maplestory.io copy, which
had dropped every portal with a destination, resolved some frame links wrongly and had older HP for 4 mobs). The
bot only reads these files at run time; it never goes online. The data and pictures belong to Nexon: local use only.

```
mcw/manifest.json           source (client export), build time; per map / mob: name, counts
mcw/changes.txt             what the last build changed vs the one before (after a game patch: what to re-check)
mcw/maps/<id>/map.json      footholds (by id: x1,y1,x2,y2, prev/next, layerId, groupId, flags), ladderRopes
                            (x, y1, y2, isLadder), mobs (spawns: id, x, y = ground under it, walkAreaX1/X2 = rx0/rx1,
                            footholdId, hidden, mobTime), npcs, portals, miniMap (centerX/Y, width, height,
                            magnification, canvas = minimap.png as base64), vrBounds, info (the client's, as is)
mcw/maps/<id>/minimap.png   the minimap picture (301 of 336 maps have one)
mcw/mobs/<id>/mob.json      info (stats as the client names them: level, maxHP, speed %, pushed, fs, flags ...),
                            link (drawn with another mob's frames), framebooks (anim -> count), frames: per frame
                            origin (the mob's feet, in the PNG), lt/rb (body box) and head relative to the feet,
                            delay (ms), n (the client's frame number), same (a reused picture: stand_0 = move_0)
mcw/mobs/<id>/<anim>_<n>.png  one frame, RGBA, facing LEFT (flip for right): the client's canvas as is, n = 0..count-1
mcw/items/items.npz         what a DROP shows (PLAN-loot.md): every distinct item picture = info/iconRaw of every
                            Etc / Use / Setup item and equip + the 4 meso sizes x 4 frames (Special/0900.img
                            09000000-3), BGRA packed: pix, start, hw, org, item (class id), f (meso frame), delay,
                            n_feat / kept (the vote's features / usable ones), weak, cash (every id showing it is a
                            cash-shop item: never drops, not searched). Read with gamedata.load_items()
mcw/slots/pack.npz, .json   the hotkey reader's pictures (maplebrain/perception/slots.py, PLAN-tracker step 7): the
                            quickslot bar's two panels, its 71 key labels ("0" and "O" share one), the amount digits,
                            every item's info/icon (WITH its shadow), every skill's icon / disabled / mouse-over and
                            the key-binding actions ("JUMP" ...) as a cell shows them: 5,059 distinct pictures; the
                            json: per picture its ids, names, the item's spec (hp, mp ...). From the export's Slots\
                            (tools/cwdata/export_slots.ps1, called by export.ps1)
mcw/skills.json             every skill of the exported job files (Skill/000, 100, 130, 300, 400, 410; 200.img holds
                            no skills): id, job, name, desc, master (its top level), passive, type, weapon, action,
                            req, common, and per level its numbers as the client names them (mpCon, hpCon, damage,
                            mobCount, range, lt / rb, time, cooltime, x, y, indieSpeed, indieJump ...) + `h`, the
                            client's own line for that level. Read with gamedata.load_skills(); the character's
                            profile names a skill and its level, the numbers come from here (PLAN-tracker step 6)
mcw/items/items.json        id -> name, kind, w, h, o (file origin), g (its picture), same (+ same_f): the picture
                            class's id = the meso's if a meso frame shows it, else the lowest id; weak; link (the item
                            whose picture a UOL borrows: 257 scroll-family items); mesos: frames [{g, w, h, o, delay}]
```
Items (2026-11-17 build): 5,016 ids (4,755 with their own picture + 257 by a link + 4 meso sizes), 5,028 pictures ->
4,601 distinct; 24 `weak` (< 16 usable 2x2 features: see-through glasses / wings / "Transparent ..." items, Piece of
Ice, 3 with no opaque pixel at all) - the finder cannot vote for those; 2,750 cash-shop equips (info/cash) = 2,675
cash-only pictures, not searched -> 1,920 pictures searched. Skipped by the export: 1 nameless cash weapon
(01702302) whose iconRaw links to a canvas the client lacks; 0900.img's 09000004-7 (not the 4 meso sizes).

Ids are the client's without the zero padding: map `000000042` -> 42, mob `0000002` -> 2 (Snail 2, Blue Snail 3,
Red Snail 5; maps 40/41/42 = Snail Hunting Ground I/II/III). Names come from the client's `String` data.

**Measured (2026-11-01):** sprites appear 1:1 in our normalized 1366x768 frames (best fit on live snails: height
x1.00, width x0.98, 1 px). The live Snail matches `hit1_0.png` exactly.

## How it's made

1. **Copy** the game's `Data` folder (`C:\Nexon\Library\maplestorycw\appdata\Data`) to `C:\Users\Yoav\dev\cw-data\Data`.
   Never open the install itself (integrity check).
2. **Export** with HaRepacker's MapleLib (`C:\Users\Yoav\dev\harepacker-11.1.0\lib`, see `tools/cwdata/`), ~10 s:
   ```powershell
   $env:DOTNET_ReadyToRun=0; pwsh -NoProfile -File tools\cwdata\export.ps1
   ```
   -> `C:\Users\Yoav\dev\cw-data\export`: every map and mob as XML, every minimap and mob frame as PNG (links
   resolved). Key `WzMapleVersion.BMS`; mobs are in the encrypted pack `Packs\Mob_00000.ms`.
3. **Build** (~7 s): `.venv\Scripts\python -m maplebrain assets build` -> `assets/mcw`, rebuilt from
   scratch next to the old one and swapped in; prints and writes `changes.txt`.
4. **The scene models** (~5 min, EVERY map - no map list): `.venv\Scripts\python -m maplebrain assets scene` ->
   `assets/scene` (not in git, so nothing shows when it is stale: until 2026-11-21 only the 5 maps of the replay
   gate's clips had been rebuilt since 2026-11-16, every other map lacked the fit's front planes and the
   2026-11-18 patch's 28 maps had none).
5. `.venv\Scripts\python -m pytest`, then commit `assets/mcw` (it's in git: the diff shows the patch).

## After a game patch

Reading the client doesn't make a patch free: the data is only as new as the last export, and a patch can change
what the bot was tuned on. Do steps 1-4, then **read `changes.txt`** (and `git diff --stat assets/mcw`):
- **maps added / changed**: footholds or ropes moved -> navmap / jump tests (`test_navmap`, `test_jump`) may need new
  numbers; a changed minimap picture -> map recognition (`test_identify`) and the minimap locator.
- **mobs changed**: new frames -> sprite detection (hues, scores; `test_sprites` on recorded frames); stats (speed,
  maxHP, pushed) -> anything tuned on them.
- If the export itself fails: HaRepacker may need an update for a new client format/version (report the error).
- Then a short live run on the farming map before longer sessions.

Drops (loot): found by their exact client picture (`mcw/items`, PLAN-loot.md); nothing on the live path reads them yet.
