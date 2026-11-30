# 首次消费边界与账本代际

实际记录替身的两份 journal 把当前运行代复记为 parent_generation，缺少旧权威代。

普通 prepare_once 在读取 assignment_id/instruction 和生成 S01/generic run 前已写独占 claim，不能拿它直接消费拟议训练任务。

保留原失败和首版运行代；账本将父代取自已验证 parent_runtime_build_sha256，老协议回落原字段。

已登记请求在正常 from_startup 首次创建资源目录以及 prepare_once 创建 claim 前都复用同一原资源发布门。计算独立正式作业规格以支持后续明确发放；原准备请求拒绝必须无新 claim/ledger。
