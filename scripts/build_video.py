import json
import math
import os
import re
import subprocess
from PIL import Image, ImageDraw, ImageFont


PALETTES = [
    {
        "sky_top": (34, 153, 238),
        "sky_bot": (135, 218, 255),
        "ground": (76, 187, 92),
        "ground_dark": (48, 142, 64),
        "accent": (255, 196, 20),
        "burst": (255, 82, 82),
        "sfx": "DHAMAKA!",
    },
    {
        "sky_top": (255, 138, 43),
        "sky_bot": (255, 214, 102),
        "ground": (64, 168, 158),
        "ground_dark": (38, 126, 118),
        "accent": (255, 245, 130),
        "burst": (255, 64, 129),
        "sfx": "BOING!",
    },
    {
        "sky_top": (118, 92, 245),
        "sky_bot": (196, 178, 255),
        "ground": (255, 179, 56),
        "ground_dark": (218, 138, 24),
        "accent": (92, 232, 180),
        "burst": (255, 92, 54),
        "sfx": "TWIST!",
    },
    {
        "sky_top": (22, 178, 166),
        "sky_bot": (148, 242, 224),
        "ground": (244, 114, 94),
        "ground_dark": (198, 78, 62),
        "accent": (255, 218, 68),
        "burst": (255, 196, 20),
        "sfx": "POP!",
    },
]


def get_audio_duration(audio_path: str) -> float:
    cmd = ["ffmpeg", "-i", audio_path, "-f", "null", "-"]
    res = subprocess.run(cmd, capture_output=True, text=True)
    combined = (res.stderr or "") + "\n" + (res.stdout or "")
    matches = re.findall(r"time=(\d+):(\d+):(\d+(?:\.\d+)?)", combined)
    if matches:
        hh, mm, ss = matches[-1]
        total = int(hh) * 3600 + int(mm) * 60 + float(ss)
        if total > 2.0:
            return total
    return 60.0


def load_font(size: int, bold: bool = False):
    candidates = []
    if bold:
        candidates.extend([
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "C:\\Windows\\Fonts\\arialbd.ttf",
        ])
    candidates.extend([
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:\\Windows\\Fonts\\arial.ttf",
    ])
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def split_into_beats(narration: str, num_beats: int = 4) -> list[str]:
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", narration.strip()) if s.strip()]
    if not sentences:
        return [narration.strip() or "Comedy cartoon breakdown"]

    beats = []
    chunk_size = max(1, math.ceil(len(sentences) / num_beats))
    for i in range(0, len(sentences), chunk_size):
        part = " ".join(sentences[i : i + chunk_size]).strip()
        if part:
            beats.append(part)
    return beats[:5]


def fit_lines(draw, text: str, max_w: int, font, max_lines: int) -> list[str]:
    words = text.split()
    lines = []
    cur = ""
    for w in words:
        trial = f"{cur} {w}".strip()
        bbox = draw.textbbox((0, 0), trial, font=font)
        if (bbox[2] - bbox[0]) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)

    if len(lines) > max_lines:
        lines = lines[:max_lines]
        last = lines[-1]
        while last and (draw.textbbox((0, 0), last + "...", font=font)[2] - draw.textbbox((0, 0), last + "...", font=font)[0]) > max_w:
            last = " ".join(last.split()[:-1])
        lines[-1] = (last + "...") if last else "..."
    return lines


def draw_fitted_text(draw, text: str, x: int, y: int, max_w: int, font, fill, max_lines: int = 4, line_gap: int = 12) -> int:
    lines = fit_lines(draw, text, max_w, font, max_lines)
    curr_y = y
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        h = (bbox[3] - bbox[1]) + line_gap
        draw.text((x, curr_y), line, font=font, fill=fill)
        curr_y += h
    return curr_y


def draw_comic_starburst(draw, cx: int, cy: int, outer_r: int, inner_r: int, points: int, fill, outline=(17, 19, 24)):
    pts = []
    for i in range(points * 2):
        angle = (math.pi / points) * i - math.pi / 2
        r = outer_r if i % 2 == 0 else inner_r
        pts.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
    draw.polygon(pts, fill=fill, outline=outline)


