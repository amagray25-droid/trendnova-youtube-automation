import json
import math
import os
import re
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from PIL import Image, ImageDraw, ImageFont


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
        return [narration.strip() or "Tech breakdown"]
    beats = []
    chunk = max(1, math.ceil(len(sentences) / num_beats))
    for i in range(0, len(sentences), chunk):
        part = " ".join(sentences[i : i + chunk]).strip()
        if part:
            beats.append(part)
    return beats[:5]


def fit_lines(draw, text: str, max_w: int, font, max_lines: int) -> list[str]:
    words = text.split()
    lines, cur = [], ""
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


def draw_fitted(draw, text: str, x: int, y: int, max_w: int, font, fill, max_lines: int = 3, gap: int = 10):
    curr_y = y
    for line in fit_lines(draw, text, max_w, font, max_lines):
        bbox = draw.textbbox((0, 0), line, font=font)
        draw.text((x, curr_y), line, font=font, fill=fill)
        curr_y += (bbox[3] - bbox[1]) + gap
    return curr_y


def build_overlay_png(
    beat_text: str,
    idx: int,
    total: int,
    topic: str,
    hook_stat: str,
    out_png: str,
) -> None:
    w, h = 1080, 1920
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    badge_f = load_font(26, bold=True)
    topic_f = load_font(26, bold=True)
    stat_f = load_font(44, bold=True)
    lbl_f = load_font(22, bold=True)

    draw.rounded_rectangle([56, 68, 405, 126], radius=20, fill=(10, 12, 18, 235), outline=(255, 122, 0, 255), width=3)
    draw.text((80, 82), f"TECH BRIEF  {idx + 1}/{total}", font=badge_f, fill=(255, 175, 65, 255))

    prog_w = w - 112
    draw.rounded_rectangle([56, 136, w - 56, 144], radius=4, fill=(255, 255, 255, 45))
    fill_w = max(48, int(prog_w * ((idx + 1) / max(1, total))))
    draw.rounded_rectangle([56, 136, 56 + fill_w, 144], radius=4, fill=(255, 122, 0, 255))

    if topic:
        draw.rounded_rectangle([56, 156, w - 56, 214], radius=16, fill=(10, 12, 18, 215))
        draw_fitted(draw, topic, 78, 170, w - 156, topic_f, (242, 246, 250, 255), max_lines=1, gap=4)

    hud_y0 = 1425
    draw.rounded_rectangle([56, hud_y0, w - 56, 1830], radius=28, fill=(9, 11, 16, 232), outline=(255, 122, 0, 140), width=2)

    nums = re.findall(r"\b\d+[xX%]?\b", beat_text)
    cleaned_hook = (hook_stat or "").strip().upper()
    if idx == 0 and cleaned_hook:
        stat_tag = cleaned_hook
    elif nums:
        stat_tag = nums[0].upper()
    elif cleaned_hook:
        stat_tag = cleaned_hook
    else:
        stat_tag = f"0{idx + 1}X"
    draw.text((86, hud_y0 + 24), f"KEY SIGNAL: {stat_tag}", font=stat_f, fill=(255, 132, 18, 255))

    ratios = [(0.90, "EFFICIENCY"), (0.58, "LEGACY")] if idx % 2 == 0 else [(0.93, "READINESS"), (0.52, "FRICTION")]
    by = hud_y0 + 98
    for ratio, name in ratios:
        draw.text((86, by), name, font=lbl_f, fill=(215, 222, 232, 255))
        draw.rounded_rectangle([260, by + 2, w - 90, by + 30], radius=12, fill=(32, 36, 48, 245))
        draw.rounded_rectangle([260, by + 2, 260 + int((w - 350) * ratio), by + 30], radius=12, fill=(255, 122, 0, 255))
        by += 54

    short_note = " ".join(beat_text.split()[:10])
    draw_fitted(draw, short_note, 86, hud_y0 + 216, w - 172, topic_f, (250, 252, 255, 255), max_lines=2, gap=8)

    img.save(out_png, "PNG")


def build_thumbnail(data: dict, out_path: str) -> None:
    w, h = 1280, 720
    img = Image.new("RGB", (w, h), (10, 12, 18))
    draw = ImageDraw.Draw(img)
    draw.ellipse([720, 40, 1260, 680], fill=(205, 76, 0))
    draw.rounded_rectangle([60, 56, 320, 110], radius=18, fill=(255, 122, 0))
    badge_f = load_font(28, bold=True)
    draw.text((84, 68), "TRENDNOVA", font=badge_f, fill=(10, 12, 18))

    hook_f = load_font(74, bold=True)
    hook_txt = (data.get("thumbnail_text") or data.get("selected_topic") or "TECH SHIFT").upper()
    y_next = draw_fitted(draw, hook_txt, 60, 165, w - 120, hook_f, (255, 255, 255), max_lines=3, gap=14)

    topic_txt = data.get("selected_topic", "")
    if topic_txt:
        sub_f = load_font(32, bold=False)
        draw_fitted(draw, topic_txt, 60, max(y_next + 24, 490), w - 120, sub_f, (226, 232, 240), max_lines=2, gap=10)
    img.save(out_path, "JPEG", quality=94)


def query_for_beat(beat_text: str, topic: str, idx: int, visual_queries: list[str] | None = None) -> str:
    if visual_queries and idx < len(visual_queries):
        q = str(visual_queries[idx]).strip()
        if q:
            return q
    s = f"{topic} {beat_text}".lower()
    if any(k in s for k in ["battery", "ev", "charge", "energy"]):
        return "electric car battery technology"
    if any(k in s for k in ["drone", "plane", "flight", "delivery"]):
        return "drone aerial technology"
    if any(k in s for k in ["ai", "chip", "model", "server", "phone"]):
        return "computer chip circuit futuristic"
    fallback_queries = [
        "technology laboratory futuristic",
        "data center server",
        "modern city aerial",
        "engineering prototype",
    ]
    return fallback_queries[idx % len(fallback_queries)]


