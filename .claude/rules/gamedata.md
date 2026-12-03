---
paths:
  - "assets/**"
  - "maplebrain/gamedata.py"
  - "tools/cwdata/**"
  - "docs/game_rules.md"
  - "docs/meowdb.md"
---
# Game data and game rules: standing rules

- **The client's own files are the only game-data source** (since 2026-11-03). The old web API
  (maplestory.io) had bugs and is gone: never bring it back. What the files hold: `assets/README.md`.
- **The steps after a game patch:** `assets/README.md`. In short: the copy of the client's Data folder at
  `C:\Users\Yoav\dev\cw-data\Data` (never open the install itself) -> `$env:DOTNET_ReadyToRun=0; pwsh -NoProfile
  -File tools\cwdata\export.ps1` -> `python -m maplebrain assets build` -> `python -m maplebrain assets scene`
  (every map: `assets/scene` is not in git, a partial build goes unnoticed) -> read `changes.txt`, run pytest.
- **Export gotchas:** the key is `WzMapleVersion.BMS` (GMS / EMS report success and give garbled names); pwsh
  needs `DOTNET_ReadyToRun=0` or it crashes; call MapleLib from PowerShell, don't compile C# against it.
- **Game rules** (how we and the mobs move, hits, spawning, drops, EXP) are written up in `docs/game_rules.md`
  with their sources, in this order: **what we measured on our footage** (the user, 2026-11-24), then
  **meowdb.com's Classic World guides** (the user, 2026-11-25; what they say: `docs/meowdb.md`), then v83 code -
  HeavenClient for the client's side, Cosmic for the server's. A replaced rule stays written, marked as replaced.
  Where no source has a rule, the doc says NOT FOUND: don't fill the gap with a guess, and don't make "measure
  it from footage first" a precondition (the user, 2026-11-20). The v83 sources are AGPL-3.0 and meowdb is
  someone's site: rules in our own words, a constant or one line quoted at most.
- No further work on server data (respawn, aggro, drop lifetime, EXP) until a job needs it (the user, 2026-11-21).
- The character's own numbers (speed, jump, its skills' levels, its keys) are in no game file: they are in its
  profile (`profiles/<character>.toml`, `maplebrain/profile.py`). A skill's numbers per level are in the files
  (`assets/mcw/skills.json`); what is measured live (walk, climb, the swing, a potion) is in the facts registry
  (`maplebrain/track/facts.py`), the rule's number kept beside it.
