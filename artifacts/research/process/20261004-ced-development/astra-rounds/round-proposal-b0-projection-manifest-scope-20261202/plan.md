# B0 投影候选 Git 导出清单准备修正

gpt-6.2-astra · f577745ed035f2282e68e15b83d176c212dfcae8 · 2026-12-02

## 原始失败

Ruff 定向 lint 产生 trial/.ruff_cache/.gitignore。首次临时递归遍历将其交给 git show HEAD:.ruff_cache/.gitignore，退出128，manifest未写，候选未计时。保留 manifest.scope.original.txt、精确目标RED和双进程软件准入回执。现有三项额外路径在下表逐条登记，其排除依据为不属于冻结 Git 导出范围；不删除原缓存。

## 清单生成

使用冻结 commit，以 git ls-tree -rz <commit> -- src pyproject.toml scripts/probe_rgbd_model.py scripts/probe_rgbd_roles.py scripts/run_rgbd_pilot.py assets/robots/franka_panda/scene.xml 枚举所有 mode/type/object/path。验证426条、无重复/路径逃逸/意外链接/缺项；依 git cat-file blob 读取各baseline文件原字节，分别计算 baseline 与 trial 普通文件 SHA256，核对文件类型和导出可执行位，一次性新写全量映射供原 reader 使用。根工作区导出字节全部等于基线；候选差异精确等于登记的 sqlite.py 和 visual_bootstrap.py 及下列摘要。独立枚举试验树所有额外路径，仅豁免已核实的 Ruff 缓存名称，未解释的可导入源码或其它多余项目先查明。来源 commit、清单自身和额外文件摘要分开保存，避免改变原 reader 的条目格式。

## 历史绑定和执行环境

父轮 check_pins 沿用旧路径与原SHA复验，不改旧 pins 配合试验树。cwd 保持根项目以解析原件和相对配置；用绝对解释器/启动器，PYTHONPATH 的 trial/src 优先，核对 sqlite 与 visual_bootstrap 及相关运行模块实际 __file__、源码SHA。PilotWorkerAttempt 使用 binding.root 组装和再验53项来源，单看 import 路径不足：分别记录运行模块与绑定路径，明确两候选文件是否包含于53项。若包含，须在软件夹具明确使用合法的 trial 来源根并重新核验完整53项；若不包含，证明53个实际来源字节在根和试验树一致。不得伪造云角色或用混合源测量冒充候选结果。只允许修正测量准备或其入口的显式路径，不改产品。

## 验收边界

先做无模型、无物理的轻量取证，保存完整426项、实际排除、两文件差异、root零差异、所有实导入 origin、argv、exit、manifest SHA 与新输出位置。长SQLite节点及其他计时工作释放资源后，才沿上一轮 fresh software guard 原方法在独立新进程/目录、同样原始负载与阈值下对照。任何新异常保留并按AGENTS另轮。本轮仅写计划，不启动候选或测试。

## 候选差异及额外缓存

- `src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py` {'baseline': '13f152693246afd4533b0eceb83d7d3f1070341538a93ee191b66d1eca46e8a2', 'candidate': 'fcb2bb9f69f70b533b0ddf1ab081ee7c41d3c8a9c0c04117ac61c01c53feb978'}
- `src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py` {'baseline': '6285530f111e810c009b2ff2a8000872445c4deaab88a81d01ed82276621845e', 'candidate': '5e089b1608994daec50285c3a7f83166dfa51e4a373c7d4b72759a5a638a0517'}
- `.ruff_cache/.gitignore`
- `.ruff_cache/0.14.14/16961204705204721944`
- `.ruff_cache/CACHEDIR.TAG`

## 输入 SHA256

- `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec`  `AGENTS.md`
- `2f051cb8ba3f32d3d2de3efb5f6c41ecf2336538a15a4a37dc5f4ef2d8457e5a`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-post-cache-wait-guard-components-20261202/plan.json`
- `11e3644251c204947add75cb903fd7b5102044389e659d67946752134b7b6a97`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-post-cache-wait-guard-components-20261202/live-guard-software.public.json`
- `9fd99cec2d36f1856cc32bdb4af51beb710223478af41b4f072ca995dc9d1b0f`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-post-cache-wait-guard-components-20261202/measure_live_guards.py`
- `456b160d52eb4cb74d4ffcf20ba71f945cf72bdc807d7f617c66031c0f08f0f9`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-post-cache-wait-guard-components-20261202/measure_projection_candidate.py`
- `c65f25d39be3af97ba6d57a83d81b10482213fa2a5eee08e122e2062af20b3c6`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-post-cache-wait-guard-components-20261202/measure_bootstrap_projections.py`
- `c7e71dc21a43d72d4c58d451e6d7fa185056327f1171f7e19f69823f38ce3d68`  `cache/research/proposal-all-tests-sol62-20261130/b0-post-cache-projection-code-01/manifest.scope.original.txt`
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865`  `cache/research/proposal-all-tests-sol62-20261130/b0-post-cache-projection-code-01/red-refined.exit`
- `eb11236afc0d4ad02eb1c9cf4e91a1dfd905584076034931a9c0f080d45096f7`  `cache/research/proposal-all-tests-sol62-20261130/b0-post-cache-projection-code-01/red-refined.xml`
- `89e09ec1c319cab5a107ce2ac3dd2cbdb9ebfb900f9f95224907c5772134fcbf`  `cache/research/proposal-all-tests-sol62-20261130/b0-post-cache-projection-code-01/red-refined.stdout`
- `fcb2bb9f69f70b533b0ddf1ab081ee7c41d3c8a9c0c04117ac61c01c53feb978`  `cache/research/proposal-all-tests-sol62-20261130/b0-post-cache-projection-code-01/trial/src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py`
- `5e089b1608994daec50285c3a7f83166dfa51e4a373c7d4b72759a5a638a0517`  `cache/research/proposal-all-tests-sol62-20261130/b0-post-cache-projection-code-01/trial/src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py`
- `13f152693246afd4533b0eceb83d7d3f1070341538a93ee191b66d1eca46e8a2`  `src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py`
- `6285530f111e810c009b2ff2a8000872445c4deaab88a81d01ed82276621845e`  `src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py`
- `9e3a60f1e6ec4ae60215c11d54b171392745ec25e9dded433d5bd921363af316`  `cache/research/proposal-all-tests-sol62-20261130/b0-post-cache-projection-code-01/trial/.ruff_cache/.gitignore`
- `5953156d7e0c564a427251316eaf26f8870e6483ae2197f916b630e4f93e31ae`  `cache/research/proposal-all-tests-sol62-20261130/b0-post-cache-projection-code-01/trial/.ruff_cache/CACHEDIR.TAG`
- `81dd1d02e4b264adba731eec07d6921042f933b795af4e68726e29f03b7ee3e2`  `src/cloud_edge_robot_arm/research/pilot_worker.py`
- `d6e6c7a42cc57a2ef0aa2e205c6499fe84244be53c8ca91241137265d2fc69dc`  `src/cloud_edge_robot_arm/vision/runtime_binding.py`
