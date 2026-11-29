# G4 RW3 阶段一验证环境勘误

规划模型 gpt-6.2-astra。原计划字节保留。

测试 test_successor_cli_freezes_overlay_and_default_preflight_is_cpu_only 将两个子进程解释器固定为 root/.venv/bin/python。该开发检出没有此文件，主项目解释器存在并可执行。此次核查确认启动前路径缺失；未运行测试或把它记作产品 CLI 失败。

限 tests/test_protocol_generation_sources.py 内这一用例，使用 sys.executable 作为 common 的第一个元素，按需导入 sys。保留原开发工作树 cwd、脚本、两个 subprocess.run 的参数/输入、输出检查、PREFLIGHT_ONLY、actual_calls==0、1/199 及两边账本断言。不建软链、不安装包、不改生产入口或原计划。

原计划阶段一已要求拒绝归档/证据成员增删、路径或命名空间替换及 SHA 漂移：旧目录成员别名、悬空链接、顶层 generation.json 链接和旧证据成员漏列四种负控均在原范围内，不改判据。

使用已核对主项目解释器及原环境从该工作树先复跑此单例，再按原计划执行受影响的 CPU 回归；保存命令、首次退出及修订后输出和 SHA。若出现新的 CLI 或协议失败先另报 Astra。正式、真实分配、仿真、采图及硬件均为0。

## 核实输入 SHA256

- `f87b740ebee0afe1baf33a721d5ab0bb6bda575cd79a0d72b7ba5f1476e0def8`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-g4-recovery-v3-integration-20261129/plan.md`
- `348cadbac3ef9d92368e47dd0169d826f6ce84980555b94f54c73c7b09022a5f`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-g4-recovery-v3-integration-20261129/plan.json`
- `16a26591ad7a3c63304ef66b853f99f92187ef47e544a93032715e4b73231f0a`  `tests/test_protocol_generation_sources.py`
- `5596a380df0f027702815d1541b6dfd5c9a64e419d83573b13c6f86ec72cbd2a`  `scripts/generate_rgbd_protocol_evidence.py`
