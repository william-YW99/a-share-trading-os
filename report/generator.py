from html import escape


def generate_report(payload):
    md = generate_markdown(payload)
    html = generate_html(payload, md)
    return {
        "md": md,
        "html": html,
        "summary": generate_summary(payload),
    }


def generate_markdown(payload):
    meta = payload["meta"]
    lines = [
        "# 交易操作系统持仓日报",
        "",
        f"- 任务类型：{_job_type_label(meta.get('job_type'))}",
        f"- 开始时间：{meta.get('started_at')}",
        f"- 完成时间：{meta.get('finished_at')}",
        f"- 行情日期：{meta.get('data_as_of')}",
        f"- 数据源：{_source_label(meta.get('data_source'))}",
        f"- 数据完整度：{_health_label(meta.get('data_health', {}).get('status'))} ({meta.get('data_health', {}).get('loaded_symbols')}/{meta.get('data_health', {}).get('expected_symbols')})",
        f"- 执行模式：{_mode_label(meta.get('mode'))}",
        f"- 股票市值：{_fmt(meta.get('total_value'))}",
        f"- 现金：{_fmt(meta.get('cash'))}",
        f"- 总资产口径：{_fmt(meta.get('capital'))}",
        f"- 股票仓位：{_fmt_pct(meta.get('exposure'))}",
        "",
        "边界：本系统只做模拟执行和风控提示，没有发送任何券商委托。",
        "",
    ]
    if meta.get("errors"):
        lines.extend(["## 数据告警", ""])
        lines.extend(f"- {_warning_label(error)}" for error in meta["errors"])
        lines.append("")

    lines.extend(["## 持仓决策", ""])
    for row in payload.get("results", []):
        position = row["position"]
        decision = row["decision"]
        execution = row["execution"]
        workspace = row["workspace"]
        quant = row["quant"]
        metrics = _position_metrics(row)
        action_label = _display_action(row)
        reason_label = _display_reason(row)
        lines.extend(
            [
                f"### {position['name']} ({position['code']})",
                "",
                f"- 持仓数量：{metrics['shares']}",
                f"- 成本价：{_fmt(metrics['cost'])}",
                f"- 最新价：{_fmt(row.get('price'))}",
                f"- 持仓市值：{_fmt(metrics['market_value'])}",
                f"- 浮盈亏：{_fmt(metrics['pnl'])}",
                f"- 盈亏比例：{_fmt_pct(metrics['pnl_pct'])}",
                f"- 智能体趋势判断：{_trend_label(workspace['research']['trend'])}",
                f"- 智能体风险判断：{_risk_label(workspace['risk']['level'])}",
                f"- 量化强度：{_fmt(quant.get('alpha'))}",
                f"- 最终动作：{action_label}",
                f"- 评分：{decision['score']}",
                f"- 原因：{reason_label}",
                f"- 模拟执行：{_execution_label(execution['status'])} / 股数={execution['shares']}",
                "",
            ]
        )
    return "\n".join(lines)


