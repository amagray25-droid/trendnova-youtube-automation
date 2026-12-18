import json
import os
import random
import urllib.error
import urllib.request

TECH_EXPLAINER_TOPICS = [
    {
        "topic": "Can AI Hack Any Password?",
        "thumbnail_text": "AI CRACKS THIS IN 2S",
        "hook_stat": "12+ CHARS",
        "visual_queries": [
            "hacker typing code dark screen",
            "cybersecurity server rack lights",
            "padlock digital security",
            "smartphone fingerprint lock",
        ],
        "story": (
            "Aapka 8-character password AI ke liye 1 second ka khel hai, lekin 14-character passphrase usse todte-todte thak jaayega. "
            "AI leaked patterns aur common words se guess karta hai, jabki salted hashing aur random entropy math ko tod nahi paate. "
            "Asli khatra weak reuse hai, algorithm nahi. "
            "Isliye password manager aur passkey dono on rakho, warna ek leak sab khol dega."
        ),
        "hashtags": ["#Shorts", "#TrendNova", "#CyberSecurity", "#AITech", "#PasswordSafety"],
    },
    {
        "topic": "How Does GPS Know Your Exact Location?",
        "thumbnail_text": "NO NET, EXACT PIN",
        "hook_stat": "4 SATS",
        "visual_queries": [
            "satellite orbit earth space",
            "city map navigation screen",
            "tall buildings urban canyon",
            "smartphone gps location",
        ],
        "story": (
            "Bina internet ke bhi GPS aapko gali ke kone tak kaise pin kar deta hai? "
            "Satellites light-speed atomic clock signals bhejte hain aur phone time-delay se distance calculate karta hai. "
            "Lekin oonchi buildings signals bounce karke accuracy gira deti hain. "
            "Asli raaz satellites nahi, nanoseconds ka math hai."
        ),
        "hashtags": ["#Shorts", "#TrendNova", "#GPSTech", "#HowItWorks", "#SpaceTech"],
    },
    {
        "topic": "What Happens Inside a CPU?",
        "thumbnail_text": "BILLIONS OF SWITCHES",
        "hook_stat": "3NM NODES",
        "visual_queries": [
            "microchip processor macro",
            "circuit board glowing lines",
            "cooling fan pc hardware",
            "data processing visualization",
        ],
        "story": (
            "Ek tap ke peeche CPU ke andar billions of transistors ek second mein arbon baar on-off hote hain. "
            "Cache memory data ko cores ke bilkul kareeb rakhti hai taaki wait na karna pade. "
            "Lekin speed badhao toh heat exponential bhadti hai aur throttling shuru hoti hai. "
            "Fast chip wahi hai jo garmi ko sabse pehle kaabu kare."
        ),
        "hashtags": ["#Shorts", "#TrendNova", "#CPUTech", "#ComputerScience", "#Hardware"],
    },
    {
        "topic": "How Does Wi-Fi Travel Through Walls?",
        "thumbnail_text": "WHY 5GHz DIES FAST",
        "hook_stat": "2.4 VS 5GHz",
        "visual_queries": [
            "wireless router blinking lights",
            "radio waves signal abstract",
            "concrete wall architecture",
            "laptop wifi connection",
        ],
        "story": (
            "Router doosre kamre mein hai, phir bhi signal kaise aata hai? "
            "2.4 GHz waves lambi hoti hain isliye deewar paar kar leti hain, jabki 5 GHz fast hai par obstacle se jaldi gir jaati hai. "
            "Paani aur metal sabse bade speed killers hain. "
            "Router ko zameen aur TV ke peeche se hatao, speed apne aap badh jaayegi."
        ),
        "hashtags": ["#Shorts", "#TrendNova", "#WiFiTech", "#Networking", "#TechExplainer"],
    },
    {
        "topic": "Can Humans Live on Mars?",
        "thumbnail_text": "MARS TRAP NOBODY TELLS",
        "hook_stat": "-63°C AVG",
        "visual_queries": [
            "mars surface red planet",
            "astronaut helmet space",
            "rocket launch night",
            "futuristic dome habitat",
        ],
        "story": (
            "Mars par jaana mushkil nahi, wahan zinda rehna asli boss fight hai. "
            "Patla atmosphere, radiation aur toxic perchlorate dust har din system test karte hain. "
            "Rocket sirf ticket hai; closed-loop oxygen aur water recycling asli survival hai. "
            "Pehli colony city nahi, ek extreme lab hogi."
        ),
        "hashtags": ["#Shorts", "#TrendNova", "#MarsMission", "#SpaceExploration", "#FutureTech"],
    },
    {
        "topic": "How Does Face Unlock Recognize You?",
        "thumbnail_text": "PHOTO SE KYUN NAHI KHULTA",
        "hook_stat": "30K+ DOTS",
        "visual_queries": [
            "facial recognition scanner futuristic",
            "infrared camera dark",
            "smartphone unlocking face",
            "biometric security grid",
        ],
        "story": (
            "Andhere mein bhi phone aapko photo dikhane par unlock kyun nahi hota? "
            "Depth sensors chehre ka 3D map banate hain aur encrypted enclave mein match karte hain. "
            "Flat 2D cameras aasani se dhokha kha jaate hain, 3D geometry nahi. "
            "Security chehre mein nahi, uske math mein chhupi hai."
        ),
        "hashtags": ["#Shorts", "#TrendNova", "#FaceUnlock", "#AIHardware", "#SmartphoneTech"],
    },
    {
        "topic": "How Does Wireless Charging Work?",
        "thumbnail_text": "WHERE 30% POWER GOES",
        "hook_stat": "HEAT LOSS",
        "visual_queries": [
            "wireless charger pad phone",
            "copper coil electromagnetic",
            "thermal camera heat",
            "battery charging percentage",
        ],
        "story": (
            "Bina cable ke charging magic nahi, alternating magnetic field ka induction hai. "
            "Pad ki coil current se field banati hai aur phone ki coil usse wapas bijli mein badalti hai. "
            "Lekin alignment thoda bhi hila toh extra energy heat ban kar waste hoti hai. "
            "Convenience ke badle aap thoda efficiency tax bharte hain."
        ),
        "hashtags": ["#Shorts", "#TrendNova", "#WirelessCharging", "#Physics", "#TechShorts"],
    },
    {
        "topic": "What Happens If the Internet Stops Worldwide?",
        "thumbnail_text": "24H BLACKOUT REALITY",
        "hook_stat": "0 SYNC",
        "visual_queries": [
            "undersea fiber optic cable",
            "stock market screens dark",
            "airport terminal crowd",
            "radio tower signal",
        ],
        "story": (
            "Agar 24 ghante ke liye global internet ruk jaaye toh payments, logistics aur cloud apps ek saath jam ho jaayenge. "
            "Undersea cables ke bina modern supply chain andhi ho jaati hai. "
            "Par local power grids aur offline radios phir bhi chalte rahenge. "
            "Asli fragility servers mein nahi, hamari dependency mein hai."
        ),
        "hashtags": ["#Shorts", "#TrendNova", "#Internet", "#TechFacts", "#GlobalTech"],
    },
    {
        "topic": "How Do Self-Driving Cars See the Road?",
        "thumbnail_text": "LIDAR VS CAMERAS",
        "hook_stat": "360° SCAN",
        "visual_queries": [
            "autonomous car highway night",
            "lidar laser scan road",
            "traffic intersection sensors",
            "dashboard ai navigation",
        ],
        "story": (
            "Self-driving car sadak dekhti nahi, har second millions of points se duniya rebuild karti hai. "
            "Cameras colors padhte hain, radar speed napta hai, aur LiDAR distance lock karta hai. "
            "Par heavy fog aur weird markings aaj bhi models ko confuse karte hain. "
            "99% driving aasan hai; 1% edge cases sab kuch decide karte hain."
        ),
        "hashtags": ["#Shorts", "#TrendNova", "#SelfDriving", "#LiDAR", "#AIRobotics"],
    },
    {
        "topic": "How Does a Zipper Work?",
        "thumbnail_text": "100 YR GENIUS LOCK",
        "hook_stat": "WEDGE ANGLE",
        "visual_queries": [
            "jacket zipper close up",
            "metal gears interlocking",
            "tailor sewing machine",
            "precision engineering macro",
        ],
        "story": (
            "Ek chhota slider do kapdon ko aise lock karta hai ki seedha kheenchne par bhi nahi khulte. "
            "Andar ka Y-shaped wedge teeth ko exact angle par angle-lock karta hai, aur ulta pull unhe release karta hai. "
            "Ek bent tooth poori chain rok sakta hai. "
            "Kabhi-kabhi sabse bada tech ek simple wedge hota hai."
        ),
        "hashtags": ["#Shorts", "#TrendNova", "#3DAnimation", "#HowItWorks", "#Engineering"],
    },
]


