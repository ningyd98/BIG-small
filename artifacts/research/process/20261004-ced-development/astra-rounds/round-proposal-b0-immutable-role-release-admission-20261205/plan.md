# B0 私有不可变角色发布协议的开发准入

## 依据与决定

55源的纯词法后缀方案在18个边界结果与调用序列等价，裸AB/BA每次仅省0.4262/0.5175ms；真实WAIT仍约20.7ms/步，预算4.167ms。作业库去一次初始化已被真实换库行为否证。新实验单设 B0 实验发布契约 v1；默认 worker、所有正式运行和未显式登记的方法继续现行逐文件 fresh 读取。本次不改生产，不跑云。

## 实际角色与发行边界

validate_role_probe_bindings 从 report.config_path 读真实配置，重算 cloud/edge/device 文件和 bundle/config 摘要；RoleRuntimeBinding.validate 还校验 planner snapshot、请求设置、edge policy 与文件；verify_role_probe_evidence 验原 nominal。这里未发现给新发行方授予角色的 signer allowlist 或部署 ACL。保持这些校验，不用旧名义包签新源码。私有实验建独立测试签发者及只验签 worker，使用研究者专属目录0700、私钥仅发行进程0600或等价隔离、worker只持预固定公钥。绑定真实 OS 主体与持有者；同一用户能控制宿主及发行进程属于明确受信条件。记录实际签发、错钥/自报公钥拒绝；不使用既有正式密钥，不把测试签名/文件权限等同于项目授权。

## 可交付的第一阶段

私有 build/install/verify 三入口，在两个冷进程从准确相同内容构建规范 manifest。用当前55登记源作为必要子集，另纳入原真实入口装载的全部项目模块、脚本与包资源、配置/XML/纹理、Python/stdlib/venv/扩展及 ELF 依赖、MuJoCo/EGL驱动与运行 ABI。逐项说明是复制的不可变对象，还是受信平台基座（需单独固定与验证）。禁止把两个旧结果合并冒充新闭包：旧54件缺 contracts，完整674件实际载入151个项目模块；旧memfd还依赖18个外部研究脚本。冻结启动参数、cwd、sys.path、入口、延迟导入与资源读取；对普通启动、预检、保护停机、异常与真实执行分支分别记录导入/打开来源。未走的分支不得标闭合；无法封装的动态依赖需收窄实验范围。

## 安装与代际

签名覆盖域/版本、generation、前代、单调发行序号、manifest摘要、角色/配置/ABI/入口、授权方法、有效起止与撤销服务身份。内容根 tmpfs 从已验字节经封印输入复制，关闭传递fd和所有可写别名后只读；验证每个成员与路径、文件类型/模式、mount/namespace/root、无可写子挂载或外部目录fd、进程能力为空。保留生产入场全量哈希，在封存后再验已加载来源及原场景。每次启动冻结 OS、信任基座、issuer key pin 与预期代，拒绝签名替换、错用途、过期等号、rollback、预载/同名模块、晚导入、外部写fd、同dev异mount、不同root及别名。对照真实 host 可写底层的只读bind和私有副本，独立 writer 改同inode和路径后只后者应隔离。子进程继承限制必须实测；不可验证时不签。

## 活令牌与撤销

在私有真实 SQLite 上由独立测试发行进程原子激活/撤销/更换代，单调 epoch 与 owner(job/run/attempt/lease/episode)、nonce、到期一并绑定。每次原 source 守卫位置读取当前有效记录并验证已安装对象身份，不能复用上次 active；每步及 dispatch 前继续原 cancellation、lease、claim、硬保护和新鲜度验证。用锁/事务标明撤销与实际派发的线性化点；如没有共同提交边界，则试验只准无命令 WAIT，不承诺“检查后、派发前”安全。发行者和worker不得相互改写受信记录；读失败、签名/代/owner不符、过期、撤销、进程重启、真库替换或保护源不可用均拒。负控在角色前后、积分间、dispatch前、终态和重新安装之间插入真实writer，证明下一次读立即拒绝及零停后步/命令。不得重引旧单连接跨路径快照、ABA假设或跳DDL效果。

## 差分与整体预算

同实际55源/同布局，A现行逐项路径，B新协议；先在同一个已签只读域比较两种守卫，再单列安装、发行、每次新鲜令牌读取和撤销到停机时延。两个独立进程无包装AB/BA，分相报告无探针端到端与独占叶耗时；SQLite原job/lease/attempt读取及前后来源核验独立计数，原调用次数和副作用保持。若只测了不可变发布源，列出未省去的运行时 validate/lease/physics成本；两大桶全部去掉的历史乐观余量仍>4.167ms。先使用真实软件owner及故障注入验证；仅闭包、ACL、撤销及对照全部通过才做另行预登记无网原生同配方、独占两锁、120s、真实全步/全部WAIT、零云、保护终态及两次独立冷读。验收以实际 1:1 追至回复可见边界、10s云/5s本地原有效域及120s原时限、计量所有迟回、取消/错误与真实停止延迟；记录每批及尾部欠步/墙时，不按均值放过错过的边界。结果不足仅报新协议局部性能。

## 权限与停止条件

无需向用户取得正式密钥即可在新私有目录做可复现装配、一次性测试署名、负控、计时和零云开发证明。同代正式登记则需权责方确定发行信任根、ACL/轮换撤销治理、平台假设、协议版本、方法公平性、可回退部署和新角色资格；不得由实验者自行授予。归档新协议/原方法并行的所有拒绝与各自的输入，原正式 B0 480分母及旧工作流独立。G1签发、硬件与真实外呼均不在此计划实施范围。

## 输入 SHA256

