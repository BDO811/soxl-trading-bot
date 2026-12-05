# Implementation plan

## Phase 0. Repository and paper simulator
- [x] Create repository.
- [x] Preserve initial manually driven paper simulator.
- [x] Document requirements and coding guidance.
- [ ] Add deterministic tests for arithmetic, state transitions, concurrency and recovery.

## Phase 1. Robust local engine
- [ ] Separate price feed, strategy, broker adapter, persistence, notification and dashboard services.
- [ ] Define an event-sourced state machine: IDLE, BUY_SUBMITTED, BUY_PARTIAL, BOUGHT, SELL_SUBMITTED, SELL_PARTIAL, COMPLETED, PAUSED, ERROR.
- [ ] Persist unique cycle ID and broker order IDs with idempotent event processing.
- [ ] Handle partial fills, cancellation, rejects and restart reconciliation.
- [ ] Validate quote age, exchange session, balance, buying power and maximum position.
- [ ] Fail closed on unexpected brokerage response.

## Phase 2. Fidelity brokerage integration
- [ ] Verify permitted interfaces and terms for automation.
- [ ] Confirm the order ticket supports OTO, limit/limit and GTC for the account.
- [ ] Build a preview-only integration and record order details locally.
- [ ] Validate order and position reconciliation using a non-live test process.
- [ ] Gate any live submission behind separate explicit authorization and safeguards.

## Phase 3. Notifications and operations
- [ ] Connect SMS via Twilio or another provider, with secrets held locally.
- [ ] Notify buy fill, sell fill, completed round trip, new order ready, errors and session expiry.
- [ ] macOS launchd startup, structured logging, heartbeat and health monitoring.
- [ ] Emergency stop that halts NEW orders, with distinct controls for existing broker orders.

## Phase 4. Hosted read-only dashboard
- [ ] Define minimal outbound telemetry, with no account identifiers or secrets.
- [ ] Hosted dashboard and backend using Vercel/Supabase or comparable services.
- [ ] Require authentication and row-level access control.
- [ ] Set Squarespace DNS for tradingbots.athemventures.com once hosting is deployed.
- [ ] Display stale/offline status based on last successful heartbeat.
- [ ] Never expose the local development server or Mac Studio network ports.

## Trading details requiring careful implementation
- The initial simulator assumes filled orders on price touches. This is not how real exchange fills work.
- Profit needs actual fill quantities and execution prices, costs, and fees. The $1 gain is a target spread, not guaranteed.
- GTC and conditional orders may expire or be adjusted by broker rules.
- Browser session expiration or service loss must not cause duplicate submissions.

## Fidelity verification

Fidelity's [conditional orders help](https://www.fidelity.com/webcontent/ap002390-mlo-content/20.01/help/learn_trading_conditional.shtml)
documents unique order IDs for both legs and requires a complete primary
fill before releasing the secondary. Its
[order types FAQ](https://scs.fidelity.com/trading/faqs-order-types)
describes a shared 180-day GTC window for an OTO. An eligible order may
expire while partially filled and require reconciliation.

[Published access terms](https://prime.fidelity.com/terms-of-use) restrict
third-party automated or repeated access without Fidelity authorization.
An authorized interface for this retail account, including any automated
preview requests, still needs confirmation from Fidelity before connecting.
