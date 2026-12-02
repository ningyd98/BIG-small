# B0 同宿主软件 EGL 序号与零网资产预检

GPT-6.2 Astra，2026-12-03。绝对 argv、cwd 与输入 SHA256 见 plan.json。

1. 原 asset 进程在 selected_software 第59行读取 MUJOCO_EGL_DEVICE_ID，值为空或非十进制，尚未验证设备、创建 session 或实际发送。此前八模式和 vault 原件继续有效。经文件核查真实 nominal.claim 与 nominal 目录尚未创建。

2. 同一宿主、候选绝对 cwd、原 .venv/bin/python -I -B；创建全新私有回执目录，umask 077。分离的独立进程 argv 见 JSON。第一进程执行 egl_probe.py enumerate，将 stdout 独占创建为 devices.json，另存 stderr/exit。实际 helper 不接受 devices 子命令，也不接收输出文件参数。仅从这次返回的完整 devices 数组筛出 software=true 且具声明软件扩展的行；若多条取最小真实 ordinal，零条/截断/不一致停止。保存选定行、所有行、主机/库、解释器/argv、SHA256。

3. 第二进程在启动前显式传入 MUJOCO_GL=egl、LIBGL_ALWAYS_SOFTWARE=1、MUJOCO_EGL_DEVICE_ID 为刚选定 ordinal 的十进制字符串。此 helper、capture_reset 和现 successor 均不读取 BIGSMALL_* 设备选择变量；保留宿主已有合法环境，不虚构别名或硬编码 #1。使用原 refresh_nominal_successor.py asset，继承原零网络审计、自检和两把非阻塞锁；不可用则等待，不绕过。内部重新枚举检查 software、对当前 display 句柄做绑定验证、检查 llvmpipe，输出必须同一 ordinal。无须额外创建独立无锁 context。

4. 以新名保存完整 asset stdout/stderr/exit，原件不覆盖；正常入口证明320×240、同步RGB/深度/实例三通道同一状态、模型/帧 SHA、原场景与 seed、零物理步、零控制、零云。检查 paid claim 仍不存在；后续父流程必须把同一合格 selector 用到名义/原生子进程，由其重新检查设备和显示身份。宿主或枚举变更先重新资格核验。若 asset 仍失败保存原件并另立计划；本轮不使用 paid 入口。
