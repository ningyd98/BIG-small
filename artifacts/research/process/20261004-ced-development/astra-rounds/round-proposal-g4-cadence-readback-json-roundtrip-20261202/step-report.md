# G4 完整结果的 JSON 冷读回

原生入口已退出 0 并登记 `PROVEN`。首次独立读回将重新计算的 Python 结构直接与 JSON 解码结果比较，`safety_events` 和 `self_collision_checked_pairs` 的 tuple 与 list 表示导致断言失败。墙钟和独立物理结果各自的完整规范 JSON 字节均一致。[原始断言](evidence/original-type-assertion.stderr.gz) · [类型差异](roundtrip-diff.public.json)

采用项目已有的规范 JSON 进行两处整结构比较。变更确定性值、增删字段、重排非空数组均被检出。两个新冷进程从同一原件复算并生成逐字节一致的结果。唯一原分配、原生运行与所有原始文件保留。[比较负例](roundtrip-controls.public.json) · [完整独立读回](../round-proposal-g4-offline-teacher-capture-cadence-20261202/native-independent.public.json)
