"""Anomaly detection over a normalized report."""

from __future__ import annotations

from typing import Any


def _get(report: dict[str, Any], *path: str) -> Any:
    node: Any = report
    for key in path:
        if not isinstance(node, dict):
            return None
        node = node.get(key)
    return node


def detect_anomalies(report: dict[str, Any], thresholds: dict[str, Any]) -> list[dict[str, Any]]:
    """Return a list of anomaly records for metrics that breach thresholds."""
    anomalies: list[dict[str, Any]] = []

    tps = _get(report, "solana", "performance", "tps")
    if tps is not None and thresholds.get("min_tps") is not None and tps < thresholds["min_tps"]:
        anomalies.append({
            "metric": "tps",
            "value": tps,
            "threshold": thresholds["min_tps"],
            "severity": "warning",
            "message": f"TPS ({tps:,.0f}) is below the {thresholds['min_tps']:,.0f} threshold.",
        })

    delinquent = _get(report, "solana", "validators", "delinquent_stake_pct")
    if (
        delinquent is not None
        and thresholds.get("max_delinquent_stake_pct") is not None
        and delinquent > thresholds["max_delinquent_stake_pct"]
    ):
        anomalies.append({
            "metric": "delinquent_stake_pct",
            "value": delinquent,
            "threshold": thresholds["max_delinquent_stake_pct"],
            "severity": "critical",
            "message": (
                f"Delinquent stake ({delinquent:.2f}%) exceeds "
                f"{thresholds['max_delinquent_stake_pct']:.2f}%."
            ),
        })

    price_change = _get(report, "coingecko", "change_24h_pct")
    if (
        price_change is not None
        and thresholds.get("max_abs_price_change_24h_pct") is not None
        and abs(price_change) > thresholds["max_abs_price_change_24h_pct"]
    ):
        anomalies.append({
            "metric": "price_change_24h_pct",
            "value": price_change,
            "threshold": thresholds["max_abs_price_change_24h_pct"],
            "severity": "warning",
            "message": (
                f"24h price change ({price_change:+.2f}%) exceeds "
                f"±{thresholds['max_abs_price_change_24h_pct']:.2f}%."
            ),
        })

    return anomalies
