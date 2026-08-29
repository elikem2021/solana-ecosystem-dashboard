import unittest

from solana_dashboard.anomaly import detect_anomalies


class AnomalyTests(unittest.TestCase):
    def test_detects_tps_below_threshold(self):
        report = {
            "solana": {"performance": {"tps": 500}},
            "defillama": {"tvl_usd": 1_000_000_000},
            "coingecko": {"change_24h_pct": 1.0},
        }
        thresholds = {"min_tps": 1000}

        anomalies = detect_anomalies(report, thresholds)

        self.assertEqual(len(anomalies), 1)
        self.assertEqual(anomalies[0]["metric"], "tps")
        self.assertEqual(anomalies[0]["severity"], "warning")
        self.assertIn("500", anomalies[0]["message"])

    def test_detects_delinquent_stake_above_threshold(self):
        report = {
            "solana": {
                "performance": {"tps": 2000},
                "validators": {"delinquent_stake_pct": 8.0},
            },
            "defillama": {"tvl_usd": 1_000_000_000},
            "coingecko": {"change_24h_pct": 1.0},
        }
        thresholds = {"min_tps": 1000, "max_delinquent_stake_pct": 5}

        anomalies = detect_anomalies(report, thresholds)

        self.assertEqual(len(anomalies), 1)
        self.assertEqual(anomalies[0]["metric"], "delinquent_stake_pct")
        self.assertEqual(anomalies[0]["severity"], "critical")

    def test_detects_large_price_swing(self):
        report = {
            "solana": {"performance": {"tps": 2000}, "validators": {"delinquent_stake_pct": 1.0}},
            "defillama": {"tvl_usd": 1_000_000_000},
            "coingecko": {"change_24h_pct": -12.0},
        }
        thresholds = {"min_tps": 1000, "max_delinquent_stake_pct": 5, "max_abs_price_change_24h_pct": 10}

        anomalies = detect_anomalies(report, thresholds)

        self.assertEqual(len(anomalies), 1)
        self.assertEqual(anomalies[0]["metric"], "price_change_24h_pct")
        self.assertEqual(anomalies[0]["severity"], "warning")

    def test_returns_empty_list_when_all_healthy(self):
        report = {
            "solana": {"performance": {"tps": 3000}, "validators": {"delinquent_stake_pct": 1.0}},
            "defillama": {"tvl_usd": 1_000_000_000},
            "coingecko": {"change_24h_pct": 2.0},
        }
        thresholds = {"min_tps": 1000, "max_delinquent_stake_pct": 5, "max_abs_price_change_24h_pct": 10}

        anomalies = detect_anomalies(report, thresholds)

        self.assertEqual(anomalies, [])

    def test_skips_missing_metrics_gracefully(self):
        report = {"solana": {}, "defillama": {}, "coingecko": {}}
        thresholds = {"min_tps": 1000}

        anomalies = detect_anomalies(report, thresholds)

        self.assertEqual(anomalies, [])


if __name__ == "__main__":
    unittest.main()
