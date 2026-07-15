import json
import os
import subprocess
import urllib.parse
from datetime import datetime
from pathlib import Path

import yaml

from data.cache import load_price_cache, save_price_cache
from data.tushare import get_latest_prices


BASE_DIR = Path(__file__).resolve().parents[1]


def load_config(base_dir=BASE_DIR):
    base_dir = Path(base_dir)
    path = base_dir / "config.local.yaml"
    if not path.exists():
        path = base_dir / "config.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def load_positions(base_dir=BASE_DIR):
    base_dir = Path(base_dir)
    path = base_dir / "positions.local.yaml"
    if not path.exists():
        path = base_dir / "positions.yaml"
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    return payload.get("positions", [])


def get_price(code, base_dir=BASE_DIR, config=None):
    config = config or load_config(base_dir)
    result = get_prices([code], base_dir=base_dir, config=config)
    return result["prices"].get(str(code))


def get_prices(codes, base_dir=BASE_DIR, config=None):
    config = config or load_config(base_dir)
    source = config.get("market", {}).get("source", "akshare")
    codes = [str(code) for code in codes]
    errors = []

    if source == "sample":
        sample = _load_sample_prices(base_dir, config)
        return {
            **sample,
            "data_health": _health(codes, sample["prices"], cache_hit=False),
        }

    if source == "tushare":
        tushare = get_latest_prices(codes, config)
        if tushare["prices"]:
            save_price_cache(base_dir, tushare["prices"], tushare["source"])
            return {
                **tushare,
                "data_health": _health(codes, tushare["prices"], cache_hit=False),
            }
        errors.extend(tushare["errors"])

    if source in {"akshare", "tushare"}:
        live = _fetch_akshare_prices(codes)
        if set(live["prices"]) != set(codes):
            curl_live = _fetch_eastmoney_curl_prices(codes, config=config)
            live = {
                "as_of": curl_live["as_of"] if curl_live["prices"] else live["as_of"],
                "source": curl_live["source"] if curl_live["prices"] else live["source"],
                "prices": {**live["prices"], **curl_live["prices"]},
                "errors": live["errors"] + curl_live["errors"],
            }
        if live["prices"]:
            save_price_cache(base_dir, live["prices"], live["source"])
            return {
                **live,
                "data_health": _health(codes, live["prices"], cache_hit=False),
            }
        errors.extend(live["errors"])

    market_config = config.get("market", {})
    cache = (
        load_price_cache(
            base_dir,
            max_age_hours=market_config.get("cache_max_age_hours", 72),
        )
        if market_config.get("cache_enabled", True)
        else {}
    )
    cached_prices = {
        code: float(price)
        for code, price in cache.get("prices", {}).items()
        if code in codes
    }
    if cached_prices:
        return {
            "as_of": cache.get("saved_at", datetime.now().isoformat(timespec="seconds")),
            "source": f"cache:{cache.get('source', 'unknown')}",
            "prices": cached_prices,
            "errors": errors + ["live market source unavailable; cache fallback used"],
            "data_health": _health(codes, cached_prices, cache_hit=True),
        }

    return {
        "as_of": datetime.now().isoformat(timespec="seconds"),
        "source": source,
        "prices": {},
        "errors": errors + ["no live or fresh local cache prices available"],
        "data_health": _health(codes, {}, cache_hit=False),
    }


def _load_sample_prices(base_dir, config):
    market_config = config.get("market", {})
    sample_file = market_config.get("sample_file", "examples/sample_prices.yaml")
    path = Path(base_dir) / sample_file
    try:
        payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        prices = {
            str(code).zfill(6): float(price)
            for code, price in (payload.get("prices") or {}).items()
            if float(price) > 0
        }
        return {
            "as_of": str(payload.get("as_of", "sample")),
            "source": "sample_file",
            "prices": prices,
            "errors": [],
        }
    except (OSError, TypeError, ValueError, yaml.YAMLError) as exc:
        return {
            "as_of": "",
            "source": "sample_file",
            "prices": {},
            "errors": [f"sample prices failed: {type(exc).__name__}: {exc}"],
        }


