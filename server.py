from flask import Flask, request, jsonify
import requests, os
from urllib.parse import quote

app = Flask(__name__)

@app.after_request
def add_cors(resp):
    resp.headers['Access-Control-Allow-Origin'] = '*'
    resp.headers['Access-Control-Allow-Methods'] = 'GET, OPTIONS'
    resp.headers['Access-Control-Allow-Headers'] = '*'
    return resp

UA = {"User-Agent": "Mozilla/5.0 (Linux; Android 10) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36"}
TIMEOUT = 10

SOURCES = [
    ("GitHub",    "json", lambda n: f"https://api.github.com/users/{n}",                        lambda j: bool(j.get("login"))),
    ("GitLab",    "json", lambda n: f"https://gitlab.com/api/v4/users?username={n}",            lambda j: isinstance(j, list) and len(j) > 0),
    ("Reddit",    "json", lambda n: f"https://www.reddit.com/user/{n}/about.json",              lambda j: bool(j.get("data"))),
    ("Hacker News","json",lambda n: f"https://hacker-news.firebaseio.com/v0/user/{n}.json",     lambda j: bool(j)),
    ("Keybase",   "json", lambda n: f"https://keybase.io/_/api/1.0/user/lookup.json?username={n}", lambda j: j.get("status", {}).get("code") == 0),
    ("Telegram",  "text", lambda n: f"https://t.me/{n}",                                        "tgme_page_title"),
    ("VK",        "text", lambda n: f"https://vk.com/{n}",                                      ["profile", "wall", "page_name"]),
    ("YouTube",   "text", lambda n: f"https://www.youtube.com/@{n}",                            ["channelId", "externalId"]),
    ("TikTok",    "text", lambda n: f"https://www.tiktok.com/@{n}",                             ["\"uniqueId\"", "userInfo"]),
    ("Twitch",    "text", lambda n: f"https://www.twitch.tv/{n}",                               ["isLive", "profile"]),
    ("SoundCloud","text", lambda n: f"https://soundcloud.com/{n}",                              ["soundcloud://", "hydratable"]),
    ("Pinterest", "text", lambda n: f"https://www.pinterest.com/{n}/",                          ["pinterestapp", "profile"]),
]

def check(source, n):
    name, kind, url_fn, rule = source
    try:
        r = requests.get(url_fn(n), headers=UA, timeout=TIMEOUT, allow_redirects=True)
        if r.status_code == 404:
            return "no"
        if r.status_code >= 400:
            return "no"
        if kind == "json":
            j = r.json()
            return "ok" if rule(j) else "no"
        else:
            text = r.text
            if isinstance(rule, list):
                return "ok" if any(m in text for m in rule) else "no"
            return "ok" if rule in text else "no"
    except Exception:
        return "no"

@app.route("/api/check")
def api_check():
    nick = (request.args.get("nick") or "").strip().lstrip("@")
    if not nick:
        return jsonify({"error": "nick required"}), 400
    n = quote(nick)
    results = []
    for s in SOURCES:
        results.append({"net": s[0], "state": check(s, n)})
    return jsonify({"nick": nick, "results": results})

@app.route("/")
def root():
    return "NickRadar proxy OK"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
