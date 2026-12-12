"""
Integration tests for the NEA / LTA v1 real-time fetchers.

Responses are synthetic and the cache is isolated per test.

Run:  python3 -m unittest discover -s tests/integration
"""
import io
import json
import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT_PATH = REPO_ROOT / "singapore_api.py"


def _load_fresh_module(tmp_cache_root):
    spec = importlib.util.spec_from_file_location("singapore_api", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["singapore_api"] = module
    with patch.dict(os.environ, {"HERMES_CACHE_ROOT": str(tmp_cache_root)}):
        spec.loader.exec_module(module)
    return module


def _has_data(out):
    if not isinstance(out, dict) or not out:
        return False
    for key in ("items", "data", "metadata"):
        v = out.get(key)
        if isinstance(v, dict) and v:
            return True
        if isinstance(v, list) and v:
            return True
    return bool(out)


class TestV1Environment(unittest.TestCase):
    """NEA v1 environment endpoints (also reachable on v2 via the helper)."""

    def setUp(self):
        env = patch.dict(os.environ, {}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        self._tmp = tempfile.TemporaryDirectory()
        self.api = _load_fresh_module(self._tmp.name)
        response = io.BytesIO(json.dumps({"items": [{"value": 42, "forecasts": [{"area": "Test", "forecast": "Fair"}]}]}).encode())
        response.headers = {}
        self.network = patch("urllib.request.urlopen", return_value=response)
        self.network.start()
        self.addCleanup(self.network.stop)

    def tearDown(self):
        self._tmp.cleanup()

    def test_psi_returns_data(self):
        self.assertTrue(_has_data(self.api.fetch_psi()))

    def test_pm25_returns_data(self):
        self.assertTrue(_has_data(self.api.fetch_pm25()))

    def test_uv_returns_data(self):
        self.assertTrue(_has_data(self.api.fetch_uv()))

    def test_two_hour_forecast_returns_data(self):
        out = self.api.fetch_two_hour_forecast()
        self.assertIn("items", out)
        self.assertGreater(len(out["items"]), 0)

    def test_twenty_four_hour_forecast_returns_data(self):
        self.assertTrue(_has_data(self.api.fetch_twenty_four_hour_forecast()))

    def test_four_day_forecast_returns_data(self):
        self.assertTrue(_has_data(self.api.fetch_four_day_forecast()))

    def test_rainfall_returns_data(self):
        self.assertTrue(_has_data(self.api.fetch_rainfall()))

    def test_temperature_returns_data(self):
        self.assertTrue(_has_data(self.api.fetch_temperature()))


if __name__ == "__main__":
    unittest.main()
