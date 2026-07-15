from datetime import datetime, timedelta
import os
import time


def get_fundamentals(code):
    return {
        "code": code,
        "enabled": False,
        "source": "tushare_placeholder",
        "note": "Fundamental adapter is reserved; market prices can use TuShare daily.",
    }


def get_latest_prices(codes, config):
    tushare_config = ((config.get("market") or {}).get("tushare") or {})
    token_env = tushare_config.get("token_env", "TUSHARE_TOKEN")
    token = os.environ.get(token_env)
    if not token:
        return {
            "as_of": "",
            "source": "tushare.daily",
            "prices": {},
            "errors": [f"missing token env: {token_env}"],
        }

    try:
        import tushare as ts
        from tushare.pro import client as _ts_client

        http_url = tushare_config.get("http_url")
        if http_url:
            _ts_client.DataApi._DataApi__http_url = http_url

        pro = ts.pro_api(token)
        today = datetime.now().strftime("%Y%m%d")
        start = (datetime.now() - timedelta(days=int(tushare_config.get("lookback_days", 14)))).strftime("%Y%m%d")
        rate_limit_sec = float(tushare_config.get("rate_limit_sec", 0.6))
        cal = pro.trade_cal(exchange="", start_date=start, end_date=today, is_open="1")
        trade_dates = sorted([str(value) for value in cal.get("cal_date", [])], reverse=True)
        errors = []

        for trade_date in trade_dates:
            df = pro.daily(trade_date=trade_date)
            time.sleep(rate_limit_sec)
            if df is None or df.empty:
                errors.append(f"tushare daily empty for {trade_date}")
                continue
            prices = {}
            ts_codes = {_ts_code(code): code for code in codes}
            rows = df[df["ts_code"].isin(ts_codes)]
            for _, row in rows.iterrows():
                code = ts_codes[str(row["ts_code"])]
                prices[code] = float(row["close"])
            if prices:
                return {
                    "as_of": trade_date,
                    "source": f"tushare.daily:{http_url or 'default'}",
                    "prices": prices,
                    "errors": errors,
                }
            errors.append(f"tushare daily missing target symbols for {trade_date}")

        return {
            "as_of": "",
            "source": f"tushare.daily:{http_url or 'default'}",
            "prices": {},
            "errors": errors + ["no TuShare daily prices found for target symbols"],
        }
    except Exception as exc:
        return {
            "as_of": "",
            "source": "tushare.daily",
            "prices": {},
            "errors": [f"tushare failed: {type(exc).__name__}: {exc}"],
        }


def _ts_code(code):
    code = str(code).zfill(6)
    suffix = "SH" if code.startswith("6") else "SZ"
    return f"{code}.{suffix}"