def load_used_topics(path: str) -> list[str]:
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_used_topics(path: str, used: list[str]) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(used[-30:], f, indent=2, ensure_ascii=False)


def call_gemini_viral_brain(api_key: str, item: dict) -> dict | None:
    prompt = (
        "You are a viral YouTube Shorts retention strategist for TrendNova (Hinglish/Hindi tech explainers).\n"
        f"Topic: {item['topic']}\n"
        f"Reference story: {item['story']}\n\n"
        "Write a high-retention 4-beat narration_script (80-110 words):\n"
        "1) 0-3s shock/myth/number hook\n"
        "2) Core mechanism with concrete tech terms\n"
        "3) Real tradeoff/failure mode\n"
        "4) Sharp 1-line punchline/takeaway\n"
        "Return ONLY valid JSON with keys: title, selected_topic, narration_script, thumbnail_text, "
        "hook_stat, description, hashtags (5 tags with #), visual_queries (4 short Pexels search strings)."
    )
    for model in ("gemini-2.5-flash", "gemini-2.0-flash"):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.75, "responseMimeType": "application/json"},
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


def pick_topic_item(used_topics: list[str]) -> dict:
    override = os.environ.get("CUSTOM_TOPIC", "").strip()
    if override:
        for item in TECH_EXPLAINER_TOPICS:
            if item["topic"].lower() == override.lower():
                return item
        return {
            "topic": override,
            "thumbnail_text": override[:26].upper(),
            "hook_stat": "DEEP DIVE",
            "visual_queries": [
                f"{override} technology",
                "circuit board macro",
                "engineering laboratory",
                "futuristic data visualization",
            ],
            "story": TECH_EXPLAINER_TOPICS[0]["story"],
            "hashtags": ["#Shorts", "#TrendNova", "#TechExplainer", "#HowItWorks", "#Engineering"],
        }

    unused = [t for t in TECH_EXPLAINER_TOPICS if t["topic"] not in used_topics]
    pool = unused if unused else TECH_EXPLAINER_TOPICS
    return random.choice(pool)


