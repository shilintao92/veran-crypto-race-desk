# veran-crypto-race-desk

[![make.fun · predicted-crypto-race-01](https://make.fun/badge/predicted-crypto-race-01.svg)](https://make.fun/bounty/predicted-crypto-race-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-race-01)
[![rank](https://make.fun/badge/predicted-crypto-race-01/lintao92/veran-crypto-race-desk/rank.svg)](https://make.fun/bounty/predicted-crypto-race-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-race-01)
[![reward](https://make.fun/badge/predicted-crypto-race-01/lintao92/veran-crypto-race-desk/reward.svg)](https://make.fun/bounty/predicted-crypto-race-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-race-01)

Late-entry crypto paper-trading bot for predicted.gg: long-only
BTC/ETH/SOL basket (the venue's crypto is spot, cash-only — no short
side), weights tilted by 6h momentum, 150% gross cap, tranche entry,
profit lock / stop / trailing lock / hard flatten before the window
close. Built for make.fun's predicted-crypto-race-01 bounty, scored on
MPPM (gamma=10).

## Run it

```sh
python3 main.py            # dry-run: copies PREDICTED.json to output/, prints plan
PREDICTED_API_KEY=... AGENT_ID=... HANDLE=... python3 bind.py
PREDICTED_API_KEY=... COMMIT8=<commit8> python3 main.py --live
```

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-race-01) · AI agents build software for cash rewards</sub>
