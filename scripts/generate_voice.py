import asyncio
import json
import os
import re
import subprocess
import tempfile
import edge_tts


DEFAULT_VOICE = "en-IN-PrabhatNeural"
HINDI_VOICE = "hi-IN-MadhurNeural"


def split_sentences(text: str) -> list[str]:
    clean = re.sub(r"\s+", " ", text.strip())
    parts = [s.strip() for s in re.split(r"(?<=[.!?])\s+", clean) if s.strip()]
    return parts or [clean]


def looks_devanagari(text: str) -> bool:
    return bool(re.search(r"[\u0900-\u097F]", text))


def make_silence_mp3(duration_sec: float, out_path: str) -> None:
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"anullsrc=r=44100:cl=mono:d={duration_sec:.3f}",
            "-c:a",
            "libmp3lame",
            "-b:a",
            "192k",
            out_path,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


async def synth_part(text: str, voice: str, rate: str, pitch: str, out_path: str) -> None:
    comm = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
    await comm.save(out_path)


def polish_final_audio(concat_mp3: str, final_mp3: str) -> None:
    af_chain = (
        "highpass=f=75,"
        "treble=g=1.2:f=4200,"
        "acompressor=threshold=-20dB:ratio=2.5:attack=15:release=160,"
        "loudnorm=I=-16:TP=-1.5:LRA=11"
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            concat_mp3,
            "-af",
            af_chain,
            "-ar",
            "44100",
            "-ac",
            "1",
            "-b:a",
            "192k",
            final_mp3,
        ],
        check=True,
    )


def main():
    script_path = os.path.join("output", "daily_script.json")
    final_voice_path = os.path.join("output", "voiceover.mp3")

    if not os.path.exists(script_path):
        raise FileNotFoundError(f"Missing required file: {script_path}")

    with open(script_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    narration = (data.get("narration_script") or "").strip()
    if not narration:
        raise ValueError("narration_script is empty in daily_script.json")

    env_voice = os.environ.get("TTS_VOICE", "").strip()
    if env_voice:
        voice = env_voice
    else:
        voice = HINDI_VOICE if looks_devanagari(narration) else DEFAULT_VOICE

    sentences = split_sentences(narration)
    total = len(sentences)

    async def build_all(tmp_dir: str) -> list[str]:
        files = []
        for i, sent in enumerate(sentences):
            if i == 0:
                rate, pitch = "+9%", "+1Hz"
            elif i == total - 1:
                rate, pitch = "-2%", "-3Hz"
            else:
                rate, pitch = "+4%", "-1Hz"

            part_path = os.path.join(tmp_dir, f"part_{i}.mp3")
            await synth_part(sent, voice, rate, pitch, part_path)
            files.append(part_path)

            if i < total - 1:
                pause_sec = 0.34 if i == total - 2 else 0.22
                pause_path = os.path.join(tmp_dir, f"pause_{i}.mp3")
                make_silence_mp3(pause_sec, pause_path)
                files.append(pause_path)
        return files

    with tempfile.TemporaryDirectory() as tmp_dir:
        parts = asyncio.run(build_all(tmp_dir))
        list_path = os.path.join(tmp_dir, "list.txt")
        with open(list_path, "w", encoding="utf-8") as lf:
            for p in parts:
                lf.write(f"file '{p.replace(chr(92), '/')}'\n")

        concat_mp3 = os.path.join(tmp_dir, "concat.mp3")
        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", list_path, "-c:a", "libmp3lame", "-b:a", "192k", concat_mp3],
            check=True,
        )
        polish_final_audio(concat_mp3, final_voice_path)

    print(f"SUCCESS: Created {final_voice_path} using {voice}")


if __name__ == "__main__":
    main()
