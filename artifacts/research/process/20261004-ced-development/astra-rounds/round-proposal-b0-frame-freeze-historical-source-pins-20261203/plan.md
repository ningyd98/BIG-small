# B0 历史来源的 Git 原件验证

GPT-6.2 Astra，2026-12-03。固定提交 59fbb62bdfd8596ac81bd8190797d940c78de3d8；四处清单差异、三项 blob ID、实际输入 SHA256 见 plan.json。

1. 原 register 在 qualified_role→vector.verify_inputs→old.validate_inputs 失败。完整四份清单逐项复核，在两份 manifest 共发现四处，涉及三条历史路径，确切清单名、路径、Git blob ID、原始 SHA 和当前值见结构化表。失败发生在取锁及创建 native 目录前，首次 launcher、日志和已签四次真实名义 wire 全部保留。

2. 仅在新私有 successor 的历史输入核验内按（清单绝对身份、相对路径）精确命中四项。先验每份 manifest SHA；使用 git --no-replace-objects rev-parse COMMIT:PATH 检查固定提交对象路径与 blob ID，cat-file -t 必须 blob，cat-file blob 导出原字节后计算 SHA256 与旧清单原值比较。其余每项仍对原 ROOT/name 逐文件读并哈希。禁止更改 ROOT、git checkout、通用 digest 注入或改旧计划/主树文件；原历史 authority 返回结构和原输入计数均保持。在实际调用栈之外的 profile 私有 SQLite 夹具不替换。

3. 仅增加私有薄入口，保留原失败运行器原字节。离线输出逐项依据、原件、计数和判定，核验混用清单名、更换 blob/提交路径、错针脚、其他未豁免成员变化等私有负控均拒绝。所有当前 worker 源校验继续使用实际隔离候选和普通 pin_worker_source_inventory 重新读完53项，不能用历史 blob 代替当前源。

4. 重用现有四次真实 Sol 原始结果与双冷读，复核当前 claim、报告、wire、名义包与候选来源绑定；不再付费。源检查通过后以新日志承接原 register 和一次启动标记，正常取得原锁、原几何门、原时标与原验证链；只授权原计划的一次原生 trial，不额外重跑、不覆盖旧失败。如发现其他原件差异或已消费登记，先保留并停止，不扩展例外。
