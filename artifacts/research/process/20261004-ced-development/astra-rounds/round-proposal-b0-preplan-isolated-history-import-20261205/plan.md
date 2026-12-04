# B0 历史导入的解释器隔离预检

1. 保全两次预检原件。第一轮缺少角色报告指定的 YAML；第二轮已经通过真实角色验证、15/5/13 源摘要相等和 worker inventory，随后在 refresh_nominal.py 第 44 行退出。对应启动行为只有 -B，未启用隔离。131 passed 是已有软件回归结果。

2. 实施前逐项核对 SHA256。复制 enter_native_02.sh 为私有 sibling；启动行唯一语义差异为同一 .venv/bin/python 的 -B 改为 -I -B，另用全新输出目录。保留显式 sys.path、原路径单文件只读 YAML、挂载、断网、禁付费以及原追踪和时限。

3. 核对实际 argv 和解释器来源；两个独立 preflight 进程均须满足 sys.flags.isolated == 1、sys.dont_write_bytecode、sys.flags.optimize == 0。经过原 run_native → refresh_nominal_successor → refresh_nominal 导入，核对实际模块来源；保留历史 catalog、pool 与已消费 984583 的完整去重及物理间距检查。

4. 在新根保存每次 stdout、stderr、退出码、原预检输出与输入清单；两次均正常退出且原确定性登记内容相符才签预检。如出现缺依赖，记录异常及绝对路径，逐项查历史来源、SHA 与消费位置，再单列修复。此轮止于双预检；实际 worker、claim、仿真、模型调用与正式样本数均为零。

## 输入 SHA256

- `9c341f23c46e3ba6ed5ea8ff4e17891cc249d3493362e1f9b793869af49e2620`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-preplan-sandbox-role-reader-20261205/plan.md`
- `2d88fa48f89dbc377ce1a579e94afbab68a57142175d26de69833b9edeb365bf`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-preplan-sandbox-role-reader-20261205/plan.json`
- `45f23bc2e467b985c232500466e96e34add7c31b2d62a6859c66d783ebdf8d84`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sensor-frame-freeze-native-20261203/run_native.py`
- `c75059ab39878783af45ba3cfc990b503bbff9f9c767e1e499b2919ea89887bb`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sensor-frame-freeze-native-20261203/refresh_nominal_successor.py`
- `f34b6488f3692cb9ce89c207bbac29425d25d8e2761c1dfd5acb19d4d4880191`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sensor-frame-freeze-native-20261203/refresh_nominal.py`
- `441d9806dd06ed695d2cf19ca5be48105b63270384a3c8d4487ee2ddcc421ded`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/run_native.py`
- `f765139a555b94941fff8f74a1d716db5ee690023f5977b2516b9d44ddd38977`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/enter_native.sh`
- `11f5ddc373149dc1bd0e082c29174461c69e5ddb9279188d5231febf5b409e38`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/enter_native_02.sh`
- `0bacf0fae9121389ef36ea306c8125a8fb8618d662f500eff9cd0270d25f7f9e`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/native/preflight-a.stderr`
- `14aa93387dd9bc91e4b5d17fd63108bd9af0040d831804ce8ec840eff9b9c7ea`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/native/role-reader-diagnostic.stdout`
- `35c6e51687643b820a87e3b3c81204fe76f1716233b582d0152758cb6eb267f5`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/native-02/preflight-a.stderr`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/native-02/preflight-a.stdout`
- `6b3721b5e679444462c74cd629c2a3f5b645d8a74e163001c9fffb94820b0356`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/native-02/runtime-manifest.json`
- `7681b543308f71f8be56d4dbf810d96a25aa2c569c96f4a9cc68a7cbdd926ea9`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/green-final.stdout`
- `9ec3f29c9a8c60b7206a55c531b64023b893a9d006975e1efb8b50856cbd8bb8`  `/tmp/bigsmall-b0-role-current.UyQQ8c/role-runtime/configs/research/ced_roles.yaml`
