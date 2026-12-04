# 已付费 Workbench 终态的 SQLite 私有副本冷读

## 真实失败与归属

唯一新业务已付款一次，角色资格另四次；保存原 transport/outcome/票/terminal-snapshot/v4，尚待最终双冷读。cold-a 第一次失败在 verify_0522_controls→seal→capture_source，对 simulation/events.sqlite 的第一次 SELECT 抛 sqlite3.OperationalError。run_cold.sh 只读绑定 readable；两个数据库目前均无 WAL/SHM 兄弟，文件头版本见下。这里是已证布局，究竟由辅助文件创建失败触发，须用相同 SQLite 版本、相同只读 mount 在测试副本对照，禁止改判原 API/图/物理。

## 最小单变量

新建私有冷读 sibling，原 generation 所签的 launcher、角色路径及 raw 输入继续逐字验证，新的读者及新 launcher 单列 SHA，禁止替换冻结文件。优先保持 seal()/两个 mode=ro SELECT 原代码，通过新启动器为 legacy 读取专设精确的私有工作目录：从已封存 simulation/jobs.sqlite 与 events.sqlite 各自复制整个真实存在的同名 -wal/-shm/-journal 家族到 0700 新目录；按普通文件、无链接、长度/哈希、无 writer、复制前后同清单检查，不伪造缺失旁件、不复制 profile/vault。使用新 sibling seal 的可选本地 db_root 或等价窄入口，两个旧查询只指向各自副本；原 raw/media/graph/terminal-snapshot、角色配置、收据仍在原只读 capsule。读取用原 mode=ro 与 query_only，允许 SQLite 在私有父目录按需创建临时索引；如确需 recovery，沿既有已审临时副本恢复工具，仅对副本操作并记录。不得用 immutable=1 跳过非空 WAL，不通过 catch 直接置为成功。

## 对照与两次冷读

在断网、无 credentials、原限额下验证小 WAL fixture：仅在 WAL 中提交的行必须检出；丢失有登记的 WAL、摘要错误、来源路径混用均须拒绝。用新的 cold-sqlite-copy-a 与 -b 路径，各起全新 namespace/解释器/独立终态副本和私有临时 SQLite 家族。沿原启动 argv 和相同 source/cwd/role yaml、EGL/时钟政策、清空环境且禁止 paid、独立 netns。取开始/结束源和旧 cold-a 文件 SHA、完整退出与 stderr；比较两份规范化结果与源码/代际/时间、独立 worker-source + 两库 terminal/nonce、真实一笔业务返回、TAKEN 在 camera 前且唯一 CAPTURED、六阶段 owner 生命周期、逐原件/帧校验及独立物理 verdict；不能只用退出码或 graph 状态掩盖 legacy 失败。每个验证类别保留自身状态；物理放置成功须独立证据。若再失败保留新 raw 和拒因，另轮处理。

## 预算与隐私

不再开云、申请角色、入队、捕获、积分或重启运行。新路径只保留私有必要证据；公网交付只给 hash、状态与计数。禁止读取/输出凭据、原 wire body、nonce 等隐私正文。本轮只写计划，未启动任何读者或业务。

## 数据库文件头和旁文件

{"events.sqlite": {"size": 2912256, "sqlite_header_write_read_versions": [2, 2], "wal_present": false, "shm_present": false}, "jobs.sqlite": {"size": 159744, "sqlite_header_write_read_versions": [2, 2], "wal_present": false, "shm_present": false}}

## 输入 SHA256

