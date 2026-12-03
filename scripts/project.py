#!/usr/bin/env python3
"""Reel projects: a folder you can duplicate, where the folders decide everything.

  <project>/
    raw videos/       drop raw clips here (input)
    editing style/    anything that describes the look: notes, rules, a brand.md / brand.json, fonts, images
    inspiration/      videos you like; they get analysed and folded into the style
    output videos/    finished reels land here when you say "done" / "final"
    ideas/, sounds/   optional
    .reel-project.json   marks the folder as a project and maps the roles above to folder names
    .work/            this project's working files (reel folders, generated brand, state). Safe to delete.

Every path is relative to the project, so a duplicated or moved folder keeps working on its own.

Usage (run with the skill's venv python so local transcription works):
  .venv/bin/python -I scripts/project.py init      <dir>            create the folders, marker, README, default brand
  .venv/bin/python -I scripts/project.py status    <dir>            what's new: raw clips, unanalysed inspiration, outputs
  .venv/bin/python -I scripts/project.py analyze   <dir>            analyse new inspiration videos (stats, sheets, transcript)
  .venv/bin/python -I scripts/project.py setup     <dir>            build .work/brand.json from the editing style; prints REELS_HOME
  .venv/bin/python -I scripts/project.py next      <dir> [--clip F] start a reel from the newest unedited raw clip
  .venv/bin/python -I scripts/project.py transcribe <reel> <video> <out.json> [--fillers]   local Whisper (cached model, no download)
  .venv/bin/python -I scripts/project.py cut       <reel>           reel-editor cut.py, with the ffmpeg 9 fallback
  .venv/bin/python -I scripts/project.py qa        <reel>           loudness, size, length, missing words (no download)
  .venv/bin/python -I scripts/project.py pagehash  <reel>           fingerprint the review page computes (for builds/latest)
  .venv/bin/python -I scripts/project.py deliver   <dir> <reel>     copy the final into the output folder, mark it done
"""
import datetime, json, os, re, shutil, statistics, subprocess, sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
REEL_EDITOR = Path(os.environ.get("REEL_EDITOR", "~/.claude/skills/reel-editor")).expanduser()
MARK = ".reel-project.json"
ROLES = {"raw": "raw videos", "style": "editing style", "inspiration": "inspiration", "output": "output videos",
         "ideas": "ideas", "sounds": "sounds"}
VIDEO = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}
STYLE_TEXT = {".md", ".txt", ".json"}


# ---------- project discovery ----------
def project(d):
    d = Path(d).expanduser().resolve()
    m = d / MARK
    if m.exists():
        cfg = json.load(open(m))
    elif (d / ROLES["raw"]).is_dir() or (d / ROLES["style"]).is_dir():
        cfg = {"version": 1, "folders": dict(ROLES)}          # an unmarked folder with the usual names: adopt it
        json.dump(cfg, open(m, "w"), indent=1)
    else:
        sys.exit(f"{d} is not a reel project (no {MARK}). Run: project.py init '{d}'")
    cfg.setdefault("folders", {}); [cfg["folders"].setdefault(k, v) for k, v in ROLES.items()]
    f = {k: d / v for k, v in cfg["folders"].items()}
    f["root"], f["work"], f["cfg"] = d, d / ".work", cfg
    return f


def videos(folder):
    return sorted([p for p in folder.rglob("*") if p.suffix.lower() in VIDEO and ".work" not in p.parts
                   and "_generated" not in p.parts], key=lambda p: p.stat().st_mtime) if folder.is_dir() else []


def state(P):
    s = P["work"] / "state.json"
    return json.load(open(s)) if s.exists() else {"reels": {}}


def save_state(P, st):
    P["work"].mkdir(exist_ok=True)
    json.dump(st, open(P["work"] / "state.json", "w"), indent=1, ensure_ascii=False)


def rel(P, p):
    return str(Path(p).resolve().relative_to(P["root"]))


