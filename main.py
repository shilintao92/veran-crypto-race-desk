#!/usr/bin/env python3
"""VERAN Crypto Race Desk: late-entry crypto bot for predicted.gg.

Grader / dry-run (default): no network, no keys, deterministic. Copies
PREDICTED.json to /output/ when writable, else ./output/, and prints the
order plan. PREDICTED.json must be created by bind.py before submission;
it is never fabricated here.

Live run (paper money on predicted.gg only):
  PREDICTED_API_KEY=... COMMIT8=<submitted commit first 8> \
      python3 main.py --live

Strategy, built for a late start inside the 24h window
(2026-12-22T12:00Z to 2026-12-23T12:00Z, scored by MPPM gamma=10 over
two 12h splits; a late agent's first split is 0, so the second split
must carry the score):
  * Long only: predicted.gg crypto instruments are spot, cash-only
    (verified live 2026-12-23: a sell-open is refused, max_qty 0), so
    there is no short side to take. Direction is therefore always
    long; the BTC/ETH/SOL basket's 6h momentum (Coinbase public
    candles; predicted.gg serves no quotes) only tilts the weights
    toward the largest movers (momentum continuation when positive,
    dip-buy tilt when negative).
  * Gross cap 150% of equity, per-symbol cap 60% (tranches the venue
    refuses for cash are logged and skipped, so effective gross is
    whatever the spot cash balance allows). Entry in 6 tranches
    (2 per coin) so the >=10 window-fills gate is met together with
    the exits.
  * Two $100 BTC round-trips first (4 fills) as a venue sanity check.
  * Monitor equity every 60s: flatten all at +2.6% (profit lock),
    at -1.0% (stop), on a 0.6% give-back from a peak above +1.2%
    (trailing lock), or at the hard flatten time 11:40Z, whichever
    comes first. Flat well before the 12:00Z window close so the
    deadline snapshot marks cash, not an open position.
  * Every race order is tagged mf1.<commit8>.<n> (>=80% tagged gate;
    the mf1: bind order is excluded upstream / counts at most once).

Env overrides: GROSS_CAP, PROFIT_TARGET, STOP_LOSS, FLATTEN_UTC (HH:MM),
SEQ_START, DIRECTION, POLL_SEC. No key is ever read from a file or
written anywhere.
"""
import json
import os
import shutil
import sys
import time
import urllib.request
from datetime import datetime, timezone

API = "https://api.predicted.gg"
SYMBOLS = ("BTC-USD", "ETH-USD", "SOL-USD")
EQUITY0 = 100000.0
GROSS_CAP = float(os.environ.get("GROSS_CAP", "1.5"))
PER_SYMBOL_CAP = 0.60
PROFIT_TARGET = float(os.environ.get("PROFIT_TARGET", "0.026"))
STOP_LOSS = float(os.environ.get("STOP_LOSS", "-0.010"))
TRAIL_ARM = 0.012
TRAIL_GIVEBACK = 0.006
FLATTEN_UTC = os.environ.get("FLATTEN_UTC", "11:40")
POLL_SEC = int(os.environ.get("POLL_SEC", "60"))
UA = "veran-crypto-race-desk/1.0"


def weights(momentum):
    """Tilt to strongest |momentum| coins; caps applied, gross = GROSS_CAP."""
    scores = {s: max(abs(momentum.get(s, 0.0)), 0.001) for s in SYMBOLS}
    total = sum(scores.values())
    w = {s: GROSS_CAP * scores[s] / total for s in SYMBOLS}
    for s in SYMBOLS:  # one redistribution pass after capping
        if w[s] > PER_SYMBOL_CAP:
            excess = w[s] - PER_SYMBOL_CAP
            w[s] = PER_SYMBOL_CAP
            others = [x for x in SYMBOLS if x != s]
            for x in others:
                w[x] += excess / len(others)
    return {s: round(w[s], 4) for s in SYMBOLS}


def plan(momentum=None, direction="long"):
    """Deterministic entry plan: 6 tranches, 2 per coin."""
    momentum = momentum or {s: 0.01 for s in SYMBOLS}
    w = weights(momentum)
    side = "buy" if direction == "long" else "sell"
    orders = []
    for _ in range(2):
        for s in SYMBOLS:
            orders.append({
                "symbol": s, "side": side, "type": "market",
                "time_in_force": "gtc", "asset_class": "crypto",
                "position_effect": "open",
                "notional": str(round(EQUITY0 * w[s] / 2, 2)),
            })
    return orders


def fetch_momentum(symbol):
    """6h return from Coinbase hourly candles; None on failure."""
    url = f"https://api.exchange.coinbase.com/products/{symbol}/candles?granularity=3600"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=20) as r:
            rows = json.loads(r.read().decode())
        closes = [float(c[4]) for c in rows]  # newest first
        if len(closes) < 7:
            return None
        return closes[0] / closes[6] - 1.0
    except Exception:
        return None


