# G1 历史证据报告的评分依赖来源勘误

封存 helper-sources 时新增的“全部传递模块全文相同”断言失败。原 CLI 读回和独立原件核算各已运行一次。本勘误仅对照源文件和已生成输出的字节摘要。

## 核查与判定

冻结 runtime-build.json 对每份比较用历史源码提供文件摘要。两个不同全文的文件分别为 g1_mount_trials.py 与 simulation/mujoco/backend.py。对应版本及其被用定义的 AST 摘要见同目录 source-amendment.json。脚本按文件级相等与指定定义相等分别登记。比较包括函数体、类型注解及类装饰器，排除文件位置。可用 Python 3.12 的 ast.parse 取顶层同名唯一节点，按 JSON 记录的方法重新计算。

1. dual.score_case 经 g1_mount_score 的显式导入调用 command_readback。此函数两版均按同一绑定调用 guarded_clock.command_evidence，且两版均从 collections 导入 Counter。command_evidence 只调用本模块的 absolute_step 和 Python 内置对象，absolute_step 仅接受非负的精确 int；二者定义及 guarded_clock 全文相同。command_readback 其余名字是内置函数、ValueError 和局部值。Counter 用于统计已接受命令类型。
2. proposal_scoring 从 simulation.mujoco.backend 导入 PhysicsStepObservation。score_case 用其构造历史真值样本，再传入独立物理评价。该数据类只有注解字段，两版相同，均通过 dataclasses.dataclass(frozen=True, slots=True) 生成构造器，启用 future annotations。读回未创建后端或调用变更的动力学方法。
3. 正常入口调用 g1_formal_score.check_scene；本勘误不将模块里的其他入口或采集调用列为曾执行。两个变动文件的完整 SHA 均须如实保留。已检范围未检出评分定义或所列绑定的语义差异。此结论限本轮具体调用与同一 Python 环境；不证明历史解释器、整个模块、第三方环境或任意入口相同。

## 实施、止损与验收

执行代理可据此登记 helper-sources：全文一致项填写两份 SHA，例外项填写两份不同的 SHA、共同 AST SHA、调用链与导入名；以冻结 runtime-build 的摘要核对原件源码。仅可作源代码/导入绑定静态检查或合成变异负控，例如更改 absolute_step 的类型条件、改绑 Counter、改变数据类参数，均应拒绝等价登记。既有真实 CLI 与独立读回各已用 1/1；追加额度均为零。本勘误未再打开试次原件进行计算。保留错误断言及其失败事实。若实现方发现新增可达的不同条件、绑定、字段或缺失冻结源码，应撤回该路径的等价声明并标注来源不足，再由 Astra 规划。已有逐槽结果和固定摆放的范围不扩大。
