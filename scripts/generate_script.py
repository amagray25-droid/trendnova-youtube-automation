import json
import os
import random
import urllib.error
import urllib.request


CASE_STUDY_TOPICS = [
    {
        "topic": "Why Cheap Pricing Alone Doesn't Guarantee Product Success",
        "thumbnail_text": "CHEAP PRICE TRAP?",
        "story": (
            "Ek zabardast idea aur kam keemat sunne mein har kisi ko badi jeet lagti hai. "
            "Shuru mein hype aur expectations aasman par hoti hain, lekin market mein tikne ke liye sirf sasta hona kaafi nahi hota. "
            "Jab buyers ko quality, trust, ya status value mein compromise dikhne lagta hai, tab demand dheere-dheere ruk jaati hai. "
            "Asli seekh yeh hai: product ko sirf sasta nahi, balki logon ki zaroorat aur bharose ke laayak banana padta hai."
        ),
        "hashtags": ["#Shorts", "#TrendNova", "#BusinessCaseStudy", "#HindiStory", "#MarketingLesson"],
    },
    {
        "topic": "How Fast Scaling Without Distribution Breaks Good Ideas",
        "thumbnail_text": "SCALE BEFORE READY?",
        "story": (
            "Kai brands ka product behtareen hota hai, par launch ke waqt sahi jagah aur sahi buyers tak pahunch nahi paata. "
            "Agar delivery, support, ya customer experience mein rukawat aaye, toh pehli impression hi kamzor pad jaati hai. "
            "Dheere-dheere log doosre aasaan aur bharosemand options ki taraf shift ho jaate hain. "
            "Asli seekh yeh hai: sirf banana kaafi nahi, sahi channel aur aasaan access bhi utna hi zaroori hai."
        ),
        "hashtags": ["#Shorts", "#TrendNova", "#StartupStory", "#CaseStudyHindi", "#BusinessTips"],
    },
    {
        "topic": "Why Customer Perception Beats Spec Sheets Every Time",
        "thumbnail_text": "PERCEPTION VS SPECS",
        "story": (
            "Engineers aur builders aksar features, numbers, aur technical strength par dhyan dete hain. "
            "Lekin aam customer faisla karte waqt sabse pehle yeh dekhta hai ki uske aas-paas is cheez ki kya chhavi bani hai. "
            "Ek negative tag ya galat positioning achhe features ko bhi peeche chhod sakti hai. "
            "Asli seekh yeh hai: market mein wahi jeetta hai jo features ke saath-saath sahi perception bhi build kare."
        ),
        "hashtags": ["#Shorts", "#TrendNova", "#BrandingLesson", "#HindiExplainer", "#GrowthMindset"],
    },
    {
        "topic": "The Hidden Risk of Adding Features Without Fixing Core Value",
        "thumbnail_text": "MORE FEATURES, LESS FIT?",
        "story": (
            "Jab kisi product ki growth rukti hai, toh aksar naye features aur updates jodne ki koshish ki jaati hai. "
            "Lekin agar keemat badh jaaye aur asli problem phir bhi poori tarah hal na ho, toh customer naya option chunta hai. "
            "Competition mein wahi aage nikalta hai jo core experience ko simple aur strong rakhta hai. "
            "Asli seekh yeh hai: har naya feature tabhi kaam karta hai jab buniyadi vaada mazboot ho."
        ),
        "hashtags": ["#Shorts", "#TrendNova", "#ProductStrategy", "#CaseStudy", "#HindiShorts"],
    },
]


def call_gemini_for_case_study(api_key: str, item: dict) -> dict | None:
    prompt = (
        "You are a Hindi storytelling and business case-study scriptwriter for YouTube Shorts channel TrendNova.\n"
        "Write an engaging Hindi (written in clean Roman Hindi/Hinglish or clear Hindi story flow) case-study script "
        "inspired by this business lesson:\n"
        f"Topic: {item['topic']}\n"
        f"Reference Flow: {item['story']}\n\n"
        "Rules:\n"
        "- Follow a clear 4-part documentary arc in narration_script: Hook -> Context/Idea -> Turning Point/Mistake -> Key Lesson.\n"
        "- Keep narration_script around 90 to 120 words (about 38-50 seconds of natural voiceover).\n"
        "- Avoid political controversies or copyrighted trademarks.\n"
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
                "temperature": 0.75,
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

    item = random.choice(CASE_STUDY_TOPICS)
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()

    generated = call_gemini_for_case_study(api_key, item) if api_key else None

    if generated:
        title = str(generated.get("title") or f"{item['thumbnail_text']} #Shorts").strip()[:100]
        selected_topic = str(generated.get("selected_topic") or item["topic"]).strip()
        narration_script = str(generated.get("narration_script") or item["story"]).strip()
        thumbnail_text = str(generated.get("thumbnail_text") or item["thumbnail_text"]).strip()
        description = str(
            generated.get("description")
            or f"Business & story case study on TrendNova: {selected_topic}."
        ).strip()
        raw_tags = generated.get("hashtags") or item["hashtags"]
        hashtags = [
            t if str(t).startswith("#") else f"#{t}"
            for t in raw_tags
            if str(t).strip()
        ][:6] or item["hashtags"]
    else:
        selected_topic = item["topic"]
        narration_script = item["story"]
        thumbnail_text = item["thumbnail_text"]
        title = f"{thumbnail_text} - {selected_topic[:55]} #Shorts"[:100]
        description = f"Business & story case study on TrendNova: {selected_topic}."
        hashtags = item["hashtags"]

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

    print("SUCCESS: Generated Hindi case-study script at", out_path)
    print("Topic:", selected_topic)


if __name__ == "__main__":
    main()
