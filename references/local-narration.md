# Local dubbing (VoxCPM2 + faster-whisper + FFmpeg)

This route reproduces the successful local commercial narration workflow, not a cloud subscription. Ask which delivery and voice the user wants; use synthetic reference audio or a reference whose rights/consent are confirmed. No model weights, old project-specific voice, third-party recordings, or private data are bundled. Do not apply creative EQ/denoise, pitch shifting or voice speed changes by default: prior tests favored the original clean voice. Audition rather than assuming one voice fits all modalities.

## 1. Environment and voice audition

A validated configuration was Windows, Python 3.11, RTX 5060 Ti 16 GB, torch/torchaudio 2.8.0 CUDA 12.8, voxcpm 2.0.3. Local model VoxCPM2, weights revision `7936080b41163874f38610f46f438e2c0757f9fd`, Apache-2.0 per model card; check current license/rights before distribution. Model: https://huggingface.co/openbmb/VoxCPM2 ; implementation: https://github.com/OpenBMB/VoxCPM. On different hardware validate CUDA and memory in a pilot rather than promising equivalent speed. Model downloads/installations require authorized network/storage; inference stays offline.

Example PowerShell, run in the project (use dedicated ignored venvs/cache, not repository source):
```powershell
py -3.11 -m venv .build/tts-env
$tts = ".build/tts-env/Scripts/python.exe"
& $tts -m pip install torch==2.8.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu128
& $tts -m pip install voxcpm==2.0.3 numpy soundfile
& $tts -c "from huggingface_hub import snapshot_download; snapshot_download('openbmb/VoxCPM2',revision='7936080b41163874f38610f46f438e2c0757f9fd',local_dir='.build/voxcpm2')"
py -3.11 -m venv .build/asr-env
$asr = ".build/asr-env/Scripts/python.exe"
& $asr -m pip install faster-whisper==1.2.1
& $asr -c "from huggingface_hub import snapshot_download; snapshot_download('Systran/faster-whisper-small',local_dir='.build/whisper-small')"
$script = ".agents/skills/product-pitch/scripts/dublagem.py"
```
Linux/macOS paths differ; validate supported model backend rather than claiming the CUDA route works everywhere. FFmpeg and ffprobe must be installed, FFmpeg built with libass for burned subtitles; specify environment variables FFMPEG/FFPROBE if not on PATH.

Create a short common audition text, relevant to the user's language and audience. Offer 2–3 tonal options, not model noise comparisons unless requested. A previously favored PT-BR commercial descriptor:
> A native Brazilian Portuguese male, 40s, resonant polished baritone, crisp natural diction, understated premium product narrator, confident but approachable, fluid pace, clear clean tone, not theatrical

Corporate can be calm, factual and decisive; training clear, friendly and patient, never robotic. Choose the actual gender, language and timbre with the user. Generate a sample:
```powershell
& $tts $script sample --model .build/voxcpm2 --out .build/audicao/premium.wav --text "Simplifique a rotina e acompanhe seus resultados no seu ritmo." --voice-description "Native Brazilian Portuguese, polished warm baritone, natural product narrator, fluid, clear and not theatrical"
```
Listen to the actual output with the user. Confirm the sample, exact spoken reference transcript, language and style. Use the approved reference waveform plus identical reference transcript for consistent timbre in both reference and prompt modes. Avoid cloning real people without explicit authorization. Store selected reference privately; only approved final generic synthetic assets may be packaged if explicitly requested.

## 2. Synthesize and align actual speech

Use the approved silent master MP4 plus its exact measured SRT. The bundled script skips planner [hold ...] markers, speaks only approved text, and rejects overlapping/nonpositive cues. If a pronunciation differs (e.g. expansion of an acronym) supply an approved JSON dictionary mapping source SRT cue number to spoken phrase via `--spoken-overrides`; don't silently edit displayed caption text. The final CTA must remain the user's approved CTA.

```powershell
& $tts $script synth --model .build/voxcpm2 --srt legendas/video_pitch_completo.srt --reference .build/audicao/premium.wav --reference-text "Simplifique a rotina e acompanhe seus resultados no seu ritmo." --language pt --out .build/dublagem
& $asr $script align --model .build/whisper-small --out .build/dublagem
```

Default reference + prompt, seed 42, CFG 2, 10 steps, max tokens 512, no denoiser, CUDA, original waveform; cut only genuinely silent edges with consonant margins, headroom only. Per-cue WAV (48k mono PCM16) and hash-linked cache are recorded. Use `--only N --force` to regenerate a specific cue; alignment is refreshed when its SHA changes. Mode `--reference-only` is an alternative only after audition. Keep weights and raw output ignored. Whisper small CPU/int8 with 4 threads, word timestamps, no prior-text conditioning, no network. Reject transcript similarity <0.82, then listen to any suspect pronunciation; a good ASR score is not naturalness or truth. Align captions to approved display text using real word anchors and interpolation, never replace approved wording with ASR hallucinations.

## 3. Re-time visuals; render and review

```powershell
& $tts $script render --source videos/video_pitch_completo.mp4 --out .build/dublagem --name video_pitch_narrado --no-render
# Review timing.json, subtitle reading speed, intended holds and video speed per cue.
& $tts $script render --source videos/video_pitch_completo.mp4 --out .build/dublagem --name video_pitch_narrado
# Add --burn-in only if the user wants open captions. Choose --caption-position bottom or upper,
# or customize placement after checking actual frames.
```

Match visual duration to natural take, not the other way around. Preserve original footage, fade/gap intent, add short natural breath space; do not stretch/compress voice or force words into shorter visual time. Limit gain compensation ±2 dB and headroom; no EQ, pitch, compressor, de-esser or denoise without an audition and approval. Re-render visual sections if speed is unreadable or excessive; the script refuses a large speed mismatch by default (review before adjusting `--min-speed`/`--max-speed`). SRT splits at natural word boundaries into max 2 lines, normally <=46 characters/line; timestamp from Whisper. It flags fast or low-coverage captions for review. Preserve silent master and source SRT. Output MP4 H.264/yuv420p, 30fps, AAC 48k, faststart; separate UTF-8 SRT always, burned captions only on request. Keep a timing report and approved voice/model reference (no secret data).

Review decoded audio and all block boundaries, pronunciation, loudness, unnatural artifacts, silence, black frames, caption sync and reading speed. Inspect every CTA/disclosure: captions cannot cover app UI or caveats. Verify fps, frame/sample duration, streams and exact SRT bounds with ffprobe; inspect sample real frames. Make a short pilot block for approval before full render. Copy only final MP4/SRT/timing + authorized reusable references to the project deliverables and keep raw audio/weights/cache out of Git. Deliver the narrated version separately from silent/editable deck. Never imply an avatar or all embedded PPTX videos are narrated unless separately rendered and verified.

Test helper invariants with `python scripts/dublagem.py --self-test`. This is a deterministic logic check, not a GPU/voice-quality test.
