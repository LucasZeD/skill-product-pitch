#!/usr/bin/env python3
"""Local, deterministic SRT/offset planner and optional ffprobe audit.
No third-party Python dependencies, network operations, or media mutation.
Milliseconds are integers. See templates/timeline.json and capture reference.
"""
import argparse
import copy
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SLUG = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}\Z")


def integer(x, label, minimum=0, maximum=24*60*60*1000):
    if type(x) is not int or not minimum <= x <= maximum:
        raise ValueError(f"{label}: expected integer {minimum}..{maximum}")
    return x


def nonempty(x, label):
    if not isinstance(x, str) or not x.strip():
        raise ValueError(f"{label}: missing text")
    return x.strip()


def clock(ms):
    seconds, millis = divmod(ms, 1000)
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02},{millis:03}"


def hold(ms):
    minutes, remainder = divmod(ms, 60000)
    seconds, millis = divmod(remainder, 1000)
    return f"[hold {minutes}:{seconds:02}.{millis:03}s]"


def speech_lines(text, width=56):
    # Preserve explicit line breaks; otherwise wrap at words, at most two lines.
    if "\n" in text:
        lines = text.splitlines()
    else:
        import textwrap
        lines = textwrap.wrap(text, width=width, break_long_words=False,
                              break_on_hyphens=False)
    if not 1 <= len(lines) <= 2 or any(not l.strip() for l in lines):
        raise ValueError("speech must fit at most two lines; split into separate cues")
    if any("[hold" in l.lower() for l in lines):
        raise ValueError("speech cannot contain a hold marker")
    return "\n".join(lines)


def plan(data):
    settings = data.get("settings", {})
    fade = integer(settings.get("fade_ms", 300), "fade_ms", 0, 1000)
    hold_max = integer(settings.get("hold_max_ms", 1000), "hold_max_ms", 1, 5000)
    min_total = integer(settings.get("min_total_ms", 0), "min_total_ms")
    max_total = integer(settings.get("max_total_ms", 24*60*60*1000), "max_total_ms", 1)
    if min_total > max_total:
        raise ValueError("min_total_ms exceeds max_total_ms")
    resolution = settings.get("resolution", [1280, 720])
    if not isinstance(resolution, list) or len(resolution) != 2:
        raise ValueError("resolution must be [width,height]")
    for val in resolution:
        integer(val, "resolution", 2, 8192)
    fps = integer(settings.get("fps", 30), "fps", 1, 120)
    blocks = data.get("blocks")
    if not isinstance(blocks, list) or not blocks:
        raise ValueError("blocks must be a nonempty ordered list")
    seen = set()
    result = []
    master = []
    warnings = []
    offset = 0
    for block in blocks:
        slug = block.get("slug")
        if not isinstance(slug, str) or not SLUG.fullmatch(slug) or slug in seen or slug == "pitch_completo":
            raise ValueError(f"invalid, reserved or duplicate block slug: {slug!r}")
        seen.add(slug)
        cues = block.get("cues")
        if not isinstance(cues, list) or not cues:
            raise ValueError(f"{slug}: no cues")
        cursor = 0
        local = []

        def add(duration, text, kind):
            nonlocal cursor
            local.append((cursor, cursor + duration, text, kind))
            cursor += duration

        if fade:
            add(fade, hold(fade), "fade_in")
        previous = None
        speech_count = 0
        for i, cue in enumerate(cues, 1):
            label = f"{slug} cue {i}"
            duration = integer(cue.get("duration_ms"), label, 1)
            kind = cue.get("type")
            if kind == "hold":
                nonempty(cue.get("reason"), label + " hold reason")
                if previous != "speech" or i == len(cues):
                    raise ValueError(label + ": hold only between spoken cues")
                if duration > hold_max or cue.get("actions") or cue.get("text"):
                    raise ValueError(label + ": hold too long or has speech/action")
                add(duration, hold(duration), "hold")
            elif kind == "speech":
                text = nonempty(cue.get("text"), label)
                nonempty(cue.get("visual"), label + " visual evidence")
                actions = cue.get("actions", [])
                if not isinstance(actions, list):
                    raise ValueError(label + ": actions must be a list")
                last_end = 0
                for a in actions:
                    nonempty(a.get("description"), label + " action")
                    start = integer(a.get("start_ms"), label + " start", 0, duration)
                    end = integer(a.get("end_ms"), label + " end", 1, duration)
                    if start < last_end or start >= end:
                        raise ValueError(label + ": overlapping/out-of-order action window")
                    last_end = end
                # A long cue ought to contain meaningful visual change. It
                # can be a static reading beat if intentionally justified.
                if duration > 6000 and (len(actions) < 2 and not cue.get("static_reason")):
                    warnings.append(label + ": long cue; add spaced visual proof or justify static reading")
                if len(text) / (duration/1000) > 22:
                    warnings.append(label + ": estimated speech may be too fast; rehearse")
                add(duration, speech_lines(text), "speech")
                speech_count += 1
            else:
                raise ValueError(label + ": type must be speech or hold (no idle)")
            previous = kind
        if not speech_count:
            raise ValueError(slug + ": missing speech")
        if fade:
            add(fade, hold(fade), "fade_out")
        master.extend((s + offset, e + offset, t, k) for s, e, t, k in local)
        result.append({"slug": slug, "duration_ms": cursor, "offset_ms": offset, "cues": local})
        offset += cursor
    if not min_total <= offset <= max_total:
        raise ValueError(f"total duration {offset}ms outside agreed {min_total}..{max_total}ms; edit story, do not add idle padding")
    return {"blocks": result, "master": master, "total_ms": offset, "warnings": warnings,
            "resolution": resolution, "fps": fps}


