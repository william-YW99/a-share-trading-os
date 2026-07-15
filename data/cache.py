import json
from datetime import datetime
from pathlib import Path


def load_json(path, default=None):
    path = Path(path)
    if not path.exists():
        return {} if default is None else default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {} if default is None else default


def save_json(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def save_price_cache(base_dir, prices, source):
    return save_json(
        Path(base_dir) / "cache" / "market_prices.json",
        {
            "saved_at": datetime.now().isoformat(timespec="seconds"),
            "source": source,
            "prices": prices,
        },
    )


def load_price_cache(base_dir, *, max_age_hours=None, now=None):
    payload = load_json(Path(base_dir) / "cache" / "market_prices.json", default={})
    if not payload or not isinstance(payload.get("prices"), dict):
        return {}
    if max_age_hours is None:
        return payload

    try:
        saved_at = datetime.fromisoformat(str(payload["saved_at"]))
        current = now or datetime.now(tz=saved_at.tzinfo)
        age_seconds = (current - saved_at).total_seconds()
    except (KeyError, TypeError, ValueError):
        return {}

    if age_seconds < 0 or age_seconds > float(max_age_hours) * 3600:
        return {}
    return payload
