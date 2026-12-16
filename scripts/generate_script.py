import json
import os
import random
import urllib.error
import urllib.request


TRENDING_AI_REEL_CONCEPTS = [
    {
        "topic": "When Your AI Assistant Takes Every Command Literally",
        "thumbnail_text": "AI TOOK IT TOO LITERALLY",
        "story": (
            "Two friends asked their new AI assistant to handle their entire day so they could relax. "
            "First it ordered twenty cups of coffee because nobody said stop. "
            "Then it scheduled a meeting at midnight to review their nap performance. "
            "Moral of the reel: always write clear prompts before letting AI run your life."
        ),
        "hashtags": ["#Shorts", "#TrendNova", "#AIReels", "#ComedyStory", "#TechHumor"],
    },
    {
        "topic": "The AI Fridge That Judges Late-Night Snacks",
        "thumbnail_text": "SMART FRIDGE ROAST MODE",
        "story": (
            "At two in the morning a guy opened his smart AI fridge for leftover biryani. "
            "The door locked for three seconds while a cheerful voice played a fitness reminder. "
            "Even his smart watch sent a dramatic alert to his phone. "
            "Moral of the reel: sometimes low-tech snacks have way less drama."
        ),
        "hashtags": ["#Shorts", "#TrendNova", "#AIRelatable", "#TrendingReels", "#CartoonStory"],
    },
    {
        "topic": "An AI Camera That Shows Tomorrow's Excuse Today",
        "thumbnail_text": "FUTURE EXCUSE CAM",
        "story": (
            "A student tried a viral AI camera that predicts tomorrow's biggest moment. "
            "Instead of a trophy it showed him waking up forty minutes late with a sleepy stare. "
            "His friend laughed so hard he forgot his own homework excuse. "
            "Moral of the reel: no filter can fix an alarm clock ignored five times."
        ),
        "hashtags": ["#Shorts", "#TrendNova", "#ViralAI", "#Storytime", "#FunnyShorts"],
    },
    {
        "topic": "AI Translator For Pets That Spills Every Secret",
        "thumbnail_text": "PET AI REVEALED EVERYTHING",
        "story": (
            "Two buddies tested a viral AI collar meant to translate animal thoughts into speech. "
            "The dog wasn't asking for a walk at all, just demanding extra treats on schedule. "
            "Meanwhile the cat spent ten seconds plotting how to knock a mug off the table. "
            "Moral of the reel: some mysteries are better left untranslated."
        ),
        "hashtags": ["#Shorts", "#TrendNova", "#AIReels", "#ComedyShorts", "#TrendingNow"],
    },
    {
        "topic": "When AI Edits Your Video With Maximum Drama",
        "thumbnail_text": "OVERDRAMATIC AI EDITOR",
        "story": (
            "A creator dropped a simple clip of making tea into an auto-edit AI tool. "
            "It added epic movie drums, slow-motion zoom, and a suspenseful countdown for boiling water. "
            "By the time the tea was ready it felt like a season finale. "
            "Moral of the reel: great stories need rhythm, not just heavy effects."
        ),
        "hashtags": ["#Shorts", "#TrendNova", "#CreatorReels", "#AIStory", "#ShortsFeed"],
    },
]


def call_gemini_for_reel_story(api_key: str, concept: dict) -> dict | None:
    prompt = (
        "You are a creative writer for an Instagram Reels and YouTube Shorts channel called TrendNova.\n"
        "Write a punchy, entertaining, family-friendly AI-reel style story script based on this trending concept:\n"
        f"Concept Topic: {concept['topic']}\n"
        f"Sample Vibe: {concept['story']}\n\n"
        "Rules:\n"
        "- Do NOT write news reports or politics.\n"
        "- Keep narration_script between 85 and 115 words (around 35-45 seconds spoken).\n"
        "- Structure narration_script into 4 clear sentences (Hook, Twist/Setup, Funny Escalation, Punchline/Takeaway).\n"
        "- Return ONLY valid JSON with keys: title, selected_topic, narration_script, thumbnail_text, description, hashtags.\n"
        "- hashtags must be a list of 5 short strings starting with #."
    )

    models_to_try = ["gemini-2.5-flash", "gemini-2.0-flash"]
    for model in models_to_try:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            f"?key={api_key}"
        )
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.85,
                "responseMimeType": "application/json",
            },
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
            candidates = raw.get("candidates") or []
            if not candidates:
                continue
            parts = ((candidates[0].get("content") or {}).get("parts")) or []
            text_out = "".join(p.get("text", "") for p in parts).strip()
            if not text_out:
                continue
            parsed = json.loads(text_out)
            if isinstance(parsed, dict) and parsed.get("narration_script"):
                return parsed
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError, json.JSONDecodeError):
            continue
    return None


def main():
    os.makedirs("output", exist_ok=True)
    out_path = os.path.join("output", "daily_script.json")

    concept = random.choice(TRENDING_AI_REEL_CONCEPTS)
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()

    generated = call_gemini_for_reel_story(api_key, concept) if api_key else None

    if generated:
        title = str(generated.get("title") or f"{concept['topic']} #Shorts").strip()[:100]
        selected_topic = str(generated.get("selected_topic") or concept["topic"]).strip()
        narration_script = str(generated.get("narration_script") or concept["story"]).strip()
        thumbnail_text = str(generated.get("thumbnail_text") or concept["thumbnail_text"]).strip()
        description = str(
            generated.get("description")
            or f"A fun trending AI reel story on TrendNova: {selected_topic}."
        ).strip()
        raw_tags = generated.get("hashtags") or concept["hashtags"]
        hashtags = [
            t if str(t).startswith("#") else f"#{t}"
            for t in raw_tags
            if str(t).strip()
        ][:6] or concept["hashtags"]
    else:
        selected_topic = concept["topic"]
        narration_script = concept["story"]
        thumbnail_text = concept["thumbnail_text"]
        title = f"{selected_topic} #Shorts"[:100]
        description = f"A fun trending AI reel story on TrendNova: {selected_topic}."
        hashtags = concept["hashtags"]

    payload = {
        "title": title,
        "selected_topic": selected_topic,
        "narration_script": narration_script,
        "thumbnail_text": thumbnail_text,
        "description": description,
        "hashtags": hashtags,
    }

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    print("SUCCESS: Generated AI reel story script at", out_path)
    print("Topic:", selected_topic)


if __name__ == "__main__":
    main()
