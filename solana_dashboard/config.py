"""Configuration loading and validation."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

DEFAULT_CONFIG: dict[str, Any] = {
    "rpc_endpoints": [
        "https://api.mainnet-beta.solana.com",
        "https://solana-rpc.publicnode.com",
    ],
    "defillama_url": "https://api.llama.fi/v2/chains",
    "coingecko_url": (
        "https://api.coingecko.com/api/v3/simple/price"
        "?ids=solana&vs_currencies=usd&include_24hr_change=true"
        "&include_market_cap=true"
    ),
    "request_timeout_seconds": 15,
    "refresh_seconds": 300,
    "history_limit": 288,
    "anomaly_thresholds": {
        "min_tps": 1000,
        "max_block_age_seconds": 180,
        "max_delinquent_stake_pct": 5,
        "max_abs_price_change_24h_pct": 10,
        "max_abs_tvl_change_1d_pct": 10,
    },
}


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    """Load a JSON config and merge top-level values over safe defaults."""
    config = deepcopy(DEFAULT_CONFIG)
    if path is not None:
        user = json.loads(Path(path).read_text(encoding="utf-8"))
        for key, value in user.items():
            if key == "anomaly_thresholds" and isinstance(value, dict):
                config[key].update(value)
            else:
                config[key] = value
    return config
