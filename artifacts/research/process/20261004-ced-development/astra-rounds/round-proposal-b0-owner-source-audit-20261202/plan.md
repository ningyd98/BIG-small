# B0 原生角色来源核验的独占成本

作者 GPT-6.2 Astra。

1. 新原生种子 984569 两份冷读均退出 0 且 SHA256=e704efc4bcc7f1b5904707a927395073440b70d54a0604b80786e289f17fb930。实测八步 394.090901 ms，角色源整组独占 185.765006 ms、18 个 _validate_role_sources，lease_owner 81.269535 ms、other_guard 52.014145 ms；CAPTURE END 27.338 ms。旧 984568 对应源组 145.250538 ms。独立新场景/运行树，不把差值归因某一改动。即使在这份冻结轨迹中算术上扣掉全部 source_files，其他独占仍有 208.325895 ms，超过 33.333333 ms。此数是现场分项和，不等同关闭守卫的实验或所有运行的下界。

2. 先离线复算 18 个角色 span 的 wall、CPU、父调用/物理步、相位、相对路径深度、各项分布，对比旧 18 个跨度；分别核查两个绑定根的实际可比较性。984569 每次 _validate_role_sources 包括两个 root.resolve、bundle.digest、binding.evidence（含重复 bundle digest/evidence、edge evidence、device hashes、edge policy 转换）、limits/policy/config 摘要、15/5/13 角色清单的成员一致性以及一次 pin_worker_source_inventory 对所有 53 个原路径逐次查验文件。区分纯内存多次构造与真正磁盘读取，不把角色清单重叠误算为重复打开第三方文件。保留 Python/包/资产/脚本类别、数量与输入字节，若实际无第三方文件明示。18×53=954 为代码路径预测，先与有证的实际次数分列；只在计数控制实际观察到的边界上报告次数。

3. 准备可立即运行的 CPU 软件归因。复用已固定 984569 B 侧源树、原名义角色、actual-worker-sources、相同路径深/字节长度及 CPU affinity；优先直接在相同绝对树上两个新独立进程使用各自全新私有 SQLite job/lease 与输出，确认 53 项摘要（含候选 backend）等同现场。复用 attribute_guard.Probe 和 measure_live_guards 的真实 PilotWorkerAttempt、实际 check_active 与完整 owned WAIT、前后所有读取；使用原 120s/job，不引入 renderer、动作、付费或外部网络。若旧脚本内部 pin 写死历史树，在新轮次开发脚本显式验证新树/旧工具的各自摘要，不修改历史脚本或弱化正常 worker 来源登记。保留真实获租、释放、超时、额外进程和数据库来源回执，日志和 raw 不覆盖。

4. 测量分三档。无探针计正常端到端；轻探针只包工作线程上的角色验证、RoleRuntimeBinding.evidence、bundle/edge digest、configuration_hash、pin_worker_source_inventory 与 SQLite/租约边界；重探针在另一次独立短臂测 _plain_worker_sources、角色集合核对的残差、标准库路径构造/resolve/祖先 is_symlink/is_file/lstat、真实 read_bytes 与对该组字节做的 SHA256，按文件和调用点记录次数、工作量和独占 wall/CPU。对递归或重叠子调用使用同线程栈的区间并集；不能将含子调用的 stat/resolve、evidence/digest 再相加。依测试目的对 ROOT resolve 与逐文件 resolve 区分；区分 SHA256(JSON config) 与 SHA256(文件字节)，不用全局标记覆盖其他调用。每种入口每序至少 3 次预热+12 次完整调用，进程一 direct→light/heavy、进程二反序，有超时即保存失败。重探针不进无探针收益判据；记录探针膨胀，并用单一已知延迟正控确认归属，保证检查数量和结果不变。任何未分清部分列 residual。

5. 候选选择门。先报告顺序稳定的成本占比与每流程单项可节省上限；归因已经足以完成本轮。只有双方测量显示某一个纯内存重复转换有望每次完整 active 至少节约一物理步 4.167ms 时，才许可一个隔离软件对照：只对固定实际 RoleRuntimeBinding 的 edge_policy 取得等价当前 detached 投影以供验证，而非建造只使用其中一项的整份 binding.evidence。不得缓存跨次来源真实性、digest、文件/path 状态或角色/预算，必须保留当前完整独立身份检查与异常顺序；遇实际多态 evidence/自定义对象变更可见行为、并发更新、故障先后差异或无法证明等价，直接停止此候选，不为挽救候选修改调用契约。先做签名/类型契约静态排查，测试精确实例与子类、可变身份来源、坏 policy/limits/provider、角色源冲突、已被撤销租约、配置/源同时变更等。如果门不满足，仅报告 attribution，不试猜测的第二个方向。

6. 所有候选必须重跑既有换名可见性/同长同 mtime/祖先符号链接与恢复 ELOOP 对照、文件/路径缺失、原源和根替换、租约释放/替换/过期、硬安全、正式来源重开与哈希记录。冻结 old open-reopen、link-window、link-recovery、祖先对象候选未过门的旧失败；禁止保留 FD 并沿用旧 inode、一次 lstat 后切换读路径、用元数据/第三方信誉代替当前字节或通过 fallback 吞掉首个拒绝。逐步骤双侧接受/错误类型/时点及全部 53 文件 fresh read/hash、租约记录和原有活动/WAIT 次数相同。在实际运行的两种顺序、两个真实 SQLite 作业比较无探针 active/WAIT，候选需每组 active 中位净省≥4.167ms 且 WAIT 不退化，才可报告局部软件候选；任何结论不代表八步实时达标。

7. 若已确认固定安全语义内的局部预算不足，可输出独立架构研究说明；不启动服务/挂载/实机或更改正式合同。列出“每次当前可写路径真实重开”与“操作系统强制的只读版本快照、按版本和工作者/租约绑定验证”的不同威胁假设、何时需要同步拒绝、版本切换及读者生命周期。枚举内容替换/目录换名、旧映射、撤销延迟、监控进程崩溃/重启、事件丢失、跨进程并发和 lease 到期等反例。无法观测原路径更改的异步缓存不能沿用原资格；没有独立受信不变性/即时撤销证据则仅列不可采用，不将概念列为通关。任何新合同只能另轮获批。

8. 验收输出包括原件 SHA、新原始时标/工作线程与工件清单、阳性负性回执、每档计数/嵌套口径/仪器开销、两次独立冷读和步骤报告。分别记独立现场 394ms 与软件复测，所有 B0 预算、采帧、租约、TTL、动作和正式 1:1 判据沿原协议，本轮新增物理/云/正式计数为零。

逐输入 SHA256 见同目录 plan.json。
