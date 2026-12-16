import json
import math
import os
import re
import subprocess
from PIL import Image, ImageDraw, ImageFilter, ImageFont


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
        return [narration.strip() or "Trending breakdown"]

    beats = []
    chunk_size = max(1, math.ceil(len(sentences) / num_beats))
    for i in range(0, len(sentences), chunk_size):
        part = " ".join(sentences[i : i + chunk_size]).strip()
        if part:
            beats.append(part)
    return beats[:5]


def extract_punch_word(text: str, index: int) -> str:
    words = re.findall(r"[A-Za-z0-9]{4,}", text)
    if words:
        pick = words[min(index, len(words) - 1)]
        return pick.upper()
    return "BREAKDOWN"


def extract_key_points(beat_text: str, max_items: int = 3) -> list[str]:
    parts = [
        p.strip(" ,;-")
        for p in re.split(
            r"[,;]|(?:\band\b|\bbut\b|\bso\b|\binstead\b|\bbecause\b)",
            beat_text,
            flags=re.IGNORECASE,
        )
        if p.strip()
    ]
    if len(parts) >= 2:
        cleaned = []
        for p in parts[:max_items]:
            words = p.split()
            cleaned.append(" ".join(words[:6]))
        return cleaned

    words = beat_text.split()
    if len(words) >= 6:
        mid = len(words) // 2
        return [" ".join(words[:mid])[:44], " ".join(words[mid:])[:44]]
    return [beat_text[:46]]


def draw_wrapped(draw, text: str, x: int, y: int, max_w: int, font, fill, max_lines: int = 4, line_gap: int = 14) -> int:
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

    curr_y = y
    for line in lines[:max_lines]:
        bbox = draw.textbbox((0, 0), line, font=font)
        h = (bbox[3] - bbox[1]) + line_gap
        draw.text((x, curr_y), line, font=font, fill=fill)
        curr_y += h
    return curr_y


def draw_subtle_grid(draw, w: int, h: int) -> None:
    """Adds a subtle documentary map/blueprint grid in background."""
    grid_color = (20, 22, 28)
    step = 90
    for x in range(0, w, step):
        draw.line([(x, 0), (x, h)], fill=grid_color, width=1)
    for y in range(0, h, step):
        draw.line([(0, y), (w, y)], fill=grid_color, width=1)


