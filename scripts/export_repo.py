#!/usr/bin/env python3
"""Build the scrubbed copy of this project that goes to the private GitHub repo.

Usage: python3 scripts/export_repo.py [OUT_DIR]     (default ~/short-form-skill-repo)

What it does:
- Copies the skill (code, plans, styles, docs, synthesised sounds), the brand file and fonts, and the parts of
  ~/Desktop/videos that are the user's own work (ideas, scripts, how-to, sounds list, finished reels).
- Never copies the reference creator's reels, transcripts or sound clips, RedNote images, CapCut library audio,
  renders, models or downloaded tools. Those stay on this Mac.
- Applies the local, never-exported replacement list in .export_terms.json to every text file (names, handles,
  links and reel IDs become neutral labels), then fails if any of those terms remain.
Re-run it after changes, then commit and push from OUT_DIR. Files in OUT_DIR are replaced; its .git is kept.
"""
import json, re, shutil, sys
from pathlib import Path

HOME = Path.home()
SRC = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else HOME / "short-form-skill-repo"
VID = HOME / "Desktop" / "videos"
T = json.load(open(SRC / ".export_terms.json"))

TEXT = {".md", ".py", ".json", ".txt", ".sh", ".ts", ".js", ".html", ".css", ".yml", ".yaml", ".toml", ""}
SKIP = re.compile(r"(__pycache__|\.pyc$|\.DS_Store$|node_modules)")

README = """# short-form-skill

A Claude Code skill and toolkit for editing talking-head beauty clips into Reels and TikToks: freeze-frame pauses on
the face with drawn x/check marks, dashed lines, dotted ovals and arrows, a pulled-in face-chart inset, two-tier
captions and a light sound kit. No colour filters.

| Folder | What it is |
|---|---|
| `SKILL.md` | The editing playbook Claude follows |
| `HANDOFF.md` | Current state and open items |
| `scripts/` | Face tracking and the effects renderer (`face_fx.py`), previews, comparisons, `export_repo.py` (builds this repo) |
| `templates/plans/` | Effect plans; `IMG_4214_fx_v11.json` is the current best |
| `styles/`, `reference/style/` | The style guide and sound-kit notes the edits are measured against |
| `assets/sfx/` | Synthesised sound effects (original, safe to use) |
| `brand/` | Brand file for the reel-editor review flow, plus fonts (Poppins and Jellee, SIL OFL) |
| `videos/ideas/` | Reel ideas (living notes), voice guide and scripts |
| `videos/output videos/` | Finished reels |
| `videos/` | An example reel project (`README.md`, `.reel-project.json`, `editing style/STYLE.md`). Duplicate the pattern with `scripts/project.py init` |

Reference reels, transcripts, sound clips, third-party images and CapCut library audio are kept locally and are not
in this repo. The approve/reject review step uses the reel-editor skill:
https://github.com/nicolapocock/claude-reel-editor
"""

# (source, destination inside OUT)
items = [
    (SRC / "SKILL.md", "SKILL.md"), (SRC / "HANDOFF.md", "HANDOFF.md"),
    (SRC / "scripts", "scripts"), (SRC / "templates", "templates"), (SRC / "styles", "styles"),
    (SRC / "assets", "assets"),
    (SRC / "reference" / "guardrails.md", "reference/guardrails.md"),
    (SRC / "reference" / "oss-review.md", "reference/oss-review.md"),
    (SRC / "reference" / "IMG_4214-notes.md", "reference/IMG_4214-notes.md"),
    ((SRC / T["reel_dir"]).parent / "style-notes.md", "reference/style/style-notes.md"),
    ((SRC / T["reel_dir"]).parent / "sfx" / "README.md", "reference/style/sfx-kit.md"),
    (SRC / "tools" / "package.json", "tools/package.json"),
    (SRC / "tools" / "package-lock.json", "tools/package-lock.json"),
    (HOME / "reels" / "brand.md", "brand/brand.md"), (HOME / "reels" / "brand.json", "brand/brand.json"),
    (HOME / "reels" / "fonts", "brand/fonts"),
    (VID / "ideas", "videos/ideas"),
    (VID / "output videos", "videos/output videos"),
    (VID / "sounds" / "SOUNDS.md", "videos/sounds/SOUNDS.md"),
    (VID / "README.md", "videos/README.md"),
    (VID / ".reel-project.json", "videos/.reel-project.json"),
    (VID / "editing style" / "STYLE.md", "videos/editing style/STYLE.md"),
    (VID / "editing style" / "README.md", "videos/editing style/README.md"),
]
fix_names = [("reference creator.json", "reference.json"), ("voice-guide.md", "voice-guide.md")]