def srt(cues):
    return "\n\n".join(f"{i}\n{clock(start)} --> {clock(end)}\n{text}"
                       for i, (start, end, text, _kind) in enumerate(cues, 1)) + "\n"


def expected_files(result):
    files = {f"video_{b['slug']}.srt": srt(b["cues"]) for b in result["blocks"]}
    files["video_pitch_completo.srt"] = srt(result["master"])
    manifest = {"total_ms": result["total_ms"],
                "blocks": [{k: v for k, v in b.items() if k != "cues"} for b in result["blocks"]],
                "warnings": result["warnings"]}
    files["pitch_offsets.json"] = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    return files


def emit(result, out):
    # Refuse overwrite; use a new directory for revised timelines.
    out.mkdir(parents=True, exist_ok=True)
    files = expected_files(result)
    conflicts = [name for name in files if (out / name).exists()]
    if conflicts:
        raise ValueError("refusing to overwrite generated files: " + ", ".join(conflicts))
    for name, content in files.items():
        with (out / name).open("x", encoding="utf-8", newline="\n") as file:
            file.write(content)


def audit(result, out, media_dir=None):
    for name, expected in expected_files(result).items():
        path = out / name
        if path.read_text(encoding="utf-8").replace("\r\n", "\n") != expected:
            raise ValueError(f"{name}: SRT/offsets drift from planned timeline")
    if media_dir:
        for slug, duration in [(b["slug"], b["duration_ms"]) for b in result["blocks"]] + [
            ("pitch_completo", result["total_ms"])
        ]:
            path = media_dir / f"video_{slug}.mp4"
            if not path.is_file():
                raise ValueError(f"{path.name}: missing video")
            cmd = ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json",
                   str(path.resolve())]
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=30, check=True)
            probe = json.loads(p.stdout)
            streams = probe["streams"]
            videos = [v for v in streams if v.get("codec_type") == "video"]
            if len(videos) != 1 or any(v.get("codec_type") == "audio" for v in streams):
                raise ValueError(f"{path.name}: expected one video and zero audio streams")
            v = videos[0]
            if v.get("codec_name") != "h264" or v.get("pix_fmt") != "yuv420p":
                raise ValueError(f"{path.name}: expected H.264/yuv420p")
            if [v.get("width"), v.get("height")] != result["resolution"]:
                raise ValueError(f"{path.name}: unexpected resolution")
            try:
                n, d = map(float, v["avg_frame_rate"].split("/"))
                rate = n / d
                measured = float(probe["format"]["duration"]) * 1000
            except (KeyError, ValueError, ZeroDivisionError) as e:
                raise ValueError(f"{path.name}: missing measured duration or frame rate") from e
            if abs(rate - result["fps"]) > 0.1 or abs(measured - duration) > 100:
                raise ValueError(f"{path.name}: measured {measured:.1f}ms/{rate:.3f}fps, expected {duration}ms/{result['fps']}fps")


