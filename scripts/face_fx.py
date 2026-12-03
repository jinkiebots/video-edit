"""Render face-tracked explainer effects (her drawing and insert vocabulary) onto a clip.

Pairs with scripts/face_track.py. All geometry in a plan is given in ANCHOR-frame pixel
coordinates and follows the face via the per-frame similarity transforms. Output has no
captions on purpose: captions are added on top (CapCut, or scripts/render_edit.py).

Event types (all times in seconds, source timeline):
  dotted_path   {points, t_start, t_draw, t_end, closed, color, dot, gap, start_dot}
                Dots appear progressively along the path over t_draw seconds (draw-on),
                starting with a larger start dot. Mirrors the dotted triangle in
                R28 13.5-16.9 and R29 17.6-20.0.
  fill_poly     {points, t_start, t_fade, t_end, color, alpha}  soft translucent fill.
  paint_blush   {center, radius:[rx,ry], angle, t_start, t_fade, t_end, color, alpha, panel}
                Soft elliptical gradient that reads as blush on skin.
  arrow         {points (curve control points), t_start, t_draw, t_end, color, width, head}
                Curved stroke drawn on along its length, arrowhead appears at the end
                (R32 4.45-4.8, R25, R11 17.2).
  sparkle       {points, t_start, t_end, color, size}  twinkling 4-point stars.
  macro         {center, zoom, t_start, t_end}  tracked close-up crop of the composited
                frame, cut in and out hard (her macro_closeup inserts).
  card          {t_start, t_end, still_time, crop, background, ink, panels:[{box, label, sublabel,
                paints:[{center, radius, angle, alpha, color}]}]}  full-frame cream comparison
                card with rounded photo panels cut from a still of the clip, blush multiplied
                onto the skin, dark-brown labels (R28 33.4, R29 38.7). Put the
                two-tier heading on top in CapCut, in the caption font, dark brown, no shadow.
  skin_blush    {center, radius, angle, alpha, color, t_start, t_fade, t_end}  blush multiplied onto
                the tracked live face (split-face hook, R26 0.5).
  mark          {kind: x|check, center, size, color, width, t_start, t_end}  pops in.
  dotted_oval   {center, radius, angle, t_start, t_draw, t_end, color, dot, gap}  zone ring.
  label         {text, at, size, color, leader:[curve points], t_start, t_end}  tiny label + leader.
  inset         {t_start, t_end, box, still_time | image, crop, paints, lines, marks}  square diagram cut
                from a still, pasted over the chest with a soft shadow (R26 17-22).
  plan "freezes": [{t_start, t_end, source_time}]  hold one source frame (a pause on the face) while
                voice and graphics continue (R26 0.5-2.9, 14.5-17.1, 22.2-23.5, 38.0-39.3).
  plan "tame": [{t_start, t_end, center, radius, feather, darken, saturation}]  output-space soft
                region darkened/desaturated (a bright background object stealing focus).
  plan "track_segments": [{track, t_start, t_end}]  use another tracker run (its own anchor
                coordinates) for that stretch, e.g. a hook tracked from a different anchor.
  arrow "dash"  [on, off] px makes a dashed arrow (R12 22.5, R27 18.6).
  compare       {t_start, t_end, center, panels:[{name, label, label_color}], divider}
                Side-by-side split of the live face; paint_blush events with a matching
                "panel" draw only into that panel (before/after, low vs lifted).

Usage: .venv/bin/python -I scripts/face_fx.py PLAN.json
PLAN.json: {"source", "track", "output", "audio_stream": "0:a:0", "events": [...],
            "sfx": [{"file", "t", "gain_db"}], "supersample": 2}
"""

import json
import math
import subprocess
import sys
from pathlib import Path

import cv2
import numpy
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
WIDTH, HEIGHT = 1080, 1920
FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"
SHADOW_OPACITY = 0.25
FONT_LABEL = str(Path.home() / "Library/Fonts/helvetica-rounded-bold-5871d05ead8de.otf")


def grade_suffix(plan):
    """Optional ffmpeg colour grade applied to every decoded frame and still (plan["grade"])."""
    return f",{plan['grade']}" if plan.get("grade") else ""


def graded(rgb, plan):
    """plan["grade_params"]: numeric grade fitted to a reference by scripts/fit_grade.py."""
    if not plan.get("grade_params"):
        return rgb
    from fit_grade import apply_grade
    return apply_grade(rgb, plan["grade_params"])


def hex_rgba(value: str, alpha: float = 1.0):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4)) + (int(255 * alpha),)


def apply(transform, point):
    a, b, tx, c, d, ty = transform
    return a * point[0] + b * point[1] + tx, c * point[0] + d * point[1] + ty


def scale_of(transform):
    return math.hypot(transform[0], transform[3])


