# R399 与 R413 队列的新尝试

gpt-6.2-astra · 仅计划

1. 保存 session 48563 / chunk 79c6cb 的实际回执，退出137；本次 poll 返回用时不能作为 launcher 总运行时长。原两条日志均零字节，原独占目录为空，无 EGL preflight、pytest start、JUnit 或 shell exit 文件。此证据只认定启动未留下测试终态，不能归因 OOM、外部 kill 或旧的首次失败，不能把缺失的 .exit 造为137。原目录保持原样。独立已通过项目不再运行；当前组合为5173 passed、14 skipped、4 failures。

2. 旧 runner 的 run() 固定 DEST 且 mkdir(exclusive)，脚本 __main__ 直接调用 run()，源码没有 --existing 或 --output 参数。只准新开发启动适配器选择固定新私有 current-5191-full-regression-historical-fixtures-02，复用原 verify_inputs、locked_renderer、replay、historical_environment 和 CONTROLS，禁止改原物理规则/测试。先验证新路径及新 launcher receipt 不存在，再独占创建0700目录。使用此前获准的稀疏只读源 bwrap + --unshare-net，仅 lo、无凭据/硬件/付费，持久化新 mount 映射和监控 sidecar，真实 PID/start/PGID、原解释器、磁盘余量和源清单复验。使用新 queue 记录名 historical-fixtures-03.*，保存 start/stdout/stderr/真实 exit；不要复用旧空目录或launcher日志。

3. 两个原锁 inode 分别为58894551和56235981。先查看无旧任务仍在，复核 dev/inode、同一 namespace 和锁路径；曾观测空闲仅为当时快照。运行方按原顺序真正取两把原锁，校验 MuJoCo 软件 EGL 设备与 Mesa llvmpipe 后才开始；锁冲突记录持有人/等待状态并串行，不重建锁或抢占。保留 parent 全程收割和可信外部进度监控，不因短时间无 stdout 重复启动。

4. 精确组只有两组共4节点：standard-02 的三个 R399 direct children（memory/sqlite recovery、native MOCK 队列）使用原审计目录加已哈希项目绝对根的 PYTHONPATH；standard-03 只有 R413 guarded no-render，使用每阶段全新、非链接0700空 R413_STAGE_DIR。沿原顺序02 exact→02全187→03 exact→03全184，每步新 DB/vault/basetemp/selector 并记录阶段终态；exact 或前置失败封存，不自行再次启动。核02三子进程真实回收无超时；03 exact/full 分别独立读取 actual-diagnostic/preregistration、allocation、operations、clock、guard与 result：真实两次 PHYSICS END、零 CAPTURE、按序拒绝 expired_command/expired_step/closed_step、主次异常空、qualification UNKNOWN、full_horizon_producer UNAVAILABLE。区分本地仿真诊断与正式证据。

5. 独立冷读原 source pins 和新结果，四个分支要求 exact3、187、exact1、182 passed+原两项真实数据默认 skips，exit0、JUnit、phase 与原 selector 全量一一对应。完整片02/03作为单一替代来源，exact 不叠加；总数在其他原件仍核准的条件下应为5177 passed+14 skipped=5191，未验前保持5173/14/4。保留此前所有 RED、exit137及无 shell receipt 的区别。

原始 session 终态、空日志和执行输入 SHA256 见 [plan.json](plan.json)。