def draw_explainer_visual(draw, beat_idx: int, total_beats: int, beat_text: str, w: int) -> None:
    """Renders structured documentary explainer visuals below the main card."""
    visual_top = 965
    points = extract_key_points(beat_text, max_items=3)
    stage = beat_idx % 3

    if stage == 0:
        # 3-Step Cause -> Mechanism -> Outcome Flow
        stages = ["01  TRIGGER", "02  MECHANISM", "03  OUTCOME"]
        items = [
            points[0] if len(points) > 0 else "Initial event or signal",
            points[1] if len(points) > 1 else "How system processes it",
            points[2] if len(points) > 2 else "Final real-world effect",
        ]
        box_w = 272
        box_h = 245
        gap = 52
        start_x = (w - (3 * box_w + 2 * gap)) // 2

        hdr_f = load_font(20, bold=True)
        txt_f = load_font(23, bold=False)
        arr_f = load_font(36, bold=True)

        for i in range(3):
            x0 = start_x + i * (box_w + gap)
            y0 = visual_top
            highlight = i == 2
            border = (255, 122, 0) if highlight else (68, 72, 86)
            hdr_col = (255, 145, 35) if highlight else (175, 182, 196)

            draw.rounded_rectangle([x0, y0, x0 + box_w, y0 + box_h], radius=22, fill=(15, 16, 22), outline=border, width=2)
            draw.text((x0 + 18, y0 + 16), stages[i], font=hdr_f, fill=hdr_col)
            draw.line([(x0 + 18, y0 + 50), (x0 + box_w - 18, y0 + 50)], fill=(42, 44, 56), width=2)
            draw_wrapped(draw, items[i], x0 + 18, y0 + 66, box_w - 36, txt_f, (242, 245, 250), max_lines=5, line_gap=8)

            if i < 2:
                draw.text((x0 + box_w + 10, y0 + box_h // 2 - 20), "->", font=arr_f, fill=(255, 122, 0))

    elif stage == 1:
        # Side-by-Side Reality / Comparison Cards
        card_w = 452
        card_h = 265
        gap = 36
        lx = (w - (2 * card_w + gap)) // 2
        rx = lx + card_w + gap
        y0 = visual_top

        hdr_f = load_font(22, bold=True)
        txt_f = load_font(25, bold=False)

        left_pt = points[0] if len(points) > 0 else "Common surface assumption"
        right_pt = points[1] if len(points) > 1 else "Underlying real factor"

        draw.rounded_rectangle([lx, y0, lx + card_w, y0 + card_h], radius=24, fill=(16, 17, 23), outline=(82, 88, 104), width=2)
        draw.text((lx + 22, y0 + 18), "SURFACE VIEW", font=hdr_f, fill=(165, 173, 188))
        draw.line([(lx + 22, y0 + 54), (lx + card_w - 22, y0 + 54)], fill=(42, 44, 56), width=2)
        draw_wrapped(draw, left_pt, lx + 22, y0 + 70, card_w - 44, txt_f, (210, 216, 226), max_lines=5, line_gap=10)

        draw.rounded_rectangle([rx, y0, rx + card_w, y0 + card_h], radius=24, fill=(28, 17, 9), outline=(255, 122, 0), width=3)
        draw.text((rx + 22, y0 + 18), "DEEPER REALITY", font=hdr_f, fill=(255, 140, 25))
        draw.line([(rx + 22, y0 + 54), (rx + card_w - 22, y0 + 54)], fill=(85, 48, 18), width=2)
        draw_wrapped(draw, right_pt, rx + 22, y0 + 70, card_w - 44, txt_f, (255, 250, 245), max_lines=5, line_gap=10)

    else:
        # Key Pillars / Impact Bars
        bar_x = 85
        bar_w = w - 170
        bar_h = 32
        metrics = [
            ("CONTEXT", 0.88, points[0] if len(points) > 0 else "Why this matters right now"),
            ("MECHANIC", 0.94, points[1] if len(points) > 1 else "Core factor driving change"),
            ("TAKEAWAY", 0.84, points[2] if len(points) > 2 else "Bottom line to remember"),
        ]
        lbl_f = load_font(22, bold=True)

        curr_y = visual_top - 10
        for label, ratio, detail in metrics:
            draw.text((bar_x, curr_y), f"{label}:  {detail[:40]}", font=lbl_f, fill=(225, 230, 238))
            by = curr_y + 34
            draw.rounded_rectangle([bar_x, by, bar_x + bar_w, by + bar_h], radius=16, fill=(22, 23, 30), outline=(58, 60, 74), width=1)
            fill_w = max(84, int(bar_w * ratio))
            draw.rounded_rectangle([bar_x, by, bar_x + fill_w, by + bar_h], radius=16, fill=(255, 118, 0))
            curr_y += 88

    # Bottom documentary chapter indicator bar
    foot_y = 1320
    draw.rounded_rectangle([70, foot_y, w - 70, foot_y + 12], radius=6, fill=(26, 28, 36))
    prog_ratio = (beat_idx + 1) / max(1, total_beats)
    draw.rounded_rectangle([70, foot_y, 70 + int((w - 140) * prog_ratio), foot_y + 12], radius=6, fill=(255, 122, 0))


def make_kinetic_slide(
    beat_text: str,
    punch_word: str,
    beat_idx: int,
    total_beats: int,
    topic: str,
    out_path: str,
) -> None:
    w, h = 1080, 1920
    img = Image.new("RGB", (w, h), (8, 9, 12))

    glow = Image.new("RGB", (w, h), (8, 9, 12))
    gdraw = ImageDraw.Draw(glow)
    center_y = 630 if beat_idx % 2 == 0 else 750
    gdraw.ellipse([140, center_y - 260, w - 140, center_y + 260], fill=(120, 42, 0))
    gdraw.ellipse([260, center_y - 150, w - 260, center_y + 150], fill=(217, 82, 0))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=95))
    img = Image.blend(img, glow, alpha=0.72)

    draw = ImageDraw.Draw(img)
    draw_subtle_grid(draw, w, h)

    pill_label = f"TRENDNOVA  •  PART {beat_idx + 1}/{total_beats}"
    pill_font = load_font(25, bold=True)
    draw.rounded_rectangle([70, 115, 445, 173], radius=28, fill=(22, 23, 30), outline=(255, 115, 0), width=2)
    draw.text((98, 129), pill_label, font=pill_font, fill=(255, 155, 50))

    if topic:
        topic_font = load_font(28, bold=False)
        draw_wrapped(draw, topic, 70, 202, w - 140, topic_font, (170, 176, 190), max_lines=2)

    punch_font = load_font(96, bold=True)
    draw.text((70, 325), punch_word, font=punch_font, fill=(255, 122, 0))

    draw.rounded_rectangle([70, 445, 340, 457], radius=6, fill=(255, 122, 0))

    card_top = 488
    card_bottom = 925
    draw.rounded_rectangle(
        [65, card_top, w - 65, card_bottom],
        radius=34,
        fill=(16, 17, 23),
        outline=(56, 58, 72),
        width=2,
    )

    body_font = load_font(39, bold=True)
    draw_wrapped(draw, beat_text, 100, card_top + 40, w - 200, body_font, (248, 250, 252), max_lines=5, line_gap=14)

    draw_explainer_visual(draw, beat_idx, total_beats, beat_text, w)

    img.save(out_path, "JPEG", quality=92)