- `a471b0ec05ab0ba77fc8903c95ae7f560a78b16384198c87ff582797e5dabbb0`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/timing-AB.json`
- `2d206ee605354984d117d6d7a5d25bc06e43b0be24d7d6a09e814e01a60c2612`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/timing-BA.json`
- `cf1ccdf0f0bc1c9c09e0a9066ad99ce92bee9a6a9191e8fc645d400b5db068ba`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/noise-AB.json`
- `6792accc326506199939c0b3954ca185dbbd880b8969dfe4d106d8778c8dd486`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/noise-BA.json`
- `f922be4523e4deb03c33ce67514592e9d36f987d77211a166e718292b0cc56f0`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/matrix-old.json`
- `f922be4523e4deb03c33ce67514592e9d36f987d77211a166e718292b0cc56f0`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/matrix-new.json`
- `1752db793b60a74f513bfff8fa0c4dea1f2a97bc3f23c79e3c257a1e867f1237`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/preflight.json`
- `47b5fe6708c1c87070391c870c7f3dd8a0dc9bc7bc03278fafa51f7b1229277f`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/cold-forward.json`
- `47b5fe6708c1c87070391c870c7f3dd8a0dc9bc7bc03278fafa51f7b1229277f`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/cold-reverse.json`
- `6782506166c7582ed7bec6bf388c78c21100ef6a91951cac68d85f004a3497f0`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/run-lane.sh`
- `2d3419909ae43e929deef99461a654b50d720d70f967151ba3901df29369032f`  `/tmp/bigsmall-b0-wait-job-read.bGDfIs/verified-control.json`
- `da8668a83e8f41324516a3d4c90b02eb4fa66ae60ccff3b1d54410cc39a45732`  `/tmp/bigsmall-b0-wait-job-read.bGDfIs/verified-candidate.json`
- `e1d400444a56fdcdf95269fe36444da3b601403f1f5fc3cfefe2c5e84629c5cc`  `/tmp/bigsmall-b0-wait-job-read.bGDfIs/source-probe/inputs.json`
- `d51d96ba449b3654bdcadd5c3ae5158721aa524e06c94cead507d7cd5068b2d7`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-private-release-source-20261205/plan.json`
- `267beaedde0366646c2993e264800ee0183b6cb53097fd872beab816109c430a`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-private-release-source-20261205/step-report.md`
- `5a649e7dcc58df36cd21f14c2373c927d3294d2c032657a15a974634e8156a68`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-private-release-source-20261205/verification.public.json`
- `38e43a7a76a3f0ed410be07fbe6d0635471917e8d7eae49ced82a0e045f04879`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sealed-import-runtime-20261203/plan.json`
- `be58669c767787be8afe4315b20f162c4ae2a1c37205aa2ed5fcc162a907f1c0`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sealed-import-runtime-20261203/step-report.md`
- `bc7a700846af9c220644a72e06b537225dc9ec753e4e739e4e750102fa19424f`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sealed-import-runtime-20261203/sealed-import.public.json`
- `6b6ca1dffe169c6e7120b9cae2ceaacbca5a5b94fbf5496f970aec440867e9cd`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-owner-release-migration-binding-20261205/plan.json`
- `5299165dff53084615d6b9ef6f299f3ccf9b5999ca68ec0ffbf593cf8385a0d1`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-owner-release-migration-binding-20261205/step-report.md`
- `c5a661c8424d5180a3d18cca0e316888590b5702bb67a4105075ffb295fc3dcd`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-owner-release-migration-binding-20261205/verification.public.json`
- `2df221080b5beaf05ce627bc245675fdb85466b9c599a205ec55a979e245b481`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-current-41628692-sol-role-20261205/plan.json`
- `69b920b8ab7ec0473382dae7788a833c68c062f6bf8e2b2d329b3548bd5007b1`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-current-41628692-sol-role-20261205/step-report.md`
- `b74ac010c9072e4d5ce7b9eebc4224418180e3707fa09f811c354800c9b7094a`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-current-41628692-sol-role-20261205/verification.public.json`
- `09eded10d43b923f95b1a986cd6ad53009cca058deb90ec9412a65222827313b`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-inventory-path-cost-20261205/plan.json`
- `9ec3f29c9a8c60b7206a55c531b64023b893a9d006975e1efb8b50856cbd8bb8`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/configs/research/ced_roles.yaml`
- `2d82d3ef391e46c5009e4bf011c840a40f3b14879361106a9c26060b9e9a2463`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/scripts/probe_rgbd_roles.py`
- `5f843697993fef7b19a0f1c188556ed246eb1655dbec22a13e8ca1c9c9b7fd9f`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/scripts/run_rgbd_pilot.py`
- `d6e6c7a42cc57a2ef0aa2e205c6499fe84244be53c8ca91241137265d2fc69dc`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/vision/runtime_binding.py`
- `de95ed7cdf6b960e00598cde4b4a157ba7276040cd9d60980b5348b063ff359b`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/vision/worker_owner.py`
- `f0157cd2b17835726677a5b4209a941267cc5748357bfdb7d6ee0b6f05590029`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/vision/worker_runtime.py`
- `e766114f4242528575f83c4c23effeb377b3869ca258cd6b18cf7b613de77320`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/research/pilot_worker.py`
- `2a54ead0d19c66891e87782fb9353454411cb169787dbb5df4c24494ffc014a4`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/research/freeze_evidence.py`
- `03db3633bd25f15fc746ebe8c45c282de43f1a9b2111983bac633b6ce59edf62`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py`
- `7fa1542a444787f34341318fc98d2fa82f1d111ceca53608e0d23f4641b8428d`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/research/clock.py`
