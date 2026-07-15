# A-Share Trading OS Sample

一个可离线运行的 A 股投研与持仓风控样本，运行链路为：

```text
Data -> Intelligence -> Decision -> Simulated Execution -> Observability
```

默认使用固定示例行情和示例持仓，首次运行不访问网络、不需要账号或 Token，也不会发出任何券商委托。

## 快速开始

要求 Python 3.10+。

```bash
git clone https://github.com/william-YW99/a-share-trading-os.git
cd a-share-trading-os
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python run.py
python health_check.py
```

运行后会生成本地、已忽略的文件：

```text
journal/state.json
journal/log.json
output/daily_report.md
output/daily_report.html
```

运行测试：

```bash
python -m unittest discover -s tests -v
```

可选 dashboard：

```bash
streamlit run dashboard/app.py
```

## 使用真实数据前

先复制本地配置；这两个文件已被 Git 忽略：

```bash
cp examples/config.live.example.yaml config.local.yaml
cp examples/positions.example.yaml positions.local.yaml
export TUSHARE_TOKEN='your-token'
```

真实数据源失败时，系统只允许使用仍在有效期内的本地缓存；没有可用价格会标为 `BLOCKED`，不会用伪造价格继续生成结论。

## 边界

- 这是参考实现，不是自动交易系统、收益承诺或投资建议。
- 默认 `execution.mode` 为 `simulated`，`broker_enabled` 为 `false`。
- 风控优先于信号：缺失价格、止损区、超单票仓位和组合超仓会覆盖正向信号。
- 本仓库不包含真实持仓、账户资金、Token、私有行情代理、缓存、日志、Telegram/Codex 远程入口或券商连接。
- 示例行情和示例持仓只用于验证程序链路，不能用于回测结论或交易决策。

## 目录

```text
data/          行情读取、缓存与数据完整性判断
intelligence/  本地规则化研究与量化信号示例
decision/      风控优先的唯一裁决层
execution/     模拟执行，不发送券商委托
pipeline/      每日编排与可选 scheduler
journal/       状态和运行记录写入
report/        Markdown / HTML 日报生成
dashboard/     可选 Streamlit 控制台
examples/      离线演示与本地配置模板
tests/         数据边界和决策契约测试
```

仓库保留 Dockerfile 与 scheduler 模块供二次开发，但没有默认启用常驻调度。生产化之前请自行补齐交易日历、数据授权、监控、告警、备份和人工复核流程。

## License

[MIT](LICENSE)