def draw_cartoon_backdrop(draw, w: int, h: int, pal: dict, idx: int) -> None:
    # Vertical cartoon gradient sky
    horizon_y = 1260
    r1, g1, b1 = pal["sky_top"]
    r2, g2, b2 = pal["sky_bot"]
    for y in range(0, horizon_y, 8):
        t = y / max(1, horizon_y)
        col = (int(r1 + (r2 - r1) * t), int(g1 + (g2 - g1) * t), int(b1 + (b2 - b1) * t))
        draw.rectangle([0, y, w, y + 8], fill=col)

    # Halftone dots in upper corner
    dot_col = (255, 255, 255)
    for gx in range(80, 420, 48):
        for gy in range(70, 260, 48):
            if (gx + gy + idx * 48) % 96 == 0:
                draw.ellipse([gx - 5, gy - 5, gx + 5, gy + 5], fill=dot_col)

    # Cartoon sun with rays
    sun_x = 880 if idx % 2 == 0 else 200
    sun_y = 240
    draw.ellipse([sun_x - 86, sun_y - 86, sun_x + 86, sun_y + 86], fill=pal["accent"], outline=(17, 19, 24), width=6)

    # Fluffy cartoon clouds
    cloud_x = 180 if idx % 2 == 0 else 560
    cloud_y = 330
    for dx, dy, rad in [(-55, 10, 42), (-15, -12, 54), (30, -4, 48), (68, 12, 38)]:
        draw.ellipse(
            [cloud_x + dx - rad, cloud_y + dy - rad, cloud_x + dx + rad, cloud_y + dy + rad],
            fill=(255, 255, 255),
            outline=(17, 19, 24),
            width=5,
        )

    # Cartoon ground & road strip
    draw.rectangle([0, horizon_y, w, h], fill=pal["ground"], outline=(17, 19, 24), width=6)
    draw.rectangle([0, horizon_y + 140, w, horizon_y + 270], fill=(64, 68, 78), outline=(17, 19, 24), width=5)
    for dx in range(40, w, 140):
        draw.rectangle([dx, horizon_y + 196, dx + 75, horizon_y + 214], fill=(255, 220, 75))