def build_thumbnail(data: dict, out_path: str) -> None:
    w, h = 1280, 720
    img = Image.new("RGB", (w, h), (8, 9, 12))
    glow = Image.new("RGB", (w, h), (8, 9, 12))
    gdraw = ImageDraw.Draw(glow)
    gdraw.ellipse([520, 80, 1220, 640], fill=(185, 68, 0))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=80))
    img = Image.blend(img, glow, alpha=0.75)

    draw = ImageDraw.Draw(img)
    draw_subtle_grid(draw, w, h)
    draw.rounded_rectangle([60, 58, 300, 110], radius=24, fill=(255, 106, 0))
    badge_font = load_font(28, bold=True)
    draw.text((86, 69), "TRENDNOVA", font=badge_font, fill=(10, 10, 12))

    hook_text = (data.get("thumbnail_text") or data.get("selected_topic") or "TRENDING NOW").upper()
    hook_font = load_font(76, bold=True)
    next_y = draw_wrapped(draw, hook_text, 60, 165, w - 120, hook_font, (255, 255, 255), max_lines=3)

    topic_text = data.get("selected_topic", "")
    if topic_text:
        sub_font = load_font(32, bold=False)
        draw_wrapped(draw, topic_text, 60, max(next_y + 24, 480), w - 120, sub_font, (226, 232, 240), max_lines=2)

    img.save(out_path, "JPEG", quality=92)


def build_kinetic_video(voice_path: str, slide_paths: list[str], out_video_path: str) -> None:
    duration = get_audio_duration(voice_path) + 0.4
    n = max(1, len(slide_paths))
    fade_dur = 0.35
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
        f"sine=frequency=110:beep_factor=1:sample_rate=44100:duration={duration:.2f}",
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
                f"'(iw-ow)*(0.5+0.25*sin(t*0.8))':'(ih-oh)*(0.5+0.25*cos(t*0.8))',"
                f"setsar=1,format=yuv420p[{lbl}]"
            )
        else:
            expr = (
                f"[{idx}:v]scale=1144:2034,crop=1080:1920:"
                f"'(iw-ow)*(0.5-0.25*sin(t*0.8))':'(ih-oh)*(0.5-0.25*cos(t*0.8))',"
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
                f"[{curr_label}][{nxt_label}]xfade=transition=fade:duration={fade_dur:.2f}:offset={offset:.2f}[{out_lbl}]"
            )
            curr_label = out_lbl

    fc_parts.append(f"[{bgm_idx}:a]lowpass=f=220,volume=0.03[bgm]")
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
        print(f"Warning: xfade/motion pass fallback ({e}), rendering simple slide sequence...")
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
        punch = extract_punch_word(beat, idx)
        make_kinetic_slide(beat, punch, idx, len(beats), topic, sp)
        slide_paths.append(sp)

    print(f"Rendering documentary visual explainer Short across {len(slide_paths)} parts...")
    build_kinetic_video(voice_path, slide_paths, video_path)

    print("SUCCESS: Created", video_path, f"({os.path.getsize(video_path)} bytes)")
    print("SUCCESS: Created", thumb_path, f"({os.path.getsize(thumb_path)} bytes)")


if __name__ == "__main__":
    main()
