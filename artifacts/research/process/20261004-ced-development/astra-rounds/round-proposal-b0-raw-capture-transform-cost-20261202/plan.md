# B0 原始采帧边界的转换成本

作者 GPT-6.2 Astra。

1. 目的与输入。冷读 c、d 均退出 0，JSON SHA256=1dc082fbafe6b5542359433e48610110e57a0c4e69f4f29483e4c01935bef408。两份真实原始 WAIT 第 128 步 CAPTURE END 同线程独占约 81.303/80.407 ms；其内部未分项。只在新私有目录做 CPU 软件复算，禁止运行 MuJoCo/渲染/网络/云/机器人命令；最多一个隔离候选，不改产品、原件、正式权限与固定顶视/OpenCV策略。先核对每个输入指纹、两次冷读与两个 acquisition-5 来源、尺寸、标定、时钟及物理关联。

2. 按真实实现区分重复遍历。_emit_operation_source 先 detach 轻量 ledger 行，再构造 BackendOperationBoundary；__post_init__ 分别 detach parameters 和 result。CAPTURE 结果持有 SensorFrame dataclass、instance_ids、instance_labels、pass_state_hashes。_operation_detach 对 dataclass 先 asdict（对其叶按当前 Python 版本机制处理），再递归映射、tuple、数组、模型与 deepcopy 回退；不能未经测量宣称 asdict 对每个 float 实际调用 deepcopy。原类实际名称为 VisualRawRecorderV3；_on_boundary END → _record_frame → _sensor_frame → observation_from_sensor_frame（Pillow 编码 RGB PNG、小端浮点 pack、base64、RGBDObservation.model_validate、checksum）→ model_dump(mode="json")。不把 PIL 称为 OpenCV。

3. 重构。两组独立使用各自 step128/acquisition-5 的源文件；验证 raw-artifacts 索引与原 PNG、depth.f32、mask.u8、source-frame.json。PNG 实际解码为 320×240 RGB bytes（不得将压缩 PNG 当 RGB），struct.unpack("<76800f",depth) 后组成 Python float tuple；核对 mask 和有效性、同帧时间、ID、scene、episode、intrinsics、camera_to_world、calibration、两 pass hash、空实例/原标签。重新经原转换和验证，要求与冻结 observation 的规范 JSON 全字段、编码媒体和 checksum 一致。depth.f32 只承载持久化精度，恢复元组不能冒充调用时 Python float 的原始高位；latency_ms 原值未持久化，按明确标记的固定软件值重构；从代码核对原拍摄的其他默认字段。原始 params/physics_state、记录器时钟、未保存的输入值若不能唯一恢复，列出各自来源、长度、填充值对计时/结果的限制；无法获得比对目标则不宣称整事件重放与真实字节相同。

4. 分量测量。预备真实形状的 BEGIN/END、同一正常 recorder 对应的 acquisition 和原 purpose，复用原 BackendOperationBoundary 和 VisualRawRecorderV3._on_boundary，调用正常 BEGIN 分配；复用合法软件 fixture 或最小确定性 CPU recorder 外壳。只替换无关外部硬件/时钟，记录 BEGIN 分配和时钟是否在计时窗外。按固定输入测四项：完整构造 END 边界加真实回调的串行软件路径；单独边界构造（拆 result 与 params、asdict 后递归）；以预构造 boundary 单独跑录制器 END，保持所有校验和真实 _frame_aux/_frames；用预构造 SensorFrame 单独跑 observation 转换及 JSON dump。可在非计分独立进程一次记录计数、嵌套 wall/CPU、各输出和失败；按栈计算独占，绝不把嵌套子路径相加。不得逐 float 加计时器，不预先跳过验证、PNG、深度转换或 detach 参与完整基准。报告基准覆盖的子路径与现场 80ms 之间无法归属部分。对于未知物理状态的 deterministic 替身，只能以 A/B 同输入证等价。

5. 唯一候选。仅在隔离导出的 backend.py 中作一处修改：_operation_detach 的最前面 if type(value) is float: return value。内建 float 为不可变精确类型，原 deepcopy 返回同一值；不快返 tuple/list/dataclass、bytes、数组、np.float 或 float 子类，不改 asdict/recorder/序列化。基线与候选从各自全新进程载入相同固定运行时和文件集，仅允许这一处差异；输出实际 import 路径和 hash。若基本语义控制不通过或归因不支持该候选就停止于 attribution，禁止转而测试另一候选。

6. 负控和字节核验。比较规范 detached 类型、键序、不可修改的 mapping/tuple、nested 容器原始之后被修改时两侧均无别名泄漏；float、±0、NaN payload、±inf 用 binary64 比特比较；自定义 float 子类带 __deepcopy__、np.float32/64、int/bool、混合 list/tuple、嵌套 mapping/dataclass、数组、模型、会报错的 deepcopy 必须走原路并与原异常和可见效果相同。深度/长度/掩码缺失、篡改 checksum、无效标定等分别在确有对应约束的原入口做负控，要求候选与基线观察到相同拒绝或原有通过行为，区分 _record_frame 捕获异常后的 ABORTED 与直接抛错。两源全字段、RGB/depth/mask、记录 payload、calibration、checksum、aux、pass hashes、record IDs/绑定及无副作用逐字节/结构等价；测试计时字段若需要受控时钟，固定同一输入且记为软件值。

7. 计量预登记。固定 Python/依赖/CPU affinity 和计时器，防并发负载；每源 AB 与 BA 两个新进程序列，每臂先 3 轮非计时预热，再各至少 21 次正式完整调用（每轮独立 recorder 状态，初始化不入窗）；记录原始 perf_counter_ns、thread_time_ns、调用次数、输入内容与输出摘要，独立进程跟踪峰值内存及空仪器开销。报告每源每序列独立 median、p90、CPU/墙钟和效应。候选只有在全部语义检查通过、每源两个次序的完整软件 CAPTURE-END 路径墙钟中位数均净省 ≥4.167 ms、CPU 中位数同向下降时列为后续开发候选。基线/候选结果不能用于推断八步整体达到 33.333ms，亦不改变 80ms 现场观测。未达阈值或基准不完整则仅报告测得的分项与局限。

8. 输出。保留两个历史源完整原件、失败及私有 trace，把新脚本、单处候选差异、测试、原件摘要、单项与整体独占计时、两次独立回读和步骤报告入账。原名义来源、权限、租约、TTL、帧/监测频率及硬安全全部保持。软件结果不增加物理、云、正式 B0 样本。发生计划外失败按项目流程另起 Astra 轮。

输入 SHA256 见同目录 plan.json。
