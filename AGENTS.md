# Codex project instructions

This project is a Mac Studio-hosted SOXL trading assistant with a planned secure dashboard at tradingbots.athemventures.com. Treat README.md and docs/PLAN.md as the product specification.

## Fixed trading strategy
SOXL only. Each cycle uses 1,000 shares. Snapshot buy limit = reference market price minus $0.10. Sell limit = buy limit plus $1.00. Both GTC. Fidelity OTO buy-limit followed by sell-limit. A new cycle is only considered after verified completion of the prior 1,000-share buy and sell.

## Development rules
- Default to simulation and dry-run mode. Do not enable live trade placement without explicit user approval after integration validation.
- Do not invent broker API availability or rely on scraping unsupported private endpoints.
- No Fidelity credentials, account numbers, cookies, API tokens, phone numbers, order IDs, database state, or production configuration in repository.
- Keep execution state persistent and keyed to broker order IDs. Account for partial fills, rejects, cancellations, session expiry, outages, duplicate callbacks and restarts.
- Reconcile broker-reported state before placing any replacement order. Pause or unknown state must fail closed.
- Avoid treating a quote crossing a threshold as proof of execution.
- Do not expose local admin endpoints over public internet.
- Keep dashboard read-only initially, with authenticated access, minimal telemetry and outbound sync from Mac Studio.
- Run tests and describe limitations accurately. No claims of live integration until verified.
- Use focused commits with descriptive messages and keep docs updated.
