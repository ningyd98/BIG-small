# G3 真实 EGL 设备与端到端时限鉴别

GPT-6.2 Astra · 29817ffa0341b31561b8adb1d30ba8db0f8dd576

## 基线与问题

原24120302恰600步/601帧、2.5模拟秒、37.545墙钟秒；原冷评分和完整帧源固定。对内部步1..599按互斥边界重算 wall ms 中位/总计：step begin→observed 17.201/10344.911，observed→explicit start 0.279/207.644，explicit start→end 41.014/24639.853，explicit end→next begin 3.632/2236.986。部分合计不覆盖首尾；套层时标不是纯 GPU 时间。目标是辨别真实硬件路径是否减少这些段，以及端到端门是否仍失守。

## 设备/执行权限

所有 GPU 探测和 native 在与既有 host 枚举同宿主的 require_escalated 窄命令下执行，限定单个研究 launcher、当前解释器、同一源 manifest、禁网络、无凭证/模型、无真实机器人；不申请任意 shell，不改设备权限。默认沙箱无 /dev/dri、nvidia-smi 失败仅代表沙箱。新 launcher 先枚举 egl_probe.devices 和宿主可读 sysfs PCI vendor/device/driver、DRM render/card realpath/major/minor、可获 persistent ID；设备 handle 只在本进程比较。原 ordinal0 和1 都报 card1/renderD128，不以 ordinal 或节点单独认卡。首选唯一匹配 10de:2705、NVIDIA vendor/driver、EGL_NV_device_cuda 的行；硬件需 re-enumerate 后锁定唯一同指纹设备，ordinal1 不能作为结果不佳时的备选。无唯一可验匹配则停止。软件正控单独进程维持原 LIBGL_ALWAYS_SOFTWARE=1 和显式软件设备；硬件进程在加载 GL 前 unset 该环境及强制 llvmpipe/swrast 的变量，只允许已登记驱动与 libEGL/GLVND 来源、MUJOCO_GL=egl、正确硬件 MUJOCO_EGL_DEVICE_ID。不复现旧软件强制+显式硬件组合；原139/错误仅为旧现场证据。关闭 core dump，保留准确 signal、exit、stderr、最后成功阶段。

## 零步原生鉴别

独立新目录先做选择器负控（双行歧义、错PCI/设备、GL软件 fallback、无扩展/无display、软件环境硬件选项），再以两个一次性 host 子进程分别运行软件和硬件零步真实场景。无命令无 fault，两方同 seed、真实 reset、相同 r593/模型overlay、K/外参与320x240、同一 RNG 调用顺序，各采一张真实RGB-D+instances。只有 MuJoCo 本次真正的 renderer context make_current 后，调用 eglGetCurrentDisplay、eglQueryDisplayAttribEXT(EGL_DEVICE_EXT) 与本进程枚举的指针比较，记录 eglQueryString、glGetString(GL_VENDOR/RENDERER/VERSION)、加载的驱动真实路径/版本；硬件必须符合白名单且非llvmpipe/softpipe/swrast，不能用另一个最小 context 为真实相机背书。记录三pass状态hash、无积分、相同 qpos/qvel/act/ctrl/sim time、同 K/外参、尺寸/数据类型、每份图像/原实例字节与 SHA。独立输出像素一致率、有效深度掩码差、共同有效深度误差分位、实例面积和重叠、盲ID及中心几何与静态参考。不设跨驱动图像逐字相同门；真实状态/配置须一致、两方通过原ID7检测和原尺度/平面检查，实例能与原几何对位；原有限深度平面阈值只用于其原定义。若设备暴露、上下文、媒体或对位不确定，则保存可达的零步原件、退出原因和未观测项，不启动运动。设备打开前失败无法声称有 GPU 帧；至少封存同宿主软件零步帧和硬件实际失败。

## 唯一完整槽与计时

零步成功、同宿主锁/空闲与资源通过才以唯一新 seed 24120303、全新 claim 执行同族开发一次。隔离薄 adapter 复用既有 motion_successor、score_key_successor 和 canonical 源；只改变 renderer 选择/证据封存及独立登记身份，原 seed 的角色与历史分组不复用。当前 renderer 指纹在本槽真实 context 再验。600次原 step(1)、601次原三pass、共享 RNG 按实记录，先60步，+Y 0.03m/s×1.5s 单次 qfrc，余180步，保留指尖终止、硬安全、期限、512MiB墙外120s/内113s、≥1GiB闲盘、外部命令云0。每步冻结全套媒体及定位，原 native_realtime_met 表达式与原 capture_wall_s、max_frame_wall_s 等字段逐字沿用；同时报告 2.5s 总墙与逐帧墙/模拟间隔、p50/p95/max。新seed/驱动与系统负载不是同一试次，报告观测差及其局限。不得移除默认step缓存图像、降低分辨率/帧数、改数据压缩计数或把离线解码移入原时窗来取得加速。

## 归因和验收

沿同一原打点重算四互斥段和未覆盖起止；另用零步独立 profiling 小流程，在固定抽样序号分别观察真实 cached capture、真实显式三pass与GPU读回、RGB/深度/实例编码、哈希、写入。围绕实际 primitive 和 serializer 用单调时钟/线程 CPU 透传及空探针对照。区分GPU异步提交和完成/读回，若放 fence/finish 仅诊断支线并另计，不得污染主墙门或重复累计父/子段。完整运动仅保留廉价原时标，任何额外采样的开销单列。两次独立冷读 native 终态、源/renderer/三pass/硬安全/故障/600及601完整分母、OpenCV盲判、真值与运动误差。未过墙门仍报告可归因的改善和剩余；无帧/早停不得补试。旧2.5s不是正式动作/实时证书，GPU存在也不授予原正式资格。

