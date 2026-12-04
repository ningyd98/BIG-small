# G1 只读交接的无渲染导入

## 首次拒绝

bwrap --clearenv 后 MUJOCO_GL 缺省。g1_dual_trials → dynamic_vision → mujoco.gl_context 选择 GLFW；glfw.library._glfw_get_version 构造 subprocess.Popen，Python 在 io.open(p2cwrite,"wb") 包装子进程 stdin 管道时触发审计并抛 ValueError。失败在执行子进程之前，exit 1，宿主捕获的 read-a.json 为零字节。Python 已导入部分 MuJoCo 包；记录中没有模型或渲染上下文初始化、物理步或训练。未到达验签门。

## 唯一环境改动

本机已冻结 gl_context.py 明确将 disable 置于后端选择分支之外。后继仅在原 bwrap 参数的 --clearenv 之后、启动原 Python 前增加 --setenv MUJOCO_GL disable；保持原解释器、-B、受控 reader 的审计逻辑、实际生产导入顺序、只读 mounts、断网、无设备和完整审计。无需修改 pyproject、生产设置或 MuJoCo，亦不为 pipe、Popen 或写 FD 加白名单。冻结原失败和命令来源，新建 g1-independent-release-handoff-20261204-02 私有输出。

## 验证和止步

先复核上述 SHA 与父轮全套 pins、输出未存在及隔离前置；保存 bwrap argv、实际两个冷进程各自 stdout/stderr/exit，宿主负责受限写入。原 02 部署根双读同一 batch_request 及两槽原配方，按父计划检查未批准和错摘要、生产 no registered development training release authority、另一根绝对账本比较、前后零 app/claim/ledger 写入。通过条件为真实导入及两次完整、规范且一致的读回，不以单独 import 成功代替。保持 0 次模型/上下文初始化、物理/训练/派发与发证。发生新导入、审计、来源或生产门异常时，留存首错并另立 Astra 轮；不尝试其他后端或更换签名。当前交付只写计划。

## 配方双重校验

冻结首次失败的原 probe。仅在新私有 sibling 中去掉原第125行 canonical(recipe)==recipe_raw 的跨编码断言。此条件来自静态复审，首次运行停在 GLFW 导入，未触达该行。对每槽保持 encode(request) 与 encode(recipe) 分别同原部署冻结 request 和 recipe 文件逐字相等：键排序、indent=2、LF 结尾；独立输出 recipe_file_sha256=SHA256(原 recipe 文件字节)。生产 native_calibration_collection.digest(recipe) 另与 SHA256(native_calibration_collection.canonical(recipe)) 核对，输出 recipe_canonical_sha256；紧凑序列化按排序键与逗号/冒号分隔，不加末尾 LF。生产函数用显式模块名避免与 probe 的字节 digest 混淆。保留全部 request、commitments、allocation、measurement 和授权断言。文件即使只改缩进也须被文件绑定拒绝，值改变须导致生产规范摘要变化，两种摘要不能互代。记录 sibling SHA 并核仅上述诊断差异。

## 冻结导入路径

如须复现原 worker 导入环境，仅可依固定 verify_worker.py:208–209 的顺序（tree、tree/src、tree/training/site）补原运行代 tree/training/site，连同原 tree 和 tree/src 作为完整搜索前缀。冷读记录实际 __file__、模块摘要和来源根，任一冻结项目模块被覆盖或来源不符即拒绝；不安装包，不引入其他目录。其余隔离和 audit 逐项保持。

## 输入 SHA‑256

- `35d425fb01bb38e90a07175e1ceae0ae8c372e3a89a07f73386dbfeb66c1dd89`  `cache/research/proposal-all-tests-sol62-20261130/g1-independent-release-handoff-20261204-01/read-a.stderr`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `cache/research/proposal-all-tests-sol62-20261130/g1-independent-release-handoff-20261204-01/read-a.json`
- `c46ce8c11fef8cd1e81e2fd47253ca568492a9a9c368c1d6bacd462f52f4fa0a`  `/tmp/bigsmall_g1_release_handoff_read.py`
- `2f269af62ab17342f061fcd31c0b231e604d2d3dd0b9c938cf9619e589c264d7`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g1-independent-release-handoff-20261204/plan.json`
- `5ea92638cb6beba1d382b0a7bcdac76c53c4b12a86636181c6f841e2f68c2212`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g1-independent-release-handoff-20261204/plan.md`
- `a3cac3b6d582c149a93e95e4742c7fd4ad2083d31a329ee5b675e59e5377ff75`  `.venv/lib/python3.12/site-packages/mujoco/gl_context.py`
- `60b57c3380bf9bcf1ba73cef01ab02c36fbd3ddceef4de15eb8f16c49676629e`  `.venv/lib/python3.12/site-packages/mujoco/__init__.py`
- `584c79c72fd857343441cb79c8a8b32b4a39d19b0837ab59d6cb3722b31b1806`  `.venv/lib/python3.12/site-packages/mujoco/glfw/__init__.py`
- `7aa425039fa57015c6674b0973385f178009e11efbc93a91bbc1df42fc8e9204`  `.venv/lib/python3.12/site-packages/glfw/library.py`
- `baa9f9138d8d20df6284f67e7d2e790f847f65e2c5370de322d54cccd737f2d9`  `/usr/lib/python3.12/subprocess.py`
- `53f45e40e4aa0dc86ceb3ca975256c2ece9727fd16bfcfccfb750987e6a84492`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-assembly-02/builds/01f2a8cdbc28069faf05c49ec03da9187726a3954a9aa6584a45188af0d46ebc/runtime-source/scripts/graduation/g1_dual_trials.py`
- `ec63c2547e7acf3a6f89f0a871562a05931a6c577c865d9aacd343f4022628af`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-assembly-02/builds/01f2a8cdbc28069faf05c49ec03da9187726a3954a9aa6584a45188af0d46ebc/runtime-source/scripts/graduation/dynamic_vision.py`
- `01f2a8cdbc28069faf05c49ec03da9187726a3954a9aa6584a45188af0d46ebc`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-assembly-02/builds/01f2a8cdbc28069faf05c49ec03da9187726a3954a9aa6584a45188af0d46ebc/runtime-source/runtime-build.json`
- `80c6fba0a7028a629e4de4c1b860d5738e1d7233c682d4b65b4a7d1e0e175059`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-assembly-02/builds/01f2a8cdbc28069faf05c49ec03da9187726a3954a9aa6584a45188af0d46ebc/runtime-source/scripts/graduation/g1_training_external_prepare.py`
- `9f7188c65a417771bf1112445a2731e314d8150167262262a56b2869e870a2fb`  `cache/research/proposal-all-tests-sol62-20261130/g1-worker-assembly-02/builds/01f2a8cdbc28069faf05c49ec03da9187726a3954a9aa6584a45188af0d46ebc/runtime-source/src/cloud_edge_robot_arm/research/native_calibration_collection.py`
- `aa769ae98c64b46abeec9ebc1d11888c970290115dd8c787766f0ee62f2e2e4a`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g1-worker-brake-activation-20261201/verify_worker.py`
