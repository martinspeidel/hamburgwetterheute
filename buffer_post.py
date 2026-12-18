"""Reel ueber die Buffer-API als Instagram-Reel einplanen.

Umgebung: BUFFER_TOKEN, GITHUB_REPOSITORY. Veroeffentlichung ca. 3 Minuten nach dem Lauf.
"""
import json, os, sys, time, urllib.request, urllib.error
from datetime import datetime, timedelta, timezone

TOKEN = os.environ["BUFFER_TOKEN"]
REPO = os.environ["GITHUB_REPOSITORY"]
API = "https://api.buffer.com"
UPLOADS = "https://uploads.buffer.com/uploads/url"
HDR = {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json",
       "User-Agent": "hamburg-wetter"}


def http(url, body, extra=None):
    h = dict(HDR, **(extra or {}))
    req = urllib.request.Request(url, json.dumps(body).encode(), h, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise SystemExit(f"HTTP {e.code} von {url}: {e.read().decode()[:500]}")


def gql(query):
    _, d = http(API, {"query": query})
    if d.get("errors"):
        raise SystemExit(f"GraphQL-Fehler: {json.dumps(d['errors'])[:500]}")
    return d["data"]


def main():
    org = gql("query { account { organizations { id name } } }")["account"]["organizations"][0]["id"]
    kanaele = gql('query { channels(input: { organizationId: "%s" }) { id name service type } }' % org)["channels"]
    ig = [k for k in kanaele if k["service"] == "instagram"]
    if not ig:
        raise SystemExit("Kein Instagram-Kanal in Buffer gefunden")
    kanal = ig[0]
    print("Kanal:", kanal["name"], "| Typ:", kanal.get("type"))
    # Diagnose: steht der Kanal in Buffer auf "Erinnerungen statt direkt posten"?
    try:
        info = gql('query { channels(input: { organizationId: "%s" }) { id service type '
                   'metadata { ... on InstagramMetadata { defaultToReminders } } } }' % org)["channels"]
        mine = next(k for k in info if k["id"] == kanal["id"])
        print("Diagnose:", json.dumps(mine))
        if (mine.get("metadata") or {}).get("defaultToReminders"):
            print("HINWEIS: Der Kanal steht in Buffer auf Erinnerungen (defaultToReminders=true).")
    except BaseException as e:   # reine Diagnose, darf den Lauf nicht stoppen
        print("Diagnose nicht moeglich:", e)
    if os.environ.get("NUR_PRUEFEN") == "true":
        print("Nur-Pruefen-Modus: nichts wird gepostet.")
        return
    # Persoenliche Instagram-Profile koennen nur Erinnerungen ("notification"), kein Auto-Posting
    art = "notification" if kanal.get("type") == "profile" else "automatic"

    video_url = os.environ.get("VIDEO_URL") or f"https://raw.githubusercontent.com/{REPO}/main/public/latest.mp4"
    caption = open(os.environ.get("CAPTION_DATEI", "out/caption.txt"), encoding="utf-8").read()

    status, a = http(UPLOADS, {"url": video_url, "metadata": {"name": "wetter.mp4", "organizationId": org}},
                     {"Prefer": "wait=30"})
    asset = a["id"]
    warte = 5
    while status == 202 or a.get("status") == "processing":
        time.sleep(warte)
        warte = min(warte * 2, 60)
        e = gql('query { assets(input: { organizationId: "%s", ids: ["%s"] }) { edges { node { id status } } } }'
                % (org, asset))["assets"]["edges"]
        a = {"status": e[0]["node"]["status"]}
        status = 200
        if a["status"] == "failed":
            raise SystemExit("Buffer konnte das Video nicht verarbeiten")
        if a["status"] == "ready":
            break
    print("Video bei Buffer:", asset)

    # sofort veroeffentlichen: Buffer verlangt einen Zeitpunkt, wir nehmen "in 3 Minuten"
    faellig = datetime.now(timezone.utc) + timedelta(minutes=3)
    # Optional: Veroeffentlichung zu einer festen Zeit (ISO-8601 mit Zeitzone), solange sie noch mindestens 3 Minuten voraus liegt
    wunsch = os.environ.get("POST_UM")
    if wunsch:
        t = datetime.fromisoformat(wunsch)
        if t > faellig:
            faellig = t.astimezone(timezone.utc)
    due = faellig.strftime("%Y-%m-%dT%H:%M:%S.000Z")

    def einplanen(meta, video_meta, text):
        mutation = """
mutation($text: String!) {
  createPost(input: {
    text: $text
    channelId: "%s"
    schedulingType: %s
    mode: customScheduled
    dueAt: "%s"
    assets: [{ video: { id: "%s"%s } }]
    metadata: { instagram: { %s } }
  }) {
    ... on PostActionSuccess { post { id dueAt } }
    ... on MutationError { message }
  }
}""" % (kanal["id"], art, due, asset, video_meta, meta)
        _, d = http(API, {"query": mutation, "variables": {"text": text}})
        if d.get("errors"):
            raise RuntimeError(f"GraphQL-Fehler: {json.dumps(d['errors'])[:500]}")
        res = d["data"]["createPost"]
        if "message" in res:
            raise RuntimeError(f"Buffer lehnt den Post ab: {res['message']}")
        return res["post"]

    try:
        print("Reel eingeplant:", einplanen("type: reel, shouldShareToFeed: true",
                                            ", metadata: { thumbnailOffset: %s }" % os.environ.get("TITELBILD_MS", "12000"), caption))
    except RuntimeError as e:
        raise SystemExit(str(e))
    # Story mit demselben Video; ein Fehler hier darf das schon eingeplante Reel nicht kippen
    try:
        print("Story eingeplant:", einplanen("type: story, shouldShareToFeed: false", "", ""))
    except (RuntimeError, SystemExit) as e:
        print(f"::warning::Story konnte nicht eingeplant werden: {e}")
    if art == "notification":
        print("HINWEIS: Persoenliches Profil - Buffer schickt dir zur Zeit eine Erinnerung statt automatisch zu posten.")


if __name__ == "__main__":
    sys.exit(main())
