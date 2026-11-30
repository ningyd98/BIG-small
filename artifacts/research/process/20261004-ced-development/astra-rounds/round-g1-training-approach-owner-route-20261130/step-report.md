# 训练 APPROACH 的正常动作路由及真实阻断

**两个已发行合同即使将来获得执行发布，也无法按现有节奏到达 V2 首窗。** 对两个原协议逐个核对发行索引 SHA，调用原 compile_registered_task，复算首两技能的 v2 时域。fit-a/b 的 MOVE_ABOVE 合同均为 8000 ms、1920 步；正常 collection 会在控制器返回后继续保持到该终点。每槽 MOVE_ABOVE 只有 960 步独立额度，故最迟第 961 次积分尝试即拒绝，至多可能更早拒绝。APPROACH 合同也是 8000 ms，而冻结 V2 的动作调用固定 10000 ms。本轮未改变合同、名义轨、原保护或训练上限。

## 已接通的部分

正常工厂在原执行发布检查之后取同树、同槽、同派生回执的 PreparedTrainingTask，核对原 job 后将上下文绑定在此 worker 的原 robot 上。正常 SkillExecutor 最终调用 MuJoCoSkillRobot.approach；只有此显式训练上下文选择训练分支，MOVE_ABOVE 和普通作业保持原 _move 路径。生产 V2 仍拒绝原生后端。

动作叶验证原 recorder 的活动执行 span 与已消费的派发令牌、当前实际作业、meter、同一借用 owner、worker 和租约、同一 executor。要求两套 PRE 归属同一 grounding binding、同一已核帧及 episode，且光学派发有效期仍在。原 run_bound_training_approach 复核 V2 路径和字节、原采样闭包、原 PRE 事件及 encoder 时钟，并在进入 V2 前最后复查原光学时限和活 lease。进入目标与时间/速率必须符合冻结 V2 命令；不丢弃原 contract 的参数。原 FEEDBACK、meter 与 guard 生命周期仍保持。首拒同步封闭槽并保留异常；即使 V2 返回成功，也结束本次前缀，不向 full-horizon padding 或 GRASP 报告控制器成功。

训练进度中保留 V2 实际返回结局、首拒、异常及原逐步 trace。只有同 episode 的九个连续步号及间隔1/240秒且 trace 无证据错误，才记作 NINE_ROWS_RECORDED；这是窗口数据齐全标志，运动与安全是否通过仍需原件独立验收。不完整与未触发另列。原 STOP/HOLD 的实现未更改。

## 尚不能构造的现场输入

正常 native 工厂目前在 prepare-only 放行前拒绝。再往后，原生 collection 路径将自己的 raw recorder 和 SkillExecutor 接入 NativeHorizonSession；原 ClearanceEpisode 构造器却另外创建 backend、robot 和 RecordedExecutor。两者没有共同创建并采用同一 PRE 帧、同一绑定及同一执行轮次的现场构造路径，不能用后一套捕获追认前一套 PRE。新路由在这种情况下拒绝，未实例化另一个作业或设备。已有八阶段协议不应直接视为两阶段测量合同。

可行的下一步是单独登记训练专用、保持原 MOVE_ABOVE 控制和安全但在其真实返回结束前缀的测量合同；确定与发行时限一致的 V2 动作合同；让 worker 在一次实际 recorder 执行 span 内根据同一 PRE 建立 ClearanceEpisode 的借用视图，并在该视图复用原 feedback。新合同、发行代与真实路由必须另行验收。不能将本轮接线视作已具备整机执行资格。

## 零动作验收

9 项专门检查通过，合计 49 项回归通过。普通 APPROACH 与 MOVE_ABOVE 经原技能方法到记录 _move；训练缺原 PRE、错 owner、错 lease、过期、换 binding、未消费派发令牌均在 V2 前拒绝。合成绑定下进入真实已封存 V2，对未初始化的真实后端对象复现其原生类型拒绝，未触及初始化。另以明确标记的替身 V2 返回九个时钟样本，核实借用收尾、首窗留证、未晋级和随后 GRASP 拒绝。上述跨层正控替换了现场光学绑定；没有宣称真实同作业 PRE/FEEDBACK 正控。两槽合同编译实测详情见 contracts.json。新作业、授权/attempt、RESET、积分、曝光、硬件及正式评价均为零。
