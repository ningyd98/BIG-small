# 0013 只读诊断：分配身份与实际记录结构

GPT-6.2 Astra · 2026-12-02。首失原文、原输入SHA见 [plan.json](plan.json)。

## 已证失败

首次读取在read_dispatch.py第160行KeyError scene_hash。allocation原件恰有assignment_id、attempt、output、protocol_hash、state五键。已直接核对冻结pools.recovery[12]整行等于execution-plan.row；该行、source/attempt及两个冷回执的scene_hash相同。保留原stdout、stderr与失败脚本预镜像，不能把缺字段读成空串/默认值。

## 身份与包装修复

仅改独立read_dispatch.py。核allocation真实字段、ALLOCATED、ordinal=1及准确raw输出路径；协议绑定原H5、执行计划、冷读的protocol_hash和原分配SHA。先验两份冷读原件与digest，再以两个冷回执、source/attempt、execution.row和从受信H5回溯的原pools.json完整原行交叉验证scene_hash、assignment_id、group/episode及已有证据关系。保持13条账本原集合与original row不动，禁止向allocation补字段。派发BEGIN没有action_id：严格核episode、ordinal、assignment、attempt、H5、start_step与command_seq_start；RETURNED额外核action_id、end_step与command_seq_end，以两边共同ordinal/episode及动作记录绑定，禁止跳过return ID。动作包装的6个共有字段含整个result，frame.action对照完整result，backend_record与原始命令逐件匹配。

## 其他同类事实核对

原raw-step-journal实际只有PHYSICS 3116与ACTUATOR_PRE 3115，合计6231而非草案6247。按各自原始独立样本、record_seq 1..6231和逐条payload严格验证，禁止删行/松断言。教师窗由原起始361至末步3115两端均含，应核2755样本及 step>=first_step，不能用 last-first=2754。原评分实际方向位移使用object_position_m而非geom字段；逐端点核对两者并按评分器权威字段、原事件方向与recipe阈值复算，末态中心与原冷读逐值比较。已静态查两动作state_before/after TCP xyz与对应原步相等，两个frame.action等于结果，末条命令hold_current_joints。每项修复须有具体字段/源码/字节证据，其他数值或判据出现不一致另订Astra。

## 验证与出口

经已固定SHA校验后，在新目录或全新输出名以两个独立-I -B冷进程各执行原入口一次。负控包括错allocation H5/输出、换场景、END伪造action_id、BEGIN跨episode、漏journal样本和错教师窗包含边界，均应拒绝；原文件不可写。新双读必须逐字节相同且保持APPROACH TIMED_OUT首因、终态物理/安全、ledger13项原SHA一致。不得运行物理、云、原池预分配或任何重试，0014/15保持未分配。
