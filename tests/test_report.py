import json
import unittest

from solana_dashboard.report import (
    assemble_report,
    render_html,
    render_json,
    render_markdown,
)


def _sample_report():
    solana = {
        "rpc_endpoint": "https://rpc.example",
        "slot": 321,
        "block_time_unix": 1_700_000_000,
        "block_time_utc": "2023-11-14T22:13:20Z",
        "health": "ok",
        "epoch": {"number": 700, "progress_pct": 10.0},
        "performance": {"tps": 2500.0, "avg_slot_time_ms": 400.0},
        "validators": {
            "current_count": 2000,
            "delinquent_count": 10,
            "delinquent_stake_pct": 0.5,
        },
        "supply": {"circulating_sol": 450_000_000.0, "total_sol": 580_000_000.0},
    }
    defillama = {"chain": "Solana", "tvl_usd": 7_500_000_000}
    coingecko = {"price_usd": 150.25, "change_24h_pct": 3.5, "market_cap_usd": 70_000_000_000}
    return assemble_report(
        solana=solana,
        defillama=defillama,
        coingecko=coingecko,
        thresholds={"min_tps": 1000},
        source_failures=[],
    )


class ReportTests(unittest.TestCase):
    def test_assemble_report_embeds_metadata_and_anomalies(self):
        report = _sample_report()

        self.assertIn("generated_at_utc", report)
        self.assertEqual(report["version"], "1.0.0")
        self.assertEqual(report["solana"]["slot"], 321)
        self.assertEqual(report["defillama"]["tvl_usd"], 7_500_000_000)
        self.assertEqual(report["coingecko"]["price_usd"], 150.25)
        self.assertEqual(report["anomalies"], [])
        self.assertEqual(report["source_failures"], [])

    def test_assemble_report_records_source_failures(self):
        report = assemble_report(
            solana=None,
            defillama=None,
            coingecko=None,
            thresholds={},
            source_failures=[{"source": "defillama", "error": "timeout"}],
        )

        self.assertIsNone(report["solana"])
        self.assertEqual(report["source_failures"], [{"source": "defillama", "error": "timeout"}])

    def test_render_json_is_valid_and_round_trips(self):
        report = _sample_report()

        text = render_json(report)
        parsed = json.loads(text)

        self.assertEqual(parsed["solana"]["slot"], 321)
        self.assertEqual(parsed["anomalies"], [])

    def test_render_markdown_contains_key_sections(self):
        report = _sample_report()

        text = render_markdown(report)

        self.assertIn("# Solana Ecosystem Report", text)
        self.assertIn("## Network Health", text)
        self.assertIn("## Market", text)
        self.assertIn("## Anomalies", text)
        self.assertIn("7,500,000,000", text)

    def test_render_html_is_dark_and_self_contained(self):
        report = _sample_report()

        html = render_html(report)

        self.assertIn("<!DOCTYPE html>", html)
        self.assertIn("data-report", html)
        self.assertIn("background", html.lower())
        self.assertIn("150.25", html)
        self.assertIn("7,500,000,000", html)


if __name__ == "__main__":
    unittest.main()
