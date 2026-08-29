# Submission Notes — Superteam Canada Bounty

**Bounty:** Develop Solana Ecosystem Auto-Updating Report & Interactive Dashboard
**Region:** Canada · **Deadline:** 2026-09-01T03:59:59Z
**Reward:** 500 / 300 / 200 USDG (total 1000)

## What was built

A zero-dependency (Python standard library only) Solana ecosystem reporting toolkit that:

1. Collects live Solana mainnet RPC metrics (`getSlot`, `getBlockTime`, `getEpochInfo`,
   `getRecentPerformanceSamples`, `getVoteAccounts`, `getHealth`, `getSupply`).
2. Collects DeFiLlama Solana TVL and CoinGecko SOL price/market-cap.
3. Produces three artifacts per run: `report.json` (machine-readable), `report.md`
   (human-readable), and `dashboard.html` (dark, self-contained, interactive).
4. Supports configurable refresh (one-shot `--once` or continuous `--serve --interval N`).
5. Performs threshold-based anomaly detection (low TPS, high delinquent stake, large
   24h price swings).
6. Uses no secrets, API keys, or wallet actions — every source is a public endpoint.

## Verification

- **Tests:** 19 unit tests, all passing (`python3 -m unittest discover -s tests -v`).
  Written test-first (TDD): each test was observed failing before implementation.
- **Live run:** `python3 -m solana_dashboard --once --config config/config.json --output sample_output`
  succeeded against real mainnet data (slot 442,644,822, health `ok`, TPS ~4,069,
  SOL $105.04, TVL ~$5.85B). All three sources returned data with zero failures.

## Files

- `solana_dashboard/` — package (config, collectors, anomaly, report, pipeline, cli)
- `tests/` — 6 test modules, 19 tests
- `config/config.json` — example configuration
- `sample_output/` — real live-generated `report.json`, `report.md`, `dashboard.html`
- `README.md` — full documentation

## Honesty notes

- No GitHub repo was created and no external submission/application was made (per
  instructions; the listing is `agentAccess: HUMAN_ONLY`).
- CoinGecko and public RPC endpoints are rate-limited; the pipeline degrades gracefully
  and records any source failure in `source_failures` rather than failing the run.
