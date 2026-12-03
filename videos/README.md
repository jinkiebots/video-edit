# Reel project

Drop a raw clip in **raw videos/**, then tell Claude: "edit the new clip in videos into a reel".

| Folder | What goes in it |
|---|---|
| `raw videos/` | Raw talking-head clips (the input) |
| `editing style/` | Anything that describes the look you want: notes, rules ("no filters", "captions at the top"), a `brand.md` / `brand.json`, fonts, screenshots. Claude reads all of it. |
| `inspiration/` | Reels you like. Claude analyses each new one (cuts, pacing, captions, drawings, sounds) and folds it into the style. |
| `output videos/` | Finished reels land here when you say **final** |
| `ideas/`, `sounds/` | Optional: reel ideas and scripts, sound notes |

How an edit goes:
1. Claude reads `editing style/` and the analysis of `inspiration/` (it analyses new inspiration videos first).
2. It edits the newest unedited clip from `raw videos/`: face effects if the style uses them, then the cut, captions and sounds.
3. You approve each cut, caption and sound on the Reel Review page, and type **build preview** in Claude to see the draft.
4. Type **final**: the reel is saved to `output videos/`.

Duplicate this whole folder to start another project with the same rules: change what's in `editing style/` and `inspiration/` and the edits follow it.
`.reel-project.json` maps these roles to folder names, so you can rename folders as long as you update it. `.work/` holds working files and can be deleted.
