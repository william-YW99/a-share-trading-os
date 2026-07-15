def risk_check(position, price, capital):
    risk = []
    if price is None:
        risk.append("MISSING_PRICE")
        return risk
    value = float(price) * int(position.get("shares", 0))
    if capital and value / capital > 0.25:
        risk.append("OVER_POSITION")
    if price < float(position["cost"]) * 0.9:
        risk.append("STOP_ZONE")
    return risk