def ease_out(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def polyline_samples(points, closed, spacing):
    path = list(points) + ([points[0]] if closed else [])
    samples, carry = [], 0.0
    for (x0, y0), (x1, y1) in zip(path, path[1:]):
        length = math.hypot(x1 - x0, y1 - y0)
        position = carry
        while position <= length:
            f = position / length if length else 0
            samples.append((x0 + (x1 - x0) * f, y0 + (y1 - y0) * f))
            position += spacing
        carry = position - length
    return samples


def bezier(points, steps=60):
    """Quadratic/cubic Bezier through control points (2-4 points)."""
    result = []
    n = len(points) - 1
    for i in range(steps + 1):
        t = i / steps
        x = y = 0.0
        for k, (px, py) in enumerate(points):
            coefficient = math.comb(n, k) * (1 - t) ** (n - k) * t ** k
            x += coefficient * px
            y += coefficient * py
        result.append((x, y))
    return result


def active(event, t):
    return event["t_start"] <= t < event["t_end"]


def draw_dotted(draw, event, t, transform, s):
    progress = ease_out((t - event["t_start"]) / max(event.get("t_draw", 0.6), 1e-3))
    points = [apply(transform, p) for p in event["points"]]
    k = scale_of(transform)
    samples = polyline_samples(points, event.get("closed", True), event.get("gap", 15) * k)
    shown = samples[: max(1, int(len(samples) * progress))]
    color = hex_rgba(event.get("color", "#FFFFFF"))
    r = event.get("dot", 3.2) * k * s
    for x, y in shown:
        draw.ellipse((x * s - r, y * s - r, x * s + r, y * s + r), fill=color)
    if event.get("start_dot", True):
        x, y = points[0]
        big = r * 2.2
        draw.ellipse((x * s - big, y * s - big, x * s + big, y * s + big), fill=hex_rgba(event.get("start_color", "#FFF4D6")))


def draw_fill(layer, event, t, transform, s):
    fade = ease_out((t - event["t_start"]) / max(event.get("t_fade", 0.3), 1e-3))
    points = [(x * s, y * s) for x, y in (apply(transform, p) for p in event["points"])]
    shape = Image.new("L", layer.size, 0)
    ImageDraw.Draw(shape).polygon(points, fill=int(255 * event.get("alpha", 0.35) * fade))
    shape = shape.filter(ImageFilter.GaussianBlur(event.get("feather", 2) * s))
    tint = Image.new("RGBA", layer.size, hex_rgba(event.get("color", "#F48FB1")))
    tint.putalpha(shape)
    layer.alpha_composite(tint)


def draw_blush(layer, event, t, transform, s):
    fade = ease_out((t - event["t_start"]) / max(event.get("t_fade", 0.3), 1e-3))
    cx, cy = apply(transform, event["center"])
    k = scale_of(transform)
    rx, ry = (v * k * s for v in event["radius"])
    size = int(max(rx, ry) * 2.6)
    blob = Image.new("L", (size, size), 0)
    ImageDraw.Draw(blob).ellipse((size / 2 - rx, size / 2 - ry, size / 2 + rx, size / 2 + ry),
                                 fill=int(255 * event.get("alpha", 0.45) * fade))
    blob = blob.filter(ImageFilter.GaussianBlur(min(rx, ry) * 0.45))
    blob = blob.rotate(event.get("angle", 0), resample=Image.BICUBIC)
    tint = Image.new("RGBA", (size, size), hex_rgba(event.get("color", "#EE7A93")))
    tint.putalpha(blob)
    layer.alpha_composite(tint, (int(cx * s - size / 2), int(cy * s - size / 2)))


def draw_arrow(draw, event, t, transform, s):
    progress = ease_out((t - event["t_start"]) / max(event.get("t_draw", 0.35), 1e-3))
    curve = [apply(transform, p) for p in bezier(event["points"], steps=240)]
    k = scale_of(transform)
    count = max(2, int(len(curve) * progress))
    shown = [(x * s, y * s) for x, y in curve[:count]]
    width = int(event.get("width", 5) * k * s)
    color = hex_rgba(event.get("color", "#FFFFFF"))
    dash = event.get("dash")
    if dash:
        on, off = (v * k * s for v in dash)
        travelled = 0.0
        for (x0, y0), (x1, y1) in zip(shown, shown[1:]):
            if travelled % (on + off) < on:
                draw.line([(x0, y0), (x1, y1)], fill=color, width=width)
            travelled += math.hypot(x1 - x0, y1 - y0)
    else:
        draw.line(shown, fill=color, width=width, joint="curve")
        for x, y in (shown[0], shown[-1]):
            draw.ellipse((x - width / 2, y - width / 2, x + width / 2, y + width / 2), fill=color)
    if progress >= 0.98 and event.get("head", 26) > 0:
        (x0, y0), (x1, y1) = shown[-20], shown[-1]
        angle = math.atan2(y1 - y0, x1 - x0)
        head = event.get("head", 26) * k * s
        for side in (-1, 1):
            hx = x1 - head * math.cos(angle + side * 0.5)
            hy = y1 - head * math.sin(angle + side * 0.5)
            draw.line([(x1, y1), (hx, hy)], fill=color, width=width)
            draw.ellipse((hx - width / 2, hy - width / 2, hx + width / 2, hy + width / 2), fill=color)


def draw_sparkles(draw, event, t, transform, s):
    k = scale_of(transform)
    for index, point in enumerate(event["points"]):
        phase = (t - event["t_start"]) * 5 + index * 1.7
        twinkle = 0.55 + 0.45 * math.sin(phase)
        appear = ease_out((t - event["t_start"] - index * 0.08) / 0.15)
        size = event.get("size", 22) * k * s * twinkle * appear
        if size < 1:
            continue
        x, y = apply(transform, point)
        x, y = x * s, y * s
        thin = size * 0.22
        star = [(x, y - size), (x + thin, y - thin), (x + size, y), (x + thin, y + thin),
                (x, y + size), (x - thin, y + thin), (x - size, y), (x - thin, y - thin)]
        draw.polygon(star, fill=hex_rgba(event.get("color", "#FFFFFF")))


def rotation_degrees(transform):
    return math.degrees(math.atan2(transform[3], transform[0]))


def draw_mark(draw, event, t, transform, s):
    """Small hand-drawn x or check that pops in (R26 0.9 / 1.5)."""
    pop = ease_out((t - event["t_start"]) / event.get("t_pop", 0.12))
    k = scale_of(transform)
    cx, cy = apply(transform, event["center"])
    size = event.get("size", 30) * k * s * (0.55 + 0.45 * pop)
    width = max(1, int(event.get("width", 4.5) * k * s))
    color = hex_rgba(event.get("color", "#F48FB1"))
    cx, cy = cx * s, cy * s
    if event.get("kind", "x") == "x":
        segments = [[(-0.5, -0.5), (0.5, 0.5)], [(0.5, -0.5), (-0.5, 0.5)]]
    else:
        segments = [[(-0.55, 0.05), (-0.15, 0.45), (0.6, -0.5)]]
    for segment in segments:
        points = [(cx + px * size, cy + py * size) for px, py in segment]
        draw.line(points, fill=color, width=width, joint="curve")
        for x, y in (points[0], points[-1]):
            draw.ellipse((x - width / 2, y - width / 2, x + width / 2, y + width / 2), fill=color)


def ellipse_points(center, radius, angle, count=72):
    cx, cy = center
    rx, ry = radius
    a = math.radians(angle)
    points = []
    for i in range(count):
        u = 2 * math.pi * i / count - math.pi / 2
        x, y = rx * math.cos(u), ry * math.sin(u)
        points.append((cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a)))
    return points


