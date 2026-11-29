# B0 步骤契约读回修复

B0 在 PROMOTION 后拒绝发布。封存 SQLite 中八个步骤均按 TaskStep 序列化器省略空 metadata，严格读取器要求所有模型字段出现。限定修复为 TaskStep 缺少 metadata 时接受其规范编码。保留精确再编码、其他缺字段、未知字段、显式空值和类型检查。实施前核对输入摘要；用原数据库只读连接在原发布时间核验 active 与完整 publication，同时验证拒绝负控及现有仓储测试。限本轮离线开发验证，正式运行另按原研究协议。

输入 SHA256 见同目录 plan.json。
