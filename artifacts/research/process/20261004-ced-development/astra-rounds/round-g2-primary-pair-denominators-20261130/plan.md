# G2 主项配对分母修复计划

基线 `39848876c88e1acf91733344d3074fa80416a6ea`。

## 原始失败

主线程已复现三个独立误收。冻结 N=公共配对数=600，安全两臂均已分配且已知600，远程计数1200/1200。一次只把 G2_REQUESTS、G2_SUCCESS 或 G2_SAFETY 的 denominator 改为599，三次软件 G2 仍 PASS；三项均600的对照 PASS。实施前保存原输入、逐次实际输出与 SHA，再用正常 evaluate_goals 入口固定 RED。

## 生产者口径

公共计数取 len(pairs)。metrics 主分析按场景 group_id 配 B0 和 JOINT，重复同臂基组会拒绝并要求显式分层种子分析。成功及安全以一组一对二元结果作 paired_binary_effect；请求 bootstrap 按基组聚类，在同层同物理种子和网络日程配对后汇总，重复种子仍在簇内。因此每个效应 denominator 均应为独立配对场景数 N，1200 是两臂记账的 episode 总数。

## 修改范围

只修改 acceptance.py 的 G2 软件主项与对应验收测试。先验证冻结正整数 N、严格整数公共计数及各原始映射的严格整数 denominator==N，再构造对应 EffectEstimate。按项叠加既有远程和安全来源记账门；计数缺失、非整数、少于或多于 N、效应缺席时隔离该项，保留原因和所见计数。公共计数不合格时三项均不可用。

## Holm

在 holm_adjust 之前屏蔽不可用主项的原 p 值，按现有缺失规则以1.0补位；保留原五项、次序与校正算法，G3/G4 原始值及准入规则沿用原实现。对每个错项比对独立调用 holm_adjust 的完整五项结果，包含同族有效项的校正结果。避免仅在最后拦截 PASS。

## 已知失败

完整独立证据可决定 FAIL。分别验证有效请求点值低于30%且区间已定义、有效成功点差小于零、有效成功单侧上界≤−0.03、有效安全单侧下界>0.01 时，另一项错 N 仍 FAIL。错项自身的负值或越界不得贡献 FAIL；其余项合格但无已知失败则 INSUFFICIENT_EVIDENCE。只有三项及原记账、观测差、区间和 Holm 全部通过才可软件 PASS。

## 验证及边界

在原软件入口对三个错项作独立参数化 RED/GREEN；另验600正控、缺 denominator、601、布尔/浮点计数、缺效应、公共计数错误、有效 N 下未定义估计、已知独立 FAIL、默认正式调用 NOT_RUN，及 G2a 回归。核对输入 SHA 后仅运行 tests/test_research_acceptance.py 与 tests/test_research_statistics.py。本轮验收限软件；正式、物理、独立评分和远程请求均零。保留原件；输入漂移或新根因时停下复核。

## 输入 SHA256

- `docs/superpowers/specs/2026-10-03-rgbd-evidence-research-design.md`  `b8ddd92015caac9fc96c9682da1878b85445a7ed9d00c480a0edbac54b11bef2`
- `src/cloud_edge_robot_arm/research/acceptance.py`  `ab27724962ee31f2ae2ef5f9ef7e3e30dab04f73c82b3f25788383445833e2db`
- `src/cloud_edge_robot_arm/research/metrics.py`  `c91ed03513f74983fe55f9349ab30945f9c4e22af08762b68a5e86004feee523`
- `src/cloud_edge_robot_arm/research/statistics.py`  `fd3d62f68b10603b3a25cf394f8aa82cb5ab4f8ab896e33d0ff13f49ab88ac95`
- `tests/test_research_acceptance.py`  `8a642076cab20b2b946a0cf7e6c4f3e127d4174d89ab2f9b2791583a831f3e29`
- `tests/test_research_statistics.py`  `a9b9d2eb6d076a9ada20175be77f1dadb8e1ea83a9a92c441fe1cedaa8e4121a`
