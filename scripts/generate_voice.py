import asyncio
import json
import os
import re
import subprocess
import edge_tts


# Hinglish/Hindi tech explainers ke liye Madhur best rehta hai.
# Pure Indian English script ho to "en-IN-PrabhatNeural" use kar sakte hain.
DEFAULT_VOICE = "hi-IN-MadhurNeural"
VOICE_RATE = "+5%"
VOICE_PITCH = "-2Hz"


def humanize_script_text(text: str) -> str:
    """Adds subtle punctuation pauses so TTS sounds more conversational."""
    text = text.strip()
    # Replace double spaces
    text = re.sub(r"\s+", " ", text)
    # Give natural breathing pause after colons and dashes
    text = text.replace(": ", " — ")
    # Ensure sentence breaks have clean spacing
    text = re.sub(r"([.!?])([^\s])", r"\1 \2", text)
    return text


async def synthesize_voice(text: str, raw_out: str, voice: str) -> None:
    communicate = edge_tts.Communicate(
        text=text,
        voice=voice,
        rate=VOICE_RATE,
        pitch=VOICE_PITCH,
    )
    await communicate.save(raw_out)


def polish_audio_with_ffmpeg(raw_mp3: str, final_mp3: str) -> None:
    """Adds warmth, light compression, and YouTube-friendly loudness normalization."""
    af_chain = (
        "highpass=f=80,"
        "equalizer=f=220:t=q:w=1.2:g=2.5,"
        "equalizer=f=3500:t=q:w=1.4:g=2.0,"
        "acompressor=threshold=-18dB:ratio=3:attack=10:release=120,"
        "loudnorm=I=-16:TP=-1.5:LRA=11"
    )
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        raw_mp3,
        "-af",
        af_chain,
        "-ar",
        "44100",
        "-ac",
        "1",
        "-b:a",
        "192k",
        final_mp3,
    ]
    subprocess.run(cmd, check=True)


def main():
    script_path = os.path.join("output", "daily_script.json")
    raw_voice_path = os.path.join("output", "voiceover_raw.mp3")
    final_voice_path = os.path.join("output", "voiceover.mp3")

    if not os.path.exists(script_path):
        raise FileNotFoundError(f"Missing required file: {script_path}")

    with open(script_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    narration = (data.get("narration_script") or "").strip()
    if not narration:
        raise ValueError("narration_script is empty in daily_script.json")

    humanized_text = humanize_script_text(narration)
    voice = os.environ.get("TTS_VOICE", DEFAULT_VOICE).strip() or DEFAULT_VOICE

    print(f"Generating humanized voiceover with {voice} (rate={VOICE_RATE}, pitch={VOICE_PITCH})...")
    asyncio.run(synthesize_voice(humanized_text, raw_voice_path, voice))

    print("Polishing audio warmth & loudness with FFmpeg...")
    try:
        polish_audio_with_ffmpeg(raw_voice_path, final_voice_path)
        if os.path.exists(raw_voice_path):
            os.remove(raw_voice_path)
    except Exception as e:
        print(f"Warning: FFmpeg polish failed ({e}), using raw TTS audio.")
        os.replace(raw_voice_path, final_voice_path)

    print("SUCCESS: Created humanized", final_voice_path, f"({os.path.getsize(final_voice_path)} bytes)")


if __name__ == "__main__":
    main()
