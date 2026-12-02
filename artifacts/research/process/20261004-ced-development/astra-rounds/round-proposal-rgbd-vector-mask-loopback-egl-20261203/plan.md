# 回环网络命名空间中的 MuJoCo 软件 EGL 初始化

GPT-6.2 Astra · f002d403bc7f06a74a3e879e428c3129ce994634

## 现场与假设

原 sandbox 扩展精确回收：SIGINT 未退出，按身份 SIGTERM 后143。后继 rootless namespace 经独立 preflight 证实仅 lo、本地HTTP/Unix/asyncio 可用、禁外部；两精确节点均 PASS。完整283节点已收集，第一个 test_render_passes_share_frozen_state setup PASS，call 进入 MuJoCo EGL display 初始化后 SIGSEGV，子进程 -11、外层245。未验证其余282个节点。堆栈仅定位到 egl/__init__.py:56 的驱动调用，无法判断单一变量致因。原额外 EGL_PLATFORM=device 与 __EGL_VENDOR_LIBRARY_FILENAMES=50_mesa.json 及未选择 ordinal 是待区别的配置；历史硬件GPU指纹不能充当软件 renderer 的合格指纹，已有 nominal/supervisor/egl.json 为 llvmpipe 参照。

## 限定改动

只调整外层研究 runner 启动环境和诊断，保留既有 run_loopback.py、pytest 模块及产品源字节。当前 repo HEAD 与冻结产品 HEAD 分开记录，对照目标测试树/observations.py 实际字节一致。不得在失败版本上原地写输出或用单独 pytest 测试替换初次记录。

## 网络及软件驱动准入

新前缀和新私有 scratch，沿原真实 launcher 创建用户/网络 namespace，在同 namespace、同用户/UID 映射、同 Python 和库、同 cwd/cgroup 与后继 pytest 一致的环境先重新运行原 lo/AF_UNIX/禁止外部4项负控。显式 RLIMIT_CORE soft/hard=0 并在子进程确认，不执行付费/不加载凭据。仅 MUJOCO_GL=egl、LIBGL_ALWAYS_SOFTWARE=1；在加载 OpenGL/MuJoCo 前移除 EGL_PLATFORM、__EGL_VENDOR_LIBRARY_FILENAMES，并记录其 absent；同时移除或拒绝未预登记的驱动/平台/预加载覆盖。不猜设备号。以原 egl_probe.devices 在目标 namespace 本机枚举出唯一 software extension、非硬件节点的候选，记录全部行和选定 index；新子进程导入 EGL 之前设置 MUJOCO_EGL_DEVICE_ID 为该 index，同进程重新枚举并核对身份。若无合格设备/多义/旧 ordinal 已变不可证，则不启动全套。

## 真实零步与精确节点

在同一 namespace 及同样环境，用有界独立冷子进程执行最小 context，验证 eglGetCurrentDisplay 与 eglQueryDisplayAttribEXT(EGL_DEVICE_EXT) 的指针等于本进程选中软件 EGLDevice，实际 GL_RENDERER 为 llvmpipe，记录 GL/EGL vendor/version/driver libs。再用正常 MuJoCoCaptureSession 建立真实 reset、从已 current 的同一 renderer 重新验证绑定，capture_with_instances 一份 RGB-D/instance、三个 pass 同状态 SHA/尺寸及正常 close。检查未积分、未发令。不得以单独最小 context 代替实际相机绑定。紧接着对测试集第一个精确节点 tests/test_rgbd_capture_session.py::test_render_passes_share_frozen_state 在新 pytest 进程验证原 call/teardown 完整通过，再放行。任何进程退出负信号、超时或 fallback 都保留 start/exit/stderr，终止该分支；不再按 ordinal 轮试或解禁网络。

## 完整复验

外层把已确认的同一环境传给不变的 run_loopback.py，并在各子进程启动前保证 env 继承；保留其原 two-node precheck 和原18模块/283项名次及 SHA、原300s预算、实际 phases、JUnit 与退出。每一运行目录全新，禁止分片选择已通过者，核验全283项唯一终态与实际 skip 理由。引用前一轮 HTTPServer/TestClient 通过；不得因本次 EGL 有效推断软件其他失败已经修复。若已有环境/驱动前置通过而出现不同产品错误，封存首失败立新轮；若仍同 SIGSEGV，保存 namespace 标识、设备/库差异、精确最后成功阶段，保持 coverage 未完成。真实名义4次/GPU600步/主401独立，不重复。本轮只写计划。