def make_cartoon_slide(
    beat_text: str,
    beat_idx: int,
    total_beats: int,
    topic: str,
    out_path: str,
) -> None:
    w, h = 1080, 1920
    pal = PALETTES[beat_idx % len(PALETTES)]
    img = Image.new("RGB", (w, h), pal["sky_top"])
    draw = ImageDraw.Draw(img)

    draw_cartoon_backdrop(draw, w, h, pal, beat_idx)

    # Top comic panel tag
    tag_f = load_font(26, bold=True)
    draw.rounded_rectangle([64, 68, 430, 128], radius=20, fill=(255, 255, 255), outline=(17, 19, 24), width=5)
    draw.text((88, 82), f"SCENE {beat_idx + 1} OF {total_beats}", font=tag_f, fill=(17, 19, 24))

    # Comic SFX starburst badge on right
    sfx_cx = 865 if beat_idx % 2 == 0 else 855
    sfx_cy = 520
    draw_comic_starburst(draw, sfx_cx, sfx_cy, 125, 76, 10, pal["burst"], outline=(17, 19, 24))
    sfx_f = load_font(28, bold=True)
    sfx_txt = pal["sfx"]
    sb = draw.textbbox((0, 0), sfx_txt, font=sfx_f)
    draw.text((sfx_cx - (sb[2] - sb[0]) // 2, sfx_cy - (sb[3] - sb[1]) // 2), sfx_txt, font=sfx_f, fill=(255, 255, 255))

    # Topic strip
    if topic:
        top_f = load_font(28, bold=True)
        draw.rounded_rectangle([64, 152, w - 64, 214], radius=18, fill=(17, 19, 24))
        draw_fitted_text(draw, topic, 86, 166, w - 172, top_f, pal["accent"], max_lines=1, line_gap=6)

    # Main comic speech/narration bubble
    bub_x0, bub_y0 = 64, 420
    bub_x1, bub_y1 = w - 64, 1140
    # Drop shadow
    draw.rounded_rectangle([bub_x0 + 12, bub_y0 + 12, bub_x1 + 12, bub_y1 + 12], radius=38, fill=(17, 19, 24))
    draw.rounded_rectangle([bub_x0, bub_y0, bub_x1, bub_y1], radius=38, fill=(255, 255, 255), outline=(17, 19, 24), width=6)

    # Bubble pointer triangle at bottom
    ptr_x = 240 if beat_idx % 2 == 0 else 760
    draw.polygon([(ptr_x, bub_y1 - 2), (ptr_x + 70, bub_y1 - 2), (ptr_x + 25, bub_y1 + 68)], fill=(255, 255, 255), outline=(17, 19, 24))

    body_f = load_font(44, bold=True)
    draw_fitted_text(draw, beat_text, bub_x0 + 44, bub_y0 + 46, (bub_x1 - bub_x0) - 88, body_f, (17, 19, 24), max_lines=7, line_gap=16)

    # Bottom cartoon punch banner
    ban_y0 = 1520
    ban_y1 = 1690
    draw.rounded_rectangle([76, ban_y0 + 10, w - 52, ban_y1 + 10], radius=24, fill=(17, 19, 24))
    draw.rounded_rectangle([64, ban_y0, w - 64, ban_y1], radius=24, fill=pal["accent"], outline=(17, 19, 24), width=5)
    ban_f = load_font(34, bold=True)
    punch_line = " ".join(beat_text.split()[:6]).upper()
    draw_fitted_text(draw, punch_line, 92, ban_y0 + 24, w - 184, ban_f, (17, 19, 24), max_lines=2, line_gap=8)

    img.save(out_path, "JPEG", quality=92)


def build_thumbnail(data: dict, out_path: str) -> None:
    w, h = 1280, 720
    pal = PALETTES[0]
    img = Image.new("RGB", (w, h), pal["sky_top"])
    draw = ImageDraw.Draw(img)

    for y in range(0, h, 8):
        t = y / max(1, h)
        r = int(pal["sky_top"][0] + (pal["sky_bot"][0] - pal["sky_top"][0]) * t)
        g = int(pal["sky_top"][1] + (pal["sky_bot"][1] - pal["sky_top"][1]) * t)
        b = int(pal["sky_top"][2] + (pal["sky_bot"][2] - pal["sky_top"][2]) * t)
        draw.rectangle([0, y, w, y + 8], fill=(r, g, b))

    draw_comic_starburst(draw, 1080, 175, 115, 70, 10, pal["burst"], outline=(17, 19, 24))
    sfx_f = load_font(26, bold=True)
    draw.text((1025, 160), "TOON!", font=sfx_f, fill=(255, 255, 255))

    draw.rounded_rectangle([60, 52, 330, 108], radius=18, fill=pal["accent"], outline=(17, 19, 24), width=5)
    badge_f = load_font(28, bold=True)
    draw.text((84, 65), "TRENDNOVA", font=badge_f, fill=(17, 19, 24))

    draw.rounded_rectangle([60, 145, w - 60, 540], radius=28, fill=(255, 255, 255), outline=(17, 19, 24), width=6)
    hook_txt = (data.get("thumbnail_text") or data.get("selected_topic") or "COMEDY BREAKDOWN").upper()
    hook_f = load_font(72, bold=True)
    draw_fitted_text(draw, hook_txt, 95, 180, w - 190, hook_f, (17, 19, 24), max_lines=3, line_gap=14)

    topic_txt = data.get("selected_topic", "")
    if topic_txt:
        sub_f = load_font(30, bold=True)
        draw_fitted_text(draw, topic_txt, 60, 575, w - 120, sub_f, (17, 19, 24), max_lines=2, line_gap=8)

    img.save(out_path, "JPEG", quality=92)


def build_cartoon_video(voice_path: str, slide_paths: list[str], out_video_path: str) -> None:
    duration = get_audio_duration(voice_path) + 0.4
    n = max(1, len(slide_paths))
    fade_dur = 0.30
    per_slide = max(2.5, (duration + fade_dur * max(0, n - 1)) / n)

    inputs = []
    for sp in slide_paths:
        inputs.extend(["-loop", "1", "-t", f"{per_slide:.2f}", "-i", sp])

    bgm_idx = len(slide_paths)
    voice_idx = len(slide_paths) + 1

    inputs.extend([
        "-f",
        "lavfi",
        "-i",
        f"sine=frequency=146:beep_factor=1:sample_rate=44100:duration={duration:.2f}",
        "-i",
        voice_path,
    ])

    fc_parts = []
    scaled_labels = []
    for idx in range(n):
        lbl = f"s{idx}"
        if idx % 2 == 0:
            expr = (
                f"[{idx}:v]scale=1166:2074,crop=1080:1920:"
                f"'(iw-ow)*(0.5+0.25*sin(t*1.1))':'(ih-oh)*(0.5+0.25*cos(t*1.1))',"
                f"setsar=1,format=yuv420p[{lbl}]"
            )
        else:
            expr = (
                f"[{idx}:v]scale=1144:2034,crop=1080:1920:"
                f"'(iw-ow)*(0.5-0.25*sin(t*1.1))':'(ih-oh)*(0.5-0.25*cos(t*1.1))',"
                f"setsar=1,format=yuv420p[{lbl}]"
            )
        fc_parts.append(expr)
        scaled_labels.append(lbl)

    if n == 1:
        fc_parts.append(f"[{scaled_labels[0]}]copy[vout]")
    else:
        curr_label = scaled_labels[0]
        for idx in range(1, n):
            nxt_label = scaled_labels[idx]
            offset = max(0.2, idx * per_slide - idx * fade_dur)
            out_lbl = "vout" if idx == n - 1 else f"xf{idx}"
            fc_parts.append(
                f"[{curr_label}][{nxt_label}]xfade=transition=slideleft:duration={fade_dur:.2f}:offset={offset:.2f}[{out_lbl}]"
            )
            curr_label = out_lbl

    fc_parts.append(f"[{bgm_idx}:a]lowpass=f=260,volume=0.025[bgm]")
    fc_parts.append(f"[{voice_idx}:a]volume=1.15[voice]")
    fc_parts.append("[bgm][voice]amix=inputs=2:duration=shortest:dropout_transition=2[aout]")

    cmd = [
        "ffmpeg",
        "-y",
        *inputs,
        "-filter_complex",
        ";".join(fc_parts),
        "-map",
        "[vout]",
        "-map",
        "[aout]",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "23",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-shortest",
        out_video_path,
    ]

    try:
        subprocess.run(cmd, check=True)
    except Exception as e:
        print(f"Warning: cartoon transition pass fallback ({e}), rendering simple slide sequence...")
        simple_cmd = [
            "ffmpeg",
            "-y",
            "-loop",
            "1",
            "-i",
            slide_paths[0],
            "-i",
            voice_path,
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "24",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-shortest",
            out_video_path,
        ]
        subprocess.run(simple_cmd, check=True)


def main():
    script_path = os.path.join("output", "daily_script.json")
    voice_path = os.path.join("output", "voiceover.mp3")
    video_path = os.path.join("output", "final_short.mp4")
    thumb_path = os.path.join("output", "thumbnail.jpg")

    for req_file in (script_path, voice_path):
        if not os.path.exists(req_file):
            raise FileNotFoundError(f"Missing required file: {req_file}")

    with open(script_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    os.makedirs("output", exist_ok=True)
    build_thumbnail(data, thumb_path)

    narration = data.get("narration_script", "")
    topic = data.get("selected_topic", "")
    beats = split_into_beats(narration, num_beats=4)

    slide_paths = []
    for idx, beat in enumerate(beats):
        sp = os.path.join("output", f"slide_{idx + 1}.jpg")
        make_cartoon_slide(beat, idx, len(beats), topic, sp)
        slide_paths.append(sp)

    print(f"Rendering 2D cartoon comic Short across {len(slide_paths)} scenes...")
    build_cartoon_video(voice_path, slide_paths, video_path)

    print("SUCCESS: Created", video_path, f"({os.path.getsize(video_path)} bytes)")
    print("SUCCESS: Created", thumb_path, f"({os.path.getsize(thumb_path)} bytes)")


if __name__ == "__main__":
    main()
