# 开发测力场景的软件 EGL 设备准入

GPT-6.2 Astra · 2026-12-02。首次退出、已登记输入和历史真实EGL资格散列见 [plan.json](plan.json)。

## 失败实证及启动计数

第一个注册后的 run 原生驱动进程退出1、stderr定位 run 第94行 → minimal_context → selected_software 的 selection.isdecimal()，错误为 An enumerated software EGL ordinal is required。私有 native 目录已创建但为空、无egl.json；根据调用顺序，此处在devices枚举、GLContext构建、模型加载、复位、任何mj_step之前。故实际驱动启动1、此次EGL上下文0、物理episode/步/动作0；不能报告从未启动过进程。错误独立证明变量缺失或非十进制，任务记录指向清洁env缺失；当前无逐键前次环境快照时，不虚构其值。锁定原native.stdout/stderr/exit、空目录、登记2026120202、原预检/四项测试。历史A-recovered的软件ordinal 0和llvmpipe只作资格对照，不作为此次枚举值。

## 可执行的零物理准入

在原软件渲染全局EGL锁/renderer资源互斥下用原受信解释器、相同最小allowlist环境、原目录/原版本绝对probe路径，先运行 .venv/bin/python -I -B <egl_probe.py> enumerate，保存完整设备表、退出、允许的非秘密环境和锁身份。选择唯一与原批准Mesa软件身份/扩展匹配的枚举设备，歧义或没有软件设备即停止；显式将十进制 MUJOCO_EGL_DEVICE_ID 与 MUJOCO_GL=egl、PYOPENGL_PLATFORM=egl、LIBGL_ALWAYS_SOFTWARE=1、原Mesa EGL vendor配置传到两个子进程，不依赖登录shell变量。再执行同一解释器 <egl_probe.py> context，取得1×1最小上下文/绑定显示和设备、llvmpipe、库路径及SHA，对照原native平台与历史2份实际环境证据。允许枚举、创建释放一次最小上下文；不加载场景、不初始化物理引擎、不reset、不走原生轨迹；保存其真实退出。缺值、非十进制、非软件、错显示或指纹不合格均须拒绝。仅记录非秘密env，不输出其余宿主变量。

## 唯一恢复与预算

无孤儿先前驱动、独占全局B0/云共享EGL与renderer锁、原12条账本未漂移、注册与配置一致、磁盘原门通过，且上述context在同一受信环境通过，才允许重新启动一次实际自然开发前缀；receipt记录前次进程和零测量判据。原始native目录和日志保留不动、不改名或删除。专用排他新目录 native-egl-admitted-01，外层stdout/stderr/exit与launch/environment也使用新名称。优先可用的已审新输出参数；当前驱动硬编码 PRIVATE/"native"，只许可狭义改这一输出绑定为规范、唯一的新私有子目录，保持mkdir排他和登记根/计时/门槛不动，保存预镜像与diff、核验语法和四项定向后再启动。实际场景相机沿已有自然采集验指纹，不引入新图像/预热/物理步。不得再次执行register或改seed/方向。最坏总计2个驱动启动、最多1个产生物理观测，枚举/最小context进程分列。沿用原2400步、60秒故障、300秒开发上限、1800秒原操作外界及2GiB限制，不增加配额；从实际可验证时长扣除前次启动与准入开销、单列全部成本，无法核清余量时保守收紧外层时限或停止。此次任意再失败均封存，禁止自动重启；先前产品/正式/付费预算不动。

## 验收与停止

启动前真实检查资源所有权，遇其他任务占用等待，不抢锁。如需读取代码实际使用的内部锁，保持原次序，避免同进程重复占用。取得实际进程映射/库版本、argv、明确device ID、启动/结束wall和原实际camera证据；完成后沿用母计划独立两次冷读，仅依据真实保存数据判机制。未运行时保持未运行，零步骤验证不算开发力证。原0013只读预检和十二条分配不变，绝无正式G4/云/真机新增。
