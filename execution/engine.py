def execute(decision, position, price, config):
    action = decision["action"]
    execution_config = config.get("execution", {})
    mode = execution_config.get("mode", "simulated")
    lot_size = int(execution_config.get("lot_size", 100))
    default_order_size = float(execution_config.get("default_order_size", 0.05))
    account_config = config.get("account", {})
    capital = float(account_config.get("capital", 0))
    cash = float(account_config.get("cash", capital))
    note = "Simulated execution only; no broker order was sent."

    if action == "HOLD" or price is None:
        shares = 0
        status = "IGNORED"
    elif action == "BUY":
        target_value = min(capital * default_order_size, cash)
        shares = int(target_value / float(price) / lot_size) * lot_size
        if shares <= 0:
            status = "REJECTED"
            note = "INSUFFICIENT_CASH_OR_LOT_SIZE; no broker order was sent."
        else:
            status = "SIMULATED"
    elif action == "REDUCE":
        current_shares = int(position.get("shares", 0))
        shares = int((current_shares * 0.5) / lot_size) * lot_size
        if shares <= 0 and current_shares > 0:
            shares = min(lot_size, current_shares)
        status = "SIMULATED"
    elif action in {"EXIT", "SELL"}:
        shares = int(position.get("shares", 0))
        status = "SIMULATED"
    else:
        shares = 0
        status = "IGNORED"

    return {
        "status": status,
        "mode": mode,
        "broker_enabled": bool(execution_config.get("broker_enabled", False)),
        "action": action,
        "symbol": position["code"],
        "shares": shares,
        "price": price,
        "note": note,
    }
