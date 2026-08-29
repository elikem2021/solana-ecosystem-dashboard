import json
import tempfile
import unittest
from pathlib import Path

from solana_dashboard.cli import build_parser, main


def _fake_transport(endpoint, method, params, timeout):
    return {
        "getSlot": 321,
        "getBlockTime": 1_700_000_000,
        "getEpochInfo": {"epoch": 700, "slotIndex": 10, "slotsInEpoch": 100, "absoluteSlot": 321},
        "getRecentPerformanceSamples": [
            {"numSlots": 100, "numTransactions": 250_000, "samplePeriodSecs": 60}
        ],
        "getVoteAccounts": {"current": [], "delinquent": []},
        "getHealth": "ok",
        "getSupply": {
            "value": {"total": 1_000, "circulating": 900, "nonCirculating": 100, "nonCirculatingAccounts": []}
        },
    }[method]


def _fake_fetch(url, timeout):
    if "llama" in url:
        return [{"name": "Solana", "tvl": 7_500_000_000, "tokenSymbol": "SOL"}]
    return {"solana": {"usd": 150.25, "usd_24h_change": 3.5, "usd_market_cap": 70_000_000_000}}


class CliTests(unittest.TestCase):
    def test_parser_defaults_to_once_mode(self):
        parser = build_parser()
        args = parser.parse_args([])

        self.assertFalse(args.serve)
        self.assertIsNone(args.config)

    def test_parser_accepts_serve_and_interval(self):
        parser = build_parser()
        args = parser.parse_args(["--serve", "--interval", "60"])

        self.assertTrue(args.serve)
        self.assertEqual(args.interval, 60)

    def test_main_once_writes_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            config_path = tmp_path / "config.json"
            config_path.write_text(json.dumps({
                "rpc_endpoints": ["https://rpc.example"],
                "defillama_url": "https://llama.example/chains",
                "coingecko_url": "https://cg.example/price",
                "request_timeout_seconds": 5,
                "anomaly_thresholds": {"min_tps": 1000},
            }), encoding="utf-8")
            out = tmp_path / "out"

            main(
                ["--once", "--config", str(config_path), "--output", str(out)],
                rpc_transport=_fake_transport,
                http_fetcher=_fake_fetch,
            )

            self.assertTrue((out / "report.json").exists())
            self.assertTrue((out / "report.md").exists())
            self.assertTrue((out / "dashboard.html").exists())


if __name__ == "__main__":
    unittest.main()
