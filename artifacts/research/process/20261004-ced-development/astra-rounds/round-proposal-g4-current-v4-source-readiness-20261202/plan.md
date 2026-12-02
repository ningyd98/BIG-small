# G4 当前源码下的 v4 准备登记与源闭包核查

规划模型 gpt-6.2-astra。

旧 v4 在当前源码拒绝查询；普通重新登记后仍可能遗漏训练计量的无条件运行时依赖。 原查询 exit 3，零调用。准确根因是 backend.py、camera.py、skill_robot.py 三项当前源码和归档与冻结绑定不同。两个无条件导入与一个条件导入要求独立核查。

仅 CPU 对照、三文件差异及依赖核验、独立私有 stock v4 和派生验证报告，无生产修改。

## 实施与验收

1. 逐项重算输入 SHA256、复核两个 HEAD 和解释器包版本。保留两个源码树原状。固定 cwd 为附列 worktree，以根 .venv/bin/python、PYTHONPATH 指向该 worktree/src 与该 worktree。检查导入模块 __file__；环境不符即停止。所有命令捕获 argv、cwd、stdout、stderr、exit、环境版本及新目录绝对路径。

2. 复核原 v4 查询 recovery-0003 拒绝（exit 3，actual_calls=0），保存原清单摘要。逐函数比对三个旧归档与工作树，记录装饰器、renderer、时钟与 approach 调用者。用 AST 和常规 G4 构造/调用路径确认 backend 和 camera 无条件依赖 training_slot_meter，核实其在新旧清单及归档的成员资格。追溯 _training_approach_context 的所有写入、初始化和正常 G4 构造；没有证明必然不激活时登记为未解决依赖。检查运行时导入的本地依赖，不把活动 checkout 补全归档后成功导入作为封闭性证明。

3. 只在临时目录运行所列三个测试模块中经源码审查无物理、无模型、无真实登记的用例，覆盖正常调用者、计时和只准备拒绝；对 renderer/无 meter 分支可用 CPU 替身检查一次转发、返回值与异常传播。记录明确个案和结果，禁止解释为渲染性能实测。

4. 从原 consumed v3 正常登记全新私有 stock v4。目录必须全新、位于历史输出和 ledger 之外，不能复制或改名。重算源及归档，对比两个 v4 的内容变化，独立复读原六池恰有200个恢复分配名额、33个旧证据文件哈希、两次原消费（0001 PROVEN 开发，0002 FAILED，实际60s alarm）、余198。确认无重试、无新分配。

5. 在新 v4 运行普通 CPU 查询 recovery-0003，要求 eligible=true、PREFLIGHT_ONLY、actual_calls=0；以新正确内容摘要和从未存在的输出路径检查普通 --execute-once 拒绝，前后检查 ledger 字节与目录不存在。先静态核验 v4 拒绝发生在执行/分配之前，若此契约不成立则暂停，不触发命令。复核历史 v4 仍拒绝及所有冻结原件。

6. 归档全部结果，按登记、依赖封闭性、后端性能、正式验收分别报告。新 v4 即便查询合格，只要无条件导入未冻结，即标记 SOURCE_CLOSURE_INCOMPLETE 并隔离；不改变源码、pin 列表或登记字节。本轮不启动模型、设备、积分或任何实际恢复尝试。新的计划外失败原样保存，另请 Astra 制定下一轮。

7. 下一轮进入 v5 设计审查的必要条件为：对所有运行时可达本地模块与资产建独立、可复核的源/归档清单；证明可选 G1 分支在常规 G4 不激活或绑定其闭包；仅在独立测试目录验证无训练计量语义变化；提出符合 0003 冻结 role、预算、计时、输出、失败即消费约定的 backend refresh 性能试验设计，不复用0002、不消费或影射规范池名额。另行 Astra 计划确定合法后继、执行授权、锁及耐久分配、超时终态、失败保留及正负控，获批前不将 v4 转为可执行。

## 普通入口

运行位置、解释器、环境版本、原始失败、三项新旧散列及所有输入 SHA256 详见同目录 plan.json。FRESH_V4 和 ABSENT_PROBE_OUTPUT 均选新绝对路径，NEW_CONTENT_DIGEST 取本次登记后独立复算的内容摘要。

```sh
$PY scripts/generate_rgbd_protocol_evidence.py --prepare --successor-of "/home/ningyd/文档/ChatGPT/BIGsmall/cache/worktrees/harness-candidate-v10-phase2-20261121/artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/recovery-wall/protocol" --expected-predecessor-hash acd437d2a2611a1aea3f79103e9d13b455ad36e3725606972f3ce890a7b4b6b0 --protocol "$FRESH_V4"
$PY scripts/generate_rgbd_protocol_evidence.py --protocol "$FRESH_V4" --assignment recovery-0003
$PY scripts/generate_rgbd_protocol_evidence.py --protocol "$FRESH_V4" --assignment recovery-0003 --execute-once --expected-protocol-hash "$NEW_CONTENT_DIGEST" --output "$ABSENT_PROBE_OUTPUT"
```

原33件逐字节相符；2/200、198余量不变；旧拒绝、新查询及执行拒绝分别留证；独立报告源闭包缺口。正式研究本轮新增0。

冷导入原件 module-import.public.json 已纳入 SHA256 输入表。两个无条件导入实际解析到同一个未归档模块；条件分支的惰性导入仍需结合正常调用路径核查。
