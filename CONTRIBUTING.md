# Contributing

欢迎修复 bug、补充测试或完善文档。提交前请保持以下边界：

1. 不加入真实账户、持仓、Token、Cookie、私有行情端点或运行日志。
2. 不接入自动下单或券商交易接口。
3. 涉及数据源、风控或决策逻辑时，补充相应测试，并明确数据时效、失效条件与局限。
4. 运行 `python -m unittest discover -s tests -v`。

请用小而聚焦的 Pull Request，说明问题、改动和验证方式。
