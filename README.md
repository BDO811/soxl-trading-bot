# SOXL Trading Bot

Mac Studio hosted SOXL trading bot project, with a planned read-only dashboard at `tradingbots.athemventures.com`.

## Current state

**Paper simulator only. No brokerage connection, live market data, automatic live orders, SMS, or cloud dashboard are implemented.**

The `paper_bot.py` prototype uses manually supplied simulated quotes, persists cycle history in SQLite, and presents a local dashboard on `http://127.0.0.1:8765`. Its simulated fills are simplified assumptions, not evidence of real executions.

## Run the simulator

Requires Python 3.10+ on macOS or another computer.

```bash
python3 paper_bot.py
```

Open `http://127.0.0.1:8765`, click Start, and enter successive simulated quotes `40.12`, `40.02`, and `41.02` to exercise a paper cycle. Do not expose the prototype HTTP server to the public internet.

## Strategy specification

- Ticker: SOXL only.
- Account: selected locally in Fidelity. Never commit account numbers or login credentials.
- 1,000 shares per cycle.
- Buy limit: snapshot price minus $0.10, rounded to cents.
- Sell limit: buy limit plus $1.00, rounded to cents.
- Conditional type: one-triggers-the-other (OTO), buy limit followed by sell limit.
- Both legs: GTC, subject to Fidelity's supported duration and cancellation policies.
- Track the exact order IDs, fills and remaining quantity for each cycle.
- Only after the complete 1,000-share round trip, notify by SMS and calculate a new cycle at a fresh price.
- Never issue duplicate cycles after retries or application restarts.

The $1,000 per-cycle gross price-spread target is hypothetical; actual execution prices, partial fills, costs and market risks determine actual results. OTO order behavior and brokerage automation permissions require verification.

## Planned architecture

Mac Studio Python service, persistent SQLite state, Fidelity integration subject to authorization and reliability validation, SMS service, outbound status synchronization, private hosted dashboard (Vercel/Supabase candidate), Squarespace-managed DNS for `tradingbots.athemventures.com`, no Cloudflare Tunnel.

## Safety and deployment gates

Live order submission is **disabled** until brokerage access, order reconciliation, partial-fill handling, price-feed freshness, session expiration, account checks, duplicate prevention, position/risk limits, emergency stop, and monitoring have been validated with user approval. A local Pause command does not cancel brokerage orders.

See `AGENTS.md` for coding guidance and `docs/PLAN.md` for implementation milestones.

## Install the paper simulator on your Mac

From your checkout, run the following commands. Stop any foreground copy in
its Terminal with Control-C before installing. The simulator uses loopback
port 8765.

```bash
python3 -m unittest discover -s tests -v
bash scripts/install-paper-launch-agent.sh
```

The LaunchAgent starts at macOS login and restarts after a crash. The agent
uses a separate database in `~/Library/Application Support/SOXL Paper Bot/`.
To retain old simulation history, use SQLite's backup command on the old
database to copy it there before the first install. To unload the agent, run
`launchctl bootout "gui/$(id -u)/com.athemventures.soxl-paper"`.

Set Shares available below 1,000 when feeding a simulated quote to exercise
partial fills. The sell leg waits for all 1,000 shares to fill on the buy
leg. Each quote submission is a separate simulated market event. Stop and
Pause both freeze simulation progress and preserve the active cycle. Start
resumes it. Daily and monthly totals use UTC. Older cycles without a saved
completion time contribute to cumulative profit only.
