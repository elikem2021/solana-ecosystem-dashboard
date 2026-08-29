"""End-to-end collection and rendering pipeline."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from .collectors import (
    SolanaRpcClient,
    collect_coingecko,
    collect_defillama,
    collect_solana,
    http_get_json,
)
from .report import assemble_report, render_html, render_json, render_markdown

RpcTransport = Callable[[str, str, list[Any], float], Any]
HttpFetcher = Callable[[str, float], Any]


def _safe_collect(label: str, fn: Callable[[], Any], failures: list[dict[str, Any]]) -> Any:
    try:
        return fn()
    except Exception as exc:  # noqa: BLE001 - a failed source must never abort the run
        failures.append({"source": label, "error": str(exc)})
        return None


def run_once(
    config: dict[str, Any],
    output_dir: str | Path,
    rpc_transport: RpcTransport | None = None,
    http_fetcher: HttpFetcher | None = None,
) -> dict[str, Any]:
    """Collect all sources, assemble a report, and write JSON/MD/HTML artifacts."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    failures: list[dict[str, Any]] = []
    fetcher = http_fetcher or http_get_json
    timeout = config.get("request_timeout_seconds", 15)

    client = SolanaRpcClient(
        config["rpc_endpoints"],
        timeout=timeout,
        transport=rpc_transport,
    )
    solana = _safe_collect("solana", lambda: collect_solana(client), failures)
    defillama = _safe_collect(
        "defillama",
        lambda: collect_defillama(config["defillama_url"], timeout=timeout, fetch_json=fetcher),
        failures,
    )
    coingecko = _safe_collect(
        "coingecko",
        lambda: collect_coingecko(config["coingecko_url"], timeout=timeout, fetch_json=fetcher),
        failures,
    )

    report = assemble_report(
        solana=solana,
        defillama=defillama,
        coingecko=coingecko,
        thresholds=config.get("anomaly_thresholds", {}),
        source_failures=failures,
    )

    (output_dir / "report.json").write_text(render_json(report), encoding="utf-8")
    (output_dir / "report.md").write_text(render_markdown(report), encoding="utf-8")
    (output_dir / "dashboard.html").write_text(render_html(report), encoding="utf-8")
    return report
