# Worker 登记的 JSON 表示核验

## 原始 RED

工具 d55a4b，启动断言第240行位于任何锁/claim/worker/物理调用前。已核 worker-preflight-a/b.json 字节相同，worker.claim.json 和 worker/ 均不存在，保留 worker.exit/stderr/stdout/strace。seed 984583 已登记但未消费，4850 references、最近约2.555 mm、六个历史负控。四次先前角色请求与双冷原件仍有效。

## 具体差异与验证门

include_consumed_history 返回 consumed_history.consumed，源码以整数 984572/984576/984580 为 map key，磁盘 JSON 的对应键都是字符串。先开全新禁网进程只调 load_stage/preflight 并返回，不调 main/run、执行器或创建 claim；新输出根记录第一差异 JSON 路径、两侧类型并枚举全部类型/值差异。须确认仅该映射的三个预期键不同，内部 seed 与 assignment.physics_seed 仍为整数，其余字段值、类型、数组次序一致。若找到其他差异，封存并暂停。

## 最窄修复

只修外层登记比较。仍先逐字 cmp 两份冻结登记；对 freshly built registration 采用与 save 完全相同的 json.dumps(indent=2,sort_keys=True,allow_nan=False) 加末尾换行与 UTF-8，要求编码字节等于两件原件，同时 json.loads 后核 JSON 语义一致。仅允许上述三个整数 map keys 在表示边界变成字符串，拒绝同一对象中键字符串化冲突、非有限数、未知类型及不在预期路径的非字符串键。禁止 default=str、递归任意转型、改动原件、改 assignment 或改变执行器入参。claim 仍以磁盘原件 SHA 绑定，原独占锁与先后顺序保留。

## 验收

当前一对原件仅作只读输入。隔离冷对照中改变历史键/内部 seed 类型、源摘要、参考数量、最近几何或 assignment 任一项，均须在 claim 前拒绝；保留原 6 个负控和逐字双冷门。原真实失败证据只读，修复验证日志使用新名；再次真实 worker 仅在本轮比较验证完成且父计划的原条件仍成立后使用原未消费登记，独立新 stdout/stderr/exit/strace，排他创建相同绑定的唯一 claim。源代、角色、池或注册字节变化须停止，不能重签或重付。本轮仅写计划，未启动 worker 或发送模型请求。

原件 SHA256 见 plan.json。
