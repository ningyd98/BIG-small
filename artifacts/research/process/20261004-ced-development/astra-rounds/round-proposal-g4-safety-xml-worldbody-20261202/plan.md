# G4 0011 诊断器 worldbody 关节枚举

GPT-6.2 Astra · 2026-12-02。输入与读取脚本预镜像 SHA256 见 [plan.json](plan.json)。

## 问题及原证据

首次只读复算通过原件散列，随后 ElementTree.parse(...).iter("joint") 遍历到 <default> 内无 name/type 的属性模板，报 KeyError name。旧回执为空、真实 stderr/exit 和原脚本预镜像保留。冻结 worldbody 含严格顺序 joint1–joint7 (hinge) 和 finger_left_joint、finger_right_joint (slide)；无名 default/joint 不代表一个物理轴。

## 限定修改与验证

仅改诊断器 read_joint_limits.py 关节目录枚举：验证唯一 worldbody 后用该元素 iter("joint") 枚举。验证恰9个具名、唯一、标量、顺序、类型、每轴有限二元range，7个hinge以rad、左右slide以m，独立核对后端观测的同序七臂加两指、每步ranges一致。不得对整树凡缺名就跳过、猜单位或跳过真实worldbody坏节点；freejoint不属于本规则。临时XML负控包括无名默认模板可接受、worldbody缺名/额外/重名/左右换序/类型错误/range漂移必须拒绝。禁止改scene.xml、模型、阈值、执行/评分器、原结果或计划原件。

## 后续接口只读复核

原件中 journal 键为 record_seq/kind/payload，首条record_seq=1。分别检查全局连续原序列与 PHYSICS/ACTUATOR_PRE 两个子序列的payload对应，子序列不再从1重新编号；不要混同command_seq、physics_step或dispatch ordinal。source actuator-provenance 是含steps的包装；步1579含 action_id 和 finger_control_targets_m，原始命令归属用episode、begin/end、半开/闭边界和真实action_id对齐。先验证所有数组长度与单调步号再按索引读取；原观察0–5072共5073步记录，执行器1–5072，recovery_start_step=361，原独立教师窗口361–5072共4712。区分全证据 evaluate_evidence(samples, criteria,evaluation_start_step=361) 与教师窗口评价；逐字段对照 physical-terminal 教师 outcome，列表/元组可采用既有无损规范JSON，严禁改评分范围或放宽数值检查。核查首个1579、越界仅右指高界与动作归属，事件集合、时刻及命令关联应来自真实字段。发现与这些已知表示/调用约定不同的失败，保存实际 expected/observed 和形状，在新Astra前停止；本轮不授权因后续断言失败而修改其他业务逻辑。

## 验收

单独目录和新回执名，在两次全新 -I -B 冷进程对完全相同只读证据重算，来源和原件SHA应匹配旧计划、两个回执逐字节一致。输出首次/末次/峰值和窗口、右指名与单位、全窗/子窗证据数、末态放置及原FAILED。校验原始11条分配不动，保留最初失败空输出与真实非零退出。本轮不重演、无云调用、不分配、不重试，0012–0015保持未分配。
