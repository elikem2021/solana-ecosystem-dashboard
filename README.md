# Solana Ecosystem Auto-Updating Report & Interactive Dashboard

A dependency-free, **Python standard library only** toolkit that collects live Solana
mainnet metrics and public market data, then renders a machine-readable JSON report, a
human-readable Markdown report, and a dark-themed interactive HTML dashboard.

Built for the Superteam Canada bounty
*"Develop Solana Ecosystem Auto-Updating Report & Interactive Dashboard"*.

> **No API keys, no secrets, no wallet actions.** Every data source is a public,
> unauthenticated HTTPS endpoint.

---

## What it collects

| Source | Endpoint | Metrics |
|---|---|---|
| Solana RPC | `api.mainnet-beta.solana.com` (with failover) | `getSlot`, `getBlockTime`, `getEpochInfo`, `getRecentPerformanceSamples`, `getVoteAccounts`, `getHealth`, `getSupply` |
| DeFiLlama | `api.llama.fi/v2/chains` | Solana chain TVL |
| CoinGecko | `api.coingecko.com/api/v3/simple/price` | SOL price, 24h change, market cap |

Derived metrics include **TPS**, **average slot time**, **epoch progress %**,
**delinquent-stake %**, **average validator commission**, and **circulating supply %**.

## Features

- **Three output formats** — `report.json` (machine-readable), `report.md`
  (human-readable), `dashboard.html` (dark, self-contained, interactive).
- **Configurable refresh** — one-shot generation or a continuous `--serve` loop with a
  configurable interval.
- **Anomaly detection** — threshold-based alerts for low TPS, high delinquent stake, and
  large 24h price swings, surfaced in every output format.
- **Graceful degradation** — a failing source (RPC, DeFiLlama, or CoinGecko) is recorded
  in `source_failures` and never aborts the run; the other sources still render.
- **RPC failover** — multiple endpoints are tried in order.
- **Zero dependencies** — Python 3.9+ standard library only (`urllib`, `json`, `argparse`).

## Quick start

```bash
# One-shot generation (writes report.json, report.md, dashboard.html to ./output)
python3 -m solana_dashboard --once

# Use the bundled config and a custom output directory
python3 -m solana_dashboard --once --config config/config.json --output sample_output

# Continuous auto-updating mode (refresh every 60 seconds)
python3 -m solana_dashboard --serve --interval 60 --output output
```

Open `output/dashboard.html` in any browser to view the interactive dashboard.

## Configuration

`config/config.json` (all fields optional — safe defaults are built in):

```json
{
  "rpc_endpoints": [
    "https://api.mainnet-beta.solana.com",
    "https://solana-rpc.publicnode.com"
  ],
  "defillama_url": "https://api.llama.fi/v2/chains",
  "coingecko_url": "https://api.coingecko.com/api/v3/simple/price?ids=solana&vs_currencies=usd&include_24hr_change=true&include_market_cap=true",
  "request_timeout_seconds": 15,
  "refresh_seconds": 300,
  "anomaly_thresholds": {
    "min_tps": 1000,
    "max_block_age_seconds": 180,
    "max_delinquent_stake_pct": 5,
    "max_abs_price_change_24h_pct": 10,
    "max_abs_tvl_change_1d_pct": 10
  }
}
```

## Project layout

```
solana_dashboard/
  __init__.py      # version
  config.py        # config loading + safe defaults
  collectors.py    # Solana RPC, DeFiLlama, CoinGecko collectors
  anomaly.py       # threshold-based anomaly detection
  report.py        # report assembly + JSON/Markdown/HTML renderers
  pipeline.py      # end-to-end run_once() orchestration
  cli.py           # argparse CLI (--once / --serve)
  __main__.py      # python3 -m solana_dashboard entry point
tests/             # unittest suite (TDD)
config/config.json # example configuration
sample_output/     # real, live-generated sample artifacts
```

## Testing

The suite is written test-first (TDD) and uses only the standard library `unittest`
runner — no `pytest` or third-party packages required.

```bash
python3 -m unittest discover -s tests -v
```

## Sample output

`sample_output/` contains a real run against live mainnet data:

- `report.json` — full normalized metrics document
- `report.md` — human-readable summary
- `dashboard.html` — dark interactive dashboard

## Notes & limitations

- Public RPC endpoints are rate-limited; the built-in failover and 15s timeout keep runs
  resilient. For production use, add your own RPC endpoint to `rpc_endpoints`.
- CoinGecko's free tier is rate-limited; if it fails, the report still renders with
  `coingecko: null` and a `source_failures` entry.
- `getSupply` returns the full supply breakdown; it is normalized to SOL units.
