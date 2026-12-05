# serial 4 无全量跟踪的独立影子重放

serial4 原 discovery-a 在全量 open 跟踪中达到 worker 原120s期限，episode 已保护停机，commands 叶未发布。discovery-platform 的54个规范候选包含44个新增映射；该离线清单只作对照。已安装包归属、本机摘要均不能独立建立可信归档链。

一次新影子 A：用原 Python 环境运行未改 launch_native_diagnostic.py AREA PROJECT FRESH_RUN，不传 --trace；该开关只移除 strace 前缀。新空输出根名供归档，核原签名入口及 lane 参数使用不改变实验条件。启动前检查同一序号、generation、公钥pin、签名有效期及所有原件 SHA；原签名过期则停止，不伪造时钟或重签为 serial4。保留原 --remount-ro、隔离网络、llvmpipe、两锁、120步 settle、冻结984587回包、真实 owner/lease/clock 与120s期限、宿主175s supervisor、零普通命令和外呼。禁止挂载 discovery-platform 替代 /metadata/platform.json。

直接保留 stdout/stderr、host.wait、真实 job/lease/SQLite、case/episode、commands、物理/raw/timing 及 finally 写出的 native-load-discovery；按当次实际存在的叶逐项列大小/摘要，缺项显式记缺。核 trace_selected=false、是否原业务返回、是否后续 loaded_closure 拒绝及首拒。若先因120s或其他业务门失败，保留其顺序；若遇未登记路径，原校验须拒且记录名称。不能从缺少 strace 推断无其他 native 数据打开。两独立冷读从原件重算可观察边界。此单臂耗时只能描述影子重放；无论退出状态，不能成为已准入平台、配对A、B或正式结果。

发行链另轨逐件对照实际 dpkg 归属、版本、架构、正规路径/dev/inode与SHA。对报告缺本地精确包的 libegl-mesa0/mesa-libgallium 25.2.8-0ubuntu0.24.04.3、libnvidia-gl-595 595.99.02-0ubuntu0.24.04.1，从可信 Ubuntu 历史快照核 InRelease 签名、Packages 哈希、精确版本 .deb SHA 与提取叶字节。保留快照时间和当时有效性证据，不用近似版或目录准入替代。未取到则该项仍未核实；新平台索引和新签名继续沿父轮单独审批、完整A后才谈配对。此次仅制定计划，无下载、业务或云调用。

## 输入 SHA256

- `04e1383a56a212c76104ab0638e2b2425a05fc428fe20051c1d83329125c82df`  `/tmp/bigsmall-b0-native-release.0declK/discovery-platform.json`
- `f208a126ccabd227719f75333d5c602f966be59dd0b7d6ca2e74e50f200fe49b`  `/tmp/bigsmall-b0-native-release.0declK/public/release.envelope`
- `ac7ac222075c6da5e73d93b2f43d3332d0fe34b04566b9c49e5d2f3acd957c01`  `/tmp/bigsmall-b0-native-release.0declK/public/release.signature`
- `a3a89555ab6a32544cc2d835f69e9566d295ceb3e3c5f31a61c9d6bcc281f182`  `/tmp/bigsmall-b0-native-release.0declK/public/publisher.raw`
- `be3f26bced92d06314b58ffa872d03af652b2a0902a3265391f17c4706314a63`  `/tmp/bigsmall-b0-native-release.0declK/public/inputs.json`
- `daa696d0fe31cb1ac51c442e5ce3f07b20f5cfceb247922b14538628687b2d4c`  `/tmp/bigsmall-b0-native-release.0declK/cold-a/platform.json`
- `fe31bf53e4cf6c500a3f9e5af9cc7db136e05d338fa9bc4ec980a3310cfb703a`  `/tmp/bigsmall-b0-native-release.0declK/cold-a/manifest.json`
- `50036324070e5e35477699ad5bd193e8003765d5194c04c76375000fe53654d6`  `/tmp/bigsmall-b0-native-release.0declK/cold-a/role-profile.json`
- `541c45be274e9201f452eee7ca2954614c7717de58a887188f1557962bfc1012`  `/tmp/bigsmall-b0-native-release.0declK/native-signature.json`
- `a7aa8ac38bdebacd0e861dc81152286f1bfe70b01559b62e59177454f2e4eeab`  `/tmp/bigsmall-b0-native-release.0declK/preflight.json`
- `2f2291927f22dd11ef559b2460ba8fa874a539c825fb1f967233b4239cc2d349`  `/tmp/bigsmall-b0-native-release.0declK/tools/launch_native_diagnostic.py`
- `579ed1401e68bf8e0f92743af161d5a5576a64cdff679ad47e764d0451a82661`  `/tmp/bigsmall-b0-native-release.0declK/tools/verified_worker.py`
- `924c194e78e42dbee0bc7817188dc83dbf589a7b353ab048849fe8354af60d28`  `/tmp/bigsmall-b0-native-release.0declK/discovery-a/host.json`
- `a20127989e47c097aff0fe75e701744e1a59604843dbeff4f9c43197dc61708d`  `/tmp/bigsmall-b0-native-release.0declK/discovery-a/stdout.jsonl`
- `bf324b090a6221e87a03faac77ab3991f1cc5e876cfaa29bb8bc5c7ea116b133`  `/tmp/bigsmall-b0-native-release.0declK/discovery-a/stderr`
- `3e4ea31c58ea1faa0b33b0d39b748ccd393cf52793f5e676e94913306bf16d3d`  `/tmp/bigsmall-b0-native-release.0declK/discovery-a/native/case/episode.json`
- `2e25d9e954d4f2620915a4621c45d8148e91846ad1b06388d35383a594a51140`  `/tmp/bigsmall-b0-native-release.0declK/discovery-a/native/native-load-discovery.json`
- `5564e0cf8de6bb40a94107b89fcabe8238a9e2c208ef2ae675d08a494b9a976e`  `/tmp/bigsmall-b0-native-release.0declK/discovery-a/native/sys-open.trace`
- `2eccaa8609dec9950fac16b966fcfa13961176efd1e0fe36937092fabda7233d`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-discovery-trace-timeout-platform-20261205/plan.md`
- `f7c9ce4842ea2c125ca14e3612fbc6a9fa6e2569832922e2ae394d0b44f6b84c`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-discovery-trace-timeout-platform-20261205/plan.json`
