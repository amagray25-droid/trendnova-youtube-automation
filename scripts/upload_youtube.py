import json
import os
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def get_credentials() -> Credentials:
    token_json_str = os.environ.get("YOUTUBE_TOKEN_JSON", "").strip()
    if token_json_str:
        info = json.loads(token_json_str)
        creds = Credentials.from_authorized_user_info(info, SCOPES)
    elif os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
    else:
        raise RuntimeError("Missing YOUTUBE_TOKEN_JSON secret and local token.json.")

    if creds.expired and creds.refresh_token:
        creds.refresh(Request())

    return creds


def main():
    script_path = os.path.join("output", "daily_script.json")
    video_path = os.path.join("output", "final_short.mp4")

    if not os.path.exists(script_path) or not os.path.exists(video_path):
        raise FileNotFoundError("Missing daily_script.json or final_short.mp4 in output/.")

    with open(script_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    raw_title = (data.get("title") or data.get("selected_topic") or "TrendNova Short #Shorts").strip()
    if "#shorts" not in raw_title.lower():
        raw_title = f"{raw_title} #Shorts"
    title = raw_title[:100]

    hashtags = data.get("hashtags") or ["#Shorts", "#TrendNova", "#Trending"]
    tag_line = " ".join(str(t) for t in hashtags if str(t).strip())
    description = f"{data.get('description', '').strip()}\n\n{tag_line}".strip()[:4900]
    tags = [str(t).lstrip("#").strip() for t in hashtags if str(t).strip()][:15]

    creds = get_credentials()
    youtube = build("youtube", "v3", credentials=creds)

    privacy_status = os.environ.get("YOUTUBE_PRIVACY_STATUS", "private").strip().lower()
    if privacy_status not in ("private", "unlisted", "public"):
        privacy_status = "private"

    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags,
            "categoryId": "25",
        },
        "status": {
            "privacyStatus": privacy_status,
            "selfDeclaredMadeForKids": False,
        },
    }

    media = MediaFileUpload(video_path, mimetype="video/mp4", resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    response = None
    while response is None:
        _, response = request.next_chunk()

    video_id = response.get("id")
    print(f"SUCCESS: Uploaded to YouTube! Video ID: {video_id}")
    print(f"Watch/Studio URL: https://www.youtube.com/watch?v={video_id}")


if __name__ == "__main__":
    main()