# reel IDs -> R01.., plus the short forms used in the notes (any 4+ char prefix of an ID)
ids = sorted(p.stem for p in (SRC / T["reel_dir"]).glob("*.mp4"))
code = {rid: f"R{i + 1:02d}" for i, rid in enumerate(ids)}
idre = re.compile(r"(?<![A-Za-z0-9_\-])D[defg][A-Za-z0-9_\-]{2,9}(?![A-Za-z0-9])")


def id_sub(m):
    tok = m.group(0)
    for head, tail in ((tok, ""), *((tok[:i], tok[i:]) for i in range(len(tok) - 1, 3, -1) if tok[i] == "-")):
        for rid, c in code.items():
            if rid.startswith(head) or head.startswith(rid):
                return c + tail
    return tok


def scrub(text):
    for pat in T["drop_url_patterns"]:
        text = re.sub(pat, "(link kept locally)", text)
    text = idre.sub(id_sub, text)
    for a, b in T["replace"]:
        text = text.replace(a, b)
    # capitalise the label at the start of a sentence, heading, list item or table cell
    text = re.sub(r"(^|[.!?]\s+|\n[#>*\- |]*\s*|\|\s*)the reference creator", lambda m: m.group(1) + "The reference creator", text)
    return text


def put(src, rel):
    for a, b in fix_names:
        rel = rel.replace(a, b)
    dst = OUT / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.suffix.lower() in TEXT:
        dst.write_text(scrub(src.read_text(errors="replace")))
    else:
        shutil.copy2(src, dst)


for p in OUT.iterdir() if OUT.exists() else []:
    if p.name != ".git":
        shutil.rmtree(p) if p.is_dir() else p.unlink()
OUT.mkdir(parents=True, exist_ok=True)
for src, rel in items:
    if not src.exists():
        print("skip (missing):", src); continue
    if src.is_dir():
        for f in sorted(src.rglob("*")):
            if f.is_file() and not SKIP.search(str(f)):
                put(f, f"{rel}/{f.relative_to(src).as_posix()}")
    else:
        put(src, rel)

(OUT / ".gitignore").write_text(
    "# Allowlist: ignore everything, then unignore the project's own files.\n*\n!*/\n"
    "!.gitignore\n!README.md\n!SKILL.md\n!HANDOFF.md\n!scripts/**\n!templates/**\n!styles/**\n!assets/**\n"
    "!reference/**\n!tools/package.json\n!tools/package-lock.json\n!brand/**\n!videos/**\n"
    "# Never: secrets, caches, other people's media.\n.env*\n*cookies*\n__pycache__/\n*.pyc\n.DS_Store\n"
    "node_modules/\n*.m4a\n*.webp\n")
(OUT / "README.md").write_text(README)

# leftover check: no term or reel ID may survive in any text file
bad = [a for a, _ in T["replace"] if a != "~"] + ids
hits = []
for f in OUT.rglob("*"):
    if f.is_file() and ".git" not in f.parts and f.suffix.lower() in TEXT:
        t = f.read_text(errors="replace")
        hits += [f"{f.relative_to(OUT)}: {w}" for w in bad if w.lower() in t.lower()]
if hits:
    sys.exit("TERMS LEFT:\n" + "\n".join(sorted(set(hits))[:40]))
n = sum(1 for f in OUT.rglob("*") if f.is_file() and ".git" not in f.parts)
print(f"exported {n} files to {OUT} (scrub check passed)")
