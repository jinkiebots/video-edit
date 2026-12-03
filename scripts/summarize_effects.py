"""Summarize per-reel effect logs into the numbers behind a creator's style notes.

Reads reference/<creator>/effects/*.json (schema: effects/SCHEMA.md) and, when present,
reference/<creator>/analysis/<id>/meta.json and transcript.json. Reels without meta.json get
cuts and loudness measured on the fly from videos/<id>.mp4 with the same ffmpeg settings as
analyze_reference.py (nothing is written into the reference folder).

Prints Markdown tables: archetype membership, per-category frequency (talking vs music-only),
structure timings, caption placement, pacing and cut classification, and audio.

Usage: .venv/bin/python -I scripts/summarize_effects.py reference/style [--cache DIR]
"""

import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_reference import detect_cuts, loudness, probe  # noqa: E402

# Archetype assignment is editorial (topic, voice/music, CTA type); see style-notes.md section 1.
ARCHETYPES = {
    "talking_tutorial": [
        "R07", "R12", "R11", "R24", "R25",
        "R27", "R28", "R29", "R17",
        # product round-ups ("3 X I'd repurchase"), same talking format
        "R05", "R14", "R20", "R32",
    ],
    "product_launch": [
        "R15", "R16", "R18", "R30", "R31", "R33",
    ],
    "sponsored": ["R04", "R21"],
    "music_only": [
        "R01", "R02", "R03", "R06", "R09", "R10",
        "R13", "R19", "R22", "R23", "R08",
    ],
}
ROUNDUPS = {"R05", "R14", "R20", "R32"}
TALKING = ("talking_tutorial", "product_launch", "sponsored")
INSERT_CATEGORIES = {
    "macro_closeup", "product_insert", "other_person_face", "photo_or_screenshot_insert",
    "before_after", "split_screen_or_grid",
}
# Records that describe a whole-reel style rather than one on-screen occurrence.
STYLE_RECORD_FRACTION = 0.5


def load(creator: Path, cache: Path | None) -> dict:
    reels = {}
    for path in sorted((creator / "effects").glob("*.json")):
        log = json.loads(path.read_text())
        reel_id = log["id"]
        meta_path = creator / "analysis" / reel_id / "meta.json"
        transcript_path = creator / "analysis" / reel_id / "transcript.json"
        meta = json.loads(meta_path.read_text()) if meta_path.exists() else None
        measured = False
        if meta is None:
            meta = measure(creator / "videos" / f"{reel_id}.mp4", cache)
            measured = True
        transcript = json.loads(transcript_path.read_text()) if transcript_path.exists() else None
        reels[reel_id] = {"log": log, "meta": meta, "measured": measured, "transcript": transcript}
    return reels


def measure(video: Path, cache: Path | None) -> dict:
    cached = cache / f"{video.stem}.meta.json" if cache else None
    if cached and cached.exists():
        return json.loads(cached.read_text())
    info = probe(video)
    cuts = [c for c in detect_cuts(video) if c > 0.05]
    bounds = [0.0] + cuts + [info["duration"]]
    shots = [round(b - a, 2) for a, b in zip(bounds, bounds[1:])]
    meta = {
        **info, "cuts": cuts, "shot_lengths": shots,
        "median_shot": round(statistics.median(shots), 2),
        "cuts_first_3s": sum(1 for c in cuts if c < 3), "loudness_lufs": loudness(video),
    }
    if cached:
        cache.mkdir(parents=True, exist_ok=True)
        cached.write_text(json.dumps(meta))
    return meta


def archetype_of(reel_id: str) -> str:
    return next(name for name, ids in ARCHETYPES.items() if reel_id in ids)


def median(values, digits=2):
    values = list(values)
    return round(statistics.median(values), digits) if values else None


def quartiles(values):
    values = sorted(values)
    if len(values) < 4:
        return None
    q = statistics.quantiles(values, n=4)
    return round(q[0], 2), round(q[2], 2)


def is_style_record(event, duration):
    return (event["t_end"] - event["t_start"]) > STYLE_RECORD_FRACTION * duration