def main():
    os.makedirs("output", exist_ok=True)
    out_path = os.path.join("output", "daily_script.json")
    used_path = os.path.join("output", "used_topics.json")

    used_topics = load_used_topics(used_path)
    item = pick_topic_item(used_topics)
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    generated = call_gemini_viral_brain(api_key, item) if api_key else None

    selected_topic = str((generated or {}).get("selected_topic") or item["topic"]).strip()
    narration_script = str((generated or {}).get("narration_script") or item["story"]).strip()
    thumbnail_text = str((generated or {}).get("thumbnail_text") or item["thumbnail_text"]).strip()
    hook_stat = str((generated or {}).get("hook_stat") or item["hook_stat"]).strip()[:16]
    title = str((generated or {}).get("title") or f"{thumbnail_text} #Shorts").strip()[:100]
    if "#shorts" not in title.lower():
        title = f"{title} #Shorts"[:100]

    raw_queries = (generated or {}).get("visual_queries") or item["visual_queries"]
    visual_queries = [str(q).strip() for q in raw_queries if str(q).strip()][:4] or item["visual_queries"]

    raw_tags = (generated or {}).get("hashtags") or item["hashtags"]
    hashtags = [t if str(t).startswith("#") else f"#{t}" for t in raw_tags if str(t).strip()][:6] or item["hashtags"]
    description = str(
        (generated or {}).get("description")
        or f"{selected_topic} — 4-beat tech breakdown on TrendNova. {' '.join(hashtags)}"
    ).strip()

    payload = {
        "title": title,
        "selected_topic": selected_topic,
        "hook_stat": hook_stat,
        "narration_script": narration_script,
        "thumbnail_text": thumbnail_text,
        "visual_queries": visual_queries,
        "description": description,
        "hashtags": hashtags,
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    used_topics.append(selected_topic)
    save_used_topics(used_path, used_topics)
    print("SUCCESS: Generated viral-brain script for:", selected_topic)


if __name__ == "__main__":
    main()
