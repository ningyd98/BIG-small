# 双端通知配对的统一表示

作者 GPT-6.2 Astra。

1. cold-b 退出 1；stderr 的 line 237 在已通过 WAIT 245–261、CAPTURE 2/243/244/261 后失败。operations_by_begin 返回 list[list[dict]]；wait_operations 通过 zip 返回 list[tuple[dict,dict]]。Python 的 list 和 tuple 即使所含字典逐字段相同也不相等。此前嵌套/相位修复及冻结账本仍适用。

2. 只修改独立 reader 中 operations_by_begin 返回边界：依原 BEGIN 序返回 [(begin,end) for begin,end in indexed.values()]，保留内部组装、栈及二元解包校验；两个读取路径出口均为二元 tuple。tuple 固定配对结构，其中原始事件字典仍照原值读取。必须保留 all(pair in pairs for pair in raw_steps) 及现有所有 ID、帧、时标、CPU 和嵌套校验，不改为仅查 ID，也不修改原事件。

3. 两份原始账本各在内存验证全部 17 个 WAIT 配对均为 tuple 并严格属于完整 261 项。复制一个真实 END 字典后改一个字段、保留 operation_id；该配对应被原成员检查拒绝。保留前轮八项畸形序列反证。用两个独立进程对两案分别完整冷读，输出新 cold-c/cold-d 的 stdout JSON、stderr、exit，要求 0、JSON 非空且两份字节一致；原 cold-a/b 原样保留。任何另一根因按 AGENTS.md 单独记录；零模拟器、云及正式新增。

4. 前一计划中的 reader SHA 是当时许可修改文件的 preimage，本轮输入为嵌套修复后、cold-b 失败时的 reader；不能用当前 reader 替代初版，也不能以修改后的值回填旧清单。可在私有副本上逆向应用上一轮完整补丁、重算后与初版 SHA 核对；在逆向材料/重建尚未验证时，报告 preimage 指纹和可复原方法，不能声称已归档副本。已逐一比对前一计划除 reader 外的全部输入，摘要相同。本轮再保留修改前后 SHA 和可逆补丁。

前一轮和本轮 reader 指纹与其他输入见同目录 plan.json。
