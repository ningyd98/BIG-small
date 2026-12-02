# 抓持前缀冷读器的隔离导入

作者 GPT-6.2 Astra。

1. 原始 pytest 退出 2。test_prefix_gate 导入 read_prefix 时，在其第 15 行 import read_pair 触发 ModuleNotFoundError；预期的 verify_committed 缺失断言尚未运行。read_prefix 的顶层仅登记 HERE；配对冷读器位于兄弟目录，而提供该目录的 run_prefix 尚未被导入。保留本次采集失败原件。

2. 实施前重算输入，仅改 read_prefix.py 顶层引导。由 Path(__file__).resolve().parent 定位 HERE，由 HERE 显式构造固定兄弟 PAIR，导入本地模块前一次性登记 HERE、PAIR。read_pair 直接导入 src 中的项目包，因此在同一引导中可按既有 run_prefix 的根发现规则加入 ROOT/src、ROOT；禁止基于 cwd、PYTHONPATH、预载 run_prefix 或重新排列 Ruff 输出依赖副作用。只允许冻结路径的模块来源；测试侧以模块 __file__.resolve() 与期望路径精确比较。前轮获准的路径/committed 实施可独立推进，实施时核对相同文件的并行差异，不覆盖彼此。

3. 使用宿主绝对 .venv/bin/python -I -B，从 /tmp 的新进程，用 importlib.util.spec_from_file_location 加载绝对 read_prefix.py，执行前不导入 read_pair/run_prefix，不手工插入任何工程路径，不执行 __main__。核对 sys.flags.isolated 和 dont_write_bytecode；assert Path(sys.modules["read_pair"].__file__).resolve()==PAIR/"read_pair.py"；assert Path(sys.modules["run_prefix"].__file__).resolve()==HERE/"run_prefix.py"。保存实际 argv、退出码和两份解析路径。Ruff 检查同一引导；再运行触发失败的 pytest 采集，若前轮预期未实现 helper 的 RED 出现，分别记账，原始 import 失败必须消失。

4. 通过仅代表隔离冷读器可导入且两个来源正确。本轮禁止运行物理仿真、读取付费配置、认领请求槽或调用模型。96 项回归与实际运行分别沿用前轮计划；出现新的无关失败重新制定 Astra 计划。

输入 SHA256 见同目录 plan.json。
