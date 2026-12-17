"""Fresh OAuth login for one channel token (EN/DE tokens expire after 7 days while the consent screen is in Testing).
The browser opens; YOU sign in and pick the channel. The code goes straight to localhost, nobody types or sees it.
usage: .venv/bin/python reauth_channel.py token_en.pickle  ->  writes ./token_en.pickle.new and prints the channel name
"""
import os, pickle, sys
from pathlib import Path
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
import uploader

name = sys.argv[1]
# --client=client_secret_en.json forces another GCP client (DE has used the EN project's client since 28.11).
client = next((a.split("=", 1)[1] for a in sys.argv[2:] if a.startswith("--client=")), None)
secret = Path(__file__).parent / client if client else uploader._resolve_client_secret(name)
print("CLIENT", secret.name, flush=True)
flow = InstalledAppFlow.from_client_secrets_file(str(secret), uploader.SCOPES)
# --remote: no browser here; the login link is printed, the owner signs in on the phone and sends back the
# localhost address the phone could not open; it is replayed to this local server (one-time code, minutes to live).
remote = "--remote" in sys.argv
creds = flow.run_local_server(port=int(os.environ.get("REAUTH_PORT", "8766")) if remote else 0, open_browser=not remote, prompt="consent select_account", access_type="offline",
                              authorization_prompt_message="LOGIN_URL {url}")
ch = build("youtube", "v3", credentials=creds).channels().list(part="snippet", mine=True).execute()
out = Path(__file__).parent / f"{name}.new"
with open(out, "wb") as f: pickle.dump(creds, f)
os.chmod(out, 0o600)
print("SAVED", out.name, "CHANNEL:", [i["snippet"]["title"] for i in ch.get("items", [])])
