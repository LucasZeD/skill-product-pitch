---
name: product-pitch
description: Produce or revise a sales-oriented product pitch for a software system, with a fluid scripted demo or slide-led video, per-block silent MP4s, timed SRT, master preview, and editable PPTX. Use for a product pitch, not ordinary slide design or technical training.
---

# Product pitch

Deliver a short, evidence-led sales pitch: what each audience profile can do, visual proof, and its benefit. Default to a five-minute target only when the brief has no other limit; prefer clarity and pace over adding features. Follow the current user's scope and the project's feedback before generic defaults.

## Start and choose stage

1. Work inside the requested repository. Locate product requirements, architecture, decisions, actual build/demo environment, approved brand assets, prior pitch and feedback if any. Confirm what is implemented versus planned. Do not infer from menu names alone.
2. Record brief and area feedback using [templates/briefing.yaml](templates/briefing.yaml) and [templates/feedback.md](templates/feedback.md). Draft [templates/catalog.md](templates/catalog.md): audience roles, ability, benefit, proof, actual agents/automation, pitch order and a duration budget. Read [references/briefing-and-story.md](references/briefing-and-story.md).
3. Write a per-block storyboard and narration text/timings, even when delivery is silent. Use the [templates/timeline.json](templates/timeline.json) schema and read [references/capture-and-assembly.md](references/capture-and-assembly.md). Never substitute a feature-tour tutorial for a benefit-oriented pitch. Get owner and appropriate business-area approval of the actual script **before recording**.
4. After script approval, capture or build actual local slide/demo visuals and assemble silent blocks. Present each block for owner approval before master assembly. Drafting future slides is fine while waiting; don't claim approval or execute the gated step prematurely.
5. After approved blocks, assemble master MP4/SRT and review timing, privacy and visual proof with owner. After master approval, prepare editable PPTX and speaker notes; see [references/deck-and-delivery.md](references/deck-and-delivery.md). Obtain approval for final handoff.
6. **Narration service is a separate, optional stage. Default deferred.** No voice synthesis, avatar, uploading or HeyGen render until separately requested and authorized. If requested, read [references/narration-later.md](references/narration-later.md) and verify provider capabilities, rights and credit cost first.

Keep stages resumable via [templates/status.md](templates/status.md). Record decisions/approvals by role, area and date; don't invent approval or disclose names. If a required gate is missing, prepare reversible drafts for that stage, report exactly what needs approval, and stop the gated action. A user may narrow the deliverable to slides, draft script, or an existing stage.

## Non-negotiable production decisions

- Actual capabilities and supported claims only. Quantitative gains must have an approved evidence source and denominator; label synthetic numbers and future features clearly.
- No login/password/recovery, support setup, sensitive live records, personal names, credentials, or production URL in recorded output or versioned files. Authenticate before recording with authorized synthetic demo; stop if safe recording is impossible. Do not change production data or use destructive interactions.
- Use approved brand materials, real product screenshots for proof and clear AI disclosures where applicable. No invented logo, UI or avatar. If someone is evaluated by the product, sell support/devolutiva and human control, not surveillance or punishment.
- Every spoken idea has meaningful visual proof or change while it is spoken. Schedule spaced meaningful visual changes within longer cues rather than hold one frozen shot. Keep cues adjacent; use only a short deliberate hold after a chart/number. Remove loading and dead time before cutting substance. Preserve readable motion and don't accelerate speech to fit.
- Default video format: silent 16:9 H.264 MP4 at 1280×720, 30 fps, yuv420p, faststart; external SRT (never burned into silent master). Keep fades short, no double-counted transitions.
- Use editable PPTX and speaker notes where asked; embed or link silent per-block clips as appropriate, with a local download of the complete master. Do not imply narration exists when it doesn't.
- Validate actual generated artifacts, not just planned files. Reopen deck, inspect frames/contact sheets, check clips and SRT against real offsets, then provide clear paths, durations, limitations and next approval. Never upload/publish/share outside the requested destination without approval.

## Deterministic timing helper

Run `python scripts/timing.py plan <timeline.json> --out <new-output-dir>` using the bundled helper to generate SRTs and block offsets/budgets from explicit milliseconds. It flags invalid/overlapping timing, overlong holds, unplanned idle and actions outside speech windows; it warns when longer cues lack visual changes. Review the budget; use measured encoded block durations to adjust cues and regenerate before master export. Run `python scripts/timing.py --self-test` to verify helper invariants. It performs no network or media capture and does not prove visual quality, claims, rights or playback.
