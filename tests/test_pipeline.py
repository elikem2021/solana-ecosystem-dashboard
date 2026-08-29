import json
import tempfile
import unittest
from pathlib import Path

from solana_dashboard.pipeline import run_once


class PipelineTests(unittest.TestCase):
    def test_run_once_writes_all_three_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            config = {
                "rpc_endpoints": ["https://rpc.example"],
                "defillama_url": "https://llama.example/chains",
                "coingecko_url": "https://cg.example/price",
                "request_timeout_seconds": 5,
                "anomaly_thresholds": {"min_tps": 1000},
            }

            def fake_transport(endpoint, method, params, timeout):
                return {
                    "getSlot": 321,
                    "getBlockTime": 1_700_000_000,
                    "getEpochInfo": {
                        "epoch": 700,
                        "slotIndex": 10,
                        "slotsInEpoch": 100,
                        "absoluteSlot": 321,
                    },
                    "getRecentPerformanceSamples": [
                        {"numSlots": 100, "numTransactions": 250_000, "samplePeriodSecs": 60}
                    ],
                    "getVoteAccounts": {"current": [], "delinquent": []},
                    "getHealth": "ok",
                    "getSupply": {
                        "value": {
                            "total": 1_000,
                            "circulating": 900,
                            "nonCirculating": 100,
                            "nonCirculatingAccounts": [],
                        }
                    },
                }[method]

            def fake_fetch(url, timeout):
                if "llama" in url:
                    return [{"name": "Solana", "tvl": 7_500_000_000, "tokenSymbol": "SOL"}]
                return {"solana": {"usd": 150.25, "usd_24h_change": 3.5, "usd_market_cap": 70_000_000_000}}

            result = run_once(
                config,
                output_dir=out,
                rpc_transport=fake_transport,
                http_fetcher=fake_fetch,
            )

            self.assertTrue((out / "report.json").exists())
            self.assertTrue((out / "report.md").exists())
            self.assertTrue((out / "dashboard.html").exists())
            self.assertEqual(result["solana"]["slot"], 321)
            self.assertEqual(result["defillama"]["tvl_usd"], 7_500_000_000)
            self.assertEqual(result["coingecko"]["price_usd"], 150.25)
            self.assertEqual(result["source_failures"], [])

            parsed = json.loads((out / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(parsed["solana"]["slot"], 321)

    def test_run_once_records_failures_without_crashing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            config = {
                "rpc_endpoints": ["https://rpc.example"],
                "defillama_url": "https://llama.example/chains",
                "coingecko_url": "https://cg.example/price",
                "request_timeout_seconds": 5,
                "anomaly_thresholds": {},
            }

            def failing_transport(endpoint, method, params, timeout):
                raise RuntimeError("boom")

            def failing_fetch(url, timeout):
                raise RuntimeError("boom")

            result = run_once(
                config,
                output_dir=out,
                rpc_transport=failing_transport,
                http_fetcher=failing_fetch,
            )

            self.assertIsNone(result["solana"])
            self.assertIsNone(result["defillama"])
            self.assertIsNone(result["coingecko"])
            self.assertEqual(len(result["source_failures"]), 3)
            self.assertTrue((out / "report.json").exists())


if __name__ == "__main__":
    unittest.main()
