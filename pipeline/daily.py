from datetime import datetime
from pathlib import Path

from core.execution import execute
from core.governor import decide
from core.risk import risk_check
from data.market import get_prices, load_config, load_positions
from data.tushare import get_fundamentals
from intelligence.quant import get_quant_signal
from intelligence.workspace import get_workspace
from observability.journal import write_outputs
from observability.report import generate_report


BASE_DIR = Path(__file__).resolve().parents[1]


def run_daily(base_dir=BASE_DIR, job_type="daily"):
    started_at = datetime.now().isoformat(timespec="seconds")
    config = load_config(base_dir)
    positions = load_positions(base_dir)
    price_result = get_prices([position["code"] for position in positions], base_dir=base_dir, config=config)
    account_config = config.get("account", {})
    capital = float(account_config.get("capital", 0))
    cash = float(account_config.get("cash", 0))
    total_value = sum(
        float(price_result["prices"].get(position["code"], 0.0)) * int(position.get("shares", 0))
        for position in positions
    )
    portfolio = {
        "total_value": total_value,
        "exposure": total_value / capital if capital else 0.0,
        "max_total_position": float(config.get("account", {}).get("max_total_position", 0.4)),
    }

    results = []
    for position in positions:
        code = position["code"]
        price = price_result["prices"].get(code)

        fundamentals = get_fundamentals(code)
        workspace = get_workspace(position, price)
        quant = get_quant_signal(position, price, fundamentals)
        risks = risk_check(position, price, capital)
        decision = decide(workspace, quant, price, portfolio, risks=risks)
        execution = execute(decision, position, price, config)
        results.append(
            {
                "position": position,
                "price": price,
                "workspace": workspace,
                "quant": quant,
                "risk": risks,
                "decision": decision,
                "execution": execution,
            }
        )

    finished_at = datetime.now().isoformat(timespec="seconds")
    payload = {
        "meta": {
            "version": "production_live_os_v1",
            "job_type": job_type,
            "started_at": started_at,
            "finished_at": finished_at,
            "layers": ["data", "intelligence", "decision", "execution", "observability"],
            "data_as_of": price_result["as_of"],
            "data_source": price_result["source"],
            "data_health": price_result["data_health"],
            "errors": price_result["errors"],
            "capital": capital,
            "cash": cash,
            "total_value": total_value,
            "exposure": total_value / capital if capital else 0.0,
            "mode": config.get("execution", {}).get("mode", "simulated"),
        },
        "results": results,
    }
    report = generate_report(payload)
    paths = write_outputs(base_dir, payload, report=report)
    return {
        "payload": payload,
        "report": report,
        "paths": paths,
    }
