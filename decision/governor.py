def decide(workspace, quant, price, portfolio=None, risks=None, market=None):
    if price is None:
        return {
            "action": "HOLD",
            "score": 0,
            "reason": "missing_price",
        }

    risk_events = set(risks or [])
    market = market or {}

    if workspace.get("risk", {}).get("level") == "HIGH" or risk_events.intersection({"CRITICAL", "STOP_ZONE"}):
        return {
            "action": "EXIT",
            "score": -4,
            "reason": "critical_risk" if "CRITICAL" in risk_events else "workspace_high_risk",
        }

    if risk_events.intersection({"OVER_POSITION", "OVER_WEIGHT"}):
        return {
            "action": "REDUCE",
            "score": -2,
            "reason": "position_over_limit",
        }

    if market.get("risk_state") == "high":
        return {
            "action": "EXIT",
            "score": -3,
            "reason": "macro_risk",
        }

    score = 0
    if workspace.get("research", {}).get("trend") == "UP":
        score += 2
    if workspace.get("strategy", {}).get("signal", 0) >= 3:
        score += 2
    if quant.get("alpha", 0) > 0.6:
        score += 1
    if quant.get("flow") == "strong":
        score += 1

    portfolio = portfolio or {}
    exposure = portfolio.get("exposure", 0.0)
    max_total_position = portfolio.get("max_total_position", 0.4)
    over_exposure = exposure > max_total_position
    if over_exposure:
        score -= 2

    if over_exposure and score > 0:
        action = "HOLD"
        reason = "portfolio_exposure_over_limit"
    elif score >= 4:
        action = "BUY"
        reason = "workspace_quant_positive"
    elif score <= -2:
        action = "REDUCE"
        reason = "score_negative"
    else:
        action = "HOLD"
        reason = "score_neutral"

    if risk_events and action == "BUY":
        action = "HOLD"
        reason = f"risk_blocked_buy:{','.join(sorted(risk_events))}"

    return {
        "action": action,
        "score": score,
        "reason": reason,
    }
