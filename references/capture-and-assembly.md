# Silent capture, timeline and master assembly

## Plan for fluidity

Build one block per story beat, intro and ending included. In the timeline template, each speech cue has an explicit duration in integer milliseconds and a meaningful visual; list every click/scroll/highlight/reveal/subtitle-free graphic transition as an action **inside that cue**, relative to cue start. No independent idle step. The next cue starts exactly when the last ends; use a deliberate short hold only for a chart/number. Plan a natural spoken pace (~60 ms/character, minimum ~1.8 s as rough starting point, not measured voice). Never speed narration to fit. For longer speech cues, spread two or more meaningful visual changes across the cue where possible; avoid a freeze with all interactions at the beginning. Branded landscape stage framing a real local UI (allowlisted local assets/network disabled where appropriate) is useful for portrait apps. Clearly label simulators and mock responses: do not imply real inference, verified accuracy or commercial readiness. For slide-led scenes, reveal or pan only when it adds meaning; static reading beats are legitimate when the viewer has something necessary to read.

Define short fades to/from black at block edges (default 300 ms each) and keep speech outside fades. If blocks are pre-faded, concatenate without adding another transition; if using a single visual crossfade, account for overlap explicitly instead and adapt the helper. No frozen black frame or lingering idle. Rehearse and timestamp actual actions (start/end, clip in/out, cue start/end, loading removed, expected visual). If a click/wait runs longer than speech, capture separately, cut the wait, shorten or rewrite the visual sequence; don't hide unfinished/incorrect behavior. The plan isn't footage evidence.

## Capture setup

Use actual app local or permitted synthetic homologation environment; show implemented screens only. For web, a dedicated Playwright/Chromium demo context (Node or Python) with semantic selectors/visible labels, 1280×720 viewport, cursor/intentional tap highlights, recording and actual clip timestamps is typical. For native app, prefer test/emulator/screen capture or approved screenshot-based sequence. For static scenes/slides, render local HTML/SVG or slide PNG frames using approved typography/brand; keep visual proof distinguishable from mockups. Don't install unnecessary tooling or alter app product source without authorization.

Credentials may enter an ephemeral authorized session/environment only (e.g., PRES_URL, PRES_EMAIL, PRES_SENHA); never put values in CLI logs, scripts, SRT, YAML or commits. Authenticate **before** enabling recording. Verify the capture contains no access screens, account identifiers or notifications. No real users/data in demo. Capture actual graph/feature interactions with synthetic data, not fabricated app output.

For each block write footage and recorded timings; cut unnecessary loading before adding final boundary fades. Preserve originals. Render to a consistent silent H.264/yuv420p/30 fps/16:9 MP4, external SRT only. Typical FFmpeg filter sequence: scale/pad or crop intentionally, fps=30, format=yuv420p, cut/trim, apply fade=in/out on the final block timeline, encode H.264, `-an -movflags +faststart`. Explicitly inspect sample first/mid/last frames. Never use overlays which expose data or cover important disclaimers, and don't add burnt subtitles to silent footage.

## Helper and real measurements

Copy [timeline template](../templates/timeline.json) to local project output and complete actual blocks. Run:

```text
python scripts/timing.py plan path/to/timeline.json --out path/to/new-output
python scripts/timing.py audit path/to/timeline.json --out path/to/new-output
```

The bundled helper generates per-block SRTs, master SRT and offsets. It validates minute budget, speech windows, short holds, duplicate slugs and text length. Each generated fade is included exactly once; both fades of adjacent blocks are adjacent timed holds, not extra media. Per-block media duration must match its manifest duration; encode and measure via `ffprobe` and reconcile all offsets. Optional `audit --media-dir path/to/videos` compares actual durations/formats and no audio stream. No automatic media editing or external calls. The plan can be adjusted with measured timings and regenerated into a new output directory; never pretend a plan is a capture.

Master: order strictly from owner-approved map, normalize all streams, concatenate approved silent clips, preserve fades. The helper's master SRT shifts each cue by exact cumulative durations. Compare to actual media clip offsets (target ±100 ms; fix drift). Sample preview around every cut, chart and action; no silent narration gap except holds. Ensure natural cadence if later narrated.

## Review/gates

- Owner views each pair MP4 + SRT before assembling; log role/date/decision and requested changes in status.
- Validate with ffprobe: H.264, yuv420p, requested dimensions, constant target frame rate, **no audio stream**, expected duration. Validate positive cues, sequential numbers, no overlaps/gaps, holds match exact marker duration, max two lines per speech cue.
- Audit script/SRT/notes and frame samples for recognizable personal information (document, phone, name, email, account, URL), credentials, login/recovery, notifications. Use regex plus visual review; regex cannot guarantee absence of identifiers in pixels. Check screenshots against evidence/claims and no misleading metrics.
- If target is exceeded, return to storyboard/cuts: shorten dead time, group related scenes, or cut lower-value blocks while preserving benefits. Do not use artificial idle padding to hit minimum.
- Present measured duration and SRT offsets, master preview and any limitations; obtain owner approval before PPTX delivery.

## Reference render profile (owner-approved)

The ModelRadar pitch v3 (13 blocks, 6:50 silent, 6:19 narrated) is the reference quality. Reuse these settings unless the brief says otherwise:

- Timing plan: 65 ms per character of speech, minimum 1.8 s per cue, 300 ms fades at block edges, short holds only after a number or chart. Run `timing.py plan` and the audit with `--out <plan dir>`.
- Slides and data scenes: local HTML/CSS/JS rendered frame by frame with Playwright (Chromium, 1280×720), real screenshots framed with slow camera moves. Check that pans never show past image edges and that titles do not wrap.
- App captures: real local UI in the light theme (for Prefect, set `localStorage["color-scheme"] = '"light"'` with an init script; the `color_scheme` browser option alone is not enough). Back up and restore any data the demo run changes, and verify hashes.
- Encode: libx264, CRF 18, yuv420p (TV range), 30 fps, no audio, `+faststart`; one MP4 per block plus the concatenated master; external SRT with 2 lines max.
- Narration: see the default voice profile and pronunciation pass in [local-narration.md](local-narration.md).