def draw_dotted_oval(draw, event, t, transform, s):
    ring = dict(event, points=ellipse_points(event["center"], event["radius"], event.get("angle", 0)),
                closed=True, start_dot=False)
    draw_dotted(draw, ring, t, transform, s)


def draw_label(layer, event, t, transform, s):
    """Tiny lowercase label with an optional thin leader arrow to a zone (R26 5.6, 8.0)."""
    if event.get("leader"):
        draw_arrow(ImageDraw.Draw(layer), {"points": event["leader"], "t_start": event["t_start"],
                                           "t_draw": event.get("t_draw", 0.2), "width": event.get("leader_width", 2.6),
                                           "head": event.get("leader_head", 11), "color": event.get("leader_color", "#FFFFFF")},
                   t, transform, s)
    fade = ease_out((t - event["t_start"] - event.get("text_delay", 0.1)) / 0.12)
    if fade <= 0:
        return
    k = scale_of(transform)
    font = ImageFont.truetype(event.get("font", FONT_LABEL), int(event.get("size", 36) * k * s))
    x, y = apply(transform, event["at"])
    text_layer = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    ImageDraw.Draw(text_layer).text((x * s, y * s), event["text"], font=font, anchor="mm",
                                    fill=(0, 0, 0, int(110 * fade)))
    text_layer = text_layer.filter(ImageFilter.GaussianBlur(3 * s))
    ImageDraw.Draw(text_layer).text((x * s, y * s), event["text"], font=font, anchor="mm",
                                    fill=hex_rgba(event.get("color", "#FFFFFF"), fade))
    layer.alpha_composite(text_layer)