def fetch_pexels_clip(query: str, api_key: str, dest_mp4: str, used_ids: set[int]) -> bool:
    params = urllib.parse.urlencode({"query": query, "orientation": "portrait", "per_page": 8})
    req = urllib.request.Request(
        f"https://api.pexels.com/videos/search?{params}",
        headers={"Authorization": api_key, "User-Agent": "TrendNovaAutomation/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError, json.JSONDecodeError) as e:
        print(f"Pexels search failed ({query}): {e}")
        return False

    for vid in data.get("videos") or []:
        vid_id = vid.get("id")
        if vid_id in used_ids:
            continue
        mp4s = [f for f in (vid.get("video_files") or []) if f.get("file_type") == "video/mp4" and f.get("link")]
        if not mp4s:
            continue
        mp4s.sort(key=lambda x: abs((x.get("height") or 1280) - 1280))
        try:
            dl_req = urllib.request.Request(mp4s[0]["link"], headers={"User-Agent": "TrendNovaAutomation/1.0"})
            with urllib.request.urlopen(dl_req, timeout=30) as dl_resp:
                content = dl_resp.read()
            if len(content) > 50000:
                with open(dest_mp4, "wb") as f:
                    f.write(content)
                if vid_id is not None:
                    used_ids.add(vid_id)
                return True
        except Exception as e:
            print(f"Pexels download failed ({vid_id}): {e}")
    return False


def build_video(
    voice_path: str,
    beats: list[str],
    topic: str,
    api_key: str,
    out_video_path: str,
    visual_queries: list[str] | None = None,
    hook_stat: str = "",
) -> None:
    duration = get_audio_duration(voice_path) + 0.3
    n = max(1, len(beats))
    per_beat = max(2.5, duration / n)
    used_ids: set[int] = set()
    seg_paths = []

    for idx, beat in enumerate(beats):
        overlay_png = os.path.join("output", f"hud_{idx + 1}.png")
        build_overlay_png(beat, idx, n, topic, hook_stat, overlay_png)

        seg_mp4 = os.path.join("output", f"seg_{idx + 1}.mp4")
        raw_clip = os.path.join("output", f"raw_pexels_{idx + 1}.mp4")
        q = query_for_beat(beat, topic, idx, visual_queries)
        print(f"Beat {idx + 1}/{n} Pexels query: {q}")
        has_clip = bool(api_key) and fetch_pexels_clip(q, api_key, raw_clip, used_ids)

        motion_vf = (
            "scale=1166:2074:force_original_aspect_ratio=increase,"
            "crop=1080:1920:'(iw-ow)*(0.5+0.2*sin(t*0.7))':'(ih-oh)*(0.5+0.2*cos(t*0.7))',"
            "vignette=PI/6,eq=contrast=1.06:saturation=1.08,setsar=1,fps=24"
        )

        if has_clip and os.path.exists(raw_clip):
            cmd = [
                "ffmpeg", "-y", "-stream_loop", "-1", "-i", raw_clip, "-i", overlay_png,
                "-t", f"{per_beat:.2f}",
                "-filter_complex", "[0:v]" + motion_vf + "[bg];[bg][1:v]overlay=0:0,format=yuv420p[v]",
                "-map", "[v]", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "20", seg_mp4,
            ]
        else:
            bg_img = os.path.join("output", f"bg_{idx + 1}.jpg")
            Image.new("RGB", (1166, 2074), (14, 16, 24)).save(bg_img, "JPEG")
            cmd = [
                "ffmpeg", "-y", "-loop", "1", "-i", bg_img, "-i", overlay_png,
                "-t", f"{per_beat:.2f}",
                "-filter_complex", "[0:v]" + motion_vf + "[bg];[bg][1:v]overlay=0:0,format=yuv420p[v]",
                "-map", "[v]", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "20", seg_mp4,
            ]
        subprocess.run(cmd, check=True)
        seg_paths.append(seg_mp4)

    concat_list = os.path.join("output", "segments.txt")
    with open(concat_list, "w", encoding="utf-8") as f:
        for sp in seg_paths:
            f.write(f"file '{os.path.basename(sp)}'\n")

    merged = os.path.join("output", "merged_silent.mp4")
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_list, "-c:v", "copy", merged],
            check=True,
        )
    except Exception:
        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_list, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", merged],
            check=True,
        )

    subprocess.run(
        [
            "ffmpeg", "-y", "-i", merged,
            "-f", "lavfi", "-i", f"sine=frequency=130:beep_factor=1:sample_rate=44100:duration={duration:.2f}",
            "-i", voice_path,
            "-filter_complex", "[1:a]lowpass=f=240,volume=0.025[bgm];[2:a]volume=1.18[voice];[bgm][voice]amix=inputs=2:duration=shortest:dropout_transition=2[aout]",
            "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out_video_path,
        ],
        check=True,
    )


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

    beats = split_into_beats(data.get("narration_script", ""), num_beats=4)
    topic = data.get("selected_topic", "")
    hook_stat = data.get("hook_stat", "")
    raw_queries = data.get("visual_queries") or []
    visual_queries = [str(q).strip() for q in raw_queries if str(q).strip()]
    api_key = os.environ.get("PEXELS_API_KEY", "").strip()

    build_video(
        voice_path,
        beats,
        topic,
        api_key,
        video_path,
        visual_queries=visual_queries,
        hook_stat=hook_stat,
    )
    print("SUCCESS: Created", video_path, f"({os.path.getsize(video_path)} bytes)")


if __name__ == "__main__":
    main()
