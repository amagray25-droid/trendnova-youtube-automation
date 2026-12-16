import json
import os
import re
import time
import urllib.request
import xml.etree.ElementTree as ET


def fetch_rss_headlines(url: str, limit: int = 8) -> list[str]:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 TrendNovaBot/1.0"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        xml_data = resp.read()

    root = ET.fromstring(xml_data)
    headlines = []
    for item in root.findall(".//item"):
        title_el = item.find("title")
        if title_el is not None and title_el.text:
            clean_title = re.sub(r"\s*-\s*[^-]+$", "", title_el.text.strip())
            if clean_title and clean_title not in headlines:
                headlines.append(clean_title)
        if len(headlines) >= limit:
            break
    return headlines


def get_trending_topics() -> dict:
    india_url = "https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en"
    world_url = "https://news.google.com/rss?hl=en-US&gl=US&ceid=US:en"

    india_topics = []
    world_topics = []

    try:
        india_topics = fetch_rss_headlines(india_url, limit=8)
    except Exception as e:
        print(f"Warning: Could not fetch India trends: {e}")

    try:
        world_topics = fetch_rss_headlines(world_url, limit=8)
    except Exception as e:
        print(f"Warning: Could not fetch World trends: {e}")

    if not india_topics and not world_topics:
        raise RuntimeError("No trending topics could be fetched from RSS feeds.")

    return {
        "india_trends": india_topics,
        "world_trends": world_topics,
    }


def list_candidate_models(api_key: str) -> list[str]:
    fallback_models = [
        "gemini-3.8-flash",
        "gemini-3.5-flash-lite",
        "gemini-2.5-flash",
        "gemini-2.5-flash-lite",
    ]
    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
    discovered = []

    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        for m in data.get("models", []):
            methods = m.get("supportedGenerationMethods", [])
            if "generateContent" in methods:
                name = m.get("name", "")
                short_name = name.replace("models/", "", 1)
                if short_name:
                    discovered.append(short_name)

        # Prefer flash / lite models first
        flash_models = [
            n for n in discovered if "flash" in n.lower() and "image" not in n.lower() and "tts" not in n.lower()
        ]
        other_models = [
            n for n in discovered if n not in flash_models and "image" not in n.lower() and "tts" not in n.lower()
        ]
        ordered = flash_models + other_models
        if ordered:
            print("Discovered Gemini models:", ordered[:6])
            return ordered[:6]
    except Exception as e:
        print(f"Warning: Could not list models dynamically: {e}")

    return fallback_models


def call_gemini_generate(api_key: str, prompt: str) -> str:
    models = list_candidate_models(api_key)
    last_error = None

    for model in models:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={api_key}"
        )
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.7,
                "responseMimeType": "application/json",
            },
        }
        data = json.dumps(payload).encode("utf-8")

        for attempt in range(2):
            try:
                req = urllib.request.Request(
                    url,
                    data=data,
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=45) as resp:
                    result = json.loads(resp.read().decode("utf-8"))

                candidates = result.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if parts and "text" in parts[0]:
                        print(f"Successfully generated content using model: {model}")
                        return parts[0]["text"]
                raise ValueError(f"Empty response from {model}")
            except Exception as e:
                last_error = e
                print(f"Attempt {attempt + 1} failed on {model}: {e}")
                if "404" in str(e):
                    break
                time.sleep(2 ** attempt)

    raise RuntimeError(f"All Gemini attempts failed. Last error: {last_error}")


def build_prompt(trends: dict) -> str:
    return f"""
You are a viral content researcher and scriptwriter for a YouTube channel named "TrendNova".
Below are today's trending topics from India and Worldwide:

INDIA TRENDS:
{json.dumps(trends["india_trends"], indent=2)}

WORLD TRENDS:
{json.dumps(trends["world_trends"], indent=2)}

Task:
1. Pick ONE topic that has high curiosity and viral potential for a general audience.
2. Write an engaging, original, easy-to-understand 60-second YouTube Short narration script (~120 to 145 spoken words) in clear, natural English. Avoid copyrighted quotes or sensational misinformation.
3. Provide visual search keywords (3 to 5 short stock-video search phrases) that match the script.
4. Provide a catchy YouTube Shorts title (under 80 characters, including #Shorts), a concise description, 5 relevant hashtags, and a short thumbnail text idea (2-4 words).

Return STRICTLY valid JSON matching this exact schema:
{{
  "selected_topic": "string",
  "region": "India or World",
  "title": "string",
  "thumbnail_text": "string",
  "narration_script": "string",
  "visual_keywords": ["string", "string", "string"],
  "description": "string",
  "hashtags": ["#Shorts", "#TrendNova", "#Trending", "#News", "#Facts"]
}}
""".strip()


def main():
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY environment variable is missing.")

    trends = get_trending_topics()
    prompt = build_prompt(trends)
    raw_output = call_gemini_generate(api_key, prompt)

    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_output.strip(), flags=re.MULTILINE)
    parsed = json.loads(cleaned)

    os.makedirs("output", exist_ok=True)
    output_path = os.path.join("output", "daily_script.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(parsed, f, indent=2, ensure_ascii=False)

    print("SUCCESS: Generated", output_path)
    print("Selected Topic:", parsed.get("selected_topic"))
    print("Title:", parsed.get("title"))


if __name__ == "__main__":
    main()
