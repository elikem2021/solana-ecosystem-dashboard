"""Report assembly and rendering (JSON, Markdown, HTML)."""

from __future__ import annotations

import html
import json
from datetime import datetime, timezone
from typing import Any

from . import __version__
from .anomaly import detect_anomalies


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def assemble_report(
    solana: dict[str, Any] | None,
    defillama: dict[str, Any] | None,
    coingecko: dict[str, Any] | None,
    thresholds: dict[str, Any],
    source_failures: list[dict[str, Any]],
) -> dict[str, Any]:
    """Combine collected metrics into a single normalized report document."""
    report: dict[str, Any] = {
        "version": __version__,
        "generated_at_utc": _now_iso(),
        "solana": solana,
        "defillama": defillama,
        "coingecko": coingecko,
        "source_failures": source_failures,
    }
    report["anomalies"] = detect_anomalies(report, thresholds)
    return report


def render_json(report: dict[str, Any]) -> str:
    """Serialize the report as pretty-printed JSON."""
    return json.dumps(report, indent=2, ensure_ascii=False)


def _fmt_int(value: Any) -> str:
    if value is None:
        return "n/a"
    return f"{int(value):,}"


def _fmt_float(value: Any, digits: int = 2) -> str:
    if value is None:
        return "n/a"
    return f"{float(value):,.{digits}f}"


def render_markdown(report: dict[str, Any]) -> str:
    """Render the report as human-readable Markdown."""
    solana = report.get("solana") or {}
    defillama = report.get("defillama") or {}
    coingecko = report.get("coingecko") or {}
    anomalies = report.get("anomalies", [])
    failures = report.get("source_failures", [])

    lines: list[str] = []
    lines.append("# Solana Ecosystem Report")
    lines.append("")
    lines.append(f"**Generated:** {report.get('generated_at_utc')}  ")
    lines.append(f"**Version:** {report.get('version')}")
    lines.append("")

    lines.append("## Network Health")
    lines.append("")
    lines.append(f"- **RPC endpoint:** {solana.get('rpc_endpoint', 'n/a')}")
    lines.append(f"- **Slot:** {_fmt_int(solana.get('slot'))}")
    lines.append(f"- **Health:** `{solana.get('health', 'n/a')}`")
    lines.append(f"- **Block time (UTC):** {solana.get('block_time_utc', 'n/a')}")
    epoch = solana.get("epoch") or {}
    lines.append(f"- **Epoch:** {_fmt_int(epoch.get('number'))} "
                 f"({_fmt_float(epoch.get('progress_pct'), 1)}% complete)")
    perf = solana.get("performance") or {}
    lines.append(f"- **TPS:** {_fmt_float(perf.get('tps'), 1)}")
    lines.append(f"- **Avg slot time:** {_fmt_float(perf.get('avg_slot_time_ms'), 0)} ms")
    validators = solana.get("validators") or {}
    lines.append(f"- **Validators:** {_fmt_int(validators.get('current_count'))} current, "
                 f"{_fmt_int(validators.get('delinquent_count'))} delinquent "
                 f"({_fmt_float(validators.get('delinquent_stake_pct'), 2)}% stake)")
    supply = solana.get("supply") or {}
    lines.append(f"- **Circulating supply:** {_fmt_float(supply.get('circulating_sol'), 0)} SOL "
                 f"of {_fmt_float(supply.get('total_sol'), 0)} SOL total")
    lines.append("")

    lines.append("## Market")
    lines.append("")
    lines.append(f"- **SOL price:** ${_fmt_float(coingecko.get('price_usd'))}")
    lines.append(f"- **24h change:** {_fmt_float(coingecko.get('change_24h_pct'))}%")
    lines.append(f"- **Market cap:** ${_fmt_float(coingecko.get('market_cap_usd'), 0)}")
    lines.append(f"- **DeFi TVL:** ${_fmt_float(defillama.get('tvl_usd'), 0)}")
    lines.append("")

    lines.append("## Anomalies")
    lines.append("")
    if anomalies:
        for anomaly in anomalies:
            lines.append(f"- **[{anomaly['severity'].upper()}]** {anomaly['message']}")
    else:
        lines.append("No anomalies detected.")
    lines.append("")

    if failures:
        lines.append("## Source Failures")
        lines.append("")
        for failure in failures:
            lines.append(f"- **{failure.get('source')}:** {failure.get('error')}")
        lines.append("")

    return "\n".join(lines)


