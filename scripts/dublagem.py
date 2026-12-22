"""Reusable local dubbing. Only sample/synth need VoxCPM; align needs Whisper.
Final render uses numpy, stdlib WAV and FFmpeg. No inference network calls."""
import argparse
import difflib
import hashlib
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import textwrap
import unicodedata
import unittest
import wave
from functools import lru_cache
from pathlib import Path

SR, FPS = 48000, 30
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")


def sha(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def save_json(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sec(t):
    m = re.fullmatch(r"(\d{2,}):(\d{2}):(\d{2})[,.](\d{3})", t.strip())
    if not m:
        raise ValueError(f"Invalid SRT timestamp: {t}")
    h, mi, s, ms = map(int, m.groups())
    if mi >= 60 or s >= 60:
        raise ValueError(f"Invalid SRT timestamp: {t}")
    return h*3600 + mi*60 + s + ms/1000


def parse_srt(source, overrides=None):
    overrides = overrides or {}
    cues, last, seen = [], 0.0, set()
    for block in re.split(r"\n\s*\n", source.strip().replace("\r\n", "\n")):
        lines = block.splitlines()
        i = int(lines[0].strip())
        a, b = [sec(t) for t in lines[1].split("-->")]
        text = " ".join(s.strip() for s in lines[2:]).strip()
        if i in seen or b <= a or a < last or not text:
            raise ValueError(f"Invalid/overlapping cue {i}")
        seen.add(i)
        last = b
        if re.fullmatch(r"\[hold[^\]]*\]", text, flags=re.I):
            if str(i) in overrides:
                raise ValueError("A hold cannot be spoken")
            continue
        spoken = overrides.get(str(i), text)
        if not isinstance(spoken, str) or not spoken.strip():
            raise ValueError(f"Empty spoken override for {i}")
        cues.append(dict(index=i, source_start=a, source_end=b, text=text, spoken=spoken))
    if not cues or set(overrides) - {str(c["index"]) for c in cues}:
        raise ValueError("No speech or unknown override cue")
    return cues


def stamp(t):
    h, n = divmod(round(t*1000), 3600000)
    m, n = divmod(n, 60000)
    s, ms = divmod(n, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def norm(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s.lower())
                   if c.isalnum() and not unicodedata.combining(c))


def chunks(text, width=46):
    words = text.split()
    if not words or any(len(w) > width for w in words):
        raise ValueError("Caption word exceeds line width; review layout/text")
    @lru_cache(None)
    def best(i):
        if i == len(words):
            return (0, [])
        choices = []
        for j in range(i+1, len(words)+1):
            t = " ".join(words[i:j])
            lines = textwrap.wrap(t, width=width, break_long_words=False, break_on_hyphens=False)
            if len(lines) > 2:
                break
            tail, groups = best(j)
            cost = .65 + ((len(t)-68)/36)**2 + (3 if len(t)<25 and len(words)>5 else 0)
            if words[j-1].endswith((".", "!", "?", ";", ":")):
                cost -= .3
            choices.append((cost+tail, [(i, j, "\n".join(lines))]+groups))
        return min(choices, key=lambda x:x[0])
    return words, best(0)[1]


def word_times(expected, alignment, duration):
    import numpy as np
    asr = [w for w in alignment["words"] if norm(w["text"])]
    keys, actual = [norm(w) for w in expected], [norm(w["text"]) for w in asr]
    matching = difflib.SequenceMatcher(None, keys, actual, autojunk=False).get_matching_blocks()
    anchors = {0: 0.0, len(keys): duration}
    for a,b,n in matching:
        for k in range(n):
            anchors[a+k] = min(duration, max(0, float(asr[b+k]["start"])))
    if asr:
        anchors[len(keys)] = min(duration, max(float(asr[-1]["end"])+.08, anchors.get(len(keys)-1,0)+.1))
    xs=sorted(anchors)
    values=np.maximum.accumulate([anchors[x] for x in xs])
    return np.interp(np.arange(len(keys)+1), xs, values), sum(n for _,_,n in matching)/max(1,len(keys))


def model_load(path):
    import torch
    from voxcpm import VoxCPM
    if not torch.cuda.is_available():
        raise RuntimeError("Validated workflow requires CUDA; audition another backend explicitly")
    path=Path(path).resolve()
    if not (path/"model.safetensors").is_file():
        raise ValueError("Use downloaded local model directory")
    return VoxCPM.from_pretrained(str(path), load_denoiser=False, optimize=False,
                                  device="cuda:0", local_files_only=True)


def generate(model, kwargs, trim_edges=True):
    import numpy as np
    import torch
    random.seed(42); np.random.seed(42); torch.manual_seed(42); torch.cuda.manual_seed_all(42)
    torch.cuda.reset_peak_memory_stats()
    with torch.inference_mode():
        w = model.generate(cfg_value=2.0, inference_timesteps=10, max_len=512, **kwargs)
    torch.cuda.synchronize()
    sr=model.tts_model.sample_rate
    w=np.asarray(w,dtype=np.float32).squeeze()
    if sr != SR or w.ndim != 1 or not np.isfinite(w).all() or w.size < SR*.4 or np.max(np.abs(w)) <= .001:
        raise ValueError("Expected finite 48 kHz mono speech, at least 0.4s")
    if trim_edges:
        n=int(sr*.010)
        frames=np.pad(w,(0,(-w.size)%n)).reshape(-1,n)
        env=np.sqrt(np.mean(frames*frames,axis=1))
        active=np.flatnonzero(env>max(.0015,float(env.max())*.022))
        if not len(active):
            raise ValueError("Silence")
        w=w[max(0,(int(active[0])-7)*n):min(w.size,(int(active[-1])+10)*n)]
    peak=float(np.max(np.abs(w)))
    if peak>.98:
        w=w*(.98/peak)
    return w,sr


def sample(args):
    import soundfile as sf
    if args.out.exists() and not args.force:
        raise FileExistsError("Choose a fresh audition filename or --force")
    if not 1 <= len(args.text.strip()) <= 300:
        raise ValueError("Audition text must contain 1–300 characters")
    args.out.parent.mkdir(parents=True,exist_ok=True)
    model=model_load(args.model)
    w,sr=generate(model,dict(text=f"({args.voice_description}){args.text}"),trim_edges=False)
    sf.write(args.out,w,sr,subtype="PCM_16")
    save_json(args.out.with_suffix(".json"),dict(text=args.text,voice_description=args.voice_description,
              sha256=sha(args.out),seed=42,cfg=2,steps=10,sample_rate=sr))
    print(f"Audition {args.out}: {len(w)/sr:.2f}s; approve before reference use")


def synth(args):
    import soundfile as sf
    out=args.out.resolve(); out.mkdir(parents=True,exist_ok=True)
    overrides=read_json(args.spoken_overrides) if args.spoken_overrides else {}
    cues=parse_srt(args.srt.read_text(encoding="utf-8-sig"),overrides)
    reference=args.reference.resolve()
    ref_digest=sha(reference)
    model_path=args.model.resolve()
    weights=model_path/"model.safetensors"
    weight_id=sha(weights)
    mode="reference" if args.reference_only else "reference+prompt"
    manifest=dict(cues=cues,source_srt_sha256=sha(args.srt),reference_sha256=ref_digest,
                  reference_text=args.reference_text,language=args.language,mode=mode,
                  model_sha256=weight_id,seed=42,cfg=2.0,steps=10,sample_rate=SR)
    for cue in cues:
        cue["cache_key"]=hashlib.sha256(json.dumps([cue["spoken"],mode,ref_digest,args.reference_text,
                args.language,weight_id,42,2.0,10],ensure_ascii=False).encode()).hexdigest()
    if args.only and set(args.only)-{c["index"] for c in cues}:
        raise ValueError("Unknown speech cue")
    save_json(out/"narration.json",manifest)
    model=None
    for cue in cues:
        i=cue["index"]
        if args.only and i not in args.only:
            continue
        audio=out/f"fala_{i:03}.wav"; meta=out/f"fala_{i:03}.json"
        key=cue["cache_key"]
        if not args.force and audio.exists() and meta.exists() and read_json(meta).get("key")==key and read_json(meta).get("sha256")==sha(audio):
            print(f"Fala {i} cached");continue
        if model is None: model=model_load(model_path)
        kwargs=dict(text=cue["spoken"],reference_wav_path=str(reference))
        if not args.reference_only:
            kwargs.update(prompt_wav_path=str(reference),prompt_text=args.reference_text)
        w,sr=generate(model,kwargs)
        sf.write(audio,w,sr,subtype="PCM_16")
        save_json(meta,dict(key=key,sha256=sha(audio),index=i,spoken=cue["spoken"],duration=len(w)/sr))
        print(f"Fala {i}: {len(w)/sr:.2f}s",flush=True)


def align(args):
    from faster_whisper import WhisperModel
    out=args.out.resolve(); manifest=read_json(out/"narration.json")
    model=WhisperModel(str(args.model.resolve()),device="cpu",compute_type="int8",
                       cpu_threads=4,local_files_only=True)
    for cue in manifest["cues"]:
        i=cue["index"]
        if args.only and i not in args.only: continue
        audio=out/f"fala_{i:03}.wav"; meta=read_json(out/f"fala_{i:03}.json")
        digest=sha(audio)
        if digest!=meta["sha256"] or meta["spoken"]!=cue["spoken"] or meta["key"]!=cue["cache_key"]:
            raise ValueError(f"Fala {i} stale; synthesize again")
        dest=out/f"align_{i:03}.json"
        if dest.exists() and read_json(dest).get("sha256")==digest and read_json(dest).get("expected")==cue["spoken"]:
            print(f"Align {i} cached");continue
        segs,_=model.transcribe(str(audio),language=manifest["language"],beam_size=5,
                         word_timestamps=True,condition_on_previous_text=False,vad_filter=False)
        segs=list(segs)
        transcript=" ".join(s.text.strip() for s in segs)
        words=[dict(text=w.word,start=w.start,end=w.end,prob=w.probability) for s in segs for w in (s.words or [])]
        ratio=difflib.SequenceMatcher(None,norm(cue["spoken"]),norm(transcript),autojunk=False).ratio()
        save_json(dest,dict(index=i,sha256=digest,expected=cue["spoken"],transcript=transcript,similarity=ratio,words=words))
        print(f"Align {i}: {ratio:.3f} | {transcript}",flush=True)


def tool(name):
    value=os.getenv(name.upper()) or shutil.which(name)
    if not value: raise RuntimeError(f"Install {name} or set {name.upper()}")
    return str(Path(value).resolve())


def probe(fp,path):
    return json.loads(subprocess.check_output([fp,"-v","error","-show_streams","-show_format","-of","json",str(path)]))


def run(cmd,cwd):
    subprocess.run([str(x) for x in cmd],cwd=cwd,check=True)


def plan_span(source_frames, src_frame, cue, last, duration):
    endpoint=source_frames if last else round(cue["source_end"]*FPS)
    if endpoint<=src_frame or endpoint>source_frames:
        raise ValueError("Source SRT does not fit actual frame timeline")
    original=(endpoint-src_frame)/FPS
    gap_before=max(0,cue["source_start"]-src_frame/FPS)
    gap_after=max(0,endpoint/FPS-cue["source_end"])
    target=max(duration+.27+gap_before+gap_after,min(duration+.77+gap_before+gap_after,original*.90))
    frames=math.ceil(target*FPS)
    before=round((gap_before+.07)*SR)
    return endpoint,original,frames,before


def render(args):
    import numpy as np
    out=args.out.resolve(); source=args.source.resolve()
    ff,fp=tool("ffmpeg"),tool("ffprobe")
    manifest=read_json(out/"narration.json"); cues=manifest["cues"]
    info=probe(fp,source); videos=[s for s in info["streams"] if s["codec_type"]=="video"]
    if len(videos)!=1 or any(s["codec_type"]=="audio" for s in info["streams"]):
        raise ValueError("Use approved silent master with one video stream")
    rate=videos[0]["avg_frame_rate"].split("/")
    if abs(float(rate[0])/float(rate[1])-FPS)>.01:
        raise ValueError("Normalize source to 30 fps before making the measured SRT")
    src_frames=int(videos[0].get("nb_frames") or round(float(info["format"]["duration"])*FPS))
    if cues[-1]["source_end"]>src_frames/FPS+.10:
        raise ValueError("SRT exceeds source footage")
    if not re.fullmatch(r"[A-Za-z0-9_-]+",args.name):
        raise ValueError("Use a safe output name")
    final=out/(args.name+".mp4")
    if final.exists() and not args.no_render:
        raise FileExistsError("Choose a fresh output name; original retained")
    src_frame=cur=0; subtitles=[]; report=[]; parts=[]; warnings=[]
    with wave.open(str(out/"master_voice.wav"),"wb") as master:
        master.setparams((1,2,SR,0,"NONE","not compressed"))
        for n,cue in enumerate(cues):
            i=cue["index"]; audio=out/f"fala_{i:03}.wav"; a=read_json(out/f"align_{i:03}.json"); meta=read_json(out/f"fala_{i:03}.json")
            if a["sha256"]!=sha(audio) or meta["sha256"]!=a["sha256"] or meta["key"]!=cue["cache_key"] or a["expected"]!=cue["spoken"] or a["similarity"]<.82:
                raise ValueError(f"Review/regenerate aligned cue {i}: {a.get('transcript')}")
            with wave.open(str(audio)) as w:
                if (w.getnchannels(),w.getsampwidth(),w.getframerate())!=(1,2,SR):
                    raise ValueError("Expected mono PCM16 48k")
                samples=np.frombuffer(w.readframes(w.getnframes()),dtype="<i2").astype(np.float64)/32768
            duration=len(samples)/SR
            if duration<.4: raise ValueError(f"Cue {i} too short")
            rms=np.sqrt(np.mean(samples*samples)); peak=np.max(np.abs(samples))
            gain_db=float(np.clip(20*np.log10(.077937/max(rms,1e-9)),-2,2))
            gain=min(10**(gain_db/20),.98/max(peak,1e-9))
            pcm=(samples*gain*32767).round().clip(-32768,32767).astype("<i2")
            end,original,frames,before=plan_span(src_frames,src_frame,cue,n==len(cues)-1,duration)
            speed=original/(frames/FPS)
            if not args.min_speed<=speed<=args.max_speed:
                raise ValueError(f"Cue {i} requires visual speed {speed:.3f}; recapture/adjust authorized range")
            after=frames*(SR//FPS)-before-len(pcm)
            if after<0: raise ValueError("Audio exceeds plan")
            master.writeframesraw(b"\0\0"*before);master.writeframesraw(pcm.tobytes());master.writeframesraw(b"\0\0"*after)
            start=cur/FPS;voice=start+before/SR
            words,groups=chunks(cue["text"]);times,coverage=word_times(words,a,duration)
            if coverage<.75: warnings.append(f"Cue {i}: display word coverage {coverage:.2f}; verify pronunciation/align")
            prev=voice
            for ix,(left,right,display) in enumerate(groups):
                b=max(prev,voice+float(times[left])-(.06 if ix==0 else 0))
                e=voice+float(times[right])
                if ix==len(groups)-1:e=max(e,voice+duration)
                else:e=max(b+.05,e-.025)
                e=min((cur+frames)/FPS,max(e,b+.05))
                if not b<e: raise ValueError(f"Caption overflow cue {i}")
                if len(display.replace("\n"," "))/(e-b)>22:
                    warnings.append(f"Cue {i}: caption exceeds 22 chars/s; review")
                subtitles.append((b,e,display));prev=e
            part=out/f"part_{n:03}.mp4";parts.append(part)
            report.append(dict(index=i,source_start=src_frame/FPS,source_duration=original,final_start=start,
                final_duration=frames/FPS,voice_duration=duration,asr_similarity=a["similarity"],
                word_coverage=coverage,video_speed=speed,gain_db=20*np.log10(gain)))
            if not args.no_render:
                factor=(frames/FPS)/original
                vf=f"trim=duration={original:.6f},setpts=(PTS-STARTPTS)*{factor:.9f},fps=30,tpad=stop_mode=clone:stop_duration=0.2,trim=end_frame={frames}"
                run([ff,"-hide_banner","-loglevel","error","-y","-ss",f"{src_frame/FPS:.6f}","-i",source,
                     "-an","-vf",vf,"-frames:v",frames,"-c:v","libx264","-preset","ultrafast","-crf","12","-pix_fmt","yuv420p",part],out)
                if int(probe(fp,part)["streams"][0]["nb_frames"])!=frames:
                    raise ValueError("Frame count mismatch")
            cur+=frames;src_frame=end
    duration=cur/FPS
    if any(not (a<b<=duration+.001) or j and a<subtitles[j-1][1]-.001 for j,(a,b,t) in enumerate(subtitles)):
        raise ValueError("Caption timing invalid")
    srt=out/(args.name+".srt")
    srt.write_text("".join(f"{j}\n{stamp(a)} --> {stamp(b)}\n{t}\n\n" for j,(a,b,t) in enumerate(subtitles,1)),encoding="utf-8")
    save_json(out/"timing.json",dict(duration_s=duration,subtitle_count=len(subtitles),warnings=warnings,cues=report))
    print(f"Plan {duration:.2f}s; {len(subtitles)} captions; {len(warnings)} review warnings")
    for warning in warnings: print("REVIEW:",warning)
    if args.no_render:return
    concat=out/"parts.txt";concat.write_text("".join(f"file '{p.name}'\n" for p in parts),encoding="utf-8")
    mute=out/"master_retimed.mp4"
    run([ff,"-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i",concat,"-c","copy",mute],out)
    filters=[]
    if args.burn_in:
        alignment=2 if args.caption_position=="bottom" else 8
        filters=["-vf",f"subtitles={srt.name}:force_style='Alignment={alignment},FontName=Arial,FontSize=22,Outline=2,Shadow=0,MarginV=22'"]
    temp=out/"master_final.tmp.mp4"
    run([ff,"-hide_banner","-loglevel","error","-y","-i",mute,"-i",out/"master_voice.wav",*filters,
         "-map","0:v:0","-map","1:a:0","-c:v","libx264","-preset","fast","-crf","19","-pix_fmt","yuv420p",
         "-c:a","aac","-b:a","192k","-movflags","+faststart",temp],out)
    result=probe(fp,temp)
    if {s["codec_type"] for s in result["streams"]}!={"audio","video"} or abs(float(result["format"]["duration"])-duration)>.10:
        raise ValueError("Final stream/duration mismatch")
    temp.replace(final)
    print(f"Final {final}: {duration:.2f}s. Inspect decoded audio, frames and CTA before delivery.")


class Tests(unittest.TestCase):
    def test_hold_and_override(self):
        s="1\n00:00:00,000 --> 00:00:00,300\n[hold 00:00.300s]\n\n2\n00:00:00,300 --> 00:00:02,300\nUse IA.\n"
        r=parse_srt(s,{"2":"Use inteligência artificial."})
        self.assertEqual(len(r),1);self.assertEqual(r[0]["index"],2)
        self.assertEqual(r[0]["text"],"Use IA.")
        self.assertEqual(r[0]["spoken"],"Use inteligência artificial.")
        with self.assertRaises(ValueError):parse_srt(s,{"1":"Do not speak"})
    def test_invalid(self):
        with self.assertRaises(ValueError):
            parse_srt("1\n00:00:00,000 --> 00:00:00,000\nTest")
    def test_source_span(self):
        end,original,frames,before=plan_span(120,0,dict(source_start=.3,source_end=3.4),True,2.7)
        self.assertEqual(end,120);self.assertEqual(original,4)
        self.assertGreaterEqual(frames*(SR//FPS),before+round(2.7*SR))
    def test_chunks(self):
        text="This is an approved sentence with two lines of readable subtitles and a specific instruction to the viewer."
        _,g=chunks(text)
        self.assertEqual(" ".join(x[2].replace("\n"," ") for x in g),text)
        self.assertTrue(all(len(x[2].splitlines())<=2 and all(len(l)<=46 for l in x[2].splitlines()) for x in g))
        self.assertEqual(stamp(3661.234),"01:01:01,234")


def main():
    if sys.argv[1:]==["--self-test"]:
        unittest.main(argv=[sys.argv[0]]);return
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    s=sub.add_parser("sample");s.add_argument("--model",type=Path,required=True);s.add_argument("--out",type=Path,required=True);s.add_argument("--text",required=True);s.add_argument("--voice-description",required=True);s.add_argument("--force",action="store_true");s.set_defaults(func=sample)
    s=sub.add_parser("synth");s.add_argument("--model",type=Path,required=True);s.add_argument("--out",type=Path,required=True);s.add_argument("--srt",type=Path,required=True);s.add_argument("--reference",type=Path,required=True);s.add_argument("--reference-text",required=True);s.add_argument("--language",required=True);s.add_argument("--only",type=int,action="append");s.add_argument("--force",action="store_true");s.add_argument("--reference-only",action="store_true");s.add_argument("--spoken-overrides",type=Path);s.set_defaults(func=synth)
    s=sub.add_parser("align");s.add_argument("--model",type=Path,required=True);s.add_argument("--out",type=Path,required=True);s.add_argument("--only",type=int,action="append");s.set_defaults(func=align)
    s=sub.add_parser("render");s.add_argument("--source",type=Path,required=True);s.add_argument("--out",type=Path,required=True);s.add_argument("--name",default="video_narrado");s.add_argument("--no-render",action="store_true");s.add_argument("--burn-in",action="store_true");s.add_argument("--caption-position",choices=["bottom","upper"],default="bottom");s.add_argument("--min-speed",type=float,default=.75);s.add_argument("--max-speed",type=float,default=1.30);s.set_defaults(func=render)
    args=p.parse_args()
    if args.command=="render" and not 0<args.min_speed<=1<=args.max_speed:
        p.error("Invalid speed limits")
    args.func(args)


if __name__=="__main__":
    main()
