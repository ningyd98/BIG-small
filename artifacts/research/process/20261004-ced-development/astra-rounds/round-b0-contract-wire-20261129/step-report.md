# B0 原始契约发布读回

使用 plan.json 指向的封存 events.sqlite，以 mode=ro&immutable=1 打开。以原记录的 2026-11-26T13:38:14.174353+00:00 验证 current_supervision_publication，返回 True。父契约及八个步骤均通过规范序列化回读，非空 metadata 保留。显式 null、未知字段、缺少其他字段共 27 个负控全部拒绝。

执行 tests/test_visual_owner_repository.py、tests/test_visual_supervision_repository.py、tests/test_visual_verification_repository.py。pytest 输出为 220 passed, 4 skipped in 41.51s。

阶段结论为封存 B0 数据的 observer publication 可以读回。尚需在新鲜会话验证后继监督与动作，正式实验数为零。
