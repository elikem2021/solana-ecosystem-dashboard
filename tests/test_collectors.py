import unittest

from solana_dashboard.collectors import (
    SolanaRpcClient,
    collect_coingecko,
    collect_defillama,
    collect_solana,
)


class SolanaCollectorTests(unittest.TestCase):
    def test_collect_solana_normalizes_required_rpc_metrics(self):
        responses = {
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
            "getVoteAccounts": {
                "current": [
                    {"activatedStake": 800, "commission": 5},
                    {"activatedStake": 200, "commission": 7},
                ],
                "delinquent": [{"activatedStake": 100, "commission": 10}],
            },
            "getHealth": "ok",
            "getSupply": {
                "context": {"slot": 321},
                "value": {
                    "total": 1_000,
                    "circulating": 900,
                    "nonCirculating": 100,
                    "nonCirculatingAccounts": [],
                },
            },
        }
        calls = []

        def transport(endpoint, method, params, timeout):
            calls.append((endpoint, method, params, timeout))
            return responses[method]

        client = SolanaRpcClient(["https://rpc.example"], timeout=7, transport=transport)
        data = collect_solana(client)

        self.assertEqual(data["slot"], 321)
        self.assertEqual(data["health"], "ok")
        self.assertEqual(data["epoch"]["progress_pct"], 10.0)
        self.assertAlmostEqual(data["performance"]["tps"], 250_000 / 60)
        self.assertEqual(data["performance"]["avg_slot_time_ms"], 600.0)
        self.assertEqual(data["validators"]["current_count"], 2)
        self.assertEqual(data["validators"]["delinquent_count"], 1)
        self.assertAlmostEqual(data["validators"]["delinquent_stake_pct"], 100 / 1_100 * 100)
        self.assertEqual(data["supply"]["circulating_sol"], 900 / 1_000_000_000)
        self.assertEqual([call[1] for call in calls], [
            "getSlot",
            "getBlockTime",
            "getEpochInfo",
            "getRecentPerformanceSamples",
            "getVoteAccounts",
            "getHealth",
            "getSupply",
        ])

    def test_collect_defillama_selects_solana_chain_metrics(self):
        def fetch(url, timeout):
            self.assertEqual(timeout, 5)
            return [
                {"name": "Ethereum", "tvl": 10},
                {"name": "Solana", "tvl": 7_500_000_000, "tokenSymbol": "SOL"},
            ]

        data = collect_defillama("https://llama.example/chains", timeout=5, fetch_json=fetch)

        self.assertEqual(data["tvl_usd"], 7_500_000_000)
        self.assertEqual(data["chain"], "Solana")
        self.assertEqual(data["source_url"], "https://llama.example/chains")

    def test_collect_coingecko_normalizes_solana_price(self):
        def fetch(url, timeout):
            return {"solana": {"usd": 150.25, "usd_24h_change": 3.5, "usd_market_cap": 70_000_000_000}}

        data = collect_coingecko("https://cg.example/price", timeout=5, fetch_json=fetch)

        self.assertEqual(data["price_usd"], 150.25)
        self.assertEqual(data["change_24h_pct"], 3.5)
        self.assertEqual(data["market_cap_usd"], 70_000_000_000)
        self.assertEqual(data["source_url"], "https://cg.example/price")


if __name__ == "__main__":
    unittest.main()
