# G2a 冻结配对分母修复计划

开发基线 `f708afce81e6fdc66692405f39c75504b9e5a7bb`。

主线程在软件入口观察到冻结 N=600、公共配对数=2、两项 (point,lower95,upper95)=(0.4,0.2,0.6) 时 G2a 返回 PASS。

metrics.py 从同一 main_pair_rows 为两项生成分层配对 bootstrap，公共计数取 len(pairs)。statistics.py 以 len(x) 填入 EffectEstimate.denominator，零基线分支也带此计数。acceptance.py 的次项循环只比较点和区间。

## 输入 SHA256

- `docs/superpowers/specs/2026-10-03-rgbd-evidence-research-design.md`  `b8ddd92015caac9fc96c9682da1878b85445a7ed9d00c480a0edbac54b11bef2`
- `src/cloud_edge_robot_arm/research/acceptance.py`  `0b1cf4943b84868928d7101836c8a66af9b70dbc8350fab08a8c5d338b614bc6`
- `src/cloud_edge_robot_arm/research/metrics.py`  `c91ed03513f74983fe55f9349ab30945f9c4e22af08762b68a5e86004feee523`
- `src/cloud_edge_robot_arm/research/statistics.py`  `fd3d62f68b10603b3a25cf394f8aa82cb5ab4f8ab896e33d0ff13f49ab88ac95`
- `tests/test_research_acceptance.py`  `69f808a5b96d1bc2d865fb4307327751d02f973ec150c3d69d916bf9db193279`

## 实施与验收

1. 实施前复核开发基线及输入哈希。保留主线程原始失败记录，在基线上用正常 evaluate_goals(..., software_only=True) 固化最小 RED 和实际子项状态，再修改判定。
2. 仅修改 acceptance.py 的 G2a 估计量读取、判定和对应 acceptance 测试。对每项独立检查冻结 selected_n 是正整数、公共 main_paired_group_denominator 和该项 denominator 都是相等的整数，拒绝布尔值和隐式类型转换。先检查原始次项映射，再构造该项 EffectEstimate，以覆盖缺 denominator；主假设族继续原解析。
3. 完全缺席的指标沿用 NOT_RUN；已提供估计但计数缺失、超额或不足时该项为 INSUFFICIENT_EVIDENCE。完整计数下的零基线或 NA 区间沿用 INSUFFICIENT_EVIDENCE。对有效估计沿用 improvement_status，字节点阈值 0.25、惩罚 P95 时长点阈值 0.15，各需下界大于零。保留原分项和汇总优先级。
4. 用同一软件入口覆盖公共计数缺失、2、601、完整600但仅一个估计的计数缺失或为2（交换两项）。验证完整兄弟项独立出结果。两项均缺席沿用 NOT_RUN。分别覆盖完整600组两项通过、仅一项点值低于阈值导致 FAIL、下界为零、零基线 NA；取点值0.20和正下界时字节 FAIL、时长 PASS。
5. 回归运行 tests/test_research_acceptance.py 及既有相关生成器测试。复核默认 software_only=False 的正式结果仍为 NOT_RUN，G2、主假设族和校正结果逐项与原基线对照。封存 RED/GREEN 及步骤报告。

仅验证软件计数一致性。相同计数不能认证组身份或原始来源。物理、付费、正式运行及独立评分额度均为零。输入漂移或新根因时暂停。
