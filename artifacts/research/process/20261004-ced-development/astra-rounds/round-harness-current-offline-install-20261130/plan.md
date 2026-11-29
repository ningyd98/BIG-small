# Harness 当前 wheel 离线安装及准备验收

基线 `d916dc3a77f7f9b12aa2d810f014114fb40ed435`。历史回执的选定输入变化数为 0。prepare 在检出时计算选定文件摘要，子进程再绑定当次摘要；没有发现把整组输入锁到旧版回执的检查。默认 marker 资产独立固定。所有 dry-run SOURCE_PATHS 当前均存在。是否实际成功留待本轮正常入口。

1. 冻结基线及本清单；用 git archive 按提交导出 pyproject.toml、README.md、src 等构建输入至空目录，核对其完整性与提交 blob。prepare 另用同一提交的干净只读检出（保留可核实的 Git revision），先核对入口、资产和 SOURCE_PATHS。输出均在源码树外新建。旧回执 6416a6cc 只证明旧 wheel。

2. 使用无外部接口的网络命名空间，构建和验收皆用白名单环境、空凭据目录、禁用户 site、pip 配置和缓存。python3.12 -m venv 新建独立构建环境，按清单从 wheelhouse 安装 setuptools、wheel 和所需构建依赖；pip wheel --no-index --no-build-isolation --no-deps 源码导出目录，写到专用空 wheel 目录。固定新产物路径和 SHA，排除 wheelhouse 中旧的同名 0.1.0 轮子。

3. 另建全新运行 venv（include-system-site-packages=false）；在外部空 cwd 用其 python -m pip install --no-index --find-links 指定 wheelhouse 及新 wheel 的绝对路径，保存 --report 和 pip check。用 python -I、importlib.metadata 及 resources 证明包、entry point、默认 s01-component.json 来自本 venv；逐项比对 wheel RECORD 和归档 src 下的已交付源码、依赖轮子SHA。记录 sys.path、CLI 路径，拒绝 editable、用户/系统 site 或源码注入。

4. 从空 cwd 运行已安装 bigsmall-harness --version、--help、validate、doctor 及各子命令 --help（run-simulation 仅帮助）。验证默认配置、doctor 的 checkout 与外部资源边界。执行 prepare --source-checkout <同提交检出> --output <新路径>，取真实退出码及报告；经原入口运行 dry-run，核对 PREPARED、零物理步/动作/模型调用、无物理成功。另起干净进程运行 evidence <输出>，复算清单文件数、源文件和资产 SHA，与 checkout、配置、场景及本次启动逐项连接。

5. 负控：重复输出必须拒绝且原目录逐件散列相同；缺 checkout/错误配置须拒绝；在独立复制的证据目录篡改已登记字节后 evidence 必须拒绝。封存日志、退出码、wheel、构建/安装清单、只读源与证据摘要；区分 wheel 自足的 validate/doctor/evidence 和依赖源码检出、场景资产的 prepare。核对默认实例未进入执行分支，正式、硬件、出站、真实模型和实验额度均零。

6. 若当前 prepare 首拒，保留子进程状态、原因、源快照及资产散列。区分运行当次动态登记的 SOURCE_PATHS 和固定 marker 资产 SHA；核对原接口归属检查。旧版成功或使用旧源码不能代替当前结果。禁止改 pin 绕过原门，需单独 Astra 计划处理实现缺陷或不兼容。仅本轮成功路径和负控都验证后才标为 §2.5 第一层当前版本离线工程验收。

## 已核对的输入

同目录 plan.json 逐件登记源码、报告和本机 wheelhouse 的 SHA256。安装前复算全部使用项。

