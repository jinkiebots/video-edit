# Guardrails

Rules every script and skill step in this repo must follow. They come from the "avoid" findings in
`reference/oss-review.md`. Each rule is followed by the reason for it.

## Data leaving the machine

1. **Never upload source or reference media, audio, frames, or transcripts to a third-party service
   (fal.ai, ElevenLabs, Gemini, VideoDB, Pixabay/Pexels, OSS/COS buckets).** Creator footage is
   private, and every one of these is a paid account plus a data-retention policy we haven't vetted.
2. **The only exception is CapCut web, and only when the user explicitly chooses it for that
   session.** The user decides to hand their media to CapCut; a script never decides that.
3. **Transcribe locally only (faster-whisper, whisper.cpp, mlx).** ElevenLabs Scribe and
   `capcut-cli --cloud` both upload full audio, and local whisper is good enough for word timing.
4. **No code path may read an API key for an upload service (`FAL_KEY`, `ELEVENLABS_API_KEY`,
   `GEMINI_API_KEY`, `ANTHROPIC_API_KEY` for `capcut-cli translate`), and no script writes keys to
   `.env`.** If no code reads the key, no code can send media, and no secret ends up beside commits.
5. **Fail closed. Without an explicit opt-in, local deterministic operations run and anything that
   would generate or upload refuses.** This is ECC's pattern, and it keeps a missing flag from
   becoming a silent upload.

## Code provenance

6. **Copy code only from repos whose own LICENSE file is MIT, Apache-2.0, or BSD. Check that file,
   not the README or a registry badge.** With no licence, all rights are reserved.
7. **Never copy, vendor, or depend on pyCapCut, CutClaw, or remotion-dev/skills.** None of them
   has a LICENSE file. CutClaw's paper is CC BY-NC-SA.
8. **Anything borrowed goes under `scripts/borrowed/<source>/` with the upstream LICENSE and a
   header giving the origin URL, commit SHA, original path, and modifications.** MIT and Apache
   require attribution, and the SHA makes it auditable.
9. **Treat `vendor/research/` as read-only and never commit it.** These are third-party clones with
   their own `.git`, and `git add .` would stage them as embedded repos.

## Rendering stack

10. **No Remotion (rendering, captions, or `npx remotion`).** Its licence is source-available, a
    paid Company License applies above 3 people, and client rendering has mandatory telemetry.
11. **Render with local ffmpeg + Pillow. Check `ffmpeg -filters` before using `subtitles`/`ass`,
    `drawtext`, or `zscale`.** The Homebrew build here has no libass, freetype/drawtext, or zimg.
    Burn captions as PNG overlays and refuse HDR sources rather than mis-render them.
12. **Never execute prebuilt binaries shipped inside a repo (for example capcut-mate's 75 MB
    `tools/ffprobe`).** Their provenance is unverifiable. Use the system ffmpeg/ffprobe.
13. **Never fetch tools or models implicitly (`npx`, `curl | sh`, `setup.sh` wheel pulls, model
    auto-downloads). Download each file deliberately, after the user approves it, from its
    canonical source, for example YuNet from `opencv/opencv_zoo`.** Implicit fetches pull
    unpinned, unreviewed code.

## CapCut drafts

14. **No `capcut-cli --cloud` (caption or translate), and nothing that replays captured CapCut
    request headers or signatures.** That impersonates the desktop app to ByteDance's API and
    likely breaks CapCut's terms.
15. **No vendor-hosted draft services. Don't run capcut-mate or VectCutAPI with their default
    `DRAFT_URL`/`DOWNLOAD_URL`/`DRAFT_DOMAIN` (`capcut-mate.jcaigc.cn`, `install-ai-guider.top`,
    `open.capcutapi.top`).** Those defaults send drafts and media to unknown remote hosts.
16. **Check the installed CapCut desktop version before writing a draft.** 10.x reportedly rejects
    tool-written drafts as corrupted.
17. **On CapCut 9.2.8+ (macOS), write the timeline copy `Timelines/<id>/draft_info.json`, not just
    the root draft files.** The app reads the timeline copy and silently ignores a root-only write.
18. **Seed a new draft from a real app-created project (template), and write only that copy.** This
    is the most reliable recipe, and it doesn't depend on reverse-engineered defaults.
19. **Never overwrite an existing draft. Validate the draft name, write atomically, keep a `.bak`,
    and refuse while CapCut has the project open.** A half-written or clobbered draft destroys the
    user's own edits.
20. **Never commit fixture bundles or drafts exported by capcut-cli ≤ 0.17.2.** They contain
    device identifiers.

## Repository hygiene

21. **Never commit media (`*.mp4`, `*.mov`, `*.wav`, stills), `renders/`, `sources/`, cookies, or
    `.env`.** These hold creator content, personal data, and secrets.
22. **Never let ffmpeg write over its own input, and never `rm -rf` a media folder.** Both destroy
    the source irrecoverably. This idea comes from claude-video's preflight hook; we don't copy the
    hook itself.
