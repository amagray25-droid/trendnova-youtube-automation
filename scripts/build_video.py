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
        "accent": (255, 196, 20),
        "burst": (255, 82, 82),
        "sfx": "DHAMAKA!",
    },
    {
        "sky_top": (255, 138, 43),
        "sky_bot": (255, 214, 102),
        "ground": (64, 168, 158),
        "accent": (255, 245, 130),
        "burst": (255, 64, 129),
        "sfx": "BOING!",
    },
    {
        "sky_top": (118, 92, 245),
        "sky_bot": (196, 178, 255),
        "ground": (255, 179, 56),
        "accent": (92, 232, 180),
        "burst": (255, 92, 54),
        "sfx": "TWIST!",
    },
    {
        "sky_top": (22, 178, 166),
        "sky_bot": (148, 242, 224),
        "ground": (244, 114, 94),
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


def draw_comic_starburst(draw, cx: int, cy: int, outer_r: int, inner_r: int, points: int, fill, rot: float = 0.0, outline=(17, 19, 24)):
    pts = []
    for i in range(points * 2):
        angle = (math.pi / points) * i - math.pi / 2 + rot
        r = outer_r if i % 2 == 0 else inner_r
        pts.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
    draw.polygon(pts, fill=fill, outline=outline)


def draw_cartoon_character_bulky(draw, cx: int, base_y: int, bounce: float, talking: bool, pal: dict):
    """Draws an expressive bulky cartoon buddy character with animated bounce & mouth."""
    ink = (17, 19, 24)
    by = base_y - int(bounce)

    # Legs
    draw.rounded_rectangle([cx - 58, by - 65, cx - 14, by + 10], radius=18, fill=(45, 58, 120), outline=ink, width=5)
    draw.rounded_rectangle([cx + 14, by - 65, cx + 58, by + 10], radius=18, fill=(45, 58, 120), outline=ink, width=5)
    # Shoes
    draw.ellipse([cx - 72, by - 12, cx - 6, by + 26], fill=(150, 52, 35), outline=ink, width=5)
    draw.ellipse([cx + 6, by - 12, cx + 72, by + 26], fill=(150, 52, 35), outline=ink, width=5)

    # Big round belly / shirt
    draw.ellipse([cx - 108, by - 215, cx + 108, by - 45], fill=(255, 214, 52), outline=ink, width=6)
    # Waving arm
    arm_lift = int(bounce * 1.4)
    draw.line([(cx + 92, by - 155), (cx + 145, by - 195 - arm_lift)], fill=ink, width=18)
    draw.line([(cx + 92, by - 155), (cx + 145, by - 195 - arm_lift)], fill=(255, 198, 150), width=10)
    draw.ellipse([cx + 132, by - 212 - arm_lift, cx + 162, by - 182 - arm_lift], fill=(255, 198, 150), outline=ink, width=4)

    # Head
    hy = by - 255
    draw.ellipse([cx - 72, hy - 68, cx + 72, hy + 68], fill=(255, 198, 150), outline=ink, width=6)
    # Cap
    draw.pieslice([cx - 74, hy - 84, cx + 74, hy + 6], start=180, end=360, fill=pal["burst"], outline=ink, width=5)
    draw.rectangle([cx - 20, hy - 34, cx + 88, hy - 18], fill=pal["burst"], outline=ink, width=4)

    # Eyes
    draw.ellipse([cx - 36, hy - 22, cx - 6, hy + 8], fill=(255, 255, 255), outline=ink, width=4)
    draw.ellipse([cx + 6, hy - 22, cx + 36, hy + 8], fill=(255, 255, 255), outline=ink, width=4)
    draw.ellipse([cx - 24, hy - 12, cx - 12, hy], fill=ink)
    draw.ellipse([cx + 14, hy - 12, cx + 26, hy], fill=ink)

    # Expressive mouth (opens while talking)
    if talking:
        draw.ellipse([cx - 22, hy + 18, cx + 22, hy + 48], fill=(190, 40, 50), outline=ink, width=4)
    else:
        draw.arc([cx - 24, hy + 14, cx + 24, hy + 40], start=10, end=170, fill=ink, width=5)


def draw_cartoon_character_slim(draw, cx: int, base_y: int, bounce: float, talking: bool, pal: dict):
    """Draws a tall/smart cartoon sidekick character with animated bounce."""
    ink = (17, 19, 24)
    by = base_y - int(bounce)

    # Legs
    draw.line([(cx - 22, by - 85), (cx - 28, by + 12)], fill=ink, width=14)
    draw.line([(cx - 22, by - 85), (cx - 28, by + 12)], fill=(52, 62, 82), width=8)
    draw.line([(cx + 22, by - 85), (cx + 28, by + 12)], fill=ink, width=14)
    draw.line([(cx + 22, by - 85), (cx + 28, by + 12)], fill=(52, 62, 82), width=8)

    # Torso
    draw.rounded_rectangle([cx - 46, by - 215, cx + 46, by - 78], radius=22, fill=(78, 178, 255), outline=ink, width=6)

    # Head
    hy = by - 255
    draw.ellipse([cx - 56, hy - 56, cx + 56, hy + 56], fill=(255, 206, 162), outline=ink, width=6)
    # Hair tuft
    draw.polygon([(cx - 18, hy - 54), (cx - 4, hy - 86), (cx + 12, hy - 54)], fill=ink)

    # Eyes
    draw.ellipse([cx - 30, hy - 16, cx - 4, hy + 10], fill=(255, 255, 255), outline=ink, width=4)
    draw.ellipse([cx + 4, hy - 16, cx + 30, hy + 10], fill=(255, 255, 255), outline=ink, width=4)
    draw.ellipse([cx - 18, hy - 6, cx - 10, hy + 2], fill=ink)
    draw.ellipse([cx + 12, hy - 6, cx + 20, hy + 2], fill=ink)

    # Mouth
    if talking:
        draw.ellipse([cx - 16, hy + 18, cx + 16, hy + 38], fill=(190, 40, 50), outline=ink, width=4)
    else:
        draw.line([(cx - 18, hy + 26), (cx + 18, hy + 26)], fill=ink, width=5)


def render_animated_frame(
    frame_idx: int,
    fps: int,
    beat_text: str,
    beat_idx: int,
    total_beats: int,
    topic: str,
    pal: dict,
) -> bytes:
    w, h = 1080, 1920
    t = frame_idx / float(fps)

    img = Image.new("RGB", (w, h), pal["sky_top"])
    draw = ImageDraw.Draw(img)

    # Sky gradient
    horizon_y = 1320
    r1, g1, b1 = pal["sky_top"]
    r2, g2, b2 = pal["sky_bot"]
    for y in range(0, horizon_y, 12):
        ratio = y / max(1, horizon_y)
        col = (int(r1 + (r2 - r1) * ratio), int(g1 + (g2 - g1) * ratio), int(b1 + (b2 - b1) * ratio))
        draw.rectangle([0, y, w, y + 12], fill=col)

    # Rotating sun
    sun_x = 885 if beat_idx % 2 == 0 else 195
    sun_y = 235
    draw_comic_starburst(draw, sun_x, sun_y, 118, 84, 12, pal["accent"], rot=t * 0.6, outline=(17, 19, 24))

    # Moving cartoon clouds
    cloud_shift = int((t * 75) % (w + 300)) - 150
    for base_cx, cy in [(cloud_shift, 310), ((cloud_shift + 540) % (w + 300) - 150, 260)]:
        for dx, dy, rad in [(-52, 10, 40), (-14, -12, 52), (28, -4, 46), (64, 12, 36)]:
            draw.ellipse(
                [base_cx + dx - rad, cy + dy - rad, base_cx + dx + rad, cy + dy + rad],
                fill=(255, 255, 255),
                outline=(17, 19, 24),
                width=5,
            )

    # Ground + scrolling road dashes
    draw.rectangle([0, horizon_y, w, h], fill=pal["ground"], outline=(17, 19, 24), width=6)
    road_y0, road_y1 = horizon_y + 215, horizon_y + 340
    draw.rectangle([0, road_y0, w, road_y1], fill=(60, 64, 74), outline=(17, 19, 24), width=5)
    dash_offset = int((t * 260) % 160)
    for dx in range(-160, w + 160, 160):
        x_pos = dx - dash_offset
        draw.rectangle([x_pos, road_y0 + 52, x_pos + 85, road_y0 + 72], fill=(255, 220, 75))

    # Animated 2D cartoon characters standing on ground
    bounce_a = abs(math.sin(t * 7.5)) * 22.0
    bounce_b = abs(math.sin(t * 7.5 + 1.2)) * 18.0
    talking_flag = (int(t * 6) % 2) == 0

    draw_cartoon_character_bulky(draw, 330, horizon_y + 25, bounce_a, talking_flag, pal)
    draw_cartoon_character_slim(draw, 740, horizon_y + 25, bounce_b, not talking_flag, pal)

    # Top comic panel badge & topic
    tag_f = load_font(26, bold=True)
    draw.rounded_rectangle([64, 64, 430, 122], radius=20, fill=(255, 255, 255), outline=(17, 19, 24), width=5)
    draw.text((88, 78), f"SCENE {beat_idx + 1} OF {total_beats}", font=tag_f, fill=(17, 19, 24))

    if topic:
        top_f = load_font(28, bold=True)
        draw.rounded_rectangle([64, 142, w - 64, 202], radius=18, fill=(17, 19, 24))
        draw_fitted_text(draw, topic, 86, 156, w - 172, top_f, pal["accent"], max_lines=1, line_gap=6)

    # Pulsing comic SFX starburst
    sfx_pulse = 1.0 + 0.08 * math.sin(t * 10.0)
    sfx_cx, sfx_cy = 875, 470
    draw_comic_starburst(
        draw,
        sfx_cx,
        sfx_cy,
        int(118 * sfx_pulse),
        int(72 * sfx_pulse),
        10,
        pal["burst"],
        rot=0.12 * math.sin(t * 5.0),
        outline=(17, 19, 24),
    )
    sfx_f = load_font(26, bold=True)
    sfx_txt = pal["sfx"]
    sb = draw.textbbox((0, 0), sfx_txt, font=sfx_f)
    draw.text((sfx_cx - (sb[2] - sb[0]) // 2, sfx_cy - (sb[3] - sb[1]) // 2), sfx_txt, font=sfx_f, fill=(255, 255, 255))

    # Main comic speech bubble (subtle bobbing)
    bub_bob = int(math.sin(t * 4.0) * 6)
    bx0, by0 = 64, 420 + bub_bob
    bx1, by1 = w - 64, 1080 + bub_bob
    draw.rounded_rectangle([bx0 + 10, by0 + 10, bx1 + 10, by1 + 10], radius=36, fill=(17, 19, 24))
    draw.rounded_rectangle([bx0, by0, bx1, by1], radius=36, fill=(255, 255, 255), outline=(17, 19, 24), width=6)

    body_f = load_font(42, bold=True)
    draw_fitted_text(draw, beat_text, bx0 + 42, by0 + 44, (bx1 - bx0) - 84, body_f, (17, 19, 24), max_lines=7, line_gap=14)

    # Bottom punch banner
    ban_y0, ban_y1 = 1690, 1845
    draw.rounded_rectangle([74, ban_y0 + 8, w - 54, ban_y1 + 8], radius=22, fill=(17, 19, 24))
    draw.rounded_rectangle([64, ban_y0, w - 64, ban_y1], radius=22, fill=pal["accent"], outline=(17, 19, 24), width=5)
    ban_f = load_font(32, bold=True)
    punch_line = " ".join(beat_text.split()[:6]).upper()
    draw_fitted_text(draw, punch_line, 88, ban_y0 + 20, w - 176, ban_f, (17, 19, 24), max_lines=2, line_gap=8)

    return img.tobytes()


def build_thumbnail(data: dict, out_path: str) -> None:
    w, h = 1280, 720
    pal = PALETTES[0]
    img = Image.new("RGB", (w, h), pal["sky_top"])
    draw = ImageDraw.Draw(img)

    for y in range(0, h, 8):
        ratio = y / max(1, h)
        r = int(pal["sky_top"][0] + (pal["sky_bot"][0] - pal["sky_top"][0]) * ratio)
        g = int(pal["sky_top"][1] + (pal["sky_bot"][1] - pal["sky_top"][1]) * ratio)
        b = int(pal["sky_top"][2] + (pal["sky_bot"][2] - pal["sky_top"][2]) * ratio)
        draw.rectangle([0, y, w, y + 8], fill=(r, g, b))

    draw_comic_starburst(draw, 1085, 175, 112, 68, 10, pal["burst"], outline=(17, 19, 24))
    sfx_f = load_font(26, bold=True)
    draw.text((1030, 160), "TOON!", font=sfx_f, fill=(255, 255, 255))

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


def build_animated_cartoon_video(voice_path: str, beats: list[str], topic: str, out_video_path: str) -> None:
    duration = get_audio_duration(voice_path) + 0.3
    fps = 24
    n = max(1, len(beats))
    per_beat_dur = max(2.0, duration / n)
    total_frames = max(24, int(math.ceil(duration * fps)))

    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-s",
        "1080x1920",
        "-pix_fmt",
        "rgb24",
        "-r",
        str(fps),
        "-i",
        "-",
        "-f",
        "lavfi",
        "-i",
        f"sine=frequency=146:beep_factor=1:sample_rate=44100:duration={duration:.2f}",
        "-i",
        voice_path,
        "-filter_complex",
        "[1:a]lowpass=f=260,volume=0.025[bgm];[2:a]volume=1.15[voice];[bgm][voice]amix=inputs=2:duration=shortest:dropout_transition=2[aout]",
        "-map",
        "0:v",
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

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for f_idx in range(total_frames):
            cur_t = f_idx / float(fps)
            beat_idx = min(n - 1, int(cur_t / per_beat_dur))
            pal = PALETTES[beat_idx % len(PALETTES)]
            raw_bytes = render_animated_frame(
                frame_idx=f_idx,
                fps=fps,
                beat_text=beats[beat_idx],
                beat_idx=beat_idx,
                total_beats=n,
                topic=topic,
                pal=pal,
            )
            proc.stdin.write(raw_bytes)
        proc.stdin.close()
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"FFmpeg exited with code {ret}")
    except Exception:
        if proc.stdin:
            try:
                proc.stdin.close()
            except Exception:
                pass
        proc.kill()
        raise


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

    print(f"Rendering frame-by-frame 2D cartoon Short across {len(beats)} beats...")
    build_animated_cartoon_video(voice_path, beats, topic, video_path)

    print("SUCCESS: Created", video_path, f"({os.path.getsize(video_path)} bytes)")
    print("SUCCESS: Created", thumb_path, f"({os.path.getsize(thumb_path)} bytes)")


if __name__ == "__main__":
    main()
