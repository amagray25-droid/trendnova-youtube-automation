import json
import os
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def main():
    client_file = "client_secret.json"
    if not os.path.exists(client_file):
        raise FileNotFoundError("client_secret.json not found in project root.")

    flow = InstalledAppFlow.from_client_secrets_file(client_file, SCOPES)
    creds = flow.run_local_server(port=0)

    token_data = {
        "token": creds.token,
        "refresh_token": creds.refresh_token,
        "token_uri": creds.token_uri,
        "client_id": creds.client_id,
        "client_secret": creds.client_secret,
        "scopes": list(creds.scopes or SCOPES),
    }

    with open("token.json", "w", encoding="utf-8") as f:
        json.dump(token_data, f, indent=2)

    print("SUCCESS: Saved token.json with refresh_token.")
    if not creds.refresh_token:
        print("WARNING: No refresh_token returned. Revoke app access in Google Account and re-run.")


if __name__ == "__main__":
    main()
