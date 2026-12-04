# Workbench 单笔启动前历史输入只读挂载恢复

## 已消耗与现场

发布 5e4f26c783272f19633c14fe9401f42c1e91f317 已完成四笔真实角色请求，双冷回执逐字一致。角色阶段关闭，剩余额度仅 Workbench 一个初始真实 PLAN POST。check 在任何新请求/拍摄/worker 之前，664 个运行源已匹配，在 setup 读取历史 run_stage.sh 的 SHA 时 ENOENT。父计划11个输入宿主 SHA 逐一复核全部相同。

## 最小挂载

私有 /tmp 原为空，新增10个原路径只读文件映射，精确表在 plan.json；旧 registered-plan 根共7件（run_stage、三个 launcher、名义报告和双冷），旧 owned-capture 根共3件（native_capture_workbench、双冷）。另一个项目相对 plan.json 已由 project ro-bind 覆盖。先创建对应空父路径，文件逐个 --ro-bind 原绝对路径至同一绝对路径；禁止将这两个旧目录整体挂载，禁止新增 vault、profile snapshot、数据库、secret、raw/response、历史结果目录权限。限 Workbench 阶段使用，不修改已执行角色链与 verifier，保留当前角色真实原件既有挂载。新增源和目标分别核 lstat 为非符号链接普通文件、inode/dev、可读、mount ro、sha256，namespace 内以原 ROOT / name 复核全部11件和664源码。任何额外缺失另案处理，不扩目录。

## 恢复次序

封存第一次 check.stdout/stderr；对新的 run_stage.sh 执行脚本另存/记录改前改后哈希，仅改隔离挂载列表。BIGSMALL_LAUNCH_LOG_SUFFIX=-mount02 全程写独立 stdout/stderr/exit，预检确保目标成果文件不存在，禁止覆盖或删除。先以 workbench/check 同一真实网络封隔做 zero-provider check，证明 stdout/exit、单次synthetic POST、拒后续/旁路。再按父计划 workbench/vault、queue-dry-02（seed 2026120521）、独立 cold/check 后才允许唯一 paid-once seed 2026120522；没有第二笔尝试。role/paid 与任何预算/asset 重跑均无需要。

## 相机前风险

复核新 launcher 的 source-only witness 与已成功 queued-03 witness：真实独立 events SQLite mode=ro/query_only，必须在进入原 recorder.capture(source_only=True) 之前读到唯一 TAKEN，核 claim/hash、captured 尚空、原 job/lease/episode、已登记 seed/真实 reset，分别记 CLOCK_BOOTTIME；核 before/after 均120步，原 release 保持零普通技能。不能让初始普通相机在还没有 claim 时读取该行。当前新 wrapper 未显式检查 captured is None 和 seed 相符，先用冻结生产类型约束和既有真 -03 证物作离线对照，必要时只在独立诊断收据补证，不弱化准入。queue-dry 的 loss 阻断在采用前，不能声称其已验证 stale 分支拍摄。post-return 等待在 provider 线程，须在免费控制中核 job/lease 读、取消、独立时钟和低余量时不等待；不得在拍摄回调临时创建允许动作的 owner，失败原样停。原 actor 仍须两处10秒验证，原5秒 local window/lease/任何安全拒绝独立生效。修复本轮仅隔离挂载，不重签证据、不外呼。

10个精确挂载项及原件 SHA256 见 plan.json。
