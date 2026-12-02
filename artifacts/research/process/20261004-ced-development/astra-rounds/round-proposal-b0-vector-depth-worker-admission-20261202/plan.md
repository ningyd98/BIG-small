# B0 向量深度角色继任及开发 worker 注册

gpt-6.2-astra · 仅计划

1. 角色独立冷读已一致，四次付费 POST 归属名义资格。新计时仅开发。run_float_wait.py:16,38–48,262–265 固定 postfix 根并返回旧计划；run_native_throughput.py:14,135–170 固定 NOMINAL/probe，绑定后与 plan.derived_bundle_hash 比对；run_float_wait.py:224–238 以旧 registration 作底继承 bundle_hash；run_native_throughput.py:199 将其交给 scheduler，359–369 再绑定。上述四处必须一致。保留旧 plans、registration 和所有 role 原件。

2. 新轮私有目录 b0-vector-depth-worker-admission-01，开发适配器分 verify-role/register/run/read，固定 B 根 live-sol62-role-vector-depth-offline-01/candidate，以项目绝对 .venv/bin/python -I -B 启动。沿旧 validate_inputs 独立验证全部历史 pins，再验证本计划所有新 pins。仅在适配器进程内传入新的 NOMINAL 根与新增 successor authority 字典，derived_bundle_hash 明定为 0b21eb96e48c8cfdcccc8f22722dc3ddb46e743da2a9c90a7289d656463f8941，来源同时核对原 Astra 预期、两个付费冷读和 verify_role_probe_evidence 实际报告。保留 verify_role_probe_evidence、RoleRuntimeBinding.validate、bind_offline_role 全部判定。新注册显式写同一 bundle_hash 并核 scheduler assignment.role_bundle_hash 与 worker 绑定。祖先 catalog 用原 postfix 来源，另加新 nominal 首帧实测几何和同源判重证明，禁止用新目录替换旧历史来源。

3. verify-role 复用 checked_roles（51–79），15/5/13 跨组同路径必须同 SHA，与 PILOT_WORKER_SOURCE_PATHS 合并原生 pin 53 项。比对 984569 53 项键集合和唯一期望 observations.py 差异，核实际候选 backend、numpy、imports origin、worker runtime 53/53、planner 无密钥。旧报告对 B 拒绝、旧 derived digest 对 B 新报告拒绝；错误 registration digest 应被新适配器在注册前拒绝。离线无网络、无资格切换和云发送。

4. 固定历史窗口实现：run_float_wait.py:103 与170 两处恰好11，168–169 却 glob 全部。冻结的原 11 以前缀切片交给原 g4_reset，仍验证完整原 11 哈希；新增两项分别按 104–126 的同等原始方法读取真实 allocation.output、execution-plan、result.payload_hashes 对应 raw-observations、唯一 physics_step=0 以及双冷读。核 0012 scene.seed=2026103279/group=g-72ece29905f1114aab1d0771c1ef080c，0013 为 2026103280/g-e174eadb52174f8c4cf929d741b60f75。保留 2026100507 作为 generation seed。正好覆盖所有持久化分配、连续唯一，新增/在途先停重建排重清单。直接沿用旧 reference-ledger 的历史入口与原始复算，维持所有池、postfix、paid grasp、各开发拒绝和实测几何；加入 984569 registration 与 native-timing.setup.observed_geometry。旧 984562/566/567/568/569 和所有实际历史 seed/group 均排除，重复几何保留来源。

5. 注册前在 B cwd 解析实际资产、manifest 与新 scene，调用 compare_static_placements.compiled_geometry（236行）及同一 compile_pilot_scene；核 XML SHA、目标/目标区几何与 scene_fields、有效模型和依赖。四 XML 和成功名义帧仅覆盖基础场景。按 [984570,994570) 首个合格，原严格 >2 mm 比较、真实 reset/setup 几何复核。缺资产或几何证据封存停点；无回退/借用测试树。注册写独占目录，复查分配未变化与全部来源，run 重算匹配注册记录；后续拒绝不得改 seed 重跑。

6. 仅双共享锁空闲且 llvmpipe、CPU、磁盘、B 源、numpy 和16个原计时描述符通过后，以原 run_pilot_visual_worker 和 scheduler/PLAN 业务登记、原 120s/60s、5s本地/10s云、原53源实时验证及租约、顶视320×240、OpenCV、原通告与记录，复位/120步落稳后一次测 121…128。封锁网络与 planner 所有入口，零运动/夹爪命令，零付费，保留 passive CONTROL。独立新进程冷读两次 SHA 一致，审计 worker DB、原始 event/capture sample、源、租约和完整时标；原整批 wall<=8/240 s 单独判定，分别报告 CAPTURE END、source、lease、other 与上一不同场景 984569 的394.091 ms/27.338 ms。保留失败及未准入事实，正式 B0 和 H5 不变。

输入 SHA256 见 [plan.json](plan.json)。
