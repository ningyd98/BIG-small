# G4 RW2 第一片：T5 教师动作和采图边界

规划模型 gpt-6.2-astra。基线 789bbc1777e071851bf6d5f07445a9ace2e50277。

## 授权与失败证据

round57 Task 2 第59–62行已经授权教师四边界与真实入口CPU负控。本轮只做这项独立开发子集。原 recovery-0001/attempt-1 仅有整进程17.45秒上界，缺少本轮检查回执。现行教师首次及逐动作后直接调用 _capture，execute 直接调用 action，缺少 execution_checkpoint。初始观测仅在局部变量，动作后采图异常时已有 unframed_actions 保全逻辑。此为源码核查，尚未运行 RED。

## 范围与前置

先逐项核对 JSON 中原始输入；分支前移时检查所列输入及调用上下文。只准修改教师源码和新 CPU 测试，另存本轮步骤报告及 RED/GREEN 证据。使用项目测试解释器和 CPU 临时目录。不得打开渲染器、仿真、网络、硬件或真实分配账本。

## RED

先从真实 run_teacher_episode 入口编写参数化 CPU 测试，模拟设备/采图副作用和确定性检查回调，保留真实教师控制流与 recorder。记录当前接口缺失导致的预期失败。覆盖初次及后续 BEFORE_CAPTURE / AFTER_CAPTURE、BEFORE_ACTION / AFTER_ACTION。BEFORE 拒绝对应设备调用数不增加；AFTER 拒绝已发生调用数恰增一，当次原件可由调用者读取，下一次动作/采图为零。验证事件顺序、原异常传播、无 outcome 和无重复记录。

## GREEN

只加可选关键字 execution_checkpoint: Callable[[str], None] | None = None。同一回调包围首次和后续每次真实采图、每次动作（包括 dwell）。BEFORE 紧靠操作。每次 AFTER_CAPTURE 前保证已返回观测的 episode/observation ID、checksum 和时刻可保全；优先复用已有帧，无法成帧时在 recorder 保留原观测。候选实现可仅在检查拒绝的异常路径保存局部观测并原样重抛。AFTER_ACTION 在已有 action_observer 得到真实结果、步区间与半开命令边界之后，失败时通过现有 unframed_actions 保留一次原 result。后续采图前置拒绝也保留已发生动作；若成功生成完整 frame，勿重复计为 unframed。保留零步动作原语义、原 observer 顺序与 cleanup；默认 None 不改变收集结果。

## 验证与归档

在 CPU 假设备记录单调事件序列，额外核对 action_observer 位于 AFTER_ACTION 前、首帧拒绝仍可从 recorder 独立取到正确采图身份、后续拍摄拒绝能读到动作前缀、默认与显式 None 同源同输出、恒放行路径连续且无重复。仅运行新增测试和已审查的纯 CPU 回归，保存精确命令、退出码、原始 RED/GREEN、源码差异及 SHA。独审逐项比对 Task 2 教师子集；新根因或需扩大改动范围时保留首败再交 Astra。

## 验收与额度

仅能报告 T5 四种回调的软件边界与 CPU 副作用保全。真实时钟 owner、producer 接线、逐物理步、终态、journal、RW3、独立计时验收和真实恢复仍待后续。开发 actual、正式、硬件、积分、曝光、外部调用均为零。旧 1/199/200 及全部失败原件保持冻结。

## 输入 SHA256

- `5dd08d0e57660c49044b321820d5ee83d52e6f1c026c494bbaae85eb31fe93db`  `artifacts/research/process/20261004-ced-development/astra-rounds/round57-recovery-wall/plan.md`
- `5b5f47a9f455e3731e58e14092252cadda4f97369aee2a167ccc3d354a9a8450`  `artifacts/research/process/20261004-ced-development/astra-rounds/round57-recovery-wall/plan.json`
- `a7150e980ff0bcf901128701cfce2dd7569263158d5716bd311473975179a033`  `src/cloud_edge_robot_arm/datasets/rgbd/teacher.py`
- `e8de786c4557528b7c54a575b1e5a0db85cbf92d3afbacb866148ebda242726e`  `tests/test_rgbd_teacher_validation.py`
