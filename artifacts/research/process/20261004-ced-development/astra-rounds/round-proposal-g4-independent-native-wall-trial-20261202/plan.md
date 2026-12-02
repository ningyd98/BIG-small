# G4 独立开发原生墙钟实测

规划模型 gpt-6.2-astra。输入路径与 SHA256、固定版本及私有输出命名空间见同目录 plan.json。

## 问题与原始证据

原 v3 的 0002 从第 120 步注入，360 步结束注入，361 步进入恢复。真实 60 秒保护闹钟在教师动作返回前触发，附带 dispatch 无法唯一对应。前轮普通 v4 重新登记仍按设计拒绝执行，冷导入发现 training_slot_meter.py 未被固定清单覆盖。原账本 2/200。假设当前完整冻结源码可经普通入口产生一个独立、真实的开发测量；一次试验不足以推断版本性能差异。

## 复核与范围

逐项复算 input_sha256 和两个 HEAD。原目录只读，保护所有 canonical 版本、冻结原件、原始账本与输出，比较执行前后递归文件清单、内容 SHA256 和 allocation 数；锁文件按既有协作方式使用。只准在全新私有命名空间存历史目录、投影、独立协议、日志、测量和 raw，步骤报告与审计工具可写本轮目录。禁止更改产品、协议源码、预算、权威工厂、身份检查或原历史文件。

## 物理来源与身份

核验 canonical history.json 的 31 个原始来源路径及 SHA，把每一原始来源和 canonical pools.json 本身列入 catalog。独立遍历六池全部行，复算原始 group_id、scene_hash、_physical_key 并检查完备，记录池计数和交集。按成对实跑两臂原始 XML、S01/31 设置、实际初始状态、模型 body/geom 配置提取同口径初始 target/destination/distractors 与具备的物理属性，核实两臂等价，记录真实原始标识、独立资源和初始化/亚步前后差别。使用来源绑定的 JSON 投影及逐字段溯源加入 catalog；保持真实缺失，无法映射时用候选与实测几何的共同字段保守排除；无法证明分离则不能执行该分支。重新检查库存全部 group/scene/物理键及 canonical 元数据中的别名，无未解析组。assignment_id 是池内序号，可在独立建账后局部重复；记录 lineage+assignment 及实际组、场景、物理键，禁止复用 canonical 实例。

## 源与环境

从已知 nested commit 的 git ls-files -z 取得全 tracked src/scripts/configs/assets、被引用的 tests/协议文件、BOOTTIME platform evidence 和依赖的本地资源；推荐 git archive 固定源码到全新目录，复算各文件和 Git blob，核查符号链接与外部目标。若使用现有工作树逐文件比对 commit，并查明所有未追踪项和 import 搜索优先级。全部覆盖两条 G1 条件依赖路径及 training_slot_meter。预先独立冷导入和运行后复核实际 Python 项目模块路径、内容与共享库/实际 XML include、视觉和物理资源，使用无侵入 import verbose 日志/系统文件访问记录并在事务外计算散列。执行前后重算清单。固定绝对根 .venv/bin/python Python 3.12.3、mujoco 3.3.7 numpy 2.5.3 pillow 12.3.0 pydantic 2.13.5；核实真实 sys.executable、sys.prefix、发行包路径、环境清单摘要、EGL 驱动/设备、内核 boot_id、CLOCK_BOOTTIME 支持。清空外部 PYTHONPATH、凭据、模型/网络配置、禁用用户 site 和写 pyc。不得依赖另一份 checkout 的同名模块。

## 准备与审阅

执行以下 commands，均用同一环境、工作目录为固定 nested 源根，R 为绝对根，P 为绝对根 .venv/bin/python，CLI 为固定源绝对 scripts/generate_rgbd_protocol_evidence.py，D 为根下 private_namespace。验收每次新生成的 generation.json：路径、版本、全部载荷散列、环境、来源、seed、六池 3260、独立 origin 和空账本、墙钟合同；用冻结协议 content_digest 重算确定的 header 与 CLI protocol_hash 相等后才设置 H1/H2/H3。按 frozen pools.recovery 的行序选择 schedules[assignment_id].eligible 为 true 的第一行并冻结 A，不按时间/难度重选。独立核对整池及入选行的三个身份集合与全部历史零交集。

