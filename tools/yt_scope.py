# yt_scope.py — 鍵に許可されている範囲（scope）だけを表示する。YouTube API は呼ばない
import os, json, urllib.request, urllib.parse
for env in ["YT_REFRESH_TOKEN_MOSO", "YT_REFRESH_TOKEN_KAIDAN", "YT_REFRESH_TOKEN"]:
    tok = os.environ.get(env)
    if not tok:
        print(env, "未登録"); continue
    try:
        data = urllib.parse.urlencode({"client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
                                       "refresh_token": tok, "grant_type": "refresh_token"}).encode()
        r = json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token", data))
        print(env, "→", r.get("scope"))
    except Exception as e:
        print(env, "失敗", str(e)[:150])