def multiply_blobs(image, paints, fade_for=None):
    """Multiply soft blush shapes onto an RGB image (still or live frame)."""
    base = numpy.asarray(image.convert("RGB"), float) / 255
    for paint in paints:
        strength = paint.get("alpha", 0.5) * (fade_for(paint) if fade_for else 1)
        if strength <= 0:
            continue
        rx, ry = paint["radius"]
        size = int(max(rx, ry) * 5)
        blob = Image.new("L", (size, size), 0)
        ImageDraw.Draw(blob).ellipse((size / 2 - rx, size / 2 - ry, size / 2 + rx, size / 2 + ry), fill=255)
        blob = blob.filter(ImageFilter.GaussianBlur(min(rx, ry) * paint.get("softness", 0.7)))
        blob = blob.rotate(paint.get("angle", 0), resample=Image.BICUBIC)
        mask = Image.new("L", image.size, 0)
        mask.paste(blob, (int(paint["center"][0] - size / 2), int(paint["center"][1] - size / 2)))
        alpha = numpy.asarray(mask, float)[..., None] / 255 * strength
        tint = numpy.array(hex_rgba(paint.get("color", "#F08CB0"))[:3], float) / 255
        base = base * (1 - alpha) + base * tint * alpha
    return Image.fromarray((base.clip(0, 1) * 255).astype(numpy.uint8))


def live_blush(image, events, t, transform):
    """skin_blush events: blush multiplied onto the tracked live face."""
    k = scale_of(transform)
    turn = rotation_degrees(transform)
    paints = []
    for event in events:
        if event["type"] != "skin_blush" or not active(event, t):
            continue
        fade = ease_out((t - event["t_start"]) / max(event.get("t_fade", 0.3), 1e-3))
        rx, ry = event["radius"]
        paints.append(dict(event, center=apply(transform, event["center"]), radius=(rx * k, ry * k),
                           angle=event.get("angle", 0) - turn, alpha=event.get("alpha", 0.5) * fade))
    return multiply_blobs(image, paints) if paints else image


INSET_CACHE = {}


def draw_still_overlays(image, event):
    """Lines, arrows and marks drawn in still-frame coordinates onto an inset still."""
    s = 2
    layer = Image.new("RGBA", (image.width * s, image.height * s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    identity = [1, 0, 0, 0, 1, 0]
    for line in event.get("lines", []):
        draw_arrow(draw, dict(line, t_start=-10, t_draw=0.01), 0, identity, s)
    for mark in event.get("marks", []):
        draw_mark(draw, dict(mark, t_start=-10), 0, identity, s)
    image = image.convert("RGBA")
    image.alpha_composite(layer.resize(image.size, Image.LANCZOS))
    return image


def inset_image(event, plan):
    key = id(event)
    if key not in INSET_CACHE and event.get("image"):
        # An external picture (e.g. a RedNote face chart, as in R26 17-22): marks and lines are
        # drawn in the picture's own pixel coordinates, then it is cropped and scaled into the box.
        picture = draw_still_overlays(Image.open(event["image"]).convert("RGB"), event)
        x0, y0, x1, y1 = event["box"]
        crop = event.get("crop", (0, 0, picture.width, picture.height))
        INSET_CACHE[key] = picture.crop(tuple(crop)).resize((x1 - x0, y1 - y0), Image.LANCZOS)
    if key not in INSET_CACHE:
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-ss", str(event["still_time"]), "-i", plan["source"], "-frames:v", "1",
             "-vf", f"scale={WIDTH}:{HEIGHT}{grade_suffix(plan)}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
            capture_output=True, check=True).stdout
        still_rgb = graded(numpy.frombuffer(raw, numpy.uint8).reshape(HEIGHT, WIDTH, 3), plan)
        still = multiply_blobs(Image.fromarray(still_rgb), event.get("paints", []))
        still = draw_still_overlays(still, event)
        x0, y0, x1, y1 = event["box"]
        mask_spec = event.get("face_mask")
        if mask_spec:
            # Fade everything outside a soft face ellipse into a plain backing so it reads as a diagram.
            mask = Image.new("L", still.size, 0)
            (cx, cy), (rx, ry) = mask_spec["center"], mask_spec["radius"]
            ImageDraw.Draw(mask).ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=255)
            mask = mask.filter(ImageFilter.GaussianBlur(mask_spec.get("feather", 40)))
            backing = Image.new("RGB", still.size, hex_rgba(event.get("background", "#FBEFF2"))[:3])
            still = Image.composite(still.convert("RGB"), backing, mask)
        if event.get("brighten"):
            still = ImageEnhance.Brightness(still.convert("RGB")).enhance(event["brighten"])
        INSET_CACHE[key] = still.crop(tuple(event["crop"])).resize((x1 - x0, y1 - y0), Image.LANCZOS)
    return INSET_CACHE[key]


