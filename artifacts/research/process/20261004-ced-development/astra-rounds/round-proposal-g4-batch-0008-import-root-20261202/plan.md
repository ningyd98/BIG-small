# G4 0008 批次隔离入口导入修复计划

GPT-6.2 Astra · 2026-12-02。输入 SHA256 见 [plan.json](plan.json)。

## 原始失败与影响

真实 .venv/bin/python -I -B 启动于 run_permitted_batch.py 第12行导入 batch_gate 即退出。两入口均仅显式插入自身目录，先导入 batch_gate、后导入 batch_permit；旧目录仅由后者的顶层副作用插入。读入口具有同样依赖。原三个案例只读复算与回归未覆盖这一全新隔离进程入口。账本仍精确等于原七条，0008无分配。

## 限定修复

仅修改本批两个入口 run_permitted_batch.py、read_permitted_trial.py 的导入引导。由各自 __file__ 解析自身目录和明确的 sibling round-proposal-g4-canonical-offline-batch-20261202，先以确定顺序设置两个受信绝对模块目录，再执行依赖导入。检查固定 batch_gate/run_batch 来源于旧轮、batch_permit 来源于本轮、run_resume 来源于其固定目录；防止同名遮蔽或路径别名。不得依赖导入重排、PYTHONPATH、测试预加载或待验输出目录；上轮 plan/H5、batch_permit 及 RELEASES、外置路径和摘要、执行与冷读业务规则均保留原字节。保留失败版本的脚本原件及原 launcher 三件独立历史证据。

## 两个真实解释器控制

在临时私有目录、清除 PYTHONPATH、与正式启动相同的 .venv/bin/python -I -B 下，分别开一个全新冷进程。每个以 runpy.run_path(绝对入口,run_name="isolated_import_probe") 加载单一入口，严禁执行 __main__ 或调用 run/verify/execute；不得在探针中提前插路径或导入项目帮助模块。独立记录 sys.executable、flags、argv、各实际模块 __file__ 及 SHA，逐项比对已审核的显式源码路径；两个退出0。用临时 cwd 的同名假模块检查无法遮蔽真实模块，及错误 permit digest 仍拒绝。运行旧定向与隔离回归和既有三例只读重算，核查7项账本SHA、试次目录集合及已有原始哈希前后一致，canonical 配额消耗0。ruff格式检查后再次执行两次冷启动控制，以最终源码作为证据。

## 恢复条件与边界

新控制及其日志在单独的新私有诊断目录。原 launcher.stdout/stderr/exit 不得覆写；仅当上述门和原八行计划每个启动门全部通过时，后续由既有轮次授权在原批准私有根以新名字 launcher-importfix-01.stdout/.stderr/.exit 启动原CLI，许可和序号边界不变。任何新异常保留新证据，停下另订Astra计划。此计划制定中无代码修复、无模拟、无云请求、无allocation。
