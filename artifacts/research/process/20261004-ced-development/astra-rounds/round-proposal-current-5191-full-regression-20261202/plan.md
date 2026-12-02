# 5191 项 Python 全量回归

gpt-6.2-astra · 仅计划

1. 固定 58ea9a5034385961c74cfd6d7249692da079eccf，已有 319 模块、5191 个唯一完整 nodeid，增量 68 passed/6 skipped。新建 0700 私有 current-5191-full-regression-01，保留旧失败与完整工作区。固定项目 .venv Python 3.12.3、pytest 8.4.2。记录解释器/依赖、git HEAD/tree、实际执行源 src/tests/scripts/configs/assets 及按测试读取的 fixtures、冻结清单与脚本哈希。可按 commit 生成只读归档核验所有已跟踪测试/包路径；已有成功依赖的忽略资产、软链、嵌套仓库、git 元数据和 repo-relative 引用须对真实原根逐项核实。优先从当前仓库根启动，归档作来源证明；不得令 editable install 从另一树悄悄导入。核 pytest/包 __file__，每片前后检查输入；记录当前非净工作区原状，不清理/切换主工作区或纳入无关改动。若冻结输入变更，保留已完成片，停止受影响片。

2. 在默认无凭据、无付费、无真机权限的原受限环境运行，使用隔离 TMP、模型控制/运行库和每片独占 --basetemp；按原测试允许本地模拟 HTTP/loopback，不给外网、真实 profile 或硬件设备。BIGSMALL_RGBD_INTEGRATION_ROOT 默认不设置。MUJOCO_GL=egl，LIBGL_ALWAYS_SOFTWARE=1；用完全相同子环境确认实际 EGL 软件 ordinal、GL_VENDOR Mesa、GL_RENDERER llvmpipe。上层 supervisor 对所有可能接触渲染的测试按 run_vector_wait.LOCKS 原顺序同时持有两个原 inode 的 flock(EX|NB)，锁忙等待，不能新建替代锁。先排查测试是否自身取得相同锁，必要时明确唯一持有者，避免双层重入死锁。默认单 renderer 和所有片串行；只有静态证明无 renderer、共享 DB、root 输出、CPU 资源争用的纯软件片才可并行，重型 UTC 独占。

3. 从仓库根 .venv/bin/python -m pytest --collect-only -q 输出抽取以 tests/ 开头且含 :: 的完整行，逐字保留参数标点。独立比较 5191 项与原清单集合、重复数和模块计数，写 current.nodeids / SHA。按首次出现模块顺序连续装箱，目标每片≤200项，保留模块整体；exact_row 和 projection 固定同一片，证明修复在合集有效。单独取出两个 UTC 精确节点 tests/test_operational_runtime_closure.py::test_local_new_schema_ignores_utc_jump_but_external_does_not[sqlite] 与 [memory]，分别单项串行，禁止重复分入原模块片。每一节点须恰属一个片，保存 selector 文件与哈希，登记全部片后启动。

4. 命令模板从原根执行绝对 .venv/bin/python -m pytest -q -ra --durations=20 --basetemp=<private>/<shard>/tmp --junitxml=<private>/<shard>/junit.xml @<private>/<shard>/selectors.txt。每片新目录、独立 stdout/stderr/exit，登记开始/结束 UTC、monotonic、子进程 PID/PGID、启动 argv 和退出状态；可由持锁父 supervisor Popen 并 wait，不以启动 shell 返回值当终态。每60秒看 PID/starttime、CPU、I/O、RSS、日志大小和剩余空间，不因 quiet 无输出停止。历史 UTC sqlite=1750.900s、memory=1885.990s，分别预留至少90分钟，墙钟预算不足时单独记未完成。普通片以历史慢项为基准监测；默认串行，支持数小时持续监督。当前可用约55 GiB；每片启动前保留至少10 GiB，降至5 GiB 时阻止新启动并有序保护当前证据。完整保留原件、每片 basetemp 和 JUnit，不做历史清理。如剩余不足，先只读审计空间并报告停点。

5. 在 pytest 只读观测插件中从 collection 和 runtest_logreport 记完整 nodeid、phase/outcome、skip reason、持续时间；将唯一 nodeid 加入 JUnit testcase 属性，或在独立核验阶段按实际 pytest JUnit 同规则建立无歧义的一对一匹配。插件不得调用/重排测试，先对已有小片确认不增删节点。独立 reader 逐片比较 selectors、collected ids、终态报告、JUnit case 与 exit；核 setup/call/teardown 多阶段为同一 logical node，复合错误保留，绝不能盲加 XML 元素数。全局 5191 键恰一次，明确 passed/skipped/xfail/xpass/failure/error/not_run，校验每个片与聚合总数、两个重型各有独立 JUnit 和时长，任何缺片/丢失 XML/重复/中断均不声明全量完成。默认数据两个 skip 单列并保留显式真实部署检查两个失败；原六个 memory skip 的 SQLite 对照须实际通过。其他 skip 如实分类，不能预宣全量只跳八项。非零留存原日志与真实 RED；新根因先 Astra，独立无影响片可继续。

输入及节点序列 SHA256 见 [plan.json](plan.json)。