def print_archetypes(reels):
    print("## Archetypes\n")
    print("| archetype | reels | ids | median duration s | median words/s |")
    print("|---|---|---|---|---|")
    for name, ids in ARCHETYPES.items():
        durations = [reels[i]["log"]["duration"] for i in ids]
        wps = [reels[i]["meta"].get("words_per_second") for i in ids if reels[i]["meta"].get("words_per_second") is not None]
        print(f"| {name} | {len(ids)} | {', '.join(ids)} | {median(durations, 1)} | {median(wps)} |")
    print()


def print_frequency(reels):
    categories = sorted({e["category"] for r in reels.values() for e in r["log"]["events"]})
    groups = {
        "talking": [i for name in TALKING for i in ARCHETYPES[name]],
        "tutorial": ARCHETYPES["talking_tutorial"],
        "launch": ARCHETYPES["product_launch"],
        "sponsored": ARCHETYPES["sponsored"],
        "music": ARCHETYPES["music_only"],
    }
    minutes = {g: sum(reels[i]["log"]["duration"] for i in ids) / 60 for g, ids in groups.items()}
    print("## Frequency by category\n")
    print(f"Minutes: " + ", ".join(f"{g} {m:.1f}" for g, m in minutes.items()))
    print("ev/min counts every logged record; style records (span > 50% of the reel) are excluded from durations.\n")
    print("| category | talking ev/min | % tutorials (n=13) | % launch (n=6) | % sponsored (n=2) | music ev/min | % music (n=11) | median dur s (talking) | IQR |")
    print("|---|---|---|---|---|---|---|---|---|")
    for category in categories:
        def count(ids):
            return sum(1 for i in ids for e in reels[i]["log"]["events"] if e["category"] == category)

        def share(ids):
            used = sum(1 for i in ids if any(e["category"] == category for e in reels[i]["log"]["events"]))
            return f"{100 * used / len(ids):.0f}%"

        durations = [
            e["t_end"] - e["t_start"] for i in groups["talking"] for e in reels[i]["log"]["events"]
            if e["category"] == category and not is_style_record(e, reels[i]["log"]["duration"])
        ]
        print(
            f"| {category} | {count(groups['talking']) / minutes['talking']:.2f} | {share(groups['tutorial'])} | "
            f"{share(groups['launch'])} | {share(groups['sponsored'])} | {count(groups['music']) / minutes['music']:.2f} | "
            f"{share(groups['music'])} | {median(durations)} | {quartiles(durations)} |"
        )
    print()