def render_html(report: dict[str, Any]) -> str:
    """Render a dark-themed, self-contained interactive HTML dashboard."""
    solana = report.get("solana") or {}
    defillama = report.get("defillama") or {}
    coingecko = report.get("coingecko") or {}
    anomalies = report.get("anomalies", [])
    failures = report.get("source_failures", [])
    epoch = solana.get("epoch") or {}
    perf = solana.get("performance") or {}
    validators = solana.get("validators") or {}
    supply = solana.get("supply") or {}

    data_json = json.dumps(report, ensure_ascii=False).replace("</", "<\\/")

    def card(title: str, value: str, sub: str = "", accent: str = "var(--accent)") -> str:
        return (
            f'<div class="card"><div class="card-title">{html.escape(title)}</div>'
            f'<div class="card-value" style="color:{accent}">{html.escape(value)}</div>'
            f'<div class="card-sub">{html.escape(sub)}</div></div>'
        )

    anomaly_html = ""
    if anomalies:
        items = "".join(
            f'<li class="anomaly {html.escape(a["severity"])}">'
            f'<span class="sev">{html.escape(a["severity"].upper())}</span> '
            f'{html.escape(a["message"])}</li>'
            for a in anomalies
        )
        anomaly_html = f'<section class="panel"><h2>Anomalies</h2><ul class="anomalies">{items}</ul></section>'
    else:
        anomaly_html = (
            '<section class="panel"><h2>Anomalies</h2>'
            '<p class="ok">No anomalies detected.</p></section>'
        )

    failure_html = ""
    if failures:
        items = "".join(
            f'<li>{html.escape(f["source"])}: {html.escape(f["error"])}</li>' for f in failures
        )
        failure_html = (
            f'<section class="panel"><h2>Source Failures</h2><ul class="failures">{items}</ul></section>'
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Solana Ecosystem Dashboard</title>
<style>
:root {{
  --bg: #0b0b12;
  --surface: #14141f;
  --surface-2: #1b1b2a;
  --border: #2a2a3d;
  --text: #e8e8f0;
  --muted: #9497a9;
  --accent: #7132f5;
  --accent-2: #9d6bff;
  --green: #149e61;
  --red: #e5484d;
  --amber: #f5a623;
}}
* {{ box-sizing: border-box; }}
body {{
  margin: 0;
  background: var(--bg);
  color: var(--text);
  font-family: 'Inter', system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif;
  line-height: 1.5;
}}
header {{
  padding: 32px 24px 20px;
  border-bottom: 1px solid var(--border);
  background: linear-gradient(180deg, #17172a 0%, var(--bg) 100%);
}}
header h1 {{ margin: 0; font-size: 28px; letter-spacing: -0.5px; }}
header .meta {{ color: var(--muted); font-size: 13px; margin-top: 6px; }}
main {{ max-width: 1100px; margin: 0 auto; padding: 24px; }}
.grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; }}
.card {{
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 18px;
}}
.card-title {{ color: var(--muted); font-size: 12px; text-transform: uppercase; letter-spacing: 0.5px; }}
.card-value {{ font-size: 28px; font-weight: 700; margin: 6px 0 2px; }}
.card-sub {{ color: var(--muted); font-size: 13px; }}
.panel {{
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 20px;
  margin-top: 20px;
}}
.panel h2 {{ margin: 0 0 12px; font-size: 18px; }}
table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--border); }}
th {{ color: var(--muted); font-weight: 500; }}
ul.anomalies, ul.failures {{ list-style: none; padding: 0; margin: 0; }}
ul.anomalies li, ul.failures li {{ padding: 10px 12px; border-radius: 8px; margin-bottom: 8px; background: var(--surface-2); }}
.anomaly .sev {{ font-weight: 700; margin-right: 8px; }}
.anomaly.critical .sev {{ color: var(--red); }}
.anomaly.warning .sev {{ color: var(--amber); }}
.ok {{ color: var(--green); }}
.failures li {{ color: var(--amber); }}
.bar {{ height: 8px; background: var(--surface-2); border-radius: 4px; overflow: hidden; }}
.bar > span {{ display: block; height: 100%; background: var(--accent-2); }}
footer {{ text-align: center; color: var(--muted); font-size: 12px; padding: 24px; }}
</style>
</head>
<body>
<header>
  <h1>Solana Ecosystem Dashboard</h1>
  <div class="meta">Generated {html.escape(report.get("generated_at_utc", ""))} &middot; v{html.escape(report.get("version", ""))} &middot; RPC {html.escape(solana.get("rpc_endpoint", "n/a"))}</div>
</header>
<main>
  <div class="grid">
    {card("Slot", _fmt_int(solana.get("slot")), "current slot height")}
    {card("Health", str(solana.get("health", "n/a")), "cluster status", "var(--green)" if solana.get("health") == "ok" else "var(--red)")}
    {card("TPS", _fmt_float(perf.get("tps"), 1), f"avg slot {_fmt_float(perf.get('avg_slot_time_ms'), 0)} ms")}
    {card("SOL Price", "$" + _fmt_float(coingecko.get("price_usd")), f"{_fmt_float(coingecko.get('change_24h_pct'))}% 24h")}
    {card("DeFi TVL", "$" + _fmt_float(defillama.get("tvl_usd"), 0), "DeFiLlama")}
    {card("Market Cap", "$" + _fmt_float(coingecko.get("market_cap_usd"), 0), "CoinGecko")}
  </div>

  <section class="panel">
    <h2>Epoch Progress</h2>
    <div class="bar"><span style="width:{_fmt_float(epoch.get('progress_pct'), 1)}%"></span></div>
    <p style="color:var(--muted);font-size:13px;">Epoch {_fmt_int(epoch.get("number"))} &middot; {_fmt_float(epoch.get("progress_pct"), 1)}% complete</p>
  </section>

  <section class="panel">
    <h2>Validators</h2>
    <table>
      <tr><th>Current</th><th>Delinquent</th><th>Delinquent stake</th><th>Circulating supply</th></tr>
      <tr>
        <td>{_fmt_int(validators.get("current_count"))}</td>
        <td>{_fmt_int(validators.get("delinquent_count"))}</td>
        <td>{_fmt_float(validators.get("delinquent_stake_pct"), 2)}%</td>
        <td>{_fmt_float(supply.get("circulating_sol"), 0)} SOL</td>
      </tr>
    </table>
  </section>

  {anomaly_html}
  {failure_html}
</main>
<footer>Auto-generated by solana-ecosystem-dashboard &middot; no API keys required</footer>
<script type="application/json" id="report-data" data-report>{data_json}</script>
</body>
</html>
"""
