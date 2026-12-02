# 密封虚拟路径下的真实角色拒绝与独立分支续测

GPT-6.2 Astra，2026-12-03。输入和失败原件 SHA256 见 plan.json。

1. 保留03普通正控与两ZIP、生成入口和honest的断言原件。原代码先执行真实 compile_pilot_scene 并成功核对984576冻结XML，随后生产 verify_role_probe_evidence 返回非可用或scope不符，在后续默认root比较前停止；精确归因须基于真实返回的 available/scope/errors，不从断言推测错误文本。

2. 在全新私有监督目录单独启动一次 -I -B 无网络、无凭据、共享原 seal 生成字节的 honest 诊断，使用原 ProjectFinder、实际生产 verifier 与同一 NOMINAL 路径。先保存真实编译XML SHA、scenario SHA、module/member/source/compile/exec及调用状态，再记录 verifier 返回的完整 errors 与 available、scope，保留原始结果私有，不发布 wire/端点/密钥。解析异常与正常 unavailable 分开。不得替换 verifier、修改ROOT、改文件位置使它成功、从普通回执复制成功报告、或令 role/worker 绕过其拒绝。若已独立取得同一诊断且有完整输入/进程及返回证据，固定哈希后复用。

3. 重新核对03两个已完 ZIP、plain-a、生成入口与恢复针脚，禁止重复 pack 或已完成 plain-a。使用新监督者让仍未执行的预登记子项逐项调用原 probe_scenario_successor 独立子进程；复用其已生成入口、父级传入的sealed fd，输出原生期望的03新文件名或经严格配对的独占新目录；同一标签只能有一个规范回执，启动前确认不存在，禁止覆盖失败/成功文件。每个子进程的 argv、pid、stderr/stdout、exit 和输出哈希均入监督清单。honest拒绝只终止它的角色分支。

4. 复用已成功的logical-a及独立监督三件，不重复执行；按原计划完成logical-b、反序仍未做的plain-b、logical-native只读预检和系统调用轨迹、私有换路ordinary/sealed与runtime/preloaded/bad-source/descriptor/wrong-generation/missing-member原反证。逻辑__file__约束、普通来源替换应拒绝、实际生产角色校验、完整热点源码字节及原成果门均不放宽。未归档外部研究脚本与磁盘路径读取显式报告。某分支失败保留，不冒充执行过后续分支；新的独立根因另立计划。仅全部所声明范围满足父计划时判相应范围成功。无物理、SQLite任务、云或真实费用。

5. 已取得独立 honest-verifier-diagnostic.json 并固定原件哈希。实际 available=false、scope=NOMINAL_PROBE_ONLY，errors 为 role probe unavailable: ValueError: reconstructed nominal role probe gate rejected source/settings/wire；到拒绝点实际记录50个密封模块。此错误覆盖多个校验条件，不能进一步归因为其中某一条件。复用此独立结果。
