# Sparse 回归的隔离环境准入

## 原始现象

focused.log 只有 17 个点，focused.exit 为 143。PID 2435631 的历史 futex/epoll 与 SIGINT 未退仅属现场线索，不能确定具体 node、FastAPI lifespan、worker、相机或栈位置。第二版相机控制 7 项通过。本轮仅调整隔离诊断启动环境与超时证据。

## 对照工况

从固定 5192 run_suite.py 的 sandbox、environment 与 worker 入口复用 Standard-07 已验证的私有 /tmp、禁网、无凭据、LC_ALL=C.UTF-8、共享只读 venv、XDG 目录、全新 MODEL_CONTROL_DB、权限合格的空 MODEL_CONTROL_SECRET_DIR、BIGSMALL_DATA_ROOT 和 BIGSMALL_VLM_ALLOW_PAID_CALL=false。MUJOCO_GL=egl、LIBGL_ALWAYS_SOFTWARE=1，使用同版 egl_probe.devices()[0] 的唯一 software ordinal 设置 MUJOCO_EGL_DEVICE_ID，不硬编码 0；先存 EGL minimal_context、camera 与库版本/设备收据。各臂 pyproject、应用、tests 和 assets 均来自各自树；仅从已固定旧 round 导入 audit/egl 助手，打印实际模块 __file__，防止 baseline 遮蔽 candidate。按原 runner 的 bwrap 私有安全边界建立 vault；不向真实宿主 /tmp/vault 或默认库写入。

## 测试入口

在单独结果根先保存原 argv、PID/退出收据及两树 git 路径，按原 argv 仅 collect-only -q 写出有序 nodeids，定位第 18 项。原 fixture test_capture_works_without_model 在 tests/test_rgbd_runtime_control.py:150 通过 TestClient(create_app()) 创建真实 CAPTURE_ONLY 作业，固定 dashboard LOCAL_ONLY、临时 runtime DB/artifact_root 和禁止加载模型；_wait_for_status 的10秒仅在每次 GET 返回后检查，单次阻塞或退出等待须依赖外部边界。create_app 不挂 dashboard SPA；原 sparse 下先用现有 src/tests/configs/assets/data 等路径，对 FileNotFound 逐个查 Git 对象并仅补真实所需的只读文件。缺少 docs/output 不是根因证据，不复制共享运行库。

## 有界顺序

先在控制树用同工具链运行 timeout --signal=TERM --kill-after=10s 90s <venv-python> -X faulthandler -m pytest -p no:cacheprovider -vv -s -o faulthandler_timeout=25 --basetemp=<新私有路径> tests/test_rgbd_runtime_control.py::test_capture_works_without_model；再于候选树用独立根、同一配置运行一次。完整保存 stdout/stderr、exit、wall、nodeid、faulthandler 全线程栈、软件设备及子进程归属；外部监督 own process group/cgroup，到期只回收该次树且确认无残留。若 collect 显示另一 node 也必须以其真实 nodeid 独立定位。首项均过后分段串行运行原有序前缀与余段 -vv，使用按测得时长预先固定的整段外部预算，不将宽限当结果。固定库、源码、PYTHONPATH、scratch 容量和真实服务 tmp，保留两树唯一候选差异。

## 判定与并发

两臂相同挂点优先归入共同环境/服务候选，需 traceback 才归因；仅候选失败记录差异、暂停产品修复另请 Astra；两臂单项通过只能解除该单项疑点，原序列仍须复核。允许隔离的真实 native batch A/B 独立推进，优先使用不占同 EGL/磁盘/CPU 锁的准备与读回；任何共用 renderer、锁或 Standard-07 完整 suite 的资源时串行排队。无源码修改、无正式运行、不发云请求、不对既有 PID 作操作。

## Native harness 独立导入失败

工具 08d3bc，原 original.exit=1，导入异常在构造 backend 前，实际积分 0。核 simulation/models.py 第83行定义 PhysicalScenarioConfig。仅将诊断 harness 中该类型的 import 改到 cloud_edge_robot_arm.simulation.models，保留 SimulatorConfig 的生产来源、所有原 fixture 设置及断言。旧 native 根逐件封存，先用原控制与候选各自源做 import-only 校验并记录 __file__；另创新 native 输出根，在资源门允许时依前轮原设计运行 A/B，禁覆盖此次拒绝或用导入通过冒充实际物理。

原件及环境入口 SHA256 见 plan.json。
