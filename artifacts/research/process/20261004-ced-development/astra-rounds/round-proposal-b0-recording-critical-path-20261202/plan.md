# B0 原始深度验证的录制关键路径

作者 GPT-6.2 Astra。

1. 基线与问题。固定 667a715d0ee2199fba2910a1b17eb6538f05a0f3。984569 真八步 394.090901 ms / 33.333333 ms；仅从当前轨迹扣除三组来源/租约/其他守卫也剩 75.042215 ms。当时 CAPTURE END 27.338 ms；该跨度不是全部深度验证成本。既有容量 2、33.333ms 生产节拍的软件队列两轮共 48/48 次 durable ACK 错过窗口，其中历史队列输入是已生成的媒体字节，不能把更快的转换直接算成队列持久化节省。先复核双冷读/输入哈希、原时间戳、生成场景、PIL/NumPy/Pydantic 和 CPU affinity；只做本地受限无网络软件对照。保留旧链接、generation、队列等反证。

2. 唯一新候选：RGBDObservation.validate_pair 把已验证长度的 little-endian float32 深度 bytes 用 struct.iter_unpack 构造成 76800 个 Python 值、再遍历检查 finite/nonnegative 并生成正值 mask。只在隔离开发树对这一段做原始 bytes 到同长度 mask 的 native 批处理，消除每像素 Python 解包对象与多次遍历；保留模型校验入口与抛错顺序。可用已存在的 NumPy 对不可变 bytes 作显式 dtype="<u4" 的只读视图，从 IEEE 位判别：绝对位值≥0x7f800000 拒绝，符号位为 1 且绝对位值非 0 拒绝；+0/-0 均给 0，合法严格正值给 1。显式 uint8、C 顺序 tobytes。保留原长度检查、base64/PNG 验证、mask 比对、相机/时间/校验和、事件/文件 bytes、同步处理及顺序。不复用前帧、不缓存验证结果、不换压缩设置、不合并帧。NumPy 是可选依赖，须在无 NumPy 的基础环境仍走完整原分支；严禁变更基础 wheel 依赖或顶层强制导入。不可用时只改数据路径选择，不能吞下校验错误。基线为 984569 已验证的 float-detach 开发候选，不是未经该优化的产品 baseline。新双树必须只有 observations.py 这一差异。

3. 输入和归因。读取 984567/568/569 每份 acquisition-5 的 source-frame、PNG、depth.f32、mask、标定、pass hashes 及各自 raw-artifacts 清单；使用实际 bytes 和同 ID/时间/episode，通过原 load_scene、BackendOperationBoundary、VisualRawRecorderV3、observation_from_sensor_frame。归档 depth.f32 足以做验证器精确输入，重构上游 SensorFrame 的 Python float、latency 和物理上下文仍遵循已有复构限制。另测原 strict model_validate、本候选验证及整个同步 CAPTURE END，计时区禁止跳过其他工作。原队列的已编码输入用作负因果对照：该候选不会减少其每帧确认义务。不要把 48 次历史失败改标。

4. 先在完全相同的合成二进制输入上做独立 RED（新批处理还不存在或旧实现逐元素遍历；不得强迫原实现出错）。通过所有类型/边界对照才计时。每源 canonical JSON、原始 RGB 与 depth bytes、derived/supplied mask、校准、checksum、录制状态/aux/绑定逐字节比对。正/负零、最小/最大 subnormal 和 normal、最大 finite、各符号 inf、qNaN/sNaN、负 finite、混合数组、错长度/大小/编码/掩码与多错优先级、1像素/非对齐字节/最大原许可尺寸均覆盖；固定种子至少 65536 个 raw uint32 位型做分块 differential，比对原同入口的通过/拒绝、第一错误路径/消息；不要用混合数组第一个 NaN 掩盖其他位型。逐个边界及分类全合法集合/单坏值插入多位置。无 numpy 环境单独检验原分支及无新网络、无输入可变别名。失败保留输入和位型，停在软件诊断。

5. 可执行步骤。开发者只在本轮新增 bench_depth.py、readback.py 与隔离单文件 patch；提供 argparse 的 --source-root、--frames-root、--output、--mode（gates/bench）等，输出必须全新，源码树来源固定。使用原私有 host Python 绝对路径，在空 cwd 下执行“<python> -I -B <round>/bench_depth.py --source-root <A或B> --frames-root <private-cache> --output <new-dir> --mode gates”，再以相同入口 --mode bench。真路径、SHA、CPU 亲和/线程计时器、具体命令落盘。两源以上各用 A→B 和 B→A 全新独立进程，固定单核、预热3次、计分21次/帧/序，采原 perf_counter_ns 与 thread_time_ns，报告 median/p90 及每个原样记录的输出摘要；tracemalloc 或 profiler 单独非计分。首次 numpy 导入/进程启动另列冷耗时，不隐藏首帧。网络、设备、模型、管理员、挂载、云与真实物理禁用；无权限仅报告。整个新试验≤20 min 墙钟、≤512 MiB 新存储，每进程≤120 s，每阶段失败停止；复用所有历史原件只读。

6. 预登记分支。仅当所有语义/错误/顺序控制相同，三帧两次序完整同步 CAPTURE END 各净省≥4.167 ms（原一物理步），CPU 同向且 p90 不退化，才能建议另轮用全新合法原 worker 原生验证；性能不稳定或不足只记录软件结果，不放大至其它编码候选。现阶段零原生试次。即使把完整 27.338 ms 都移除，394.091 ms 也无法到达 33.333 ms；异步搬移或不等 durable ACK 均不计收益。同期若需要查当前主机瓶颈，先做原队列分量对照（写文件/文件 fsync、目录 fsync、rename、ACK、到达→开始等待），只在私有临时普通文件上，以原文件格式/次序和每一项同步确认、同文件系统、同字节数，允许每源一次 24 帧受控复算，不变更原采集；记录 mount 类型、CPU/亲和、cgroup CPU 配额/节流、调度等待、可用容量、库版本，不披露凭据。若预算限制优先完成主候选与既有队列冷读。

7. 能力判定。与已获授权且环境支持的第二台主机比较只在实际可用时进行，带相同输入摘要、Python/库、CPU/core policy、EGL/camera 既有口径、FS 与 fsync 语义、相同负载/队列容量/首尾清空，设匹配或显式分层；普通 tmpfs 或不同持久化条件不能作为替代。没有受支持主机则只交可重复命令与当前主机测值，不能归因硬件或宣称可达。用现场独占账本列串行余量和不可重叠依赖，记录权限、租约、硬安全、TTL、本地5s/云10s和完整原件保留；下一轮若需改同步确认合同或异机实跑必须单独规划。当前 G0/B0 正式计数、云、动作与物理新增均 0。

逐文件 SHA256 见同目录 plan.json。
