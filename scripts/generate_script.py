import json
import os
import random
import urllib.error
import urllib.request

TECH_EXPLAINER_TOPICS = [
    {
        "topic": "Why Solid-State Batteries Could Change EV Range Overnight",
        "thumbnail_text": "BATTERY 5X SHIFT?",
        "story": (
            "Ek naye battery design ne EV range ka poora equation hilane ka vaada kiya hai. "
            "Purane liquid cells ke muqable solid electrolyte zyada energy pack kar sakta hai. "
            "Lekin lab test se mass production aur heat safety tak ka safar sabse bada test hota hai. "
            "Asli takeaway: charging speed aur weight dono ek saath solve hon tabhi adoption aata hai."
        ),
        "hashtags": ["#Shorts", "#TrendNova", "#TechExplainer", "#AIResearch", "#FutureTech"],
    },
    {
        "topic": "How Edge AI Runs Models Without Cloud Latency",
        "thumbnail_text": "ZERO CLOUD AI",
        "story": (
            "Ab har AI request ko door ke server bhejne ki zaroorat nahi reh rahi. "
            "Quantized models aur NPU chips phone ya camera par hi instant response de sakte hain. "
            "Privacy aur offline reliability badhti hai, par heavy reasoning abhi bhi cloud mangti hai. "
            "Asli takeaway: right task ko right hardware par chalana hi real speed deta hai."
        ),
        "hashtags": ["#Shorts", "#TrendNova", "#EdgeAI", "#TechBreakdown", "#ShortsFeed"],
    },
    {
        "topic": "Autonomous Drones vs Traditional Delivery Vans",
        "thumbnail_text": "SKY VS ROAD",
        "story": (
            "Traffic jams se bachne ke liye autonomous drones short-distance logistics test kar rahe hain. "
            "Payload limit aur weather rules abhi bhi unki sabse badi rukawat hain. "
            "Vans bulk aur consistency mein jeette hain, jabki drones urgent medical ya rural drops mein. "
            "Asli takeaway: hybrid routing future delivery ka winner ban sakta hai."
        ),
        "hashtags": ["#Shorts", "#TrendNova", "#Automation", "#TechShorts", "#Engineering"],
    },
]


def call_gemini_tech_explainer(api_key: str, item: dict) -> dict | None:
    prompt = (
        "You are a scriptwriter for TrendNova YouTube Shorts in the style of fast tech/AI visual explainers.\n"
        "Create a crisp 4-sentence Hinglish/Hindi-friendly narration_script (Hook -> Mechanism/Spec -> Tradeoff -> Takeaway) "
        f"for: {item['topic']}\n"
        "Keep it 85-115 words, no news anchor filler, no copyrighted claims.\n"
        "Return ONLY valid JSON: title, selected_topic, narration_script, thumbnail_text, description, hashtags (5 tags with #)."
    )
    for model in ("gemini-2.5-flash", "gemini-2.0-flash"):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.7, "responseMimeType": "application/json"},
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
            parts = (((raw.get("candidates") or [{}])[0].get("content") or {}).get("parts")) or []
            text_out = "".join(p.get("text", "") for p in parts).strip()
            if text_out:
                parsed = json.loads(text_out)
                if isinstance(parsed, dict) and parsed.get("narration_script"):
                    return parsed
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError, json.JSONDecodeError):
            continue
    return None


def main():
    os.makedirs("output", exist_ok=True)
    out_path = os.path.join("output", "daily_script.json")

    item = random.choice(TECH_EXPLAINER_TOPICS)
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    generated = call_gemini_tech_explainer(api_key, item) if api_key else None

    selected_topic = str((generated or {}).get("selected_topic") or item["topic"]).strip()
    narration_script = str((generated or {}).get("narration_script") or item["story"]).strip()
    thumbnail_text = str((generated or {}).get("thumbnail_text") or item["thumbnail_text"]).strip()
    title = str((generated or {}).get("title") or f"{thumbnail_text} #Shorts").strip()[:100]
    if "#shorts" not in title.lower():
        title = f"{title} #Shorts"[:100]
    description = str(
        (generated or {}).get("description")
        or f"Visual tech & AI breakdown on TrendNova: {selected_topic}."
    ).strip()
    raw_tags = (generated or {}).get("hashtags") or item["hashtags"]
    hashtags = [t if str(t).startswith("#") else f"#{t}" for t in raw_tags if str(t).strip()][:6] or item["hashtags"]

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
    print("SUCCESS: Generated tech explainer script at", out_path)


if __name__ == "__main__":
    main()