- `ca500fcebf11fff8199ec8fea7c300361e04b0f01e27271c0778fc89ad12c64c`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-v4-workbench-live-source-20261205/plan.json`
- `f4cef799ad008a49520fcac81bf4be02ae3b8ed6a9b11888c32a968c74ad639b`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/cold-a/stderr`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/cold-a/stdout`
- `24eca3cb9cd572a4fc3cdfb9a6c13bd3cceea5e6d6c9169bec7bbbf1fef3bbf9`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/run_cold.sh`
- `f8303d3bfa6e1a4262480081ca7b71a755e2e4f305613303c7a67ff0b6af8a8b`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/launchers/read_live_capture.py`
- `92d429712a3cbe06497abd3fb649ee0427d98539d92d90eeb0715437baff16d9`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/launchers/seal_refresh_frame.py`
- `5857394b6b99abad72ddc4c08bf92c908816d9f9d5ec78f62677c1491a5cc0f1`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/launchers/live_generation.py`
- `93e22c798eec21ef93f90d21e38e77e75337a84be99be467abc38ab74e181e7a`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/frozen/generation.json`
- `d2f069a4d008f1bcd5d15784ba2706f7ffda9766ef4e13552e215e25772bb450`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/frozen/live-runtime.json`
- `f7d8a10725882c6bf468696599cabacc06fdaeb4c464162945da0b1ea4c35b21`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/frozen/preregistration.json`
- `c000ccd376bb7f86a733285e8d2308c97939db47e2fa6c743385172211e398b8`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/frozen/role-runtime.json`
- `aa9081b5f0ed83fadd2b8a0db866ae33407834ae7c1838a93740edf172758d75`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/role-evidence/cold-a.json`
- `aa9081b5f0ed83fadd2b8a0db866ae33407834ae7c1838a93740edf172758d75`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/role-evidence/cold-b.json`
- `24cef31b5d3994960ef299c3c9bcfcd4f9877f743b6b647eadb78ac8effa37a4`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/role-evidence/nominal/probe/role-probe-report.json`
- `5f08c423d303e9ad36cb5bf6e07d1f2aec4f048b7beb024e44a20ec9b215f17c`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/workbench-evidence/paid-once/outcome.json`
- `4792b526c52fb055b5c1fb648d617eb89c96bf59dc14290eb887e684e6a3df63`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/workbench-evidence/paid-once/transport.json`
- `38faf94558e2a78733ec30aa5908990a632bd928d8313c1dbe2d1fd087d3d240`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/workbench-evidence/paid-once/capture-only-witness.json`
- `c9b55d9af56a0688a63dbcccd6457889deddfcd07f1c979c7df262e071ff56d0`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/workbench-evidence/paid-once/frame-age.json`
- `4cd5c07817f4dcc67a9e4674ce7976e41b5be04cd25fcefc241e54f475641118`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/workbench-evidence/paid-once/terminal-seal.json`
- `7560beec73f9a2769951a8cfbdf201223681763d65b1f20490fc47f92cb3fc03`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/workbench-evidence/paid-once/queued.json`
- `38faf94558e2a78733ec30aa5908990a632bd928d8313c1dbe2d1fd087d3d240`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/workbench-evidence/paid-once/terminal-snapshot/capture-only-witness.json`
- `b6afd5b1604b85426175917c624f84dbfbb2c082ed03ebe790aab5afd5954f2c`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/workbench-evidence/paid-once/terminal-snapshot/events.sqlite`
- `a445355253ee8e15c31c76d9655078dabb32b7e10648203eff856812d151f35d`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/workbench-evidence/paid-once/terminal-snapshot/jobs.sqlite`
- `c1e4113ff5ed8f5587f94e3f2c8c5b2acbca68c717070eee002b36b6fa930ee3`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/workbench-evidence/paid-once/terminal-snapshot/terminal-binding-receipt.json`
- `b6afd5b1604b85426175917c624f84dbfbb2c082ed03ebe790aab5afd5954f2c`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/workbench-evidence/paid-once/simulation/events.sqlite`
- `a445355253ee8e15c31c76d9655078dabb32b7e10648203eff856812d151f35d`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/workbench-evidence/paid-once/simulation/jobs.sqlite`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/workbench-evidence/paid-once/simulation/jobs.sqlite.publication.lock`
- `b6afd5b1604b85426175917c624f84dbfbb2c082ed03ebe790aab5afd5954f2c`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/cold-a/readable/simulation/events.sqlite`
- `a445355253ee8e15c31c76d9655078dabb32b7e10648203eff856812d151f35d`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/cold-a/readable/simulation/jobs.sqlite`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/cold-a/readable/simulation/jobs.sqlite.publication.lock`
- `988d3e14d8becb441d184ef2239873a1e1c6cef4f466f9639d5b01cbd87080b8`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-bd00936f3e66/rgbd-attempts/lease-172f3e64a3e046fd/raw_episode_v4/manifest.json`
- `a0807ad02db0c04cf10b4304e63a13e19217d60beeeef495d6a016948f72aac9`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-bd00936f3e66/rgbd-attempts/lease-172f3e64a3e046fd/raw_episode_v3/allocation-ledger.json`
- `272e80bd79ec3300a8bba4b239bfd57796417de400476338e806e1389147314d`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-bd00936f3e66/rgbd-attempts/lease-172f3e64a3e046fd/raw_episode_v3/raw-artifacts.json`
- `6b6f61bd49540bd90abc31a7502f5dd9292adb92afe00b34ea653fb0e90f8dc8`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-bd00936f3e66/rgbd-attempts/lease-172f3e64a3e046fd/raw_episode_v3/raw-consistency.json`
- `5ba693fe2ef32f30d713a9482d2ea7b5dd5c8a946aef277adc1d1bbfbfd7e5a6`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-bd00936f3e66/rgbd-attempts/lease-172f3e64a3e046fd/raw_episode_v3/raw-envelope.json`
- `c4128ffee5b15a4d01c4a5a6f56aaaf5622cd83205ec37cd2d35f992391cc524`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-bd00936f3e66/rgbd-attempts/lease-172f3e64a3e046fd/raw_episode_v3/raw-records.json`
- `d6b3aa9b10350a189f1334c8ae9a15b836aad08f7d2aca0e5a16bb319a76cd0e`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-bd00936f3e66/rgbd-attempts/lease-172f3e64a3e046fd/raw_episode_v3/worker-source.json`