def print_structure(reels):
    print("## Structure timings (talking reels)\n")
    print("| id | archetype | dur | hook ends | first step/product | n step | n product | mid-roll CTA | final CTA starts | CTA from end s |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    rows = defaultdict(list)
    for name in TALKING:
        for reel_id in ARCHETYPES[name]:
            log = reels[reel_id]["log"]
            sections = log["structure"]
            duration = log["duration"]
            hook_end = next((s["t"] for s in sections if s["section"] != "hook"), duration)
            first_body = next((s["t"] for s in sections if s["section"] in ("step", "product")), None)
            steps = sum(1 for s in sections if s["section"] == "step")
            products = sum(1 for s in sections if s["section"] == "product")
            ctas = [s["t"] for s in sections if s["section"] == "cta"]
            final_cta = ctas[-1] if ctas else None
            mid_cta = any(t < 0.8 * duration for t in ctas)
            from_end = round(duration - final_cta, 1) if final_cta is not None else None
            rows[name].append((hook_end, from_end, mid_cta))
            print(f"| {reel_id} | {name} | {duration:.1f} | {hook_end} | {first_body} | {steps} | {products} | {mid_cta} | {final_cta} | {from_end} |")
    print()
    for name, values in rows.items():
        print(f"- {name}: median hook end {median(v[0] for v in values)} s, median final CTA {median(v[1] for v in values if v[1] is not None)} s from end, mid-roll CTA in {sum(v[2] for v in values)}/{len(values)}")
    print()


Y_PATTERN = re.compile(r"y\s*~?\s*=?\s*(0\.\d+)|\(0\.\d+\s*,\s*(0\.\d+)")


def print_caption_positions(reels):
    print("## Caption vertical placement (first y value parsed from each caption_emphasis/caption_lead description, talking reels)\n")
    bands = Counter()
    values = []
    for name in TALKING:
        for reel_id in ARCHETYPES[name]:
            for e in reels[reel_id]["log"]["events"]:
                if e["category"] not in ("caption_emphasis", "caption_lead"):
                    continue
                match = Y_PATTERN.search(e["description"])
                if not match:
                    continue
                y = float(match.group(1) or match.group(2))
                values.append(y)
                bands["top (<0.30)" if y < 0.30 else "middle (0.30-0.55)" if y < 0.55 else "chest (0.55-0.90)" if y <= 0.90 else "bottom (>0.90)"] += 1
    total = sum(bands.values())
    for band, n in bands.most_common():
        print(f"- {band}: {n} ({100 * n / total:.0f}%)")
    print(f"- n={total}, median y {median(values)}\n")


def print_emphasis_colours(reels):
    print("## Emphasis colour words (caption_emphasis, talking reels; hex or colour word in description)\n")
    palette = {
        "cream": re.compile(r"cream|#F8E8B8|#FFEFAE|#F7E7A9|#F8E4A8|#F3E6B5|#F2E3A6", re.I),
        "white": re.compile(r"\bwhite\b.*(caps|bubble|chunky|heavy)|#FFFFFF", re.I),
        "coral/red": re.compile(r"coral|\bred\b|#F87870|#F05A5A|#FC6C6C|#E8566E|#E0475E", re.I),
        "pink": re.compile(r"\bpink\b|#F5B3CF|#F4B9CC|#F8C8D8|#F27BB0|#F7B8D0|#F9BBDD", re.I),
        "mint": re.compile(r"mint|aqua|#A8E8E8|#A9E5DD|#A4EEE4|#8EE2D6|#B5E8E0", re.I),
        "plum/dark": re.compile(r"plum|#3E1F33|#3B2A3F|navy|#1A1838", re.I),
        "lavender": re.compile(r"lavender|#C8B8F8|#9878F8", re.I),
        "serif italic": re.compile(r"serif", re.I),
        "script": re.compile(r"script|calligraph", re.I),
    }
    counts = Counter()
    reels_using = defaultdict(set)
    for name in TALKING:
        for reel_id in ARCHETYPES[name]:
            for e in reels[reel_id]["log"]["events"]:
                if e["category"] != "caption_emphasis":
                    continue
                text = e["subtype"] + " " + e["description"].split("Style:")[0]
                for label, pattern in palette.items():
                    if pattern.search(text):
                        counts[label] += 1
                        reels_using[label].add(reel_id)
    for label, n in counts.most_common():
        print(f"- {label}: {n} mentions in {len(reels_using[label])} reels")
    print()


def classify_cuts(reels):
    print("## Pacing and cut classification\n")
    print("| id | archetype | src | dur | cuts | cuts/min | median shot | p25-p75 shot | <1 s shots | cuts first 3 s | cuts at insert boundary | cuts at zoom event | LUFS |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    totals = defaultdict(lambda: Counter())
    shot_pool = defaultdict(list)
    for name, ids in ARCHETYPES.items():
        for reel_id in ids:
            reel = reels[reel_id]
            meta, log = reel["meta"], reel["log"]
            cuts = meta["cuts"]
            shots = meta["shot_lengths"]
            inserts = [e for e in log["events"] if e["category"] in INSERT_CATEGORIES and not is_style_record(e, log["duration"])]
            zooms = [e for e in log["events"] if e["category"] in ("zoom_punch", "zoom_ramp")]
            at_insert = sum(
                1 for c in cuts
                if any(abs(e["t_start"] - c) < 0.2 or abs(e["t_end"] - c) < 0.2 for e in inserts)
            )
            at_zoom = sum(1 for c in cuts if any(abs(e["t_start"] - c) < 0.2 or abs(e["t_end"] - c) < 0.2 for e in zooms))
            under_one = sum(1 for s in shots if s < 1.0)
            totals[name].update(cuts=len(cuts), at_insert=at_insert, at_zoom=at_zoom, zooms=len(zooms))
            shot_pool[name].extend(shots)
            print(
                f"| {reel_id} | {name} | {'measured' if reel['measured'] else 'meta'} | {log['duration']:.1f} | {len(cuts)} | "
                f"{60 * len(cuts) / log['duration']:.1f} | {meta['median_shot']} | {quartiles(shots)} | "
                f"{100 * under_one / len(shots):.0f}% | {meta['cuts_first_3s']} | {at_insert} | {at_zoom} | {meta.get('loudness_lufs')} |"
            )
    print()
    for name, t in totals.items():
        pool = shot_pool[name]
        print(
            f"- {name}: {t['cuts']} cuts, median shot {median(pool)} s (IQR {quartiles(pool)}), "
            f"{100 * t['at_insert'] / max(t['cuts'], 1):.0f}% of cuts open/close a logged insert, "
            f"{t['zooms']} zoom events, {t['at_zoom']} cuts at a zoom"
        )
    print()


NO_MUSIC = re.compile(r"no (clear |continuous |beat-driven )?music|music bed: not confirmed|no background music|unscored", re.I)


def music_bed(reel) -> str:
    """'bed', 'none' or 'partial' from the audio_music / other records of one reel."""
    records = [
        e for e in reel["log"]["events"]
        if e["category"] == "audio_music" or (e["category"] == "other" and "music" in e["subtype"].lower())
    ]
    absent = [e for e in records if NO_MUSIC.search(e["subtype"] + " " + e["description"][:120])]
    present = [e for e in records if e not in absent]
    if present and absent:
        return "partial"
    return "bed" if present else "none"


def print_audio(reels):
    print("## Audio\n")
    print("| archetype | SFX records | SFX/min | reels with SFX | reels with SFX in first 5 s | music bed: full / partial / none | median LUFS |")
    print("|---|---|---|---|---|---|---|")
    for name, ids in ARCHETYPES.items():
        sfx = [(i, e) for i in ids for e in reels[i]["log"]["events"] if e["category"] == "audio_sfx"]
        minutes = sum(reels[i]["log"]["duration"] for i in ids) / 60
        early = len({i for i, e in sfx if e["t_start"] < 5})
        beds = Counter(music_bed(reels[i]) for i in ids)
        lufs = [reels[i]["meta"].get("loudness_lufs") for i in ids if reels[i]["meta"].get("loudness_lufs") is not None]
        print(
            f"| {name} | {len(sfx)} | {len(sfx) / minutes:.2f} | {len({i for i, _ in sfx})}/{len(ids)} | {early} | "
            f"{beds['bed']} / {beds['partial']} / {beds['none']} | {median(lufs, 1)} |"
        )
    print()
    for name in TALKING:
        print(f"- {name} music bed: " + ", ".join(f"{i}={music_bed(reels[i])}" for i in ARCHETYPES[name]))
    print()


def print_caption_rate(reels):
    """Emphasis keywords per minute, only from reels whose log has one record per caption phrase."""
    print("## Caption density (reels logged per phrase, >= 10 caption_emphasis records)\n")
    rates = []
    for name in TALKING:
        for reel_id in ARCHETYPES[name]:
            log = reels[reel_id]["log"]
            n = sum(1 for e in log["events"] if e["category"] == "caption_emphasis")
            if n >= 10:
                words = len(reels[reel_id]["transcript"]["words"]) if reels[reel_id]["transcript"] else None
                rates.append(60 * n / log["duration"])
                per_word = f", one emphasis per {words / n:.1f} spoken words" if words else ""
                print(f"- {reel_id}: {n} emphasis phrases, {60 * n / log['duration']:.1f}/min{per_word}")
    print(f"- median {median(rates, 1)} emphasis phrases per minute\n")
    kinds = Counter()
    for reel in reels.values():
        for e in reel["log"]["events"]:
            if e["category"] != "audio_sfx":
                continue
            text = (e["subtype"] + " " + e["description"]).lower()
            if "bleep" in text or "beep" in text or "censor" in text:
                kinds["censor bleep 1 kHz"] += 1
            elif "bloop" in text or "pop" in text and "hz" in text and "740" in text:
                kinds["bloop pop ~700-750 Hz"] += 1
            elif "boom" in text or "sub" in text or "bass" in text or "ta-dum" in text:
                kinds["low boom / sub drop"] += 1
            elif "click" in text or "tick" in text:
                kinds["click / tick"] += 1
            elif "swish" in text or "whoosh" in text:
                kinds["swish / whoosh"] += 1
            elif "gliss" in text or "rising" in text or "riser" in text or "arpeggio" in text:
                kinds["rising shimmer / arpeggio"] += 1
            elif "pop" in text:
                kinds["soft pop ~420 Hz"] += 1
            else:
                kinds["chime / ding / twinkle"] += 1
    print("SFX kinds (keyword-classified): " + ", ".join(f"{k} {v}" for k, v in kinds.most_common()) + "\n")


QUOTED = re.compile(r"['\"]([^'\"]+)['\"]")


def print_keyword_sync(reels):
    """How far ahead of the spoken keyword a two-tier caption record starts (record t_start vs word start)."""
    print("## Lead-line lead time (caption_emphasis records shaped 'lead' / 'KEYWORD', matched to transcript)\n")
    offsets = []
    for name in TALKING:
        for reel_id in ARCHETYPES[name]:
            transcript = reels[reel_id]["transcript"]
            if not transcript:
                continue
            words = [(w["start"], re.sub(r"[^a-z0-9]", "", w["word"].lower())) for w in transcript["words"]]
            for e in reels[reel_id]["log"]["events"]:
                if e["category"] != "caption_emphasis" or "/" not in e["subtype"]:
                    continue
                parts = QUOTED.findall(e["subtype"])
                if len(parts) < 2:
                    continue
                keyword = re.sub(r"[^a-z0-9]", "", parts[1].split()[0].lower())
                if not keyword:
                    continue
                candidates = [s for s, w in words if w == keyword and -0.5 < s - e["t_start"] < 2.5]
                if candidates:
                    offsets.append(round(candidates[0] - e["t_start"], 2))
    if offsets:
        print(f"- n={len(offsets)}, keyword spoken a median {median(offsets)} s after the lockup record starts (IQR {quartiles(offsets)})\n")


def print_per_reel_counts(reels):
    print("## Per-reel event counts (talking reels)\n")
    keys = ["caption_emphasis", "caption_lead", "face_drawing", "annotation_arrow_label", "macro_closeup",
            "photo_or_screenshot_insert", "other_person_face", "product_insert", "sticker_emoji_sparkle", "audio_sfx"]
    print("| id | " + " | ".join(keys) + " |")
    print("|---|" + "---|" * len(keys))
    for name in TALKING:
        for reel_id in ARCHETYPES[name]:
            counts = Counter(e["category"] for e in reels[reel_id]["log"]["events"])
            print(f"| {reel_id} | " + " | ".join(str(counts[k]) for k in keys) + " |")
    print()


def main(argv):
    creator = Path(argv[1])
    cache = Path(argv[argv.index("--cache") + 1]) if "--cache" in argv else None
    reels = load(creator, cache)
    assigned = {i for ids in ARCHETYPES.values() for i in ids}
    missing = set(reels) - assigned
    if missing:
        sys.exit(f"unassigned reels: {sorted(missing)}")
    print_archetypes(reels)
    print_frequency(reels)
    print_structure(reels)
    print_caption_positions(reels)
    print_emphasis_colours(reels)
    print_caption_rate(reels)
    print_keyword_sync(reels)
    print_per_reel_counts(reels)
    classify_cuts(reels)
    print_audio(reels)


if __name__ == "__main__":
    main(sys.argv)