## 独占与预算

在执行前取得既有 nested experiments/results/g1-visibility-pose-repair-20261124/egl.lock 的同一 inode 独占 flock，另序列化 canonical producer/renderer.lock 的既有 inode 与其它共享 renderer 使用者。原生 v3 将自行独占 D/renderer.lock；核实三者路径/inode，避免同锁重复自锁。串行预检并保持外锁到退出。固定 MUJOCO_GL=egl，真实 320×240 RGB-D、120 settle、原故障及动作。Linux BOOTTIME 的故障墙钟和仿真时间各 60s，操作最多 1800s、留存 ≤2GiB、保留至少 10GiB 可用空间（执行前额外预留最大输出空间）。单一原生 alarm，无竞争计时器。零供应商调用/联网/硬件执行。

## 执行与取证

在预检确认 eligible、attempt 1、独立 v3 的 allocation_directory 恰为 D/v1/allocations、预检返回 H3 后单次启动。不预写 allocation，不直接调用私有 collector 或传入自造 lease。出现分配或部分输出即消费，无重试/换号/新目录复跑。保留真实退出码、stdout/stderr、原始 allocation、执行计划、源动作/帧/深度/故障/控制、连续物理 journal、墙钟 startup/journal/terminal、异常及所有已写字节。独立冷进程调用 verify_recovery_wall_receipt(output, frozen_plan)，独立按 T5 从原始状态和控制重算故障、教师 dispatch、最终稳定区间、违规、步时、BOOTTIME 故障/首次恢复和总时长，逐一记录缺失或不完整的上下界；不得以模拟时间充当墙钟。超时直接报告原生失败。无真实成功 receipt 不认成功，无论结果正式样本新增 0。

## 可替代的实测

只在独立原生路径执行前因来源闭合、同环境或命名空间资格不足而不能执行时，允许一项预登记离线性能微测量（若硬件/锁等通用先决条件不可用则停止）。使用固定 nested 的公共 MuJoCoPhysicsBackend + SimulatorConfig 及 PhysicalScenarioConfig 默认开发场景，以新 seed 2026120201、相同 Panda scene.xml、320×240 EGL RGB-D、原 dt 建立独立重置；独占上述 renderer 锁，120 步 settle，然后套用同样 240 物理步和每步公共 capture_sensor_frame 的已登记工作负载。分别测 BOOTTIME、步数、模拟时长、实际 RGB-D 字节和 hash、动作/状态样本及每步耗时，以同样 60s 保护终止并保留部分日志。只称物理步进与渲染吞吐，明确与 G4 fault/teacher/T5 的不同。单一未分配开发案例，绝无私有 collector 或协议授权。若正常主试验消耗 allocation，则禁止以此替代原结果。

## 停止与交付

原始失败/部分成功按事实保存，计划外根因或范围变化触发下一轮 Astra。报告分别列软件验证、真实开发试验、原 G4 正式研究验收。公开只提交派生证据、步骤报告、封闭性审计和 raw 清单。核对原账本仍为 2/200，canonical 0003 未消耗，独立账本单独统计。

## 普通 CLI 命令

```bash
"$P" "$CLI" --prepare --protocol "$D/v1" --seed 2026120201 --history-catalog "$D/history-catalog.json"
"$P" "$CLI" --prepare --protocol "$D/v2" --successor-of "$D/v1" --expected-predecessor-hash "$H1"
"$P" "$CLI" --prepare --protocol "$D/v3" --successor-of "$D/v2" --expected-predecessor-hash "$H2"
"$P" "$CLI" --protocol "$D/v3" --assignment "$A" --attempt 1
"$P" "$CLI" --protocol "$D/v3" --assignment "$A" --attempt 1 --expected-protocol-hash "$H3" --execute-once --output "$D/raw-attempt-1"
```

双臂 physics.json 第 0 步目标中心 [0.45, 0, 0.035]、目的地 xy [0.2, 0.25]。用原始坐标系及精度比较候选，要求目标与目的地均可区别；只用于排除，禁止补造 SceneSpec。四个源码/资源目录预期有 895 个 tracked 常规文件，另加入已固定的 platform report.json。
