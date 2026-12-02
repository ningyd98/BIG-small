# UTC 闭包源码中的监督与 bootstrap 解码边界

2026-12-02 · 历史源码 `d3c4919f5ba178ee6cb70e952d6806fde1a0e4f7`

以 `git show` 取历史源码，与计划保存的当前和历史摘要分别比对，并定位实际安装在内存和 SQLite 仓库上的 reader 装饰器。两个后端的 local 命中各从原 JSON 重新读取，随后经 `VisualSupervisionRecord.from_payload` 进入严格解码。在私有作用域缺行时拒绝，作用域外缺行才可能走具体仓库原 getter 及其验证字节缓存。

| 历史调用段 | 源码可达边界 | 现场记录 |
| --- | --- | --- |
| 原所有者线程的 `assert_supervision_plan_pending` | 两次 `_check_optional_sources` 和一次直接监督读取，均须通过此前的 lease、角色或帧检查。两次 frame-current 校验还读 publication、original 和 bootstrap | 内存原节点证实外层 `complete_supervision_plan` 已进入，未记录内部 getter 次数或正常返回 |
| `_local_supervision_transition` | 进入后两处监督读取可在提交前到达，提交成功后还有来源复核 | 两后端末次持久确认均为修订 3 的 `RESERVE_PLAN`。缺少后续各次 getter、输入摘要和完成记录 |
| SQLite 原节点 `_b_t3_ground_and_route` | `publish_grounding → check_active → bootstrap → local dispatcher → VisualBootstrapRecord.from_payload` | 原保存的线程栈直接观察到一处 bootstrap 记录历史回放。样本没有同一监督修订的解码次数 |

若能证明原所有者线程正常完成对应校验且其间同一记录没有更新，三条待处理校验路径可重复解码同一监督修订。原快照只能确定控制流位置和最后已提交修订，两个节点的实际次数和终态仍未知。本轮观察只读原文本和 Git 字节，原 UTC 节点、应用 getter、公开编解码器和云 API 的新增启动次数均为零。[位置与原件摘要](call-boundaries.public.json)
