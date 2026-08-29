import json
import tempfile
import unittest
from pathlib import Path

from solana_dashboard.config import load_config


class ConfigTests(unittest.TestCase):
    def test_load_config_merges_user_values_with_safe_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text(json.dumps({"refresh_seconds": 90}), encoding="utf-8")

            config = load_config(path)

        self.assertEqual(config["refresh_seconds"], 90)
        self.assertEqual(config["rpc_endpoints"][0], "https://api.mainnet-beta.solana.com")
        self.assertGreaterEqual(config["request_timeout_seconds"], 1)
        self.assertNotIn("api_key", config)


if __name__ == "__main__":
    unittest.main()
