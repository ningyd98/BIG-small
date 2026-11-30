# 首个 CLOUD_RETURN 的当前参考

封存帧与独立 SQLite 的 source route、原始合同、当前 owner 匹配。对计划绑定的原 prepare_worker_step 从轮廓解析到 grounded 构造的原语句做 CPU 抽取，止于 bind_step_grounding 之前。原对象 MOVE_ABOVE 的 TCP 命令点为 (0.3891032110, 0.0322026444, 0.1600000000) m。route 当时帧龄 2.159064 s，owner revision 1、generation 0。错 owner、帧、步骤、过期各自拒绝；读前读后 SQLite 字节一致。原 prepare 仍在绑定时计算 generation + 1，随后 publish_grounding 一次。本轮未调用两者。

原 require_native_action_evidence 在原生门处取两次 robot.get_state，后续 worker_route 又取一次。两处还各自调用 tracker.facts；该方法会更新追踪器内部状态。原生门存储的 context 摘要涵盖角色、合同及步骤，但没有原生门两次状态和 verdict 的实际时刻。独立记录替身调用原入口，以 source route 的快照与时刻复现完整原门行；仅在替身中将 TCP x 增 1 mm 且时钟延后 1 ms，仍得到逐字段相同的门行。故相同门行不能证明 source route 与首个原生门同次状态或同一时刻。复算出的 TCP 只在可交叉验证的路由域成立。原 5 s、10 mm 的 UNKNOWN 完整保留。

正常入口的安全采集点为 require_native_action_evidence 内、已构造 online 和原 now 之后，在相同调用中记录现有变量的只读快照，并把当前 owner 的 revision/generation/checkpoint/identity、草案来源、策略及首步绑定到同一条记录。需要同时取得原 facts 所用的第二次状态以核对两次读取；复用现有读取，禁止再调用 facts 或机器人。检查当前已经进入的 CLOUD_RETURN，不能提前执行 prepare，也不能将不一致的状态署为同一状态。新增可执行代码会使已冻结的 execution.py 角色指纹改变，归档缺失的首门采集点也不能补写；未来需要独立预登记新角色来源与新的授权采集切片。当前不具备可验证的原角色在线接入条件。

原固定周期、调用顺序、首次远端请求均未更改。软件验证无远程请求、积分、曝光、签发、作业、B03。replay.py 与 entry_control.py 在独立 Python 进程运行；readback.json、entry-control.json 是读回输出。原件和源码未修改。
