# 联合监护解冻空闲时的异常回收

GPT-6.2 Astra · 仅计划

1. 监护已成功解冻并回到空闲，夹具断言异常后通道关闭。v2 recover仅在原本frozen=1时取member handles；该次SIGTERM后 --collect scope已删除，独立回收校验因缺少冻结成员句柄等证据而失败。failed.json保存了watchdog traceback与outer -15，未分别封存原断言。退出码或路径消失不足以补签原恢复。

2. 仅私有watchdog的EOF/故障恢复分支及父层证据记录。用注册时固定的unit、cgroup dirfd/events fd、leader pidfd、start_tick和pgrp确认当前 populated=1/frozen=0；watchdog自己在scope之外。记录初态及统一单调恢复截止，限定同一个精确unit请求freeze，等真实frozen=1/populated=1后复核原身份、原无子cgroup前提，冻结内双读成员集合并为每一member取得pidfd。若原本已冻结，沿既有路径；原本真实空组单独记实。禁止对失去身份、被替换或迁移的scope操作。

3. 固定句柄后向同一unit发送SIGTERM，记录操作返回与时间；同一恢复预算内保证请求thaw，尽可能实证frozen=0并等待populated=0。若scope自然被收集，严格沿原规则证来源、所有成员内核退出与父真实wait，报告scope_removed_after_exit，不填造observed_thawed或populated=0。freeze/capture时遇成员退出、超时或控制失败则异常路径仅对准确绑定的scope/pidfd尝试安全解冻与止损，保留不完整凭证；不可让异常退出遗留冻结unit。各分支均记录是否实际取得句柄、真实时间、控制结果和所有权。

4. 父夹具先保存原异常的类型、阶段、消息及有界traceback，再执行受保护的清理，单独保存watchdog异常/返回、真实wait与双流EOF。清理成功不改变原断言失败，清理失败不覆盖首错；两层不同故障均可检索，输出使用新路径。

5. 无业务真实正控在成功解冻后故意断言/EOF，验证正确重新冻结、完整pidfd、SIGTERM、thaw、各pidfd退出与父wait；同时覆盖原已冻结超时和空组。负控包括原unit被替换、活后代/遗漏句柄、未确认freeze、错误pgrp、SIGTERM或解冻失败、父wait缺失、超0.75s。必须检验真实单调时间、止损及清理双记录，不可用伪造已空替代。保留100ms业务采样门与独立0.75s恢复门。联合资格仍需重测，两个业务原节点无新证据；性能优化可独立进行。

## 输入 SHA256

- cd9e042e4c97b8f2bef8c9b88246ccfc14fda2c72ce9a7db1d23283bf19ff41f  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-joint-timing-fdinfo-profile-01/failed.json`
- fac5d4d3ff63267a8859470cdbeab1e242878c767056b4c1f8a38310686cba22  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-joint-timing-fdinfo-profile-01/monitor.jsonl`
- 7413925873f5a67c13b4ee7303eb5bfdafa53d3a4e51e7ab8b7f0a3b44e3464f  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-joint-timing-fdinfo-profile-01/lifecycle-timing.json`
- ca773cf921213b09d604e29423c7b7b680243540a6cc376bbfda019bf16cba6d  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-joint-timing-fdinfo-profile-01/worker.stdout`
- 1cc5ebe9b991899e0cac1ad4c9d37e6222dac4a9f07a7220eb0ed65fc10e7cc3  `/tmp/bigsmall-standard10-bounded-driver-01/profile_standard07_joint_monitor.py`
- 6bdccff47b2b0bdacd7d35549b30482c4cfbe152976841fbb935f04e00c09d46  `/tmp/bigsmall-standard10-bounded-driver-01/check_standard07_joint_monitor_v2.py`
- e94dda76eba0c477e9862f06f6d0269b30076d203d316d92e6609c2478b2ced1  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_quiescent_monitor.py`
- e6fc3a1956a2c569a7cab857884122302ed5042340ac81027368a01d7445082b  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_quiescent_lifecycle_v2.py`
- 9ec858885c5db813654f218bd4948bb8975ea27353640ebe2156dd847c4d5c9f  `/tmp/bigsmall-standard10-bounded-driver-01/check_standard07_quiescent_lifecycle_v2.py`
- a6018bb50d0ce6e04dfe6268df86e80fe418d9df2788d5afd352c25f08e62611  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-watchdog-reaped-cgroup-20261204/plan.json`
