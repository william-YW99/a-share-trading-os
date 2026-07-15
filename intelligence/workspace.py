def get_workspace(position, price):
    pnl = _pnl(position, price)
    if pnl > 0.08:
        trend = "UP"
    elif pnl < -0.05:
        trend = "DOWN"
    else:
        trend = "NEUTRAL"

    risk_level = "LOW"
    warnings = []
    if price is None:
        risk_level = "HIGH"
        warnings.append("missing_price")
    elif price < position["cost"] * 0.9:
        risk_level = "HIGH"
        warnings.append("below_stop_zone")

    signal = 0
    if pnl > 0.2:
        signal = 4
    elif pnl > 0.08:
        signal = 3
    elif pnl > 0:
        signal = 1
    elif pnl < -0.1:
        signal = -3

    return {
        "research": {"trend": trend, "summary": f"{position['name']} trend={trend}"},
        "strategy": {"signal": signal, "confidence": 0.65 if trend != "NEUTRAL" else 0.5},
        "risk": {"level": risk_level, "warnings": warnings},
        "review": {"note": "sample rules; review before any real-world use"},
        "execution": {"permission": "SIMULATED_ONLY"},
    }


def _pnl(position, price):
    if price is None or not position.get("cost"):
        return 0.0
    return (float(price) - float(position["cost"])) / float(position["cost"])
