# 付费启动前的 CPU EGL 设备诊断与恢复

作者 GPT-6.2 Astra。

1. 记录 PID 1815221、SIGSEGV、exit 139。原 stderr 包含 libEGL software-on-explicit-hardware 警告及 PCI 10de:2705，完整 stderr 私有原样冻结，公开记录只写摘要与指纹。paid/raw 已存在且为空；未出现 events、wire 或全局 paid.claim。前一 CPU EGL 免费预检双冷读相同，5155 物理样本、一次闭爪。错误发生在首事件前，EGL 设备选择为待验证假设，信号本身不能证明崩溃函数。不得读取或分发 core 中的私有内存。

2. 预算审计先于任何新启动。对照冻结 runner：本地 profile 装载先于仿真，唯一模型发送在 exclusive paid.claim 创建、写入及 fsync 之后。核查 load_planner → ModelControlService.visual_planner → 构造器在装载阶段无网络尝试、无调用者或其他路径消费本次配额；原 raw 为空且没有 claim/wire/请求回执，记录原进程终止和槽状态。仅就此 runner 的实际模型请求计零，不扩展成全机无网络流量。发现 claim、并行持有者、不确定或其他传输路径即停在零新增请求。历史 paid/raw、双回执、日志及锁不得迁移、覆盖或删除。

3. 零网络 EGL 定位：在相同 require_escalated 启动权限、同宿主 venv -I -B、相同工作目录/CPU 软件渲染设置的新短进程，与成功的默认 sandbox 各作一份只读枚举。最小白名单环境，去除模型配置和付费参数，不加载 planner、模型或场景。先用 GLVND Mesa 扩展 eglQueryDevicesEXT 和 eglQueryDeviceStringEXT 查询索引、EXT_device_software 标识及可获得的 DRM render node/driver，记录 EGL 平台、供应商、库版本/路径，不 dump 完整环境。不得为了找软件索引逐个创建已知硬件上下文。只在识别的软件候选上用隔离子进程设 MUJOCO_EGL_DEVICE_ID=<枚举所得索引>，同一 Mesa vendor/force software 设置创建最小 EGL 上下文，读实际 GL_VENDOR/GL_RENDERER/GL_VERSION 与 EGL_VENDOR/VERSION，要求 llvmpipe/明确获证的原 CPU 渲染器；只凭序号、Mesa 或环境变量不足。保留 stdout、stderr、退出状态及必要的已脱敏命令。不可鉴别相同 CPU 渲染器则停止，不发送请求。

4. 锁定成功环境后，用完全一致的 escalated 执行环境、相同设备选择和入口作全程免费实跑；唯一差异是无权付费且不加载模型。每次进程启动都重查软件设备身份，在实际采帧上下文中核验 renderer（无物理推进或动作副作用）；有差异在传输前停止。若宿主不能稳定提供 CPU EGL，可选择工具明确支持且获授权的默认 sandbox+网络模式，仍须在其准确运行环境完成指纹、完整零付费预检及当前双冷读。不得绕过网络授权、拆分仿真和网络以复用过期帧或使用 GPU。只有无仿真 EGL 诊断无法满足闭环，另保留完整试次证据。

5. 本轮可改仅开发 runner/launcher 的 EGL 身份预检、严格输出路径、定向回归及对应冷读摘要。使用原 PRIVATE 下全新 PRIVATE/preflight-egl-03/raw、PRIVATE/preflight-egl-03-a.json 和 -b.json；实际输出仅 PRIVATE/paid-egl-02/raw，全局唯一锁仍为 PRIVATE/paid.claim。严格无别名、专用模式、排他创建、当前 runner 与批准计划哈希、所有原件哈希、双读相同。清楚标记旧 02 物理成功和旧付费 launcher 启动失败。在新 runner、launcher 或运行环境指纹改变后，用最终指纹重建新双证明再授权；支付入口核验本轮计划和 launcher/EGL 指纹与新证明一致。不得修改旧证明使其匹配新路径。

6. 验证路径拒绝、拒绝硬件与错误索引、无请求/无锁时的设备预检失败、已有 claim 阻止重复、旧 paid/raw 保留。完成原回归和相同故障的完整零付费预检，独立双读必须证明实际持稳、LIFT SCENE_MISSING 258→258 或该次实测同索引前后不变、原三步前缀和四步窗口、真实后端只闭爪一次、终态和无安全违规、0 请求。将“环境可用”和“物理成功”分别记账。若证据完整，方可一次进入新的实际流程；云端 TTL 10 s、Rcap 60 s、抓持及动作标识门、双读、无重试和原预算全数保留。新付费阶段任意异常不再自行启动；是否已尝试/消费以独占槽、调用边界与 wire 证据分类，价格缺失记未知。正式研究新增零。

输入 SHA256 见同目录 plan.json。