class SelfTest(unittest.TestCase):
    def fixture(self):
        return {"settings": {"fade_ms": 300, "hold_max_ms": 1000}, "blocks": [
            {"slug": "intro", "cues": [
                {"type": "speech", "text": "First sentence.", "duration_ms": 1800,
                 "visual": "Real screen", "actions": [{"start_ms": 100, "end_ms": 700, "description": "Show"}]},
                {"type": "hold", "duration_ms": 500, "reason": "chart"},
                {"type": "speech", "text": "Then the benefit.", "duration_ms": 2000, "visual": "Benefit"}]},
            {"slug": "final", "cues": [
                {"type": "speech", "text": "Next step.", "duration_ms": 1800, "visual": "CTA"}]}
        ]}

    def test_contiguous_exact_offsets(self):
        r = plan(self.fixture())
        self.assertEqual(r["blocks"][1]["offset_ms"], 4900)
        self.assertEqual(r["total_ms"], 7300)
        self.assertEqual(r["master"][0][:2], (0, 300))
        self.assertTrue(all(x[1] == y[0] for x, y in zip(r["master"], r["master"][1:])))
        self.assertEqual(r["master"][-1][1], r["total_ms"])
        self.assertEqual(sum(k.startswith("fade") for *_, k in r["master"]), 4)
        self.assertEqual(clock(3661234), "01:01:01,234")

    def test_rejects_bad_timing(self):
        for change in ("overrun", "hold", "duplicate", "gap", "too_short", "overlap"):
            d = self.fixture()
            c = d["blocks"][0]["cues"]
            if change == "overrun":
                c[0]["actions"][0]["end_ms"] = 1801
            elif change == "hold":
                c[1]["duration_ms"] = 1001
            elif change == "duplicate":
                d["blocks"][1]["slug"] = "intro"
            elif change == "gap":
                c[1]["type"] = "idle"
            elif change == "too_short":
                d["settings"]["min_total_ms"] = 7500
            else:
                c[0]["actions"].append({"start_ms": 300, "end_ms": 1000, "description": "Overlap"})
            with self.subTest(change=change), self.assertRaises(ValueError):
                plan(d)

    def test_files_and_audit(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            r = plan(self.fixture())
            emit(r, path)
            audit(r, path)
            with self.assertRaises(ValueError):
                emit(r, path)
            p = path / "video_intro.srt"
            p.write_text("drift", encoding="utf-8")
            with self.assertRaises(ValueError):
                audit(r, path)


def main():
    if sys.argv[1:] == ["--self-test"]:
        unittest.main(argv=[sys.argv[0]])
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("plan", "audit"))
    parser.add_argument("timeline", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--media-dir", type=Path, help="audit only: check MP4s with installed ffprobe")
    args = parser.parse_args()
    if args.command == "plan" and args.media_dir:
        parser.error("--media-dir is only for audit")
    try:
        result = plan(json.loads(args.timeline.read_text(encoding="utf-8-sig")))
        if args.command == "plan":
            emit(result, args.out)
        else:
            audit(result, args.out, args.media_dir)
        print(f"{args.command} OK: {len(result['blocks'])} blocks; {result['total_ms']/1000:.3f}s")
        for note in result["warnings"]:
            print(f"REVIEW: {note}")
    except (ValueError, TypeError, KeyError, AttributeError, OSError, subprocess.SubprocessError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