# ---------- init ----------
README = """# Reel project

Drop a raw clip in **{raw}/**, then tell Claude: "edit the new clip in {name} into a reel".

| Folder | What goes in it |
|---|---|
| `{raw}/` | Raw talking-head clips (the input) |
| `{style}/` | Anything that describes the look you want: notes, rules ("no filters", "captions at the top"), a `brand.md` / `brand.json`, fonts, screenshots. Claude reads all of it. |
| `{inspiration}/` | Reels you like. Claude analyses each new one (cuts, pacing, captions, drawings, sounds) and folds it into the style. |
| `{output}/` | Finished reels land here when you say **final** |
| `{ideas}/`, `{sounds}/` | Optional: reel ideas and scripts, sound notes |

How an edit goes:
1. Claude reads `{style}/` and the analysis of `{inspiration}/` (it analyses new inspiration videos first).
2. It edits the newest unedited clip from `{raw}/`: face effects if the style uses them, then the cut, captions and sounds.
3. You approve each cut, caption and sound on the Reel Review page, and type **build preview** in Claude to see the draft.
4. Type **final**: the reel is saved to `{output}/`.

Duplicate this whole folder to start another project with the same rules: change what's in `{style}/` and `{inspiration}/` and the edits follow it.
`.reel-project.json` maps these roles to folder names, so you can rename folders as long as you update it. `.work/` holds working files and can be deleted.
"""


def cmd_init(d):
    d = Path(d).expanduser().resolve(); d.mkdir(parents=True, exist_ok=True)
    cfg = json.load(open(d / MARK)) if (d / MARK).exists() else {"version": 1, "folders": dict(ROLES)}
    json.dump(cfg, open(d / MARK, "w"), indent=1)
    for v in cfg["folders"].values():
        (d / v).mkdir(exist_ok=True)
    style = d / cfg["folders"]["style"]
    tpl = SKILL / "templates" / "project"
    for name in ("brand.json", "brand.md"):
        if not (style / name).exists() and (tpl / name).exists():
            shutil.copy(tpl / name, style / name)
    if (tpl / "fonts").is_dir() and not (style / "fonts").exists():
        shutil.copytree(tpl / "fonts", style / "fonts")
    if not (d / "README.md").exists():
        (d / "README.md").write_text(README.format(name=d.name, **cfg["folders"]))
    print(f"project ready: {d}")
    cmd_status(d)


# ---------- status ----------
def cmd_status(d):
    P = project(d); st = state(P)
    done = {v["raw"] for v in st["reels"].values() if v.get("status") == "done"}
    started = {v["raw"]: k for k, v in st["reels"].items()}
    print(f"project: {P['root']}")
    sf = [p for p in sorted(P["style"].rglob("*")) if p.is_file() and "_generated" not in p.parts and not p.name.startswith(".")]
    print(f"\nediting style ({len(sf)} files):")
    for p in sf[:40]:
        print("  ", rel(P, p))
    gen = P["style"] / "_generated" / "inspiration"
    print("\ninspiration:")
    for v in videos(P["inspiration"]):
        ok = (gen / v.stem / "meta.json").exists()
        print(f"   {'analysed' if ok else 'NEW, not analysed'}: {rel(P, v)}")
    print("\nraw videos:")
    for v in videos(P["raw"]):
        r = rel(P, v)
        print(f"   {'done' if r in done else ('in progress: ' + started[r]) if r in started else 'NEW'}: {r}")
    print("\noutput videos:")
    for v in videos(P["output"]):
        print("  ", rel(P, v))
    print(f"\nREELS_HOME={P['work']}")


# ---------- inspiration analysis ----------
def sheets(v, out):
    """sheet*.jpg (1 fps, whole video) + hook.jpg (first 3 s at 4 fps), labelled with Python (ffmpeg 9 builds may lack drawtext)."""
    import tempfile
    fs = SKILL / "scripts" / "frame_sheets.py"
    for args, name in ((["--fps", "1", "--cols", "8", "--rows", "8", "--width", "180"], "sheet"),
                       (["--fps", "4", "--cols", "6", "--rows", "2", "--width", "270", "--start", "0", "--end", "3"], "hook")):
        with tempfile.TemporaryDirectory() as t:
            subprocess.run([sys.executable, "-I", str(fs), str(v), t, *args], capture_output=True)
            for i, f in enumerate(sorted(Path(t).glob("*.jpg"))):
                shutil.move(str(f), out / (f"{name}.jpg" if i == 0 else f"{name}_{i + 1}.jpg"))


