# B0 向量深度角色的本机凭据与资产预检

gpt-6.2-astra · 仅计划 · bb2649fb9268ad58b37045f71f89762dcf8b9bf7

1. 封存 first-preflight.stdout/stderr；新的私有回执分别命名 vault-host-01、asset-host-01（各自 stdout/stderr/exit）。复核计划输入和预算 verification.json，查付费输出及全局 claim 均不存在。首次失败在 get_profile → has_secret 的封装读取；同一异常涵盖锁、权限、完整性等，单凭异常不能锁定系统调用。

2. 沿 12 月 1 日已验证的本机入口，对同一解释器、原用户、原绝对 data/model_control.db 和现有 secret store 配置作一次经审批 require_escalated 的零网络预检，无持久前缀规则。默认 ENCRYPTED_FILE 使用原数据库绝对路径派生命名空间，读取也要 O_RDWR 打开并 flock。核对用户/目录选择一致性只记布尔值，避免输出环境、库内容和钥匙。保留既有仓储构造时的幂等初始化，禁用注册、更新、复制、权限修改及显式取钥。历史同条件成功只证明路径可行。

3. 固定候选目录为 cwd，使用原项目 .venv/bin/python -I -B；短只读外层在 runpy.run_path 前以 sys.addaudithook 拒绝 socket.connect、socket.getaddrinfo、socket.sendto，入口 sys.argv 为已哈希 run_vector_nominal.py --preflight。冻结外层并先在无凭据子进程对三种事件做拒绝负控。保留退出码和脱敏断言。核对模型、原配置版本、三个角色值、原设置、expected_bundle 与旧证据拒绝；零请求、零 claim。审批被拒或同宿主仍失败，保存结果，停在凭据门，不更换身份或存储。

4. 资产为独立零付费前置。实际 B 与仓库四个 XML 逐字节相同。正常 probe 显式 320×240、RGB+depth、domain_randomization=False、seed=0；默认 model_path 相对 cwd，后端该分支走 MjModel.from_xml_path。B 的 scene.xml 未见 file/include 引用。固定 B 为 cwd，解析实际 XML 依赖引用和默认模型绝对路径并记录哈希；同时确认 candidate 包、probe、config 真实导入来源。不得从工作目录外隐式借资产。四个 XML 的数量本身不能推出资源缺失。

5. 在与付费运行相同宿主/同软件 EGL 设置，单独无凭据和带拒网审计的子进程获得原两把 renderer lock（非阻塞），以旧 egl.selected_software() 验证 llvmpipe 与实际软件 ordinal，禁止 GPU fallback。完全照 probe_rgbd_roles.py 的 SimulatorConfig，进入 MuJoCoCaptureSession、reset S01 后一次 capture_with_instances，记录原生源、场景/seed、尺寸、非空 RGB/深度/实例、三 pass 状态 hash 相等、采集前后物理步和动作计数不变，再释放锁。验证正常库和模型来源；如报错保留原异常与缺项路径，禁用临时 XML、下载、改树和替代模型。需新资产/不同入口则另立计划。

6. 两门成功后再以相同 B cwd、原解释器、同宿主/凭据命名空间、经审批运行唯一已哈希 launcher：<project>/.venv/bin/python -I -B <absolute-role-round>/run_vector_nominal.py。保留两锁、既定软件 EGL、授权开关、现有 durable exclusive claim、先验预算及首轮+3 warm 最多4次；单一 launcher，禁止第二次尝试、试探网络或重置 claim。沿上轮独立冷读、费用未知处理、10s 云/5s 本地约束与证据边界。角色资格须由真实原协议报告决定；后续八步计时零云且另行授权条件照原计划。

输入 SHA256 见 [plan.json](plan.json)。