def paste_inset(image, event, t, plan):
    """Square diagram over the chest while she keeps talking (R26 17.0-21.9)."""
    picture = inset_image(event, plan)
    pop = ease_out((t - event["t_start"]) / event.get("t_pop", 0.14))
    scale = event.get("pop_from", 0.86) + (1 - event.get("pop_from", 0.86)) * pop
    w, h = int(picture.width * scale), int(picture.height * scale)
    x0, y0, x1, y1 = event["box"]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    left, top = int(cx - w / 2), int(cy - h / 2)
    border, radius = event.get("border", 0), event.get("corner", 0)
    shadow = Image.new("RGBA", image.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((left - border, top - border + 6, left + w + border, top + h + border + 6),
                                             radius=radius + border, fill=(0, 0, 0, 70))
    shadow = shadow.filter(ImageFilter.GaussianBlur(14))
    out = image.convert("RGBA")
    out.alpha_composite(shadow)
    if border:
        frame = Image.new("RGBA", image.size, (0, 0, 0, 0))
        ImageDraw.Draw(frame).rounded_rectangle((left - border, top - border, left + w + border, top + h + border),
                                                radius=radius + border, fill=(255, 255, 255, 255))
        out.alpha_composite(frame)
    photo = picture.resize((w, h), Image.LANCZOS).convert("RGBA")
    out.alpha_composite(rounded(photo, radius) if radius else photo, (left, top))
    return out.convert("RGB")


def overlay_for(events, t, transform, panel, s):
    layer = Image.new("RGBA", (WIDTH * s, HEIGHT * s), (0, 0, 0, 0))
    for event in events:
        if not active(event, t) or event.get("panel") not in (None, panel):
            continue
        kind = event["type"]
        if kind == "fill_poly":
            draw_fill(layer, event, t, transform, s)
        elif kind == "paint_blush":
            draw_blush(layer, event, t, transform, s)
        elif kind == "label":
            draw_label(layer, event, t, transform, s)
    draw = ImageDraw.Draw(layer)
    for event in events:
        if not active(event, t) or event.get("panel") not in (None, panel):
            continue
        kind = event["type"]
        if kind == "dotted_path":
            draw_dotted(draw, event, t, transform, s)
        elif kind == "arrow":
            draw_arrow(draw, event, t, transform, s)
        elif kind == "sparkle":
            draw_sparkles(draw, event, t, transform, s)
        elif kind == "mark":
            draw_mark(draw, event, t, transform, s)
        elif kind == "dotted_oval":
            draw_dotted_oval(draw, event, t, transform, s)
    return layer.resize((WIDTH, HEIGHT), Image.LANCZOS) if s > 1 else layer


def composite(frame, events, t, transform, panel, s):
    base = live_blush(Image.fromarray(frame), events, t, transform).convert("RGBA")
    layer = overlay_for(events, t, transform, panel, s)
    if SHADOW_OPACITY:
        alpha = layer.getchannel("A").filter(ImageFilter.GaussianBlur(2))
        shadow = Image.new("RGBA", layer.size, (0, 0, 0, 0))
        shadow.putalpha(alpha.point(lambda v: int(v * SHADOW_OPACITY)))
        base.alpha_composite(shadow, (0, 2))
    base.alpha_composite(layer)
    return base.convert("RGB")


def label_pill(image, text, center_x, top, color):
    font = ImageFont.truetype(FONT_BOLD, 58)
    draw = ImageDraw.Draw(image)
    box = draw.textbbox((0, 0), text, font=font)
    w, h = box[2] - box[0] + 56, box[3] - box[1] + 30
    x0, y0 = center_x - w / 2, top
    draw.rounded_rectangle((x0, y0, x0 + w, y0 + h), radius=h / 2, fill=hex_rgba(color))
    draw.text((center_x, y0 + h / 2), text, font=font, fill=(255, 255, 255, 255), anchor="mm")


def paint_still(image, paints):
    """Multiply soft blush shapes onto a still so they read as makeup, not stickers."""
    base = numpy.asarray(image.convert("RGB"), float) / 255
    for paint in paints:
        rx, ry = paint["radius"]
        size = int(max(rx, ry) * 5)
        blob = Image.new("L", (size, size), 0)
        ImageDraw.Draw(blob).ellipse((size / 2 - rx, size / 2 - ry, size / 2 + rx, size / 2 + ry), fill=255)
        blob = blob.filter(ImageFilter.GaussianBlur(min(rx, ry) * paint.get("softness", 0.55)))
        blob = blob.rotate(paint.get("angle", 0), resample=Image.BICUBIC)
        mask = Image.new("L", image.size, 0)
        mask.paste(blob, (int(paint["center"][0] - size / 2), int(paint["center"][1] - size / 2)))
        alpha = numpy.asarray(mask, float)[..., None] / 255 * paint.get("alpha", 0.5)
        tint = numpy.array(hex_rgba(paint.get("color", "#E46A7E"))[:3], float) / 255
        base = base * (1 - alpha) + base * tint * alpha
    return Image.fromarray((base.clip(0, 1) * 255).astype(numpy.uint8))


def rounded(image, radius):
    mask = Image.new("L", image.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, image.width - 1, image.height - 1), radius=radius, fill=255)
    out = Image.new("RGBA", image.size)
    out.paste(image, (0, 0), mask)
    return out


CARD_CACHE = {}