- `README.md`  `728a98d43268a6a1cca6876b6907395642d0740ad6bbb29f4f049c0fdfc1160e`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round-graduation-integration-20261123/installation.public.json`  `ad24d12a8b28886b3ef9a044ed640d98a865639b86cbb95ff5e5acc8cd26c3d0`
- `assets/robots/franka_panda/scene_pose_marker_side_y_plus_75mm_component_v1.xml`  `18049666e288ce3992d44e8a520ee5b4101a4fa89dc825bcd75f78e408a198f0`
- `configs/research/ced_roles.yaml`  `a8c21a58b28d7850e5d577027409e4e1db18be659219f33c2ed029fc06479e47`
- `docs/开题报告_集成电路工程_20261024.md`  `183c7e64aca750a3f9f4626e29721e4676dd69ebc12c81e02a6d822f915c726c`
- `pyproject.toml`  `034a85388f25f1aedfb856f1783e6d3c6a3413f00d4a1825b907fe3749399565`
- `scripts/run_sol_molmo_single_episode.py`  `2745c196738dc9f87bd1e51cedf1da8970441c89971a6ace305e4cf4e560a24e`
- `src/cloud_edge_robot_arm/__init__.py`  `fee98df345ea72bcb72b2bbc92060a1a9dc578eb1dbd93b4dc16c35aa44175ef`
- `src/cloud_edge_robot_arm/cloud/planning/pipeline.py`  `1782564be8f0d4a1773b7113228000540728b00cebd7f4ce8285ab3041da6d1a`
- `src/cloud_edge_robot_arm/harness/__init__.py`  `24f4522667043605c194f1dbd026ac2166cf3c0063ee75c0a87df55f10553173`
- `src/cloud_edge_robot_arm/harness/__main__.py`  `9506b66ee1bd9799476f8862a5c7790223f234c811690a6ca44aa71b0dcd0ca1`
- `src/cloud_edge_robot_arm/harness/_native.py`  `48d8ddec4e304dc062f587c88dc124d3858390e8358fb5d980e21743fe95f276`
- `src/cloud_edge_robot_arm/harness/_ownership.py`  `7926c32bf2cb1282bc2fcd1a513fb6e9faefb772f9a9c128bf6e86eb0602d548`
- `src/cloud_edge_robot_arm/harness/checkout.py`  `575276eabbe152dcb83519aaa3cc0bd8e88f2307679d968b1e34e0c228c7b2a5`
- `src/cloud_edge_robot_arm/harness/cli.py`  `77fa57f9f5e9d5db7e4a7b9e07447361e926f466bd28ca1c4c37d3c1494dff31`
- `src/cloud_edge_robot_arm/harness/config.py`  `a9b39e1b615553cfe74ae94ebb79d8f3c120909132e4eda2560bda40441fe110`
- `src/cloud_edge_robot_arm/harness/evidence.py`  `c6cdde353ef2a5cc6dfdc0a954f88e8708d238efd51cda1478a7aa4e09aba1b2`
- `src/cloud_edge_robot_arm/harness/s01-component.json`  `7dfb58819d886464955ec70afc1be2a7cf487a2d7a367921758c879bc419120e`
- `src/cloud_edge_robot_arm/research/native_collection_application.py`  `f878b74e43f1315df3fdf6385c0d7199fe4e7ca1cd60776ccf2c413e1e61bfb5`
- `src/cloud_edge_robot_arm/research/sol_molmo_components.py`  `572c767dc594decc409fc7ccf041f1a91661877ec4ada4175940fbd949e0539f`
- `src/cloud_edge_robot_arm/research/sol_molmo_scenarios.py`  `1c6a535a86601c288f5d9dcb46d0c59d6ba16de2484b32679d7bb4b1d15a36b1`
- `src/cloud_edge_robot_arm/research/sol_molmo_single_episode.py`  `e4ecc81c3af2f7570575ba8f76f1f135f86d083a07154ec9294ebd44592ace85`
- `src/cloud_edge_robot_arm/simulation/models.py`  `2199dacce74d62ae8d434110eef466d0136898005c9559581568873f74d7606e`
- `src/cloud_edge_robot_arm/simulation/mujoco/backend.py`  `120869db03b009b919c550c01d2b9803e9203523148484d24bb99403edf0e843`
- `src/cloud_edge_robot_arm/simulation_runtime/worker.py`  `35844661596f08b704ee4b5a04a16c487f2d708e8283918e4353208e318b433e`
- `src/cloud_edge_robot_arm/vision/capture.py`  `12424f34802d1b08c32624c423e3f113760b26ad6302736df17e968b9216e5a7`
- `src/cloud_edge_robot_arm/vision/cloud_vision_fallback.py`  `00e1b652db687c32baaa8a6ed50bc4de59dff6c8f028ab16d21857e097782940`
- `src/cloud_edge_robot_arm/vision/execution.py`  `3200406ed37d3b45ec094ed65cb9ea2f871de682dd7e5d889f057d2a41878d31`
- `src/cloud_edge_robot_arm/vision/grounded_planner.py`  `e22bc0e915eaddeb804fd98dcb17f33008f7cd27478c468c9c869d3924bf1782`
- `src/cloud_edge_robot_arm/vision/marked_asset.py`  `fab7d618f85e538548929ea92ef7cc8a451a7aa7e35befc2e627b948f13fc891`
- `src/cloud_edge_robot_arm/vision/marker_families.py`  `93fe11e893b3d9caeb0d891e60ad46d9c26ce13b0c88357b5e4751c389c317e1`
- `src/cloud_edge_robot_arm/vision/model_resources.py`  `de80a9c145a8567ff32adcfcad942a98ec28beab5f3e7209c22dd5a7c6a08707`
- `src/cloud_edge_robot_arm/vision/molmo_pointing.py`  `2d7e67b3b88699582eda60a24531a41cc6edb137786d365abb05bc5b6becd5aa`
- `src/cloud_edge_robot_arm/vision/molmo_worker.py`  `28fbff2e2e2366b75d4560722bb4a6d9f5295ba63e41e35a08960f783622a936`
- `src/cloud_edge_robot_arm/vision/point_association.py`  `392bc1c00f56c6068783caff8d815d8eb0f4c1cb07c758b3b078f8101eb64e29`
- `src/cloud_edge_robot_arm/vision/pose_markers.py`  `acd89f0044fa7df44c1384692eef55c61d6280377a36e20e2649336669dff139`
- `src/cloud_edge_robot_arm/vision/request_control.py`  `d1437bb2555253e58baef013474a750567d3e410aac91d8d8308be00fceb793b`
- `src/cloud_edge_robot_arm/vision/role_models.py`  `cfc28c29856be9cedcb0b8ca626d6e51e83cec8eaf2c0f637a03b71f757b81bf`
- `src/cloud_edge_robot_arm/vision/top_grasp.py`  `4726f87207d271dfad133852677a50abdc9b267b7a8688742cc87c6869dbc0ae`
- `src/cloud_edge_robot_arm/vision/tracking.py`  `760da7138c4ea6c6b7dffbf585fb62dc9923d35b2b94c27a482b3c08cf5b0356`
