#!/usr/bin/env python3
"""Puts an already-uploaded version code on more Google Play tracks.

The upload action sends the AAB to one track. A second closed-testing track
(e.g. "Group testers" next to Alpha) needs the same version code, and Play
refuses a second upload of it, so this adds the existing code to each extra
track in one edit.

usage: play-add-to-tracks.py <package> <version-code> <release-name> <status> \
         <lang> <whatsnew-file> <track>[,<track>...]

Env: PLAY_JSON = the service account key JSON. Track names match the Play
Console names case-insensitively ("Group testers"); the built-in ones are
internal / alpha / beta / production.
"""
import json, os, sys
import google.auth.transport.requests
from google.oauth2 import service_account

pkg, code, name, status, lang, notes_file, tracks_arg = sys.argv[1:8]
wanted = [t.strip() for t in tracks_arg.split(",") if t.strip()]
if not wanted:
    print("no extra tracks"); sys.exit(0)

creds = service_account.Credentials.from_service_account_info(
    json.loads(os.environ["PLAY_JSON"]),
    scopes=["https://www.googleapis.com/auth/androidpublisher"])
s = google.auth.transport.requests.AuthorizedSession(creds)
base = f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{pkg}/edits"

def ok(r):
    if r.status_code >= 300:
        print(f"::error::Play API {r.request.method} {r.url.split('/edits')[-1]} -> {r.status_code}: {r.text[:500]}")
        sys.exit(1)
    return r.json() if r.text else {}

edit = ok(s.post(base))["id"]
have = {t["track"].lower(): t["track"] for t in ok(s.get(f"{base}/{edit}/tracks")).get("tracks", [])}
notes = open(notes_file, encoding="utf-8").read().strip()[:500]

for want in wanted:
    track = have.get(want.lower())
    if not track:
        print(f"::error::No Play track named '{want}'. Tracks: {', '.join(sorted(have.values()))}")
        sys.exit(1)
    body = {"track": track, "releases": [{
        "name": name, "versionCodes": [code], "status": status,
        "releaseNotes": [{"language": lang, "text": notes}]}]}
    ok(s.put(f"{base}/{edit}/tracks/{track}", json=body))
    print(f"added {code} to '{track}' ({status})")

ok(s.post(f"{base}/{edit}:commit"))
print("committed")
