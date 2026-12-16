import json
import math
import os
import subprocess
from PIL import Image, ImageDraw, ImageFont


def get_audio_duration(audio_path: str) -> float:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        audio_path,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return max(10.0, float(res.stdout.strip()))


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


def draw_wrapped_text(draw, text: str, box_x: int, box_y: int, box_w: int, font, fill):
    words = text.split()
    lines = []
    current = ""
    for word in words:
        trial = f"{current} {word}".strip()
        bbox = draw.textbbox((0, 0), trial, font=font)
        if (bbox[2] - bbox[0]) <= box_w:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)

    y = box_y
    for line in lines[:5]:
        bbox = draw.textbbox((0, 0), line, font=font)
        line_h = (bbox[3] - bbox[1]) + 14
        draw.text((box_x, y), line, font=font, fill=fill)
        y += line_h
    return y


def build_thumbnail(data: dict, out_path: str) -> None:
    w, h = 1280, 720
    img = Image.new("RGB", (w, h), (14, 18, 34))
    draw = ImageDraw.Draw(img)

    # Smooth background gradient blocks
    for x in range(0, w, 16):
        ratio = x / w
        r = int(14 + ratio * 28)
        g = int(18 + ratio * 22)
        b = int(34 + math.sin(ratio * math.pi) * 45)
        draw.rectangle([x, 0, x + 16, h], fill=(r, g, b))

    # Accent bar & badge
    draw.rectangle([60, 60, 340, 112], fill=(239, 68, 68))
    badge_font = load_font(28, bold=True)
    draw.text((82, 70), "TRENDNOVA", font=badge_font, fill=(255, 255, 255))

    hook_text = (data.get("thumbnail_text") or data.get("selected_topic") or "TRENDING NOW").upper()
    hook_font = load_font(78, bold=True)
    next_y = draw_wrapped_text(draw, hook_text, 60, 165, w - 120, hook_font, (255, 255, 255))

    topic_text = data.get("selected_topic", "")
    if topic_text:
        sub_font = load_font(34, bold=False)
        draw_wrapped_text(draw, topic_text, 60, max(next_y + 30, 470), w - 120, sub_font, (203, 213, 225))

    img.save(out_path, "JPEG", quality=92)


def build_short_video(voice_path: str, srt_path: str, out_video_path: str) -> None:
    duration = get_audio_duration(voice_path) + 0.5
    dur_str = f"{duration:.2f}"

    # Visual background (1080x1920) + subtle ambient background music (zero copyright risk)
    base_cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "lavfi",
        "-i",
        f"color=c=#0f172a:s=1080x1920:d={dur_str}:r=30",
        "-f",
        "lavfi",
        "-i",
        f"sine=frequency=110:beep_factor=1:sample_rate=44100:duration={dur_str}",
        "-i",
        voice_path,
        "-filter_complex",
        (
            "[0:v]drawbox=x=0:y=260:w=1080:h=8:color=#ef4444@0.85:t=fill,"
            "drawbox=x=0:y=1640:w=1080:h=8:color=#38bdf8@0.75:t=fill[bg];"
            "[1:a]lowpass=f=240,volume=0.035[bgm];"
            "[2:a]volume=1.15[voice];"
            "[bgm][voice]amix=inputs=2:duration=first:dropout_transition=2[aout]"
        ),
        "-map",
        "[bg]",
        "-map",
        "[aout]",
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
    subprocess.run(base_cmd, check=True)

    # Try burning subtitles if captions.srt exists and is non-empty
    if os.path.exists(srt_path) and os.path.getsize(srt_path) > 0:
        captioned_path = out_video_path.replace(".mp4", "_subbed.mp4")
        escaped_srt = srt_path.replace("\\", "/").replace(":", "\\:")
        sub_cmd = [
            "ffmpeg",
            "-y",
            "-i",
            out_video_path,
            "-vf",
            (
                f"subtitles='{escaped_srt}':force_style="
                "'FontName=DejaVu Sans,FontSize=20,PrimaryColour=&H00FFFFFF,"
                "OutlineColour=&H00000000,BorderStyle=3,Outline=2,Shadow=1,"
                "Alignment=2,MarginV=160'"
            ),
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "24",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "copy",
            captioned_path,
        ]
        try:
            subprocess.run(sub_cmd, check=True)
            os.replace(captioned_path, out_video_path)
            print("Subtitles burned cleanly into video.")
        except Exception as e:
            print(f"Warning: Could not burn subtitles ({e}). Keeping clean video.")
            if os.path.exists(captioned_path):
                os.remove(captioned_path)


def main():
    script_path = os.path.join("output", "daily_script.json")
    voice_path = os.path.join("output", "voiceover.mp3")
    srt_path = os.path.join("output", "captions.srt")
    video_path = os.path.join("output", "final_short.mp4")
    thumb_path = os.path.join("output", "thumbnail.jpg")

    for req_file in (script_path, voice_path):
        if not os.path.exists(req_file):
            raise FileNotFoundError(f"Missing required file: {req_file}")

    with open(script_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    os.makedirs("output", exist_ok=True)
    print("Building thumbnail...")
    build_thumbnail(data, thumb_path)

    print("Rendering 9:16 vertical Short video with FFmpeg...")
    build_short_video(voice_path, srt_path, video_path)

    print("SUCCESS: Created", video_path, f"({os.path.getsize(video_path)} bytes)")
    print("SUCCESS: Created", thumb_path, f"({os.path.getsize(thumb_path)} bytes)")


if __name__ == "__main__":
    main()