## 运行配方

拟新增本轮私有 renderer_probe.py 的 enumerate/check/zero 和 renderer_motion.py 的 register/run，先静态复核 import、原 pins 与尝试账本。每个零步进程 timeout 45s，独占设备锁；示例在核准宿主上下文执行 .venv/bin/python "$ROUND/renderer_probe.py" zero --device hardware --registration "$NEW/devices.json" --out "$NEW/hw-zero"；随后只有已达门者用 timeout 120s .venv/bin/python "$ROUND/renderer_motion.py" run --registration "$NEW/motion-registration.json" --out "$NEW/session"。若无宿主批准记录明确的 permission stop，继续软件零步或原件只读归因，不换范围解禁。所有诊断无云/硬件机器人/生产门修改，本轮只写计划。

## 输入 SHA256

- 4087bce733a545a2b96e15d59af2d4a39770c9702a2f28eb0105cc072193085b  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marked-family-target-motion-20261203/plan.json
- 16e5943ab5b6b26eac0477bc5693bbde530bcf72ed1f0120dd3b0ed51149f4a6  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marked-family-target-motion-20261203/target_motion.py
- e89b0034e76a929c1ab25c822d5b926966e585bf09d3ea99cb5849656c98fa72  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marked-family-target-motion-20261203/score_motion.py
- b51ec991c3f9a0f8c09e3268c187128dda8633e4c313cebe64d8418ee1a13349  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marked-family-target-motion-20261203/motion_inputs.py
- 01182b57b515d5057b3207cdc3bbeb7762ba0d40786d123ceaaf098e3b27d32a  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-target-motion-actuator-receipt-20261203/plan.json
- 64db80347a2ac7917843fc56169de8b7cd1cce29f53d969182cf405d264237f5  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-target-motion-actuator-receipt-20261203/motion_successor.py
- ea4ceedb7491bfd302346b3faf933ef850cdee2aeb2f575a5707c3ddbaa42993  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-motion-blind-key-order-20261203/plan.json
- 3c29dd9a8daf2cc5d9bb833e35a21cdc6b1e1ef62ec2508752fb6368cbdc4318  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-motion-blind-key-order-20261203/score_key_successor.py
- b925cd7cb4c0cf7dd56d8588c40161b21eb999b429e411be67183094304a9bcc  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-motion-blind-key-order-20261203/key-readback.public.json
- e7d2ee3bbdda3021af9d55ab2c04ed11f3f46499b3d5143f01ae3c5876b4a91d  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-sol62-prefix-paid-egl-20261202/plan.json
- 6bf1ad42c06242e89c76ea1daef915a396850243319c77af2348b2318b59dba6  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-sol62-prefix-paid-egl-20261202/step-report.md
- 460b720819a1402048fd0d7cd45bf7cd79210fcd6815cf7a5d80d1530e90a857  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-sol62-grasp-prefix-20261202/egl_probe.py
- ecaba40cac97bedcaee42e0f702716d836bc0c2c39b4310d4c41cb5cf8fabb1e  cache/research/proposal-all-tests-sol62-20261130/g4-sol62-grasp-prefix-01/paid/launcher.stderr
- 690e07064753123c967bbac0180f32da6a753a5bd8b79a47644cef58e776d9f0  cache/research/proposal-all-tests-sol62-20261130/g4-sol62-grasp-prefix-01/paid/launcher.exit
- babc012dfd844b0bebbabca7e6ab7049269c61575a118e7da44786502f0bd237  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/devices.json
- 2a4f2769c24655bb5d95677ce0e509d94578004e6640282f81c21a3ce2c4d7fb  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/registration.json
- 6c375bce17cedbbcf6ddcdea5a52ba933a740f94a2f5c6553822c0f365e92902  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/cold-key-a.json
- 6c375bce17cedbbcf6ddcdea5a52ba933a740f94a2f5c6553822c0f365e92902  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/cold-key-b.json
- b925cd7cb4c0cf7dd56d8588c40161b21eb999b429e411be67183094304a9bcc  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/blind-key-diagnostic.json
- 56b61e394a4ec09675b26ab38011be91951c730ca69d87a5c18ea30808b772e6  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/session/terminal.json
- 32b9484f6fb6d1a669b85b68e0b2aab807dfc089e7916a43839e07e8f66af6aa  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/session/frames.jsonl
- c50e68112408620a62ee8a8fdc7c6b5cc73272aecf1f3c7d9bb07ac2ba061c5d  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/session/physics.jsonl
- 894d5c5e27888b062be36c8f30dcc92a0743f9cafdbb090e97930d3d8ebb6044  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/session/egl.json
- 498efa2b2947d70cce8e311aa57a77fbcb50a978db592f44cba8d0ac2f5aa7e0  src/cloud_edge_robot_arm/simulation/mujoco/backend.py
- d85aa6eda7c9f658f2e3bb550c44b3462ebd65e290d5c7d9b79fa30639136e2f  src/cloud_edge_robot_arm/simulation/mujoco/camera.py
- f8121afbed70cb1ed8fa182c0b5595c54e12b88989c591878ac9987d8fe7ec7b  src/cloud_edge_robot_arm/vision/capture.py
- 68f9e6e0675a4b6ccdead896bd767c685fd53357591ab1fdf4d71d124c72264f  src/cloud_edge_robot_arm/vision/pose_markers.py
