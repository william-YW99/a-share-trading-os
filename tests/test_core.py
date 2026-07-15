from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

# Test discovery may import ``quant_system/data`` first.  Clear that top-level
# package alias so this module always exercises this sample's data
# package rather than whichever test happened to load first.
for module_name in [name for name in sys.modules if name == "data" or name.startswith("data.")]:
    del sys.modules[module_name]

from data import market as market_module  # noqa: E402
from decision.governor import decide  # noqa: E402


class TradingOsMarketBoundaryTest(unittest.TestCase):
    def _config(self, max_age_hours: int = 72) -> dict:
        return {
            "market": {
                "source": "tushare",
                "cache_enabled": True,
                "cache_max_age_hours": max_age_hours,
            }
        }

    def _write_cache(self, base_dir: Path, *, saved_at: str, prices: dict) -> None:
        path = base_dir / "cache" / "market_prices.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps({"saved_at": saved_at, "source": "test", "prices": prices}),
            encoding="utf-8",
        )

    def _no_live_sources(self):
        return mock.patch.multiple(
            market_module,
            get_latest_prices=mock.DEFAULT,
            _fetch_akshare_prices=mock.DEFAULT,
            _fetch_eastmoney_curl_prices=mock.DEFAULT,
        )

    @staticmethod
    def _empty_source(source: str) -> dict:
        return {"as_of": "", "source": source, "prices": {}, "errors": [f"{source} unavailable"]}

    def test_fresh_production_cache_is_last_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base_dir = Path(tmp)
            self._write_cache(base_dir, saved_at=datetime.now().isoformat(timespec="seconds"), prices={"000001": 10.0})
            with self._no_live_sources() as patched:
                patched["get_latest_prices"].return_value = self._empty_source("tushare")
                patched["_fetch_akshare_prices"].return_value = self._empty_source("akshare")
                patched["_fetch_eastmoney_curl_prices"].return_value = self._empty_source("eastmoney")
                result = market_module.get_prices(["000001"], base_dir=base_dir, config=self._config())
            self.assertEqual(result["prices"], {"000001": 10.0})
            self.assertEqual(result["source"], "cache:test")
            self.assertEqual(result["data_health"]["status"], "OK")

    def test_stale_cache_fails_closed_without_vibetrade(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base_dir = Path(tmp)
            stale = (datetime.now() - timedelta(hours=73)).isoformat(timespec="seconds")
            self._write_cache(base_dir, saved_at=stale, prices={"000001": 10.0})
            with self._no_live_sources() as patched:
                patched["get_latest_prices"].return_value = self._empty_source("tushare")
                patched["_fetch_akshare_prices"].return_value = self._empty_source("akshare")
                patched["_fetch_eastmoney_curl_prices"].return_value = self._empty_source("eastmoney")
                result = market_module.get_prices(["000001"], base_dir=base_dir, config=self._config())
            self.assertEqual(result["prices"], {})
            self.assertEqual(result["data_health"]["status"], "BLOCKED")
            self.assertNotIn("vibetrade", json.dumps(result).lower())

    def test_corrupt_cache_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base_dir = Path(tmp)
            path = base_dir / "cache" / "market_prices.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("not-json", encoding="utf-8")
            with self._no_live_sources() as patched:
                patched["get_latest_prices"].return_value = self._empty_source("tushare")
                patched["_fetch_akshare_prices"].return_value = self._empty_source("akshare")
                patched["_fetch_eastmoney_curl_prices"].return_value = self._empty_source("eastmoney")
                result = market_module.get_prices(["000001"], base_dir=base_dir, config=self._config())
            self.assertEqual(result["data_health"]["status"], "BLOCKED")

    def test_partial_cache_marks_missing_symbols(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base_dir = Path(tmp)
            self._write_cache(base_dir, saved_at=datetime.now().isoformat(timespec="seconds"), prices={"000001": 10.0})
            with self._no_live_sources() as patched:
                patched["get_latest_prices"].return_value = self._empty_source("tushare")
                patched["_fetch_akshare_prices"].return_value = self._empty_source("akshare")
                patched["_fetch_eastmoney_curl_prices"].return_value = self._empty_source("eastmoney")
                result = market_module.get_prices(["000001", "000002"], base_dir=base_dir, config=self._config())
            self.assertEqual(result["data_health"]["status"], "PARTIAL")
            self.assertEqual(result["data_health"]["missing_symbols"], ["000002"])

    def test_market_module_has_no_vibetrade_path_dependency(self) -> None:
        source = (PROJECT_ROOT / "data" / "market.py").read_text(encoding="utf-8").lower()
        self.assertNotIn("vibetrade-research-v1", source)
        self.assertNotIn("vibetrade_state", source)

    def test_sample_prices_make_the_demo_runnable_offline(self) -> None:
        sample = PROJECT_ROOT / "examples" / "sample_prices.yaml"
        result = market_module.get_prices(
            ["600000", "000001"],
            base_dir=PROJECT_ROOT,
            config={"market": {"source": "sample", "sample_file": str(sample.relative_to(PROJECT_ROOT))}},
        )
        self.assertEqual(result["data_health"]["status"], "OK")
        self.assertEqual(set(result["prices"]), {"600000", "000001"})


class TradingOsGovernorTest(unittest.TestCase):
    def setUp(self) -> None:
        self.workspace = {
            "research": {"trend": "UP"},
            "strategy": {"signal": 4},
            "risk": {"level": "LOW"},
        }
        self.quant = {"alpha": 0.8, "flow": "strong"}
        self.portfolio = {"exposure": 0.2, "max_total_position": 0.95}

    def test_missing_price_holds(self) -> None:
        self.assertEqual(decide(self.workspace, self.quant, None, self.portfolio)["action"], "HOLD")

    def test_workspace_high_risk_exits(self) -> None:
        workspace = {**self.workspace, "risk": {"level": "HIGH"}}
        self.assertEqual(decide(workspace, self.quant, 10.0, self.portfolio)["action"], "EXIT")

    def test_critical_risk_exits(self) -> None:
        result = decide(self.workspace, self.quant, 10.0, self.portfolio, risks=["CRITICAL"])
        self.assertEqual((result["action"], result["reason"]), ("EXIT", "critical_risk"))

    def test_stop_zone_exits(self) -> None:
        self.assertEqual(decide(self.workspace, self.quant, 10.0, self.portfolio, risks=["STOP_ZONE"])["action"], "EXIT")

    def test_over_position_reduces(self) -> None:
        result = decide(self.workspace, self.quant, 10.0, self.portfolio, risks=["OVER_POSITION"])
        self.assertEqual((result["action"], result["reason"]), ("REDUCE", "position_over_limit"))

    def test_macro_high_risk_exits(self) -> None:
        result = decide(self.workspace, self.quant, 10.0, self.portfolio, market={"risk_state": "high"})
        self.assertEqual((result["action"], result["reason"]), ("EXIT", "macro_risk"))

    def test_unknown_risk_blocks_buy(self) -> None:
        result = decide(self.workspace, self.quant, 10.0, self.portfolio, risks=["DATA_WARNING"])
        self.assertEqual(result["action"], "HOLD")
        self.assertEqual(result["reason"], "risk_blocked_buy:DATA_WARNING")


if __name__ == "__main__":
    unittest.main()
