# 独立开发右指前缀：实际相机初始化后的上下文核验

GPT-6.2 Astra · 2026-12-02。失败原件和代码输入见 [plan.json](plan.json)。

## 失败、计数与先决条件

真实原A已启动一个开发原生进程并取得minimal EGL回执，apply_scene已返回；读取空_camera时报AttributeError，精确位置早于patch mj_step、backend.step(120)、故障和run_teacher_episode。原dynamics空、无result/compiled.mjb，B目录不存在。空日志本身不足证明未执行；以完整栈、固定源控制流、目录/进程和12条账本校验累计自然前缀0、实际旧启动1且已退出；历史CPU/EGL使用和失败永久留存。确认无孤儿原生进程、锁归属无冲突且登记文件字节相同，否则不启动。禁止重新选seed、重写registration或修改旧A。

## 冻结调用路径

vision.capture.MuJoCoCaptureSession.apply_scene委托datasets.rgbd.capture.apply_scene；设置实际模型相机参数和场景，reset/forward准备数据，不保证RGB-D相机对象已创建。原开发路径普通backend.step(120)结束调用_update_sensor_frame；在已启用RGB/深度、非on-demand及普通observer路径才懒建MuJoCoRGBDCamera并作原有缓存采集。在按需路径其返回时仍可为空；教师run_teacher_episode的首个_capture明确调用capture_sensor_frame_with_instances，完成后已有AFTER_CAPTURE，早于首个动作。无须假定apply_scene或首个物理观察已创建renderer，也不得把minimal EGL的身份当作实际相机上下文。

## 最小修复

只允许调整私有开发驱动的上下文核验位置与阶段名字/目录映射。对A/B在相同已有边界做一次验真：优先在既有backend.step(120)返回且相机/renderer已存在时验证；若合法on-demand尚未创建，延至教师既有首次AFTER_CAPTURE且actions为空；必须在第一条动作派发前成功，用实际renderer上下文、真实GL vendor/renderer与资格回执一致，记录phase、原步数、帧/命令计数与原生库。该检查不调用capture、mj_step、mj_forward、额外渲染/预热，不改变原故障、动作或采样。无法取得匹配的实际上下文即保留失败停机。保持原节点/阈值/相机/可见标记/渲染参数和原计时预算。

## 恢复命名及阶段门

用新排他目录 A-recovered、B-recovered，逻辑模式继续分别为A（原观察）和B（只读仪表），禁止将路径字符串作为模式导致A误开测力。B的依赖显式指向本次A-recovered真实成功回执，验证原登记场景、源、两动作/自然前缀、实际相机身份、frame/controls及上限；不使用旧失败A路径。日志分别新建，不覆盖A.exit等。最多再各启动一次；任一新启动无论失败位置均自行停止，不能自循环重试。最终计数原始失败A一进程+最多两次恢复启动，累计至多两个自然前缀，且原开发上限600秒总生产预算/4800步/2GiB须计入已实际耗用和剩余成本；无法证明剩余资源覆盖则报告停点。

## 验证及验收

先用临时无原生对象覆盖延迟构造、现成renderer、错误fingerprint、教师首次AFTER_CAPTURE前后、未完成A拒绝B、路径冲突和仪表模式A/B负控；检查无额外步、帧、命令或模拟入口。再在B0/云开发共享EGL资源锁和原renderer锁按既有顺序独占，其他工作在运行时等候，不抢锁；核对磁盘和权限。每次保留实际进程、退出、EGL双身份、注册sha、钩子范围、动作/步/原件；按母计划独立双冷读力数据和A/B轨迹。任何意外新根因另订Astra，冻结12条原池分配、无真实硬件、云或正式G4。
