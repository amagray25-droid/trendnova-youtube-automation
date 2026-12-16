import asyncio
import json
import os
import edge_tts

# Natural Indian-English or Global-English neural voices (100% free, no API key needed)
VOICE = "en-IN-PrabhatNeural"  # You can also switch to "en-IN-NeerjaNeural" or "en-US-AndrewMultilingualNeural"


async def create_voice_and_subtitles(text: str, audio_path: str, srt_path: str) -> None:
    communicate = edge_tts.Communicate(text=text, voice=VOICE, rate="+4%")
    submaker = edge_tts.SubMaker()

    with open(audio_path, "wb") as audio_file:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_file.write(chunk["data"])
            elif chunk["type"] in ("WordBoundary", "SentenceBoundary"):
                submaker.feed(chunk)

    srt_content = submaker.get_srt()
    with open(srt_path, "w", encoding="utf-8") as srt_file:
        srt_file.write(srt_content)


def main():
    script_path = os.path.join("output", "daily_script.json")
    if not os.path.exists(script_path):
        raise FileNotFoundError(f"Missing {script_path}. Run generate_script.py first.")

    with open(script_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    narration = data.get("narration_script", "").strip()
    if not narration:
        raise ValueError("narration_script is empty in daily_script.json")

    os.makedirs("output", exist_ok=True)
    audio_path = os.path.join("output", "voiceover.mp3")
    srt_path = os.path.join("output", "captions.srt")

    print(f"Generating voiceover with {VOICE}...")
    asyncio.run(create_voice_and_subtitles(narration, audio_path, srt_path))

    if not os.path.exists(audio_path) or os.path.getsize(audio_path) == 0:
        raise RuntimeError("Voiceover MP3 was not generated properly.")

    print(f"SUCCESS: Created {audio_path} ({os.path.getsize(audio_path)} bytes)")
    print(f"SUCCESS: Created {srt_path} ({os.path.getsize(srt_path)} bytes)")


if __name__ == "__main__":
    main()
