def get_quant_signal(position, price, fundamentals=None):
    pnl = 0.0
    if price is not None and position.get("cost"):
        pnl = (float(price) - float(position["cost"])) / float(position["cost"])

    alpha = 0.5
    if pnl > 0.15:
        alpha = 0.7
    elif pnl > 0.05:
        alpha = 0.62
    elif pnl < -0.1:
        alpha = 0.35

    flow = "strong" if pnl > 0.08 else "normal"
    return {
        "alpha": alpha,
        "flow": flow,
        "pnl": pnl,
        "fundamentals": fundamentals or {},
    }
