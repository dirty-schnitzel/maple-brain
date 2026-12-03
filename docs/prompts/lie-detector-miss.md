# Session prompt: the Lie Detector serve missed (branch `lie-record`)

Run as: Opus, medium. Work in the worktree `.claude\worktrees\lie-record` (branch `lie-record`; run Python as
`C:\Users\Yoav\dev\maple-work\.venv\Scripts\python.exe` from that folder).

## What is built (f907df9, tests green)
`serve` records every Lie Detector it sees: `runtime/record.py` `record_lie` (from the sighting until no look has
seen it for `Perception.lie_gone_s` = 5 s, cap 300 s; keys + mouse; siren from its LieWatch) into
`CORPUS\incoming\<date_time>_lie`, filed in the background by `tools/data/corpus.py lie-add` straight into `lie\` (no
stay under `maps\`). `runner._on_lie` is the one hand-over (idle, hunt, observe); `LieDetector.reset` after each.
No cost until one shows up. The branch also holds `[no-merge] brain:` commits (another session's temporary beginner
fixes): they are never merged - only the Lie Detector commits go to `dev`.

## The open problem
Hunt `runs\v2\20261129_122124_4` (A Split Road, no frames saved): a Lie Detector came at ~500 s (something static at
the bottom right, ~500-518 s, the scene's explained share 0.97 -> 0.76; then near the top centre ~520-531 s) and was
never detected - the best score of the whole hunt 0.50 (bar 0.75). It was failed; at 534 s the character was in the
Lie Detector room (the scene camera "lost" = another map). Unknown: a kind without a title template (the client's
`AntiMacro.img` has a curtain-theatre `lieDetector/back.png` and a "Enter the text" `Macro/step2` window with none),
or the hunt's GPU look failing where the CPU look would not.

## The user's rule for this (2026-11-29)
"don't add anything if you can't find the lie detector start live" - no template, fallback or safety net from tick
records. The user records the next one with `record` (CPU look, every frame on video).

## Steps
1. Ask the user whether a new Lie Detector recording exists (`corpus.py list`, `F:\dev\maple-corpus\lie\`, incoming).
   None -> stop; nothing to do.
2. With footage: find the frames it is on screen by eye; score them with the CPU (`LieDetector.score`) and the GPU
   (`GpuLieLook.look`) - the comparison script idea: every 60th frame, both scores and places.
3. Both low -> a new kind: cut its native title from the client (`tools/perc/ld/cut_native.py`, its grading: synthetic
   / real / false max over the native frames) and add it only if it clears the bar with a margin over the false max.
   CPU high, GPU low -> fix the GPU look, with a test on the frames.
4. Done = the recorded Lie Detector is caught by both looks, `pytest tests/test_record.py tests/test_runner.py
   tests/test_corpus.py tests/test_liedetector_gpu.py` green, committed on `lie-record`, the user asked to merge.

Leave alone: the `[no-merge]` commits, the `assets\scene` junction in the worktree (remove it before ever deleting
the worktree, never by a recursive delete).
