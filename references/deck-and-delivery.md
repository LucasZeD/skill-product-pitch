# Editable deck and delivery

A pitch deck is a sales story, not a manual. Use the approved master order and actual screens from the same demo. Suggested 12–16 slides when appropriate: cover/promise, problem/opportunity, benefits by profile, feature proof (screens + clips), optional management/affected-profile views, and closing next step. A shorter brief takes precedence. Use consistent approved colors, logo, editable text and layout masters. No generated avatar or fictitious product screenshot. If showing AI-generated estimates or decisions, appropriate caveat must remain visible; never cover it with captions.

Prefer native editable charts only if underlying values have an approved source; otherwise use actual permitted screenshots with synthetic-data labels. Fonts must be embeddable/licensed or use a compatible substitute. Render gradients and SVG accents as compatible PNG only where necessary, keep headings/layout editable. At normal slide view, inspect all slides for clipping, contrast, readability, overcrowding, inconsistent alignment and spelling. Inspect representative frames and verify slide videos actually play or resolve accessible relative links. Avoid bloated deck: embed appropriate clips; otherwise link sibling video files and document relative layout. Full pitch is for download and review, not a duplicate of every embedded block. Use speaker notes/markdown aligned with the approved cue text. For silent delivery, label narration “deferred”; no recorded audio or service upload.

Sample project output (adapt paths to the actual repository):
```text
dist/presentation/v1/
  README.md                 # status/decisions/approval records/limits
  <slug>_presentation.pptx   # editable deck
  <slug>_presentation.md     # speaker notes by slide
  videos/video_<block>.mp4
  videos/video_pitch_completo.mp4
  legendas/video_<block>.srt
  legendas/video_pitch_completo.srt
  pitch_offsets.json
```

Use a separate local staging directory for raw recordings and generation scripts. Keep private auth state/temporary media outside tracked deliverables (or properly ignored); review exact intended files before commit, if requested. Do not upload or share assets with a service beyond scope. Before handoff, confirm files open, lengths and links, record approved sources/roles and limitations; provide only approved destination. Never mark a gated stage done merely because artifacts were drafted.
