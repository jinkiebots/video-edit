"""Build a CapCut desktop (macOS) draft from a clip plus captions, using pycapcut.

pycapcut on its own writes draft_content.json plus a template draft_meta_info.json
(the JianYing/Windows layout). CapCut for macOS 9.x reads draft_info.json and, in
recent builds, a nested Timelines/<main_timeline_id>/draft_info.json. The
``layout`` argument selects which of these to write:

- "pycapcut": pycapcut's own output, unchanged.
- "root": draft_info.json at the draft root, with a filled-in draft_meta_info.json.
- "nested": "root" plus Timelines/project.json, Timelines/<id>/draft_info.json and
  timeline_layout.json, mirroring drafts that CapCut 9.5+ writes itself.

Usage:
    .venv/bin/python -I scripts/capcut_draft.py <draft_name> <clip.mp4> [--layout nested]
"""

import argparse
import json
import os
import sys
import time
import uuid
from dataclasses import dataclass
from typing import List, Sequence

import pycapcut as cc
from pycapcut import KeyframeProperty, trange

DEFAULT_DRAFT_ROOT = os.path.expanduser(
    "~/Movies/CapCut/User Data/Projects/com.lveditor.draft"
)
MAC_PLATFORM = {
    "os": "mac",
    "os_version": "",
    "app_id": 359289,
    "app_version": "9.7.1",
    "app_source": "cc",
}


@dataclass
class Caption:
    text: str
    start: str  # pycapcut time string, e.g. "0s" or "2.5s"
    duration: str


def build_draft(
    draft_name: str,
    clip_path: str,
    captions: Sequence[Caption],
    *,
    draft_root: str = DEFAULT_DRAFT_ROOT,
    layout: str = "nested",
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
    punch_in_scale: float = 1.25,
) -> str:
    """Write a new draft folder and return its path. Refuses to overwrite."""
    if layout not in ("pycapcut", "root", "nested"):
        raise ValueError(f"unknown layout {layout!r}")
    clip_path = os.path.abspath(clip_path)

    folder = cc.DraftFolder(draft_root)
    script = folder.create_draft(draft_name, width, height, fps, allow_replace=False)
    draft_path = os.path.join(draft_root, draft_name)

    script.add_track(cc.TrackType.video)
    script.add_track(cc.TrackType.text)

    material = cc.VideoMaterial(clip_path)
    clip_seconds = material.duration / 1_000_000
    video = cc.VideoSegment(material, trange("0s", f"{clip_seconds}s"))
    # Zoom punch-in: hold 1.0 for the first second, push in over half a second.
    for prop in (KeyframeProperty.scale_x, KeyframeProperty.scale_y):
        video.add_keyframe(prop, "0s", 1.0)
        video.add_keyframe(prop, "1s", 1.0)
        video.add_keyframe(prop, "1.5s", punch_in_scale)
    script.add_segment(video)

    style = cc.TextStyle(size=10.0, bold=True, color=(1.0, 1.0, 1.0), align=1,
                         auto_wrapping=True, max_line_width=0.8)
    border = cc.TextBorder(color=(0.0, 0.0, 0.0), width=40.0)
    # transform_y is in half-canvas units; negative moves down.
    lower_middle = cc.ClipSettings(transform_y=-0.55)
    for caption in captions:
        script.add_segment(cc.TextSegment(
            caption.text, trange(caption.start, caption.duration),
            style=style, border=border, clip_settings=lower_middle,
        ))

    if layout == "pycapcut":
        script.save()
        return draft_path

    content = json.loads(script.dumps())
    now_us = int(time.time() * 1_000_000)
    draft_id = str(uuid.uuid4()).upper()
    timeline_id = str(uuid.uuid4()).upper()
    content.update({
        "id": timeline_id if layout == "nested" else draft_id,
        "name": "",
        "platform": MAC_PLATFORM,
        "last_modified_platform": MAC_PLATFORM,
        "create_time": now_us // 1_000_000,
        "update_time": now_us // 1_000_000,
    })
    content["canvas_config"].setdefault("background", None)

    _write_json(os.path.join(draft_path, "draft_info.json"), content)
    _write_meta(draft_path, draft_root, draft_name, draft_id, content, material, now_us)

    if layout == "nested":
        timelines = os.path.join(draft_path, "Timelines")
        os.makedirs(os.path.join(timelines, timeline_id))
        _write_json(os.path.join(timelines, timeline_id, "draft_info.json"), content)
        _write_json(os.path.join(timelines, "project.json"), {
            "config": {"color_space": -1, "hdr_vivid": False, "mixed_track_mode_on": False,
                       "render_index_track_mode_on": False, "use_float_render": False},
            "create_time": now_us,
            "id": str(uuid.uuid4()).upper(),
            "main_timeline_id": timeline_id,
            "timelines": [{"create_time": now_us, "id": timeline_id, "is_marked_delete": False,
                           "name": "Timeline 01", "update_time": now_us}],
            "update_time": now_us,
            "version": 0,
        })
        _write_json(os.path.join(draft_path, "timeline_layout.json"), {
            "dockItems": [{"dockIndex": 0, "ratio": 1, "timelineIds": [timeline_id],
                           "timelineNames": ["Timeline 01"]}],
            "layoutOrientation": 1,
        })
    return draft_path


def _write_meta(draft_path, draft_root, draft_name, draft_id, content, material, now_us):
    meta_path = os.path.join(draft_path, "draft_meta_info.json")
    with open(meta_path, encoding="utf-8") as f:
        meta = json.load(f)
    meta.update({
        "draft_id": draft_id,
        "draft_name": draft_name,
        "draft_fold_path": draft_path,
        "draft_root_path": draft_root,
        "draft_cover": "",
        "tm_draft_create": now_us,
        "tm_draft_modified": now_us,
        "tm_duration": content["duration"],
        "draft_timeline_materials_size_": os.path.getsize(material.path),
    })
    for group in meta.get("draft_materials", []):
        if group.get("type") == 0:
            group["value"] = [{
                "create_time": now_us // 1_000_000,
                "duration": material.duration,
                "extra_info": os.path.basename(material.path),
                "file_Path": material.path,
                "height": material.height,
                "id": str(uuid.uuid4()),
                "import_time": now_us // 1_000_000,
                "import_time_ms": now_us,
                "item_source": 1,
                "md5": "",
                "metetype": "video",
                "roughcut_time_range": {"duration": material.duration, "start": 0},
                "sub_time_range": {"duration": -1, "start": -1},
                "type": 0,
                "width": material.width,
            }]
    _write_json(meta_path, meta)


def _write_json(path: str, data) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)


def main(argv: List[str]) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("draft_name")
    parser.add_argument("clip")
    parser.add_argument("--layout", default="nested", choices=["pycapcut", "root", "nested"])
    parser.add_argument("--draft-root", default=DEFAULT_DRAFT_ROOT)
    args = parser.parse_args(argv)
    captions = [Caption("FIRST CAPTION", "0s", "2.5s"), Caption("second caption", "2.5s", "2.5s")]
    print(build_draft(args.draft_name, args.clip, captions,
                      draft_root=args.draft_root, layout=args.layout))


if __name__ == "__main__":
    main(sys.argv[1:])
