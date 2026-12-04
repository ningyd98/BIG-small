# Workbench 采用计划后的单次静止重拍

工作台登记 `CAPTURE_ONLY_V1` 与十秒 PLAN 策略后，旧首帧只有在原时钟的整个年龄区间超过 5 秒时才可申请重拍。申请在同一事件库事务中扣一次重拍预算并更新 owner，拍摄前另做持久领取。新图只归档为 `SOURCE`，这个诊断配置在普通技能派发前结束并执行安全停机。

两个对照通过工作台原 `validate/create_run` 和 `SimulationWorker.poll_once`。两条 SQLite job、实际 MuJoCo 初始化及 reset 的种子逐一匹配。通过离线运输夹具给原规划器返回同一份已冻结的 GPT‑6.2 Sol 八步答复，两个计划均由真实运行时采用。使用真实 llvmpipe、真实工作台角色绑定流程和开发用角色输入，外部云请求为零。

| 对照 | 十秒回包门的最大原帧龄 | 实际相机调用 | SQLite 收据与结果 |
| --- | ---: | ---: | --- |
| 2026120510 | 1.546500306 秒 | 1 | 无重拍票，按原图仍有效的诊断退出 |
| 2026120511 | 6.820988666 秒 | 2 | 预算 2→1，独立只读连接在实际拍摄前读到 `TAKEN`，最终 `CAPTURED` |

过期臂申请重拍时，原帧年龄为 8.020978738–8.329255214 秒。新曝光持续区间为 354.253259 毫秒。两次曝光为不同采集 ID，同在物理步 120，三个渲染通道共享同一状态，新图未进入跟踪器。两个新进程逐字一致地复算各 20 和 25 件原件。两条试次都只有 hold 和急停命令，零普通技能、零新增物理步，物块中心位于目标区外。旧 v3 均保持 `INVALID`，唯一原因为急停前后同一步的 `terminal_snapshot_mismatch`。

事件库验证包括两独立连接竞争申请及领取、写入途中回滚、取消后拒领、拒绝旧帧完成和完成后拒绝重放。独立代码审查发现草稿丢失策略键可能降为普通作业。工作台启动现从草稿和持久清单任一侧触发双向核对，实际入队反例在初始化前拒绝。最终候选的定向回归为 235 通过、2 跳过、0 失败。

第一次离线运输因夹具错用像素坐标，在十秒验收后未采用计划。用同一冻结原回复核实原协议为 `normalized_1000`，原图像素映射为 [179,120] 和 [132,73]；独立原帧重放也复现了误用像素协议的越界。修正坐标的首组旧夹具把实际入队种子写死为 0，原结果仅作该种子的开发证据。正式入队的两条对照随后独立完成。原始输出、失败及 SQLite 均在本机私有证据目录保存。

本轮未取得新云调用或正式样本。后续新帧目标身份和独立运动校准另有 Astra 计划。当前只采集票不提供发令权限。[核验](verification.public.json) · [启动防降级计划](../round-proposal-g3-workbench-capture-only-manifest-downgrade-20261205/plan.md) · [新帧识别计划](../round-proposal-g3-workbench-captured-frame-identity-20261205/plan.md)

## 复现

从候选源工作目录运行。环境使用项目虚拟环境。输出根须是尚未创建的私有目录。旧 `native_stop.py` 提供项目既有渲染锁和软件 EGL 探针。

```sh
stop_round="$round_dir/../round-proposal-g3-workbench-safe-stop-interval-fix-20261205"
PYTHONPATH="$PWD/src:$PWD:$stop_round" BIGSMALL_VLM_ALLOW_PAID_CALL=false \
  python -B "$round_dir/native_capture_workbench.py" "$workspace" "$archived_episode" \
    "$fresh" --seed 2026120510 --delay 0
PYTHONPATH="$PWD/src:$PWD:$stop_round" BIGSMALL_VLM_ALLOW_PAID_CALL=false \
  python -B "$round_dir/native_capture_workbench.py" "$workspace" "$archived_episode" \
    "$stale" --seed 2026120511 --delay 5.26
PYTHONPATH="$PWD/src:$PWD" python -B "$round_dir/read_capture_workbench.py" "$fresh" "$stale"
```