def generate_html(payload, md_text):
    meta = payload["meta"]
    rows = []
    for row in payload.get("results", []):
        metrics = _position_metrics(row)
        rows.append(
            "<tr>"
            f"<td>{escape(row['position']['code'])}</td>"
            f"<td>{escape(row['position']['name'])}</td>"
            f"<td>{metrics['shares']}</td>"
            f"<td>{_fmt(metrics['cost'])}</td>"
            f"<td>{_fmt(row.get('price'))}</td>"
            f"<td>{_fmt(metrics['market_value'])}</td>"
            f"<td class=\"{_pnl_class(metrics['pnl'])}\">{_fmt(metrics['pnl'])}</td>"
            f"<td class=\"{_pnl_class(metrics['pnl'])}\">{_fmt_pct(metrics['pnl_pct'])}</td>"
            f"<td>{escape(_trend_label(row['workspace']['research']['trend']))}</td>"
            f"<td>{_fmt(row['quant'].get('alpha'))}</td>"
            f"<td>{escape(_display_action(row))}</td>"
            f"<td>{escape(_display_reason(row))}</td>"
            f"<td>{escape(_execution_label(row['execution']['status']))}</td>"
            f"<td>{row['execution']['shares']}</td>"
            "</tr>"
        )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>交易操作系统持仓日报</title>
  <style>
    body {{ font-family: Arial, "PingFang SC", sans-serif; margin: 32px; background: #f7f9fc; color: #172033; }}
    .panel {{ background: white; border: 1px solid #dfe5ef; border-radius: 8px; padding: 16px; margin-bottom: 16px; }}
    table {{ width: 100%; border-collapse: collapse; background: white; }}
    th, td {{ border-bottom: 1px solid #e3e8f0; padding: 10px; text-align: left; }}
    th {{ color: #5d6b82; font-size: 13px; }}
    .gain {{ color: #d92d20; font-weight: 700; }}
    .loss {{ color: #039855; font-weight: 700; }}
    .flat {{ color: #667085; }}
    pre {{ white-space: pre-wrap; background: #111827; color: #f4f7fb; padding: 16px; border-radius: 8px; }}
  </style>
</head>
<body>
  <h1>交易操作系统持仓日报</h1>
  <section class="panel">
    <b>数据完整度：</b> {escape(_health_label(meta.get('data_health', {}).get('status')))}
    &nbsp; <b>行情日期：</b> {escape(str(meta.get('data_as_of', 'unknown')))}
    &nbsp; <b>数据源：</b> {escape(_source_label(meta.get('data_source')))}
    &nbsp; <b>模式：</b> {escape(_mode_label(meta.get('mode')))}
    &nbsp; <b>仓位：</b> {_fmt_pct(meta.get('exposure'))}
    &nbsp; <b>现金：</b> {_fmt(meta.get('cash'))}
  </section>
  <section class="panel">
    <table>
      <thead><tr><th>代码</th><th>名称</th><th>数量</th><th>成本</th><th>现价</th><th>市值</th><th>浮盈亏</th><th>盈亏%</th><th>趋势</th><th>量化强度</th><th>动作</th><th>原因</th><th>模拟状态</th><th>模拟股数</th></tr></thead>
      <tbody>{''.join(rows)}</tbody>
    </table>
  </section>
  <pre>{escape(md_text)}</pre>
</body>
</html>
"""


def generate_summary(payload):
    actions = {}
    for row in payload.get("results", []):
        action = _action_label(row["decision"]["action"])
        actions[action] = actions.get(action, 0) + 1
    action_text = ", ".join(f"{key}:{value}" for key, value in sorted(actions.items()))
    return (
        f"交易操作系统 | 数据={_health_label(payload['meta']['data_health']['status'])} | "
        f"仓位={_fmt_pct(payload['meta'].get('exposure'))} | 动作={action_text}"
    )


def _position_metrics(row):
    position = row["position"]
    price = row.get("price")
    shares = int(position.get("shares", 0))
    cost = float(position.get("cost", 0) or 0)
    price_value = float(price) if price is not None else 0.0
    market_value = price_value * shares
    pnl = (price_value - cost) * shares if price is not None else 0.0
    pnl_pct = ((price_value - cost) / cost) if cost and price is not None else None
    return {
        "shares": shares,
        "cost": cost,
        "market_value": market_value,
        "pnl": pnl,
        "pnl_pct": pnl_pct,
    }


def _pnl_class(value):
    if value is None:
        return "flat"
    if float(value) > 0:
        return "gain"
    if float(value) < 0:
        return "loss"
    return "flat"


def _job_type_label(value):
    labels = {
        "daily": "日常日报",
        "market_open": "开盘检查",
        "after_close": "收盘复盘",
        "manual": "手动运行",
    }
    return labels.get(str(value), str(value or "-"))


def _health_label(value):
    labels = {
        "OK": "正常",
        "PARTIAL": "部分缺失",
        "BLOCKED": "不可用",
        "UNKNOWN": "未知",
    }
    return labels.get(str(value), str(value or "未知"))


def _mode_label(value):
    labels = {
        "simulated": "模拟执行",
        "paper": "模拟执行",
        "live": "实盘模式",
    }
    return labels.get(str(value), str(value or "-"))


def _source_label(value):
    value = str(value or "")
    if value.startswith("tushare.daily:"):
        source = value.split(":", 1)[1]
        if source and source != "default":
            return f"TuShare日线（代理：{source}）"
        return "TuShare日线"
    if value.startswith("akshare."):
        return "AKShare实时行情"
    if value.startswith("eastmoney.curl"):
        return "东方财富公开行情"
    if value.startswith("cache:"):
        return "本地行情缓存"
    return value or "-"


def _warning_label(value):
    text = str(value or "")
    if text.startswith("tushare daily empty for "):
        trade_date = text.rsplit(" ", 1)[-1]
        return f"TuShare在 {trade_date} 暂未返回日线数据，已使用最近一个完整交易日行情。"
    if text.startswith("tushare daily missing target symbols for "):
        trade_date = text.rsplit(" ", 1)[-1]
        return f"TuShare在 {trade_date} 未返回全部目标持仓，已继续向前查找可用交易日。"
    if "live market source unavailable" in text and "cache fallback used" in text:
        return "实时行情源不可用，已使用本地缓存。"
    return text


def _trend_label(value):
    labels = {
        "UP": "向上",
        "DOWN": "向下",
        "NEUTRAL": "震荡",
    }
    return labels.get(str(value), str(value or "-"))


def _risk_label(value):
    labels = {
        "LOW": "低风险",
        "MEDIUM": "中等风险",
        "HIGH": "高风险",
    }
    return labels.get(str(value), str(value or "-"))


def _action_label(value):
    labels = {
        "BUY": "买入",
        "HOLD": "持有",
        "REDUCE": "降低仓位",
        "EXIT": "清仓",
        "SELL": "卖出",
    }
    return labels.get(str(value), str(value or "-"))


def _display_action(row):
    action = row.get("decision", {}).get("action")
    execution = row.get("execution", {})
    if action == "BUY" and execution.get("status") == "REJECTED":
        return "买入信号（未执行）"
    return _action_label(action)


def _reason_label(value):
    text = str(value or "")
    labels = {
        "missing_price": "缺少行情价格，暂不动作。",
        "workspace_high_risk": "智能体风控判断为高风险。",
        "portfolio_exposure_over_limit": "组合仓位已经超过上限，不再新增买入。",
        "workspace_quant_positive": "智能体与量化信号同时偏强。",
        "score_negative": "综合评分偏弱，需要降低风险暴露。",
        "score_neutral": "综合评分中性，继续观察。",
    }
    if text.startswith("risk_blocked_buy:"):
        return "触发风险规则，拦截买入。"
    return labels.get(text, text or "-")


def _display_reason(row):
    decision = row.get("decision", {})
    execution = row.get("execution", {})
    reason = _reason_label(decision.get("reason"))
    note = str(execution.get("note") or "")
    if decision.get("action") == "BUY" and execution.get("status") == "REJECTED":
        if "INSUFFICIENT_CASH_OR_LOT_SIZE" in note:
            return f"{reason} 但当前现金不足或不满足一手交易，未模拟买入。"
        return f"{reason} 但执行层拒绝，未模拟买入。"
    return reason


def _execution_label(value):
    labels = {
        "SIMULATED": "已模拟",
        "IGNORED": "无需执行",
        "REJECTED": "已拒绝",
        "FAILED": "执行失败",
    }
    return labels.get(str(value), str(value or "-"))


def _fmt(value):
    if value is None:
        return "-"
    return f"{float(value):.2f}"


def _fmt_pct(value):
    if value is None:
        return "-"
    return f"{float(value) * 100:.2f}%"