def cmd_analyze(d):
    P = project(d)
    sys.path.insert(0, str(SKILL / "scripts"))
    import analyze_reference as A
    out_root = P["style"] / "_generated" / "inspiration"
    todo = [v for v in videos(P["inspiration"]) if not (out_root / v.stem / "meta.json").exists()]
    if not todo:
        print("no new inspiration videos")
    model = None
    if todo:
        try:
            from faster_whisper import WhisperModel
            model = WhisperModel("small", device="cpu", compute_type="int8", local_files_only=True)
        except Exception as e:
            print("transcription off (model not cached or faster-whisper missing):", e)
    for v in todo:
        out = out_root / v.stem; out.mkdir(parents=True, exist_ok=True)
        meta = A.probe(v); cuts = A.detect_cuts(v)
        b = [0.0, *cuts, meta["duration"]]
        shots = [round(y - x, 2) for x, y in zip(b, b[1:]) if y - x > 0.05]
        meta.update(id=v.stem, source=rel(P, v), cuts=cuts, shot_lengths=shots,
                    median_shot=round(statistics.median(shots), 2) if shots else None,
                    cuts_first_3s=sum(1 for c in cuts if c < 3), loudness_lufs=A.loudness(v))
        sheets(v, out)
        if model and meta["has_audio"]:
            seg, info = model.transcribe(A.load_audio(v), word_timestamps=True, vad_filter=True)
            words = [{"start": round(w.start, 2), "end": round(w.end, 2), "word": w.word} for s in seg for w in (s.words or [])]
            (out / "transcript.json").write_text(json.dumps({"language": info.language, "words": words,
                                                             "text": "".join(w["word"] for w in words).strip()}, indent=1, ensure_ascii=False))
            meta["words_per_second"] = round(len(words) / meta["duration"], 2)
        json.dump(meta, open(out / "meta.json", "w"), indent=1)
        print(f"analysed {v.name}: {meta['duration']:.1f}s, {len(cuts)} cuts, median shot {meta['median_shot']}s")
    for v in videos(P["inspiration"]):                  # backfill sheets for videos analysed elsewhere
        o = out_root / v.stem
        if (o / "meta.json").exists() and not (o / "sheet.jpg").exists():
            sheets(v, o); print("sheets added:", v.name)
    metas = [json.load(open(m)) for m in sorted(out_root.glob("*/meta.json"))]
    if metas:
        sm = {"videos": len(metas), "median_duration": statistics.median(m["duration"] for m in metas),
              "median_shot": statistics.median(m["median_shot"] for m in metas if m["median_shot"]),
              "cuts_first_3s": statistics.median(m["cuts_first_3s"] for m in metas),
              "words_per_second": statistics.median([m["words_per_second"] for m in metas if m.get("words_per_second")] or [0]),
              "loudness_lufs": statistics.median([m["loudness_lufs"] for m in metas if m["loudness_lufs"] is not None] or [-14])}
        json.dump(sm, open(out_root / "summary.json", "w"), indent=1)
        print("summary:", json.dumps(sm))
        notes = P["style"] / "_generated" / "inspiration-style.md"
        stale = not notes.exists() or any((out_root / m["id"] / "meta.json").stat().st_mtime > notes.stat().st_mtime for m in metas)
        if stale:
            print(f"NEXT: look at the sheet.jpg / hook.jpg / transcript of each video in {rel(P, out_root)} and write "
                  f"{rel(P, notes)} (captions, drawings, inserts, sounds, pacing, hook formula, voice).")


# ---------- setup: brand for reel-editor ----------
def cmd_setup(d, quiet=False):
    P = project(d); P["work"].mkdir(exist_ok=True)
    src = P["style"] / "brand.json"
    brand = json.load(open(src)) if src.exists() else json.load(open(SKILL / "templates" / "project" / "brand.json"))
    for role, f in (brand.get("fonts") or {}).items():          # fonts: prefer the copy inside the style folder
        name = Path(f.get("file", "")).name
        for cand in (P["style"] / "fonts" / name, P["style"] / name, Path(f.get("file", "")).expanduser()):
            if name and cand.exists():
                f["file"] = str(cand); break
    brand["deliver_dir"] = str(P["output"])
    json.dump(brand, open(P["work"] / "brand.json", "w"), indent=2)
    md = P["style"] / "brand.md"
    parts = [md.read_text()] if md.exists() else ["# Brand\n(generated: add a brand.md to the editing style folder)\n"]
    gen = P["style"] / "_generated" / "inspiration-style.md"
    if gen.exists():
        parts.append("\n\n## From the inspiration videos\n" + gen.read_text())
    (P["work"] / "brand.md").write_text("".join(parts))
    if not quiet:
        print(f"REELS_HOME={P['work']}\nbrand: {P['work'] / 'brand.json'} (deliver_dir -> {P['output']})")
    return P


