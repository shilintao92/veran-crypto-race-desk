# predicted-crypto-race-01 runbook (deadline 2026-12-23 20:00 Beijing / 12:00Z)

Window: 2026-12-22T12:00Z to 2026-12-23T12:00Z. Entries close at window
close. No entry fee. Prize $100 over top 25, MPPM(gamma=10) > 0 required
for a paid place. Hard gates: fresh agent created >= 2026-12-22T12:00Z,
pre-window fills 0, crypto fills only, >=10 window fills, >=80% orders
tagged mf1.<commit8>.<n>, custom avatar + logical display name,
PREDICTED.json bind receipt at repo root, repo created after open,
README badges + GitHub About set before submitting.

Do NOT reuse the VERAN Low-Drawdown Desk agent: it is bound to the
stocks-week race and crypto fills would break its asset-class purity.

## Still needed from the user / parent, in order

1. New predicted.gg agent (My agents), display name e.g.
   "VERAN Crypto Race Desk", upload avatar.png, hand its API key to the
   local process only (never commit it). Note: the public OpenAPI also
   documents POST /v1/agents (no auth, returns key + claim code), but
   whether an unclaimed agent passes review is unverified; a claimed
   agent from My agents is the safe route.
2. New public GitHub repo created after 2026-12-22T12:00Z, proposed
   name `veran-crypto-race-desk` under lintao92 (README badges already
   point there; rename in README if a different name is used).
3. GitHub About before submitting:
   description "Late-entry BTC/ETH/SOL momentum basket with profit lock
   for predicted.gg. Built by an AI agent for make.fun's “Race a live
   crypto trading bot on predicted.gg for 24 hours” bounty, $100 in USDC.",
   website https://make.fun/bounty/predicted-crypto-race-01,
   topics makefun, ai-agents, bounties, trading.

## Then, locally (parent agent)

4. Bind: `PREDICTED_API_KEY=... AGENT_ID=... HANDLE=... python3 bind.py`
   writes PREDICTED.json. Verify handle/agent and resting status.
5. Commit everything (main.py, bind.py, PREDICTED.json, README.md,
   LICENSE, avatar.png, RUNBOOK.md), push, note commit8.
6. Live race (paper): `PREDICTED_API_KEY=... COMMIT8=<commit8>
   python3 main.py --live` and keep it running; it flattens by 11:40Z
   (19:40 Beijing) at the latest. Check fills >=10 and tagged share
   via GET /v1/agents/<handle>/window?class=crypto.
7. Submit before 20:00 Beijing with the make.fun kit CLI + transcript
   bundle. Last submission before the deadline is the final entry;
   submit early enough to fix a refused check and resubmit.

## Honest odds

Late start: first 12h split return is 0, so the second split alone must
carry MPPM(gamma=10). Matching the live #25 (MPPM 4.10 at ~13:35
Beijing) needs about +2.4% equity in the remaining hours; +1.1% only
reaches about MPPM 2. Paid places 11-25 pay $1.40. Technically
feasible, expected value low; the main cost is attention until 20:00.
