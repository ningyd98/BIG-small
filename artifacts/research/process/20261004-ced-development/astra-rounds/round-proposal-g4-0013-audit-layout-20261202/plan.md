# 0013 双入口审计器冗余括号修复

GPT-6.2 Astra · 2026-12-02。Ruff失败原文与冻结输入见 [plan.json](plan.json)。

## 原始证据

普通Ruff在audit_release.py的36、39行分别报UP034，两处都是json.loads实参的冗余外层括号。plan.json嵌入同一原始字节上的Ruff输出、退出码及散列，已有11项准入绿色回执和347收集/精确120选择清单单独固定。

## 限定编辑

只去掉 historical 和 earlier 两个json.loads调用中各一层实参括号，保留路径表达式分组、read_bytes()、索引键、字典合并顺序、所有断言及外部摘要。保存预镜像，以 ast.dump(include_attributes=False) 验证前后相同，diff仅两处。旧/新许可、注册表与环境不变。

## 验证

普通 .venv/bin/ruff check 审计文件和当轮所有Python文件均须退出0。使用原审核的独立非main加载与假同名模块工作目录，在两个新 .venv/bin/python -I -B 进程中分别执行 audit_release.py run_permitted_batch 与 audit_release.py read_permitted_trial，保留各自排他新日志、JSON、退出码。核四/三模块及所有四个许可、拒绝缺项/错源/错摘要等原负控。不要把已有green或collect当作双入口成功。禁止改/覆写注册表26a2d6f7734fa4d1fc0838eb57d4d45e7f858c87499b2c784e6bdf02bbcedf3a、旧回执或账本；本轮不运行原生/云或产生分配。