def _fetch_akshare_prices(codes):
    try:
        import akshare as ak

        spot = ak.stock_zh_a_spot_em()
        prices = {}
        code_series = spot["代码"].astype(str)
        for code in codes:
            row = spot[code_series == code]
            if row.empty:
                continue
            price = float(row.iloc[0]["最新价"])
            if price > 0:
                prices[code] = price
        return {
            "as_of": datetime.now().isoformat(timespec="seconds"),
            "source": "akshare.stock_zh_a_spot_em",
            "prices": prices,
            "errors": [],
        }
    except Exception as exc:
        return {
            "as_of": datetime.now().isoformat(timespec="seconds"),
            "source": "akshare.stock_zh_a_spot_em",
            "prices": {},
            "errors": [f"akshare failed: {type(exc).__name__}: {exc}"],
        }


def _fetch_eastmoney_curl_prices(codes, config=None):
    config = config or {}
    secids = ",".join(_eastmoney_secid(code) for code in codes)
    params = {
        "fltt": "2",
        "invt": "2",
        "fields": "f12,f14,f2",
        "secids": secids,
    }
    url = "https://push2.eastmoney.com/api/qt/ulist.np/get?" + urllib.parse.urlencode(params, safe=",")
    errors = []

    for route_name, route_args in _curl_routes(config):
        cmd = ["curl", "-fsS", "--max-time", "12", "--retry", "2", "--retry-delay", "1", *route_args, url]
        try:
            raw = subprocess.check_output(cmd, text=True, stderr=subprocess.PIPE)
            payload = json.loads(raw)
            prices = {}
            for item in (payload.get("data") or {}).get("diff") or []:
                code = str(item.get("f12", "")).zfill(6)
                price = item.get("f2")
                if code in codes and price not in (None, "-", ""):
                    prices[code] = float(price)
            if prices:
                return {
                    "as_of": datetime.now().isoformat(timespec="seconds"),
                    "source": f"eastmoney.curl.{route_name}",
                    "prices": prices,
                    "errors": errors,
                }
            errors.append(f"eastmoney curl {route_name} returned no prices")
        except Exception as exc:
            errors.append(f"eastmoney curl {route_name} failed: {type(exc).__name__}: {exc}")

    return {
        "as_of": datetime.now().isoformat(timespec="seconds"),
        "source": "eastmoney.curl",
        "prices": {},
        "errors": errors,
    }


def _curl_routes(config):
    proxy_config = (config.get("market") or {}).get("proxy") or {}
    routes = [("default", [])]

    seen = set()
    env_names = [
        proxy_config.get("http_url_env", "AKSHARE_HTTP_PROXY"),
        proxy_config.get("https_url_env", "AKSHARE_HTTPS_PROXY"),
    ]
    for env_name in env_names:
        value = os.environ.get(str(env_name or "").strip())
        if value and value not in seen:
            seen.add(value)
            routes.append((f"proxy_env_{env_name}", ["-x", value]))

    for proxy in proxy_config.get("candidates", []) or []:
        if proxy and proxy not in seen:
            seen.add(proxy)
            routes.append(("proxy_config", ["-x", str(proxy)]))

    if proxy_config.get("try_noproxy", True):
        routes.append(("noproxy", ["--noproxy", "*"]))

    return routes


def _eastmoney_secid(code):
    code = str(code).zfill(6)
    market = "1" if code.startswith("6") else "0"
    return f"{market}.{code}"


def _health(codes, prices, cache_hit):
    missing = sorted(set(codes) - set(prices))
    if not missing:
        status = "OK"
    elif prices:
        status = "PARTIAL"
    else:
        status = "BLOCKED"
    return {
        "status": status,
        "expected_symbols": len(codes),
        "loaded_symbols": len(prices),
        "missing_symbols": missing,
        "cache_hit": cache_hit,
    }
