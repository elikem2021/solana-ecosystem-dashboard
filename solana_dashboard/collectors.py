"""Network collectors for Solana RPC and public market APIs."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Any, Callable

LAMPORTS_PER_SOL = 1_000_000_000
RpcTransport = Callable[[str, str, list[Any], float], Any]


class SourceError(RuntimeError):
    """Raised when every endpoint for a public source fails."""



def _utc_iso(timestamp: int | float) -> str:
    return datetime.fromtimestamp(timestamp, timezone.utc).isoformat().replace("+00:00", "Z")


def _rpc_transport(endpoint: str, method: str, params: list[Any], timeout: float) -> Any:
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    request = urllib.request.Request(
        endpoint,
        data=body,
        headers={"Content-Type": "application/json", "User-Agent": "solana-ecosystem-dashboard/1.0"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.load(response)
    except (OSError, urllib.error.URLError, json.JSONDecodeError) as exc:
        raise SourceError(f"{endpoint}: {exc}") from exc
    if "error" in payload:
        error = payload["error"]
        raise SourceError(f"{endpoint}: RPC {error.get('code')}: {error.get('message')}")
    return payload.get("result")


class SolanaRpcClient:
    """Small JSON-RPC client with endpoint failover and no credentials."""

    def __init__(
        self,
        endpoints: list[str],
        timeout: float = 15,
        transport: RpcTransport | None = None,
    ) -> None:
        if not endpoints:
            raise ValueError("at least one RPC endpoint is required")
        self.endpoints = endpoints
        self.timeout = timeout
        self.transport = transport or _rpc_transport
        self.last_endpoint: str | None = None

    def call(self, method: str, params: list[Any] | None = None) -> Any:
        errors: list[str] = []
        for endpoint in self.endpoints:
            try:
                result = self.transport(endpoint, method, params or [], self.timeout)
                self.last_endpoint = endpoint
                return result
            except (SourceError, OSError, TimeoutError, ValueError) as exc:
                errors.append(str(exc))
        raise SourceError(f"{method} failed on all RPC endpoints: {'; '.join(errors)}")


def collect_solana(client: SolanaRpcClient) -> dict[str, Any]:
    """Collect and normalize the required Solana mainnet RPC metrics."""
    slot = client.call("getSlot")
    block_time = client.call("getBlockTime", [slot])
    epoch = client.call("getEpochInfo")
    samples = client.call("getRecentPerformanceSamples", [1])
    votes = client.call("getVoteAccounts")
    health = client.call("getHealth")
    supply_response = client.call("getSupply")

    sample = samples[0] if samples else {}
    period = sample.get("samplePeriodSecs", 0)
    num_slots = sample.get("numSlots", 0)
    tx_count = sample.get("numTransactions", 0)
    current = votes.get("current", [])
    delinquent = votes.get("delinquent", [])
    current_stake = sum(int(v.get("activatedStake", 0)) for v in current)
    delinquent_stake = sum(int(v.get("activatedStake", 0)) for v in delinquent)
    all_stake = current_stake + delinquent_stake
    supply = supply_response.get("value", supply_response)
    total = int(supply.get("total", 0))
    circulating = int(supply.get("circulating", 0))
    non_circulating = int(supply.get("nonCirculating", 0))

    return {
        "rpc_endpoint": client.last_endpoint,
        "slot": slot,
        "block_time_unix": block_time,
        "block_time_utc": _utc_iso(block_time) if block_time is not None else None,
        "health": health,
        "epoch": {
            "number": epoch.get("epoch"),
            "absolute_slot": epoch.get("absoluteSlot"),
            "slot_index": epoch.get("slotIndex"),
            "slots_in_epoch": epoch.get("slotsInEpoch"),
            "progress_pct": (
                epoch.get("slotIndex", 0) / epoch.get("slotsInEpoch", 1) * 100
                if epoch.get("slotsInEpoch")
                else None
            ),
        },
        "performance": {
            "sample_period_seconds": period,
            "num_transactions": tx_count,
            "num_slots": num_slots,
            "tps": tx_count / period if period else None,
            "avg_slot_time_ms": period / num_slots * 1000 if num_slots else None,
        },
        "validators": {
            "current_count": len(current),
            "delinquent_count": len(delinquent),
            "current_stake_sol": current_stake / LAMPORTS_PER_SOL,
            "delinquent_stake_sol": delinquent_stake / LAMPORTS_PER_SOL,
            "delinquent_stake_pct": delinquent_stake / all_stake * 100 if all_stake else 0.0,
            "average_commission_pct": (
                sum(float(v.get("commission", 0)) for v in current + delinquent)
                / len(current + delinquent)
                if current or delinquent
                else None
            ),
        },
        "supply": {
            "total_sol": total / LAMPORTS_PER_SOL,
            "circulating_sol": circulating / LAMPORTS_PER_SOL,
            "non_circulating_sol": non_circulating / LAMPORTS_PER_SOL,
            "circulating_pct": circulating / total * 100 if total else None,
        },
    }


HttpFetcher = Callable[[str, float], Any]


def http_get_json(url: str, timeout: float) -> Any:
    """Fetch JSON from a public HTTPS API with an identifying user agent."""
    request = urllib.request.Request(
        url,
        headers={"Accept": "application/json", "User-Agent": "solana-ecosystem-dashboard/1.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.load(response)
    except (OSError, urllib.error.URLError, json.JSONDecodeError) as exc:
        raise SourceError(f"{url}: {exc}") from exc


def collect_defillama(
    url: str,
    timeout: float = 15,
    fetch_json: HttpFetcher = http_get_json,
) -> dict[str, Any]:
    """Collect Solana chain TVL from DeFiLlama's public chains endpoint."""
    chains = fetch_json(url, timeout)
    chain = next((item for item in chains if item.get("name", "").lower() == "solana"), None)
    if chain is None:
        raise SourceError("DeFiLlama response did not contain Solana")
    return {
        "chain": chain.get("name"),
        "token_symbol": chain.get("tokenSymbol"),
        "tvl_usd": chain.get("tvl"),
        "source_url": url,
    }


def collect_coingecko(
    url: str,
    timeout: float = 15,
    fetch_json: HttpFetcher = http_get_json,
) -> dict[str, Any]:
    """Collect Solana price from CoinGecko's public simple/price endpoint."""
    payload = fetch_json(url, timeout)
    solana = payload.get("solana", {})
    return {
        "price_usd": solana.get("usd"),
        "change_24h_pct": solana.get("usd_24h_change"),
        "market_cap_usd": solana.get("usd_market_cap"),
        "source_url": url,
    }