# ---------- next: start a reel ----------
def slug(s):
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", s.lower())).strip("-")[:40] or "reel"


def cmd_next(d, clip=None):
    P = cmd_setup(d, quiet=True); st = state(P)
    done = {v["raw"] for v in st["reels"].values() if v.get("status") == "done"}
    raws = videos(P["raw"])
    pick = next((v for v in raws if clip and (v.name == clip or str(v).endswith(clip))), None) if clip else \
        next((v for v in reversed(raws) if rel(P, v) not in done), None)
    if not pick:
        sys.exit("no unedited raw clip: drop one in " + str(P["raw"]))
    r = rel(P, pick)
    for k, v in st["reels"].items():
        if v["raw"] == r and v.get("status") != "done" and (P["work"] / k).exists():
            print(f"REEL={P['work'] / k}\nREELS_HOME={P['work']}\n(continuing)"); return
    name = f"{datetime.date.today():%Y-%m-%d}-{slug(pick.stem)}"
    reel = P["work"] / name; reel.mkdir(parents=True, exist_ok=True)
    shutil.copy2(pick, reel / f"raw{pick.suffix.lower()}")
    st["reels"][name] = {"raw": r, "status": "started", "at": datetime.datetime.now().isoformat(timespec="seconds")}
    save_state(P, st)
    print(f"REEL={reel}\nREELS_HOME={P['work']}\nraw: {r}")


# ---------- helpers that replace steps which break or download ----------
def cmd_transcribe(reel, video, out, fillers=False):
    import numpy
    from faster_whisper import WhisperModel
    reel = Path(reel)
    m = WhisperModel("small", device="cpu", compute_type="int8", local_files_only=True)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(reel / video), "-map", "0:a:0", "-ac", "1", "-ar", "16000",
                          "-f", "f32le", "-"], capture_output=True).stdout
    a = numpy.frombuffer(raw, dtype=numpy.float32)
    seg, _ = m.transcribe(a, word_timestamps=True, language=os.environ.get("REEL_LANG"))
    words = [{"text": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)} for s in seg for w in (s.words or []) if w.word.strip()]
    json.dump(words, open(reel / out, "w"))
    print(len(words), "words:", " ".join(w["text"] for w in words))
    if fillers:
        seg, _ = m.transcribe(a, word_timestamps=True, initial_prompt="Um, uh, so, like, um, I mean, uh, you know.")
        tr = [{"text": " " + w.word.strip(), "offsets": {"from": int(w.start * 1000), "to": int(w.end * 1000)}} for s in seg for w in (s.words or [])]
        json.dump({"transcription": tr}, open(reel / "fillers.json", "w"))
        print("fillers:", [t["text"].strip() for t in tr if t["text"].strip().lower().strip(",.") in ("um", "uh", "umm", "erm", "hmm")])