def card_frame(event, t, plan):
    """Her comparison card: cream page, rounded photo panels, dark-brown labels (R28 33.4)."""
    key = id(event)
    if key not in CARD_CACHE:
        stills = {}
        panels = []
        for panel in event["panels"]:
            when = panel.get("still_time", event.get("still_time"))
            if when not in stills:
                raw = subprocess.run(
                    ["ffmpeg", "-v", "error", "-ss", str(when), "-i", plan["source"], "-frames:v", "1",
                     "-vf", f"scale={WIDTH}:{HEIGHT}{grade_suffix(plan)}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                    capture_output=True, check=True).stdout
                stills[when] = Image.fromarray(graded(numpy.frombuffer(raw, numpy.uint8).reshape(HEIGHT, WIDTH, 3), plan))
            painted = paint_still(stills[when], panel.get("paints", []))
            panels.append(painted.crop(tuple(panel.get("crop", event["crop"]))))
        CARD_CACHE[key] = panels
    progress = (t - event["t_start"]) / max(event["t_end"] - event["t_start"], 1e-3)
    page = Image.new("RGBA", (WIDTH, HEIGHT), hex_rgba(event.get("background", "#FDF8F4")))
    draw = ImageDraw.Draw(page)
    ink = hex_rgba(event.get("ink", "#593F37"))
    label_font = ImageFont.truetype(event.get("label_font", FONT_LABEL), event.get("label_size", 44))
    sub_font = ImageFont.truetype(event.get("label_font", FONT_LABEL), event.get("sub_size", 25))
    push = 1 + event.get("push_in", 0.03) * progress
    for crop, panel in zip(CARD_CACHE[key], event["panels"]):
        x0, y0, x1, y1 = panel["box"]
        w, h = x1 - x0, y1 - y0
        zoomed = crop.resize((int(w * push), int(h * push)), Image.LANCZOS)
        left, top = (zoomed.width - w) // 2, (zoomed.height - h) // 2
        photo = zoomed.crop((left, top, left + w, top + h))
        page.alpha_composite(rounded(photo, event.get("corner", 26)), (x0, y0))
        center = (x0 + x1) / 2
        draw.text((center, y1 + event.get("label_gap", 62)), panel["label"], font=label_font, fill=ink, anchor="mm")
        if panel.get("sublabel"):
            draw.text((center, y1 + event.get("label_gap", 62) + 52), panel["sublabel"], font=sub_font, fill=ink, anchor="mm")
    return page.convert("RGB")


def build_camera(plan, fps, frame_count):
    """Smoothed virtual camera: per-frame (cx, cy, zoom) in source pixels.

    plan["camera"] = {"zoom": 1.35, "target": [540, 880], "smooth_s": 0.5,
                      "sources": [{"track", "point", "t_start", "t_end"}], "zoom_keys": [{"t", "zoom"}]}
    Each source maps an anchor-frame face point through its tracker run while that run is reliable;
    gaps are interpolated and the path is low-passed, so the crop behaves like a steady camera
    following the face rather than a rigid face lock.
    """
    config = plan.get("camera")
    if not config:
        return None
    known = {}
    for source in config["sources"]:
        transforms = json.loads(Path(source["track"]).read_text())["transforms"]
        for index in range(frame_count):
            t = index / fps
            if source["t_start"] <= t < source["t_end"] and index < len(transforms):
                known[index] = apply(transforms[index], source["point"])
    indices = sorted(known)
    xs = numpy.interp(range(frame_count), indices, [known[i][0] for i in indices])
    ys = numpy.interp(range(frame_count), indices, [known[i][1] for i in indices])
    window = max(1, int(config.get("smooth_s", 0.5) * fps)) | 1
    kernel = numpy.ones(window) / window
    pad = window // 2
    xs = numpy.convolve(numpy.pad(xs, pad, mode="edge"), kernel, mode="valid")
    ys = numpy.convolve(numpy.pad(ys, pad, mode="edge"), kernel, mode="valid")
    keys = sorted(config.get("zoom_keys", []), key=lambda key: key["t"])
    path = []
    for index in range(frame_count):
        zoom, target = config.get("zoom", 1.0), tuple(config.get("target", (WIDTH / 2, HEIGHT / 2)))
        for key in keys:
            if index / fps >= key["t"]:
                zoom, target = key["zoom"], tuple(key.get("target", target))
        path.append((float(xs[index]), float(ys[index]), zoom, target))
    return path


def crop_to(image, center, zoom, target=(WIDTH / 2, HEIGHT / 2), sharpen=50, radius=2.0):
    w, h = WIDTH / zoom, HEIGHT / zoom
    x0 = min(max(center[0] - target[0] / zoom, 0), WIDTH - w)
    y0 = min(max(center[1] - target[1] / zoom, 0), HEIGHT - h)
    image = image.crop((int(x0), int(y0), int(x0 + w), int(y0 + h))).resize((WIDTH, HEIGHT), Image.LANCZOS)
    return image.filter(ImageFilter.UnsharpMask(radius=radius, percent=sharpen, threshold=2)) if sharpen else image


def soften_background(frame, center, spec):
    """Blur, darken and desaturate everything outside a soft head ellipse plus the body below the chin.

    No segmentation model: the person mask is a feathered ellipse around the camera's face point
    (offset/radius in source px) joined to a band from the chin down, which is enough for a centred
    selfie and keeps the busy room from competing with the face.
    """
    cx, cy = center
    ox, oy = spec.get("head_offset", (0, -60))
    rx, ry = spec.get("head_radius", (300, 400))
    mask = numpy.zeros(frame.shape[:2], numpy.uint8)
    cv2.ellipse(mask, (int(cx + ox), int(cy + oy)), (int(rx), int(ry)), 0, 0, 360, 255, -1)
    body_top = int(cy + spec.get("body_from", 260))
    body_half = int(spec.get("body_half_width", 520))
    cv2.rectangle(mask, (int(cx - body_half), body_top), (int(cx + body_half), HEIGHT), 255, -1)
    feather = spec.get("feather", 61) | 1
    mask = cv2.GaussianBlur(mask, (0, 0), feather / 3).astype(numpy.float32)[..., None] / 255
    blurred = cv2.GaussianBlur(frame, (0, 0), spec.get("blur", 12)).astype(numpy.float32)
    grey = blurred.mean(axis=2, keepdims=True)
    saturation = spec.get("saturation", 0.7)
    background = (grey + (blurred - grey) * saturation) * spec.get("darken", 0.88)
    if spec.get("shift"):  # small RGB offset for the room only (e.g. remove a lavender cast)
        background = background + numpy.array(spec["shift"], numpy.float32)[None, None, :]
    out = frame.astype(numpy.float32) * mask + background * (1 - mask)
    return out.clip(0, 255).astype(numpy.uint8)


def add_grain(image, amount):
    array = numpy.asarray(image, numpy.float32)
    noise = numpy.random.default_rng().normal(0, 255 * amount, array.shape[:2])[..., None]
    return Image.fromarray((array + noise).clip(0, 255).astype(numpy.uint8))


def tame_region(image, spec):
    """Darken and desaturate a soft elliptical region of the output frame (e.g. a bright painting)."""
    array = numpy.asarray(image, numpy.float32)
    mask = numpy.zeros(array.shape[:2], numpy.uint8)
    (cx, cy), (rx, ry) = spec["center"], spec["radius"]
    cv2.ellipse(mask, (int(cx), int(cy)), (int(rx), int(ry)), 0, 0, 360, 255, -1)
    mask = cv2.GaussianBlur(mask, (0, 0), spec.get("feather", 150) / 3).astype(numpy.float32)[..., None] / 255
    if spec.get("blur"):
        array_blurred = cv2.GaussianBlur(array, (0, 0), spec["blur"])
    else:
        array_blurred = array
    grey = array_blurred.mean(axis=2, keepdims=True)
    tamed = (grey + (array_blurred - grey) * spec.get("saturation", 0.6)) * spec.get("darken", 0.7)
    return Image.fromarray((array * (1 - mask) + tamed * mask).clip(0, 255).astype(numpy.uint8))


def render_frame(frame, t, transform, plan, camera=None):
    image = render_view(frame, t, transform, plan, camera)
    for spec in plan.get("tame", []):
        if spec["t_start"] <= t < spec["t_end"]:
            image = tame_region(image, spec)
    return add_grain(image, plan["grain"]) if plan.get("grain") else image


def render_view(frame, t, transform, plan, camera=None):
    events, s = plan["events"], plan.get("supersample", 2)
    frame = graded(frame, plan)
    background = plan.get("background")
    if background and camera and any(start <= t < end for start, end in background.get("active", [[0, 1e9]])):
        frame = soften_background(frame, camera[:2], background)
    card = next((e for e in events if e["type"] == "card" and active(e, t)), None)
    if card:
        return card_frame(card, t, plan)
    compare = next((e for e in events if e["type"] == "compare" and active(e, t)), None)
    if compare:
        cx, _ = apply(transform, compare["center"])
        half = WIDTH // 2
        left = int(min(max(cx - half / 2, 0), WIDTH - half))
        out = Image.new("RGB", (WIDTH, HEIGHT))
        for index, panel in enumerate(compare["panels"]):
            rendered = composite(frame, events, t, transform, panel["name"], s)
            out.paste(rendered.crop((left, 0, left + half, HEIGHT)), (index * half, 0))
            label_pill(out, panel["label"], index * half + half / 2, compare.get("label_top", 250), panel["label_color"])
        draw = ImageDraw.Draw(out)
        draw.rectangle((half - 3, 0, half + 3, HEIGHT), fill=(255, 255, 255))
        return out
    image = composite(frame, events, t, transform, None, s)
    macro = next((e for e in events if e["type"] == "macro" and active(e, t)), None)
    if macro:
        zoom = macro["zoom"]
        if macro.get("ease_in"):
            zoom = 1 + (zoom - 1) * ease_out((t - macro["t_start"]) / macro["ease_in"])
        target = macro.get("target", (WIDTH / 2, HEIGHT / 2))
        image = crop_to(image, apply(transform, macro["center"]), zoom, target, macro.get("sharpen", 60),
                        macro.get("sharpen_radius", 2.0))
    elif camera:
        cx, cy, zoom, target = camera
        if zoom > 1.001:
            config = plan["camera"]
            image = crop_to(image, (cx, cy), zoom, target, config.get("sharpen", 50), config.get("sharpen_radius", 2.0))
    for inset in (e for e in events if e["type"] == "inset" and active(e, t)):
        image = paste_inset(image, inset, t, plan)
    return image


def mix_command(plan, video_only: Path, output: Path):
    command = ["ffmpeg", "-v", "error", "-y", "-i", str(video_only), "-i", plan["source"]]
    sfx = plan.get("sfx", [])
    for item in sfx:
        command += ["-i", item["file"]]
    parts = [f"[1:{plan.get('audio_stream', 'a:0').split(':', 1)[1]}]aresample=48000,aformat=channel_layouts=stereo[voice]"]
    labels = ["[voice]"]
    for index, item in enumerate(sfx):
        delay = int(item["t"] * 1000)
        parts.append(f"[{index + 2}:a]aresample=48000,aformat=channel_layouts=stereo,volume={item.get('gain_db', -10)}dB,adelay={delay}|{delay}[s{index}]")
        labels.append(f"[s{index}]")
    parts.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0:duration=first,alimiter=limit=0.89,loudnorm=I=-14:TP=-1.5:LRA=11[mix]")
    command += ["-filter_complex", ";".join(parts), "-map", "0:v", "-map", "[mix]",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(output)]
    return command


def transform_at(default, segments, index, fps):
    """Per-frame transform; track_segments let one stretch use a tracker run with its own anchor."""
    t = index / fps
    for start, end, transforms in segments:
        if start <= t < end:
            return transforms[min(index, len(transforms) - 1)]
    return default[min(index, len(default) - 1)]


STILL_CACHE = {}


def freeze_at(plan, t):
    """plan["freezes"] = [{"t_start", "t_end", "source_time"}]: hold that source frame for the span."""
    return next((f for f in plan.get("freezes", []) if f["t_start"] <= t < f["t_end"]), None)


def still_frame(plan, source_time):
    if source_time not in STILL_CACHE:
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-ss", str(source_time), "-i", plan["source"], "-frames:v", "1",
             "-vf", f"scale={WIDTH}:{HEIGHT}{grade_suffix(plan)}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
            capture_output=True, check=True).stdout
        STILL_CACHE[source_time] = numpy.frombuffer(raw, numpy.uint8).reshape(HEIGHT, WIDTH, 3)
    return STILL_CACHE[source_time]


def main() -> None:
    plan = json.loads(Path(sys.argv[1]).read_text())
    track = json.loads(Path(plan["track"]).read_text())
    fps = track["fps"]
    segments = [(seg["t_start"], seg["t_end"], json.loads(Path(seg["track"]).read_text())["transforms"])
                for seg in plan.get("track_segments", [])]
    output = Path(plan["output"])
    output.parent.mkdir(parents=True, exist_ok=True)
    video_only = output.with_suffix(".video.mp4")
    decoder = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", plan["source"], "-vf", f"fps={fps},scale={WIDTH}:{HEIGHT}{grade_suffix(plan)}",
         "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    encoder = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}",
         "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
         "-pix_fmt", "yuv420p", str(video_only)], stdin=subprocess.PIPE)
    frame_bytes = WIDTH * HEIGHT * 3
    camera = build_camera(plan, fps, len(track["transforms"]))
    index = 0
    while True:
        raw = decoder.stdout.read(frame_bytes)
        if len(raw) < frame_bytes:
            break
        frame = numpy.frombuffer(raw, numpy.uint8).reshape(HEIGHT, WIDTH, 3)
        frozen = freeze_at(plan, index / fps)
        if frozen is not None:
            # A freeze shows one held source frame (her "pause on the face") while the voice and the
            # graphics keep running; tracking and camera come from the held frame so drawings sit still.
            held = round(frozen["source_time"] * fps)
            frame = still_frame(plan, frozen["source_time"])
            transform = transform_at(track["transforms"], segments, held, fps)
            view = camera[min(held, len(camera) - 1)] if camera else None
        else:
            transform = transform_at(track["transforms"], segments, index, fps)
            view = camera[min(index, len(camera) - 1)] if camera else None
        encoder.stdin.write(render_frame(frame, index / fps, transform, plan, view).tobytes())
        index += 1
    encoder.stdin.close()
    encoder.wait()
    decoder.wait()
    subprocess.run(mix_command(plan, video_only, output), check=True)
    video_only.unlink()
    print(f"wrote {output} ({index} frames)")


if __name__ == "__main__":
    main()
