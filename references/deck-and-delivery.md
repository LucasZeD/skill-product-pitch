# Editable deck and delivery

A presentation reflects the selected modality (see [modalities.md](modalities.md)). Use the approved master order and actual screens from the same demo. Commercial: concise value, proof, differentiator and explicit audience-facing CTA. Corporate: decision context, evidence, impact/risks and a specific request. Training: learning outcomes, prerequisites, task demonstration, error/recovery and practice. A shorter brief takes precedence. No universal closing slide or invented roadmap.

Use consistent approved colors, logo, editable text and layout masters. No generated avatar or fictitious screenshot. Keep required AI caveats visible. Prefer native editable charts only with approved underlying values; otherwise use permitted real screenshots labeled synthetic. Fonts must be licensed/embeddable or use compatible substitutes. Inspect all slides at normal view for clipping, contrast, readability, alignment and spelling. Verify slide videos play or resolve accessible relative links. Embed suitable clips or link sibling files; avoid duplicating the full master. Speaker notes align with approved cues and CTA. Clearly label narration as deferred, silent or narrated.

Example (adapt to the repository):
```text
dist/presentation/
  README.md
  <slug>_presentation.pptx
  <slug>_presentation.md
  videos/video_<block>.mp4
  videos/video_pitch_completo.mp4
  legendas/video_<block>.srt
  legendas/video_pitch_completo.srt
  pitch_offsets.json
```

If dubbed, preserve the silent version and add separately named narrated MP4, recalibrated SRT and timing/voice manifest. Use a local ignored staging folder for intermediate recordings, model weights and cache; do not track credentials or personal reference voices without authorization. Verify lengths and links; record sources, approvals and limitations. Provide only the authorized destination.