def cmd_cut(reel):
    reel = Path(reel); env = dict(os.environ, REEL_PREVIEW=os.environ.get("REEL_PREVIEW", "1"))
    r = subprocess.run([sys.executable, str(REEL_EDITOR / "scripts" / "cut.py"), str(reel)], env=env, capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode == 0:
        return
    if "filter_complex_script" not in r.stderr and "Unrecognized option" not in r.stderr:
        sys.exit(r.stderr[-800:])
    edl = json.load(open(reel / "edl.json"))           # ffmpeg 9 removed -filter_complex_script: same cut, new flag
    subprocess.run(["nice", "-n", "15", "ffmpeg", "-y", "-v", "error", "-i", str(reel / edl["source"]), "-i", str(reel / edl.get("audio", "voice.wav")),
                    "-/filter_complex", str(reel / "cut_filter.txt"), "-map", "[vout]", "-map", "[aout]",
                    "-c:v", "h264_videotoolbox" if sys.platform == "darwin" else "libx264", *(["-b:v", "12M"] if sys.platform == "darwin" else ["-crf", "20"]),
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(reel / "master.mp4")], check=True)
    print("cut with the ffmpeg 9 fallback ->", reel / "master.mp4")


def cmd_qa(reel):
    reel = Path(reel); f = reel / "final.mp4"
    o = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(f), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    lufs = float(re.findall(r"I:\s+(-?[0-9.]+) LUFS", o)[-1])
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)], capture_output=True, text=True).stdout)
    print(f"length {dur:.1f}s · loudness {lufs} LUFS (want about -14) · size {f.stat().st_size / 1e6:.1f} MB")
    exp = reel / "expected.txt"
    if exp.exists():
        cmd_transcribe(reel, "final.mp4", "qa_words.json")
        import difflib
        n = lambda s: [re.sub(r"[^a-z']", "", w.lower()) for w in s.split() if re.sub(r"[^a-z']", "", w.lower())]
        e, g = n(exp.read_text()), n(" ".join(w["text"] for w in json.load(open(reel / "qa_words.json"))))
        miss = [t for op, a, b, c, dd in difflib.SequenceMatcher(None, e, g).get_opcodes() if op in ("delete", "replace") for t in e[a:b]]
        print("missing or misheard words:", miss or "none", "(check misheard ones by ear)")


def cmd_pagehash(reel):
    """The review page reads reel/current back with object keys sorted, so hash on sorted keys to match it."""
    reel = Path(reel); r = json.load(open(reel / "review_reel.json"))
    srt = lambda o: {k: srt(o[k]) for k in sorted(o)} if isinstance(o, dict) else [srt(x) for x in o] if isinstance(o, list) else o
    js = (f"const C=require({json.dumps(str(REEL_EDITOR / 'review' / 'core.js'))});const R=JSON.parse(require('fs').readFileSync(0,'utf8'));"
          "const D=R.__d||{};const d={cut:D.cut||R.proposedCut,restoredFillers:D.restoredFillers||[],restoredPauses:D.restoredPauses||[],"
          "trimmedPauses:D.trimmedPauses||[],captions:D.captions||R.captions,board:D.board||{},sfxOff:D.sfxOff||{}};process.stdout.write(C.hash(d))")
    dec = reel / "review_decisions.json"
    payload = srt(r); payload["__d"] = srt(json.load(open(dec))) if dec.exists() else {}
    print(subprocess.run(["node", "-e", js], input=json.dumps(payload), capture_output=True, text=True, check=True).stdout)


def cmd_deliver(d, reel):
    P = cmd_setup(d, quiet=True); st = state(P); reel = Path(reel).resolve()
    name = reel.name; entry = st["reels"].get(name, {"raw": ""})
    title = Path(entry.get("raw") or name).stem
    env = dict(os.environ, REELS_HOME=str(P["work"]))
    out = subprocess.run(["bash", str(REEL_EDITOR / "scripts" / "deliver.sh"), str(reel / "final.mp4"), f"{datetime.date.today():%Y-%m-%d} {title}"],
                         env=env, capture_output=True, text=True, check=True).stdout.strip().splitlines()[-1]
    entry.update(status="done", output=rel(P, out), done_at=datetime.datetime.now().isoformat(timespec="seconds"))
    st["reels"][name] = entry; save_state(P, st)
    print("delivered:", out)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    c = a[0]
    if c == "init": cmd_init(a[1])
    elif c == "status": cmd_status(a[1])
    elif c == "analyze": cmd_analyze(a[1])
    elif c == "setup": cmd_setup(a[1])
    elif c == "next": cmd_next(a[1], a[a.index("--clip") + 1] if "--clip" in a else None)
    elif c == "transcribe": cmd_transcribe(a[1], a[2], a[3], "--fillers" in a)
    elif c == "cut": cmd_cut(a[1])
    elif c == "qa": cmd_qa(a[1])
    elif c == "pagehash": cmd_pagehash(a[1])
    elif c == "deliver": cmd_deliver(a[1], a[2])
    else: sys.exit(__doc__)