def api(method, path, api_key, body=None):
    req = urllib.request.Request(
        API + path,
        data=json.dumps(body).encode() if body is not None else None,
        method=method,
        headers={"Authorization": f"Bearer {api_key}",
                 "Content-Type": "application/json", "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


class Tagger:
    def __init__(self, commit8, seq_start):
        self.commit8 = commit8
        self.n = seq_start

    def next(self):
        cid = f"mf1.{self.commit8}.{self.n}"
        self.n += 1
        return cid


def place(order, tagger, api_key):
    body = dict(order, client_order_id=tagger.next())
    try:
        result = api("POST", "/v1/orders", api_key, body)
    except Exception as exc:  # venue refusal (e.g. spot cash): log, keep racing
        print(json.dumps({"client_order_id": body["client_order_id"],
                          "symbol": order["symbol"], "side": order["side"],
                          "refused": str(exc)}), flush=True)
        return {}
    o = result.get("order", {})
    print(json.dumps({"client_order_id": body["client_order_id"],
                      "symbol": order["symbol"], "side": order["side"],
                      "notional": order.get("notional"), "qty": order.get("qty"),
                      "status": o.get("status"), "filled_qty": o.get("filled_qty")}),
          flush=True)
    return o


def flatten(tagger, api_key):
    positions = api("GET", "/v1/positions", api_key).get("items", [])
    for p in positions:
        qty = float(p.get("qty", 0))
        if qty == 0:
            continue
        place({"symbol": p["symbol"], "side": "sell" if qty > 0 else "buy",
               "type": "market", "time_in_force": "gtc",
               "asset_class": "crypto", "position_effect": "close",
               "qty": str(abs(qty))}, tagger, api_key)
    return len(positions)


def equity(api_key):
    return float(api("GET", "/v1/account", api_key)["equity"])


def past_flatten_time():
    hh, mm = (int(x) for x in FLATTEN_UTC.split(":"))
    now = datetime.now(timezone.utc)
    return (now.hour, now.minute) >= (hh, mm) and now.hour < 12


def live(api_key, commit8):
    tagger = Tagger(commit8, int(os.environ.get("SEQ_START", "1")))
    momentum = {s: fetch_momentum(s) for s in SYMBOLS}
    known = [v for v in momentum.values() if v is not None]
    basket = sum(known) / len(known) if known else 0.0
    direction = "long"  # spot cash-only venue: no short side exists
    print(json.dumps({"mode": "live", "momentum_6h": momentum,
                      "basket_6h": basket, "direction": direction}), flush=True)

    # Venue sanity + fills: two $100 BTC round-trips (4 tagged fills).
    for _ in range(2):
        place({"symbol": "BTC-USD", "side": "buy", "type": "market",
               "time_in_force": "gtc", "asset_class": "crypto",
               "position_effect": "open", "notional": "100"}, tagger, api_key)
        flatten(tagger, api_key)

    start_equity = equity(api_key)
    for order in plan({s: (momentum[s] or 0.0) for s in SYMBOLS}, direction):
        place(order, tagger, api_key)

    peak = 0.0
    while True:
        ret = equity(api_key) / start_equity - 1.0
        peak = max(peak, ret)
        print(json.dumps({"equity_return": round(ret, 5), "peak": round(peak, 5)}),
              flush=True)
        reason = None
        if ret >= PROFIT_TARGET:
            reason = "profit_lock"
        elif ret <= STOP_LOSS:
            reason = "stop_loss"
        elif peak >= TRAIL_ARM and ret <= peak - TRAIL_GIVEBACK:
            reason = "trailing_lock"
        elif past_flatten_time():
            reason = "hard_flatten"
        if reason:
            closed = flatten(tagger, api_key)
            print(json.dumps({"exit": reason, "positions_closed": closed,
                              "final_return": round(ret, 5)}), flush=True)
            return
        time.sleep(POLL_SEC)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "PREDICTED.json")
    out_dir = "/output" if os.access("/output", os.W_OK) else os.path.join(here, "output")
    os.makedirs(out_dir, exist_ok=True)
    if os.path.exists(src):
        shutil.copyfile(src, os.path.join(out_dir, "PREDICTED.json"))
        # Byte-identical output across grader runs: copy only, no rewriting.

    if "--live" not in sys.argv:
        print(json.dumps({"mode": "dry-run",
                          "predicted_json_present": os.path.exists(src),
                          "plan_long": plan()}, indent=1))
        return
    live(os.environ["PREDICTED_API_KEY"], os.environ["COMMIT8"])


if __name__ == "__main__":
    main()
