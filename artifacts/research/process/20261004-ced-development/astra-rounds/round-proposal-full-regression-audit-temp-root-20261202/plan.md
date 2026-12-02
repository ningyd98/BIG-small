# 全量回归临时目录中的 Git 祖先发现

gpt-6.2-astra · 仅计划

1. 原 standard-01 共 198 项，191 passed、6 skipped、1 failed；测试第505行先因实际脚本返回1失败。run_current_suite.env_for 第98、112行把 TMPDIR 设成仓库内 standard-01/local。test_default_paths_fall_back_with_an_empty_git_marker 第489行起用标准库 TemporaryDirectory，创建空 .git 和带中文的 src/example.py，再以临时目录作审计脚本 cwd。_git_worktree_root 在 148–161 行明确跳过空标记并继续查祖先，遇到外层真实 .git 后确认其 git rev-parse，再由 __iter__ 调用 git ls-files。因此用例所需的“没有任何真实 Git 祖先”前提已失效。给 git 设置 ceiling 也不能改变 Python 显式遍历祖先的逻辑。

2. 保留所有原证据及正在运行的原 supervisor；不修改正在使用的 launcher、默认环境、测试、Git 元数据或产品。不抢占锁。新私有 sibling current-5191-full-regression-audit-temp-01，独占每个子目录。控制 A 使用现有受影响片的 RED，可在独立受限进程以新私有仓内 TMPDIR 重放同一精确节点；控制 B 仅把 TMPDIR 改为新建 /tmp/bigsmall-audit-… 的0700绝对目录，保留 --basetemp、cwd、pytest 参数、审计插件和其它隔离项。每次新 Python 进程避免 tempfile.gettempdir 缓存；验证 TMPDIR 可写、非符号链接，真实路径及祖先没有有效 .git，并记录根路径、tempfile.gettempdir 与 _git_worktree_root 的实际只读结果。仓内预期返回项目根，仓外预期 None；目标节点仓内预计同型失败、仓外必须通过。存原 stdout/stderr/exit、JUnit；两边流程若需 renderer 均等原锁空闲。

3. 新适配器只改变临时文件默认根的位置；XDG、空 vault、数据隔离、原 basetemp 和持久证据仍各片独立。暂存用真实 OS 临时根，证据始终进新私有目录；先检查 /tmp 所在盘可用量。以原 manifest 相同冻结源、原 interpreter、软件 EGL/两锁及拒绝外部网络/硬件的设置，完整按原 selectors 顺序重跑 standard-01 的198项，而非把单一通过拼入原片。应192 passed、6 skipped、0错误，与原片唯一预期变化为该节点。追踪原其它片：只对终态有相同仓内 temp 因果证据的片用同样方法另建 successor；独立失败须另作 Astra 计划。当前查验时 standard-02 尚无 terminal.json/JUnit，不作失败或通过推定。

4. 独立冷读旧及新 selector/collected/phase/JUnit/terminal；按 nodeid 先分别发布 original、controls 和各 successor 结果。若需要跨轮有效覆盖，采用明确 shard replacement 表，同时保留每个原始结果、原及后继SHA；每个原节点恰出现于一份选定有效 shard，多阶段和重跑不重复计数。只有5191个唯一节点获完整独立对账后才能报告组合结果；不改原 campaign 的原生退出事实，不以尚在运行的片填满覆盖。

输入 SHA256 见 [plan.json](plan.json)。
