---
name: product-pitch
description: Create or revise software presentations and fluid product demos in commercial, corporate or training mode, with audience-specific calls to action, storyboard, timed video/SRT, editable PPTX and optional local narration.
---

# Product pitch

Deliver a presentation matched to its audience and intended action, with real evidence, readable visuals and fluid pacing. The current user's scope and project feedback override generic defaults.

## Start: three required choices

Before the storyboard or recording, ask the user in a single concise briefing (use answers already explicitly supplied, not assumptions):

1. **Modality**: commercial (customer acquisition), corporate (internal decision, alignment or approval), or training (learn and perform a task).
2. **Call to action (CTA)**: what specifically should this audience do at the end? Offer suitable examples for the chosen modality and confirm the actual destination/action (e.g. try/download, approve a pilot, perform a practice task). Confirm audience and channel if missing. Never advertise an unavailable download, approval or training destination.
3. **Narration**: silent video + SRT, local narration, or external narration/avatar (e.g. HeyGen). For narrated options, confirm language, voice/tone and separate vs burned captions. Ask for approval of a short voice sample before the full dub; confirm rights/cost before external use. The user may choose to defer voice.

If the choice of modality, CTA or narration is unresolved, prepare reversible drafts and ask the outstanding question; do not silently default to a corporate close or generate narration. Record answered choices in [templates/briefing.yaml](templates/briefing.yaml). Read [references/modalities.md](references/modalities.md) for the selected modality and closing pattern. Set an appropriate duration; five minutes is only a fallback for a product pitch.

## Workflow

1. Work inside the requested repository. Locate requirements, architecture, decisions, actual build/demo environment, approved brand assets, prior presentation and feedback. Confirm implemented versus planned. Do not infer features from menu names.
2. Record brief and feedback using [templates/briefing.yaml](templates/briefing.yaml) and [templates/feedback.md](templates/feedback.md). Draft [templates/catalog.md](templates/catalog.md): audience, ability, benefit or learning outcome, evidence, agents/automation, order and budget. Read [references/briefing-and-story.md](references/briefing-and-story.md).
3. Write the storyboard, narration text/timings and explicit final CTA, even when delivery is silent. Use [templates/timeline.json](templates/timeline.json) and [references/capture-and-assembly.md](references/capture-and-assembly.md). The opening, proof and closing must match the selected modality. Get owner approval and relevant business/training-area approval where applicable **before recording**.
4. After script approval, capture or build actual local slide/demo visuals and assemble silent blocks. Present each block for owner approval before master assembly. Draft other slides while waiting; never claim unreceived approval.
5. Assemble the approved silent master MP4/SRT; review timing, privacy and proof with owner. After master approval, prepare the editable PPTX and notes using [references/deck-and-delivery.md](references/deck-and-delivery.md). Obtain approval for final handoff.
6. For approved local narration, read [references/local-narration.md](references/local-narration.md). Unless the user asks for another voice, use its **default voice profile** (VoxCPM2, PT-BR premium baritone, seed 42, −18 LUFS) and run its **mandatory pronunciation pass**: adjust the spoken text of brand names, foreign names, codes and numbers through `--spoken-overrides` before accepting the dub. Use the bundled `scripts/dublagem.py` to audition a voice, synthesize cue-by-cue, align actual words with local Whisper, and retime visuals/assemble without distorting speech. Preserve the silent master. For requested external narration, read [references/narration-later.md](references/narration-later.md) first; no upload, paid render, avatar or voice cloning without scope and authorization.

Keep stages resumable via [templates/status.md](templates/status.md). Record actual decisions/approvals by role, area and date, never invented ones. The user may narrow delivery to a draft, deck or existing stage.

## Production decisions

- Actual capabilities and supported claims only. Quantitative gains require approved evidence and denominator; label synthetic numbers and future features. Training must demonstrate the real successful and error/recovery path relevant to the objective.
- No login/password/recovery, sensitive records, credentials or production URLs in recorded or versioned output. Authenticate before recording with authorized synthetic demo; do not modify production data or use destructive interactions.
- Use approved brand materials, real screenshots for proof and clear AI disclosures. No fictitious UI, invented logo or avatar. In evaluated workflows, show support/human control, not surveillance or punishment.
- Every spoken idea has meaningful visual proof or change while it is spoken. Space visual actions across longer cues. Cut loading/dead time, preserve readability and natural speech. Training may pause deliberately for learning; mark any intentional hold.
- Default silent video: 16:9 H.264 MP4, 1280×720, 30 fps, yuv420p, faststart, external SRT; no audio or burned captions in silent master. Keep fades short. For narrated versions, calibrate caption position to UI/disclosures and keep separate SRT.
- Editable PPTX and notes where requested; link/embed appropriate clips and provide the master. Label silent/narrated versions accurately.
- Validate outputs: reopen deck; inspect actual frames/contact sheets, clip and SRT offsets, decoded speech and audio/video playback if applicable. Report real limitations and next approval. Do not publish beyond authorized destination.

## Deterministic timing helper

Run `python scripts/timing.py plan <timeline.json> --out <new-output-dir>` to generate SRT and exact block offsets. It flags invalid/overlapping timing, idle, overlong holds and actions outside speech windows; warns when long cues lack visual changes. Reconcile measured encoded duration before export. Run `python scripts/timing.py --self-test` to verify invariants. This helper does not capture footage or prove visual quality.
