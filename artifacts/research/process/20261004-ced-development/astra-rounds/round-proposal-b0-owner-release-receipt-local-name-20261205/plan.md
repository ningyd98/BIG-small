# 两次读取拒绝的局部变量修订

resume AB 退出1，stdout为空。path_controls 原 error 保存首次观察拒绝；line278 的 except FileNotFoundError as error 在处理完自动清除该局部变量，line289 的 at_read=error 因而抛 UnboundLocalError。保留 first、resume、两份工具及原始终态。

仅新建 sibling，将上述 except 目标命名为 followup_error，并同步修改该 handler 内对这个异常对象的引用。保持外层 error、at_read=error、next_read=post、精确 errno/路径和全部其他分支、阈值与执行次序。

实施时先 AST parse 并检查与冻结原程序的差异仅为该 handler 目标及对应 Name 节点；用独立微型路径作用域对照验证首次拒绝和后续 ENOENT 各自入对应字段，错误路径等原负控仍拒。然后核其余脚本 SHA 不变，在新输出根完整运行原 AB/BA 和双冷读；不补算两次中断统计，无生产或实验条件变更。

## 输入 SHA256

- 6a09f64f45ec74da93df63c0c7ac75b341998deab1d901c454ed6cc8cff47a8e  /tmp/bigsmall-b0-owner-release.uDl8mT/resume/AB/stderr
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  /tmp/bigsmall-b0-owner-release.uDl8mT/resume/AB/stdout
- 19aea9ceeb7806788caa25957e669592285710460659f629bf93b7f78ad73ee7  /tmp/bigsmall-b0-owner-release.uDl8mT/resume/AB/host.json
- b10e5dece8bc97d5835d605267407c0ab77fc2c67025e6398c9e80167538322d  /tmp/bigsmall-b0-owner-release.uDl8mT/resume/program.json
- 011adc320525f15aba18e0b4e70161321e8987e02dc639ad9298e86f3ba24a6c  /tmp/bigsmall-b0-owner-release.uDl8mT/resume-tools/run_owner_cases.py
- b32a40f10a54bf045847247702805d4a6d5230352ac080843c12e7ab622099be  /tmp/bigsmall-b0-owner-release.uDl8mT/resume-tools/probe_owner.py
- a995e44d0a18ca0560caa46b05215ccff68aa76884b1ad015c1a66ed41575cb5  /tmp/bigsmall-b0-owner-release.uDl8mT/resume-tools/launch_owner_cases.py
- fcdfc560f50423db00367f99ccf1658571d7f4b1f91b0fd83073d72331860276  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-owner-release-root-rename-receipt-20261205/plan.json
