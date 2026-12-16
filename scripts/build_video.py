import json
import math
import os
import re
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from PIL import Image, ImageDraw, ImageFont


PALETTES = [
    {"sky_top": (34, 153, 238), "sky_bot": (135, 218, 255), "ground": (76, 187, 92), "accent": (255, 196, 20), "burst": (255, 82, 82), "sfx": "DHAMAKA!"},
    {"sky_top": (255, 138, 43), "sky_bot": (255, 214, 102), "ground": (64, 168, 158), "accent": (255, 245, 130), "burst": (255, 64, 129), "sfx": "BOING!"},
    {"sky_top": (118, 92, 245), "sky_bot": (196, 178, 255), "ground": (255, 179, 56), "accent": (92, 232, 180), "burst": (255, 92, 54), "sfx": "TWIST!"},
    {"sky_top": (22, 178, 166), "sky_bot": (148, 242, 224), "ground": (244, 114, 94), "accent": (255, 218, 68), "burst": (255, 196, 20), "sfx": "POP!"},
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
        return [narration.strip() or "Trending story breakdown"]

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


def build_fallback_slide(beat_text: str, beat_idx: int, total_beats: int, topic: str, out_path: str) -> None:
    w, h = 1080, 1920
    pal = PALETTES[beat_idx % len(PALETTES)]
    img = Image.new("RGB", (w, h), pal["sky_top"])
    draw = ImageDraw.Draw(img)

    horizon_y = 1320
    for y in range(0, horizon_y, 12):
        t = y / max(1, horizon_y)
        col = (
            int(pal["sky_top"][0] + (pal["sky_bot"][0] - pal["sky_top"][0]) * t),
            int(pal["sky_top"][1] + (pal["sky_bot"][1] - pal["sky_top"][1]) * t),
            int(pal["sky_top"][2] + (pal["sky_bot"][2] - pal["sky_top"][2]) * t),
        )
        draw.rectangle([0, y, w, y + 12], fill=col)

    draw.rectangle([0, horizon_y, w, h], fill=pal["ground"], outline=(17, 19, 24), width=6)

    tag_f = load_font(26, bold=True)
    draw.rounded_rectangle([64, 64, 430, 122], radius=20, fill=(255, 255, 255), outline=(17, 19, 24), width=5)
    draw.text((88, 78), f"SCENE {beat_idx + 1} OF {total_beats}", font=tag_f, fill=(17, 19, 24))

    if topic:
        top_f = load_font(28, bold=True)
        draw.rounded_rectangle([64, 142, w - 64, 202], radius=18, fill=(17, 19, 24))
        draw_fitted_text(draw, topic, 86, 156, w - 172, top_f, pal["accent"], max_lines=1, line_gap=6)

    draw.rounded_rectangle([76, 440, w - 52, 1120], radius=36, fill=(17, 19, 24))
    draw.rounded_rectangle([64, 428, w - 64, 1108], radius=36, fill=(255, 255, 255), outline=(17, 19, 24), width=6)

    body_f = load_font(42, bold=True)
    draw_fitted_text(draw, beat_text, 106, 472, w - 212, body_f, (17, 19, 24), max_lines=7, line_gap=14)

    img.save(out_path, "JPEG", quality=92)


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

    draw.rounded_rectangle([60, 52, 330, 108], radius=18, fill=pal["accent"], outline=(17, 19, 24), width=5)
    badge_f = load_font(28, bold=True)
    draw.text((84, 65), "TRENDNOVA", font=badge_f, fill=(17, 19, 24))

    draw.rounded_rectangle([60, 145, w - 60, 540], radius=28, fill=(255, 255, 255), outline=(17, 19, 24), width=6)
    hook_txt = (data.get("thumbnail_text") or data.get("selected_topic") or "TRENDING STORY").upper()
    hook_f = load_font(72, bold=True)
    draw_fitted_text(draw, hook_txt, 95, 180, w - 190, hook_f, (17, 19, 24), max_lines=3, line_gap=14)

    topic_txt = data.get("selected_topic", "")
    if topic_txt:
        sub_f = load_font(30, bold=True)
        draw_fitted_text(draw, topic_txt, 60, 575, w - 120, sub_f, (17, 19, 24), max_lines=2, line_gap=8)

    img.save(out_path, "JPEG", quality=92)


def build_query_for_beat(beat_text: str, topic: str, idx: int) -> str:
    combined = f"{topic} {beat_text}".lower()
    if any(k in combined for k in ["cake", "bake", "kitchen", "food", "cook", "snack", "biryani", "tea"]):
        return "cooking kitchen food"
    if any(k in combined for k in ["friend", "family", "laugh", "talk", "home", "room"]):
        return "friends talking lifestyle"
    if any(k in combined for k in ["market", "shop", "city", "street", "travel"]):
        return "city street market"
    if any(k in combined for k in ["ai", "phone", "tech", "camera", "screen", "smart"]):
        return "smartphone technology modern"
    defaults = ["friends talking lifestyle", "city street market", "cooking kitchen food", "celebration surprise"]
    return defaults[idx % len(defaults)]


def fetch_pexels_clip(query: str, api_key: str, dest_mp4: str, used_ids: set[int]) -> bool:
    params = urllib.parse.urlencode({
        "query": query,
        "orientation": "portrait",
        "per_page": 8,
    })
    url = f"https://api.pexels.com/videos/search?{params}"
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": api_key,
            "User-Agent": "TrendNovaAutomation/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError, json.JSONDecodeError) as e:
        print(f"Pexels search failed for '{query}': {e}")
        return False

    videos = data.get("videos") or []
    for vid in videos:
        vid_id = vid.get("id")
        if vid_id in used_ids:
            continue
        files = vid.get("video_files") or []
        # Prefer mp4 files with decent resolution
        mp4_files = [
            f for f in files
            if f.get("file_type") == "video/mp4" and f.get("link")
        ]
        if not mp4_files:
            continue
        mp4_files.sort(key=lambda x: abs((x.get("height") or 1280) - 1280))
        chosen_url = mp4_files[0]["link"]

        try:
            dl_req = urllib.request.Request(chosen_url, headers={"User-Agent": "TrendNovaAutomation/1.0"})
            with urllib.request.urlopen(dl_req, timeout=30) as dl_resp:
                content = dl_resp.read()
            if len(content) > 50000:
                with open(dest_mp4, "wb") as out:
                    out.write(content)
                if vid_id is not None:
                    used_ids.add(vid_id)
                return True
        except Exception as e:
            print(f"Pexels download failed for clip {vid_id}: {e}")
            continue
    return False


def build_video_from_segments(voice_path: str, beats: list[str], topic: str, api_key: str, out_video_path: str) -> None:
    duration = get_audio_duration(voice_path) + 0.3
    n = max(1, len(beats))
    per_beat = max(2.5, duration / n)
    used_ids: set[int] = set()
    segment_paths: list[str] = []

    for idx, beat in enumerate(beats):
        seg_out = os.path.join("output", f"seg_{idx + 1}.mp4")
        raw_clip = os.path.join("output", f"raw_pexels_{idx + 1}.mp4")
        query = build_query_for_beat(beat, topic, idx)

        got_pexels = bool(api_key) and fetch_pexels_clip(query, api_key, raw_clip, used_ids)
        if got_pexels and os.path.exists(raw_clip):
            cmd = [
                "ffmpeg",
                "-y",
                "-stream_loop",
                "-1",
                "-i",
                raw_clip,
                "-t",
                f"{per_beat:.2f}",
                "-vf",
                "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,fps=24,format=yuv420p",
                "-an",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "23",
                seg_out,
            ]
        else:
            fb_img = os.path.join("output", f"fallback_{idx + 1}.jpg")
            build_fallback_slide(beat, idx, n, topic, fb_img)
            cmd = [
                "ffmpeg",
                "-y",
                "-loop",
                "1",
                "-t",
                f"{per_beat:.2f}",
                "-i",
                fb_img,
                "-vf",
                "scale=1080:1920,setsar=1,fps=24,format=yuv420p",
                "-an",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "23",
                seg_out,
            ]

        subprocess.run(cmd, check=True)
        segment_paths.append(seg_out)

    # Concatenate video segments and attach voiceover + soft ambient bed
    concat_list = os.path.join("output", "segments.txt")
    with open(concat_list, "w", encoding="utf-8") as f:
        for sp in segment_paths:
            f.write(f"file '{os.path.abspath(sp).replace(chr(92), '/')}'\n")

    merged_video = os.path.join("output", "merged_silent.mp4")
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            concat_list,
            "-c:v",
            "copy",
            merged_video,
        ],
        check=True,
    )

    final_cmd = [
        "ffmpeg",
        "-y",
        "-i",
        merged_video,
        "-f",
        "lavfi",
        "-i",
        f"sine=frequency=130:beep_factor=1:sample_rate=44100:duration={duration:.2f}",
        "-i",
        voice_path,
        "-filter_complex",
        "[1:a]lowpass=f=240,volume=0.025[bgm];[2:a]volume=1.15[voice];[bgm][voice]amix=inputs=2:duration=shortest:dropout_transition=2[aout]",
        "-map",
        "0:v",
        "-map",
        "[aout]",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-shortest",
        out_video_path,
    ]
    subprocess.run(final_cmd, check=True)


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
    api_key = os.environ.get("PEXELS_API_KEY", "").strip()

    print(f"Building visual story Short across {len(beats)} scenes (Pexels enabled: {bool(api_key)})...")
    build_video_from_segments(voice_path, beats, topic, api_key, video_path)

    print("SUCCESS: Created", video_path, f"({os.path.getsize(video_path)} bytes)")
    print("SUCCESS: Created", thumb_path, f"({os.path.getsize(thumb_path)} bytes)")


if __name__ == "__main__":
    main()
