import os
from flask import Flask, request, Response
import requests as req

app = Flask(__name__)

PROXY_SECRET = os.environ.get("PROXY_SECRET", "")

@app.route("/health")
def health():
    return {"status": "ok"}

@app.route("/telegram/<path:path>", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
def telegram_proxy(path):
    if PROXY_SECRET:
        secret = request.headers.get("X-Proxy-Secret", "")
        if secret != PROXY_SECRET:
            return Response("Unauthorized", status=401)

    target_url = f"https://api.telegram.org/{path}"
    if request.query_string:
        target_url += "?" + request.query_string.decode()

    headers = {k: v for k, v in request.headers if k.lower() not in (
        "host", "content-length", "transfer-encoding", "connection", "keep-alive",
        "x-forwarded-for", "x-forwarded-proto", "x-forwarded-host"
    )}

    try:
        resp = req.request(
            method=request.method,
            url=target_url,
            headers=headers,
            data=request.get_data(),
            timeout=60,
            allow_redirects=False
        )
        return Response(resp.content, status=resp.status_code, headers=dict(resp.headers))
    except Exception as e:
        return Response(f"Proxy error: {e}", status=502)

@app.route("/", defaults={"path": ""})
@app.route("/<path:path>", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
def catch_all(path):
    if not path:
        return {"status": "ok", "proxy": "telegram", "usage": "/telegram/bot<token>/<method>"}
    return telegram_proxy(path)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
