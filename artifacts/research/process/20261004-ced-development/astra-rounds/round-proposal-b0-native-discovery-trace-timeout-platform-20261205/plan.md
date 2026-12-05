# 原生发现臂的期限与平台依赖复核

serial4 discovery-a 为完整 open strace 下的来源发现臂，outer_timeout_taken=false、exit1。真实软件EGL/相机与SQLite已进入；episode 记 MODEL_TIMEOUT、SAFE_STOP、零普通动作，WAIT约5.658333模拟秒/118.466墙秒。run_pilot_visual_worker 在 episode 后第768行 owner.check_active 因原120秒期限抛错，后续 commands.json 未发布。保留物理/保护证据及23MiB跟踪，不补写终态叶，不把性能差额全部定量归于 strace，不将该臂计作配对 A。

复核终态116个常规文件映射；JSON单列44个已观察但不在原平台索引的 /usr 绝对路径与 dev/inode，均为待审而非许可。独立逐条解析冻结 trace 的成功 open/openat（正确区分目录、ENOENT、已恢复的调用及相对 dirfd），对照模块/映射、真实成功读取的非映射 EGL vendor JSON 与 Mesa drirc 配置。目录枚举只证访问，不能给整目录授权。每件建立类别、原请求名和正规目标、必要别名链、同一实际只读挂载的 dev/inode、当前SHA和大小；原 trace 无 inode 的数据叶须新轻量回执绑定，不能追认原 inode。

逐件核安装包名、版本、架构、文件所有权及可信发行版签名索引→包归档→该文件字节链；仅 dpkg -S 或宿主当前摘要不足。外来驱动无经授权可核来源、漂移、错误映射、未索引成功读取均停在发现阶段。路径前缀、目录通配和自动接受扫描结果一律禁止。冻结确切新增名单与保留原平台项的差异，两冷构建复核，更新平台索引及工具 SHA，采用新测试发行序号（>4）、新激活与签名。保持 serial4 所有原件、原 CACHE_PROBE_MISS 分类及普通文件、映射身份和只读检查。

新独立 A-only 在同签场景、同984587冻结 legacy 回复、实有 llvmpipe/两原锁、120 settle、原SQLite owner、原逐项source守卫、无网和120秒限额运行。禁用全量 strace；只保留限额内轻量打开事件、可区分成功的返回证据、模块起源及 maps；必要时分阶段快照覆盖短时加载，单独说明未能观察的 native 数据，不能把 Python audit 预开事件当成功或遗漏当闭包。正常负向任务预期可安全停机且原 worker/外层完成、真实后置 commands 等必需叶和零普通技能；区分业务拒绝与主机/worker异常。记录实际时序与证据开销；如仍超时保留失败，不能调时限。

负控包含已索引错SHA/错inode、相邻未签文件、错误包版本、可写子挂载、旧签名配新代码及未审动态加载。独立两冷读对照完整包/文件清单、真实加载与原始终态。仅该 A-only 闭包、正确终态及父计划全部前置通过后，另登记同签新配对；本轮不启动 B、不申请云或实体设备。

## 输入 SHA256

- `924c194e78e42dbee0bc7817188dc83dbf589a7b353ab048849fe8354af60d28`  `/tmp/bigsmall-b0-native-release.0declK/discovery-a/host.json`
- `bf324b090a6221e87a03faac77ab3991f1cc5e876cfaa29bb8bc5c7ea116b133`  `/tmp/bigsmall-b0-native-release.0declK/discovery-a/stderr`
- `a20127989e47c097aff0fe75e701744e1a59604843dbeff4f9c43197dc61708d`  `/tmp/bigsmall-b0-native-release.0declK/discovery-a/stdout.jsonl`
- `3e4ea31c58ea1faa0b33b0d39b748ccd393cf52793f5e676e94913306bf16d3d`  `/tmp/bigsmall-b0-native-release.0declK/discovery-a/native/case/episode.json`
- `025e033f0d5f9ff1f284e08b37e5ca7496ef850fce6b6025fea35e7152038ae2`  `/tmp/bigsmall-b0-native-release.0declK/discovery-a/native/case/physical-outcome.json`
- `bcf5977442c5eb9dc59a4eef97b8631e1b303ecec3256ae3ad59392fc8d680a3`  `/tmp/bigsmall-b0-native-release.0declK/discovery-a/native/case/pilot-worker-source.json`
- `2e25d9e954d4f2620915a4621c45d8148e91846ad1b06388d35383a594a51140`  `/tmp/bigsmall-b0-native-release.0declK/discovery-a/native/native-load-discovery.json`
- `5564e0cf8de6bb40a94107b89fcabe8238a9e2c208ef2ae675d08a494b9a976e`  `/tmp/bigsmall-b0-native-release.0declK/discovery-a/native/sys-open.trace`
- `daa696d0fe31cb1ac51c442e5ce3f07b20f5cfceb247922b14538628687b2d4c`  `/tmp/bigsmall-b0-native-release.0declK/cold-a/platform.json`
- `f208a126ccabd227719f75333d5c602f966be59dd0b7d6ca2e74e50f200fe49b`  `/tmp/bigsmall-b0-native-release.0declK/public/release.envelope`
- `ac7ac222075c6da5e73d93b2f43d3332d0fe34b04566b9c49e5d2f3acd957c01`  `/tmp/bigsmall-b0-native-release.0declK/public/release.signature`
- `2f2291927f22dd11ef559b2460ba8fa874a539c825fb1f967233b4239cc2d349`  `/tmp/bigsmall-b0-native-release.0declK/tools/launch_native_diagnostic.py`
- `579ed1401e68bf8e0f92743af161d5a5576a64cdff679ad47e764d0451a82661`  `/tmp/bigsmall-b0-native-release.0declK/tools/verified_worker.py`
- `e43105afca4563d1d3e0c586dcc5fde12e83ecd646adb7e08059c9b3017f038e`  `/tmp/bigsmall-b0-native-release.0declK/tools/sign_native.py`
- `b098c6277a24eceafc5b3669a70228b5c69316900660bb3929e82513017623ff`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-immutable-release-native-wait-20261205/plan.md`
- `384e28ea0ac6f8877670d5d96a54b1eb435a323622eeaecd2e0b0173f11a8a64`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-immutable-release-native-wait-20261205/plan.json`
