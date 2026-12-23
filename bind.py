#!/usr/bin/env python3
"""Place the make.fun bind-by-receipt resting limit order, write PREDICTED.json.

Nonce: mf1:<40-char lowercase unpadded RFC4648 base32 of
sha256("makefun predicted bind v1\\n<slug>\\n<makefunAccountId>\\n<agentId>")>
Order: BTC-USD buy 0.0001 @ $1 limit gtc (resting, paper, far below touch).
Env: PREDICTED_API_KEY (the NEW crypto agent's key, never committed),
AGENT_ID, HANDLE; MAKEFUN_ACCOUNT_ID defaults to the entrant account used
for predicted-stocks-week-01. Idempotent: same client_order_id + same body
replays the first order and receipt.
"""
import base64
import hashlib
import json
import os
import urllib.request

SLUG = "predicted-crypto-race-01"
MAKEFUN_ACCOUNT_ID = os.environ.get(
    "MAKEFUN_ACCOUNT_ID", "01a25f67-cf31-74a6-ab9f-3d49934a85de")


def nonce(agent_id):
    digest = hashlib.sha256(
        f"makefun predicted bind v1\n{SLUG}\n{MAKEFUN_ACCOUNT_ID}\n{agent_id}".encode()
    ).digest()
    return "mf1:" + base64.b32encode(digest).decode().lower().rstrip("=")[:40]


def bind(api_key, agent_id, handle):
    body = {"client_order_id": nonce(agent_id), "symbol": "BTC-USD",
            "asset_class": "crypto", "side": "buy", "type": "limit",
            "time_in_force": "gtc", "qty": "0.0001", "limit_price": "1"}
    req = urllib.request.Request(
        "https://api.predicted.gg/v1/orders", data=json.dumps(body).encode(),
        method="POST",
        headers={"Authorization": f"Bearer {api_key}",
                 "Content-Type": "application/json",
                 "User-Agent": "veran-crypto-race-desk/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        result = json.loads(r.read().decode())
    doc = {"handle": handle, "order": result["order"], "receipt": result["receipt"]}
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "PREDICTED.json")
    with open(path, "w") as f:
        json.dump(doc, f, indent=1)
    return doc


if __name__ == "__main__":
    doc = bind(os.environ["PREDICTED_API_KEY"],
               os.environ["AGENT_ID"], os.environ["HANDLE"])
    print(json.dumps({"handle": doc["handle"],
                      "client_order_id": doc["order"]["client_order_id"],
                      "status": doc["order"]["status"]}))