## 输入 SHA256

- a58250799ff4a76c9623e1700bc118b0b023208360d162ce72d4418c7eb80293  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-rgbd-vector-mask-loopback-regression-20261203/plan.json
- 59e7e7b0e3294433c7a8a13fe433bb6f2168362b8dae6e3a1d18ba9cd7f999ea  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-rgbd-vector-mask-loopback-regression-20261203/run_loopback.py
- 5cf8fe3e78196514b4108917d03ee1bca8f9cb854b6dd023dcae6646e848c336  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/original-stop-signal.json
- d9c085e5c151bbc0b832caae6827bca7233e1508f557bd240195acf4cc529185  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/original-stop-term.json
- 9d9b18720961e9b4689fd763b85e7b6f36160ccd3a8a1c9ddc5103bb0f66c396  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/current-extended.exit
- a82c695d045ef91073e2f52598bb4e53520b179d8b581ad43e687bd8dd868e22  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/loopback-01.exit
- 913fb648a915866f5a6903d011ba51c6b4ff5c9f3a923b3684a0316482858fb8  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/loopback-01/preflight.json
- a0d92f44e89cc644cc88fda2d773ea8c7de501cb2648c05d0f2959cec12429bb  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/loopback-01/exact/collected.json
- 4f0accc23e3271d7dbab6e66fca41b2000ce4ee2b7fbf7cdd591561087f43ac3  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/loopback-01/exact/expected-nodeids.txt
- 591f30198b25302b1d2e7842cb32ec6efd955f5ed1fa0e5c8f938d98f69bf6f2  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/loopback-01/exact/junit.xml
- f164362f64b7af55db54edb5bdd1a1a99fc8aa48b6ebf18e37521845a1fadebe  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/loopback-01/exact/phases.jsonl
- fcde2bdfbe34ac5dbfa337074e56ab182a332e6c048cfa555acc0f10ce18939a  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/loopback-01/exact/start.json
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/loopback-01/exact/stderr
- c08730467726715fb27cfa8a430713274a38077dd9e2044171ba5f78fbcac41d  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/loopback-01/exact/stdout
- 3e42a2ad3dbeab9d1167d20261ad6305bdea31103ffc09c30f25558345966de2  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/loopback-01/exact/terminal.json
- 9e9d0036109aabc679bb2dff9240c66f3929737039a104fb57409775d8dadfa9  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/loopback-01/all/collected.json
- a293138fb3dde37d8ad976b07d0cba0cc2d0b05adfdebdb4ef19cb2bfc2c20a3  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/loopback-01/all/expected-nodeids.txt
- 7aed930434effbe1e719103927a0ddec3c88e54adcfc88c6456d136a87472ef0  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/loopback-01/all/phases.jsonl
- 08e16ee75c11a627f9afca7ad129fa26fcaf61713f5e034245bf82b83eae7f5e  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/loopback-01/all/start.json
- cf83d65f3ad48a7f1d162596d9986e76f73c4196baa2314e2e2b9e0071eda3b2  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/loopback-01/all/stderr
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/loopback-01/all/stdout
- 21b30c8d11459d86693d16900ebc7c826b88fa0153ebd01b02f9a290bbd32f69  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/loopback-01/all/terminal.json
- 1901bc817c23862907160a3d0dabe2deafea96bcceee98833f82653cdf6a2b55  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/extended-collected.stdout
- 9d6d324ddf2f79483ecf784d3654dedcf1347863ab54ecda3d3d7c993ddb28f5  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/nominal/supervisor/egl.json
- b92b3dc551fbbe274082bbbbcbd48c7ffbf402b3ff931abd77f8d992b0c1c32a  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/gpu/devices.json
- fabd9cbc6886a0abb884b241f92c7a6ee68efcbf2c82009c97566d45cbe738f5  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/gpu/session/egl.json
- 460b720819a1402048fd0d7cd45bf7cd79210fcd6815cf7a5d80d1530e90a857  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-sol62-grasp-prefix-20261202/egl_probe.py
- 061f47285a8964a49e58e1033d8936ec3224da85ae5832ebbb58051c128743a0  tests/test_rgbd_capture_session.py
- fb4c5947eca5b19b07f5edcbfb0f53da3dcd6dccdf94a7abe42f150473af1d9d  .venv/lib/python3.12/site-packages/mujoco/egl/__init__.py
