# G4 APPROACH 双表示冷读修复计划

GPT-6.2 Astra · 2026-12-02。逐文件输入 SHA256 见 [plan.json](plan.json)。

## 问题与证据

首次冷读在处理成功对照0003时于 derive 第54行拒绝整行动作。冻结 source 的 APPROACH 记录有9个顶层字段；action-events 有6个。其共有的六个字段及完整嵌套 result 均相等。source 额外带 action_id、action_type、source。此处失败没有提供物理根因证据。

## 限定修改

仅改前轮 read_approach.py 的动作表示一致性检查。显式要求并严格比较两侧 episode_id、start_step、end_step、command_seq_start、command_seq_end、完整 result（含全部子字段），核对 source 顶层 action_id 和 action_type 与事件 result 中对应值一致且本动作确为 APPROACH，并以来源定义校验 source 标签。保留原有派发 begin/end、命令区间、episode、物理步、校验和及其他全部断言。拒绝缺键；禁止无条件按两边键集合交集比较，禁止空默认或删减 result 子字段。 同一解析器内同时修正命令包装比较：已逐条核验三组原始十字段命令等于 source/commands.json 同位置记录的 backend_record。先断言数组长度及必需字段，再逐条全值比较，核对 source 包装 action_id 与派发归属、command_seq、episode、物理步和原始顺序；不得丢弃原命令子字段。保持其余数值与FK断言。

## 红绿与反例

先核验固定 SHA 和原始 AssertionError。用临时内存副本验证已知合法两种包装通过，分别对 episode、边界步/命令序号、嵌套动作 ID/类型、结果细节及缺少必需字段变异，验证全部拒绝。原始数据只读。用原解释器正常断言模式在独立冷进程重跑读取脚本到新的私有派生目录；复查0003、0004、0005均保持原有来源、终态和账本，继续前轮只读轨迹与FK诊断。在新断言失败时完整保留证据，先制定下一轮计划。 加入命令重排、截短、backend_record 漂移、错派发归属及缺字段负对照。

## 验收边界

本轮不启动模拟、渲染、生产者或云服务，不消耗新序号，不改原数据、判据、物理行为或冻结 H5。修复仅恢复不同表示之间的严格核验。不得据此认定 APPROACH 根因或恢复0006/0007执行。
