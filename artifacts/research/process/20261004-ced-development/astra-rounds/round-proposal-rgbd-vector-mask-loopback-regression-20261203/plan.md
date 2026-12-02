# RGB-D 扩展回归所需的本机网络隔离

GPT-6.2 Astra · 2012d36bde0a9ee7d77a6a6c1e5895a916912920

## 证据及诊断

当前2012d36b，实际18模块/283个唯一节点。第21项真实 HTTPServer 创建回环 socket 即 EPERM；原精确回执退出1。扩展进度日志为20点、F、1点，按顺序下一项为test_default_api_rejects_text_only_planning（TestClient）；仅此不能证明正在阻塞的具体 Python 栈，回收前用进程身份与可用栈证实。历史5191轮的 socketpair-offline-os 原 stdout 确有 socketpair-wakeup、asyncio-thread-result 和外部模拟拒绝；与卡住 TestClient 的机制相符，不直接代替当前283节点结果。

## 原始进程回收

先保存现有阶段 stdout/stderr 与大小/SHA（仍运行的文件标瞬时快照），以本次原argv、cwd、父子关系、PID加/proc starttime及启动者记录识别唯一被阻进程；正常已退出则只取真实退出码。仅对明确匹配进程/独立group先 SIGINT 并有界等待清退，必要按同一身份 TERM，最后才KILL；不按关键字批量杀。保留实际 wait status、信号、最终原日志、可用栈/JUnit或不完整说明，清点子进程和锁释放。不要覆盖EPERM或将中断推断为测试终态。

## 限定网络预检

沿历史无外网 OS 网络命名空间及 current_suite_audit 的回环审计；先定位对应宿主 launcher 的实际路径/版本、确认只授予本轮精确测试及子进程。历史 start.json 是 namespace 内部 argv，不能当外层启动命令；未查实不硬编码。若原工具不在，先验证可用同等隔离：新网络 namespace 仅 lo 可用且 UP、无默认路由/外部接口/宿主网络 namespace，AF_UNIX 仅测试需要的临时端点/socketpair；不挂载宿主 agent、Docker daemon、模型服务、用户密钥/代理 socket。清理 proxy/API/付费变量、明确禁止模型与真硬件，可信私有临时根及软件 EGL 如原选择，原资源锁不变。独立 namespace 内真实完成 loopback bind/listen/connect/request/response、Unix socketpair send/recv、asyncio.to_thread；负控非回环 bind/connect/DNS 由限制拒绝，验证 child 继承同一 netns，不向外部服务发送探针。若需要额外权限仅申请已审的无外网命名空间启动；任一阴性不成立停止，不改成 host-network 测试。

## 精确对照和完整回归

新目录先运行当前第21精确节点及第23 TestClient 节点，以有界 timeout、显式 interpreter、当前源码/pytest 配置和正确 cwd 取 exit、完整 pytest 阶段与JUnit。依需要以 f1d7647d 真实基线导出在相同 namespace 运行同对照，仅用于区分来源，不代替当前节点。随后在新进程按 plan.json 中18个原始模块的原顺序完整收集/运行，collect-only 的完整 ordered nodeid 应等于冻结的283条，不能按成功过滤、跳过 HTTP 节点或 monkeypatch transport；参数化节点按原名保留。保存精确argv、环境无密钥摘要、netns/锁/软件渲染身份证明、安装包及导入路径、逐项phase、JUnit、stdout/stderr/exit，监督超时与重复/丢节点。预计原401、GPU600步与Sol四通独立，不重做外发。

## 验收与停点

核对283个节点各有一份可信终态，保留 failures/skips 理由，另报首轮已做的节点而不相加。若正常本机 socket 已获证后仍有产品断言失败，保留新的失败原件另立轮修复；如工具不能建立隔离，报告阻断和最后一项已证能力，不开外部网络。禁止改变生产代码/接口、付费预算或验收门。

## 原模块顺序

- tests/test_rgbd_capture_session.py
- tests/test_rgbd_shared_capture.py
- tests/test_rgbd_planning.py
- tests/test_rgbd_lease_handoff.py
- tests/test_rgbd_grasp_scope.py
- tests/test_rgbd_gripper_calibration.py
- tests/test_rgbd_gripper_aperture.py
- tests/test_rgbd_motion_success_hold.py
- tests/test_rgbd_online_verification.py
- tests/test_step_rgbd.py
- tests/test_openai_sol_visual_migration.py
- tests/test_model_control_rgbd_snapshot.py
- tests/test_sol_evidence_reader.py
- tests/test_visual_raw_recorder_v3.py
- tests/test_visual_supervision.py
- tests/test_marker_association.py
- tests/test_marker_extent_integration.py
- tests/test_motion_residuals.py

## 输入 SHA256

- 4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/local-http-first.exit
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/local-http-first.stderr
- 56ad079ca2cde1363c6279ff0bc5fbce04a7602cb7e7f6267002e842e36ef58e  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/local-http-first.stdout
- 1901bc817c23862907160a3d0dabe2deafea96bcceee98833f82653cdf6a2b55  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/extended-collected.stdout
- 13881cc3dce1e6c768410b6d5ace4f5a8b5fd4946d9ae94f1f303215d56eb3be  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/current-extended.stdout
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/current-extended.stderr
- 8a51d3ad3fbe4ead3b026ace27b46b7ac1b89be4d843e26b061e2767976547cf  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5191-full-regression-20261202/step-report.md
- a4f4312db4d3d3bb60cd9342d2c7c6739b9adee36ece70f3d026897e256b3c5e  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5191-full-regression-20261202/current_suite_audit.py
- 8a06880976a28a30a205d46474e601a439bbfae5dd319a24c6dee7802a5eb291  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5191-full-regression-20261202/run_current_suite.py
- d467fcd6c094efe47e41a21191dcf3c4e3fa588cbc70708f9624b20226cf802f  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5191-full-regression-20261202/full-regression.public.json
- 32432128aba22ac06710c1674fab7d6c561e30fa22d1b223b06d484f0c12c353  cache/research/proposal-all-tests-sol62-20261130/current-5191-full-regression-dashboard-hang-01/socketpair-offline-os-01/start.json
- 845fee987110ec62eb3f5ecb098fb348436e77039397f33975051469a96ece96  cache/research/proposal-all-tests-sol62-20261130/current-5191-full-regression-dashboard-hang-01/socketpair-offline-os-01/stdout
- 8ee59c30edf38f0066c2f2692393d6f4562442e1d3241f9a76d169613d4a7852  cache/research/proposal-all-tests-sol62-20261130/current-5191-full-regression-dashboard-hang-01/socketpair-offline-os-01/terminal.json
- 61bb8290835f30c0d05def63a264c9f295b3f0e5770c62bcdc6c9ca332352fa5  cache/research/proposal-all-tests-sol62-20261130/current-5191-full-regression-dashboard-hang-01/original-stop-01/identity.json
- 75b37879e88094e35963d935360386a3f45ae5f8ec50df7ddf427adc38c3485c  cache/research/proposal-all-tests-sol62-20261130/current-5191-full-regression-dashboard-hang-01/original-stop-01/terminal.json
- 061f47285a8964a49e58e1033d8936ec3224da85ae5832ebbb58051c128743a0  tests/test_rgbd_capture_session.py
- 030f5dca954f292fac84551d6ef2e637887c2f973b4e4ca287cd47ad52659a0f  tests/test_rgbd_shared_capture.py
- b1d514ebe57648d948c741296aa9bfb6a821098433a8f47e9e42cd8b9964c70f  tests/test_rgbd_planning.py
- 9d3e71c667fe9de09c5ef946873c2bd3c5d14408f04a22a9175c2f102512348e  tests/test_rgbd_lease_handoff.py
- 0e24758db0ce204eeaf2fa0f8b7e38db1eee5344c6bd25cbbbae8e6d4c6ee019  tests/test_rgbd_grasp_scope.py
- e361ba671badf852e1015bc4b234643ee54d87e13cd572fccd8ac4fe6c08ab5f  tests/test_rgbd_gripper_calibration.py
- b81010f13d69a8a534f9f1aa20b7eee24ffac4997d86b215efa6097ec828cf64  tests/test_rgbd_gripper_aperture.py
- 57fadbe4bd486aa569afac9ffac9bd55da01c04bbcfa8e3bc3b06e814968e14c  tests/test_rgbd_motion_success_hold.py
- 6e22532183eec594b0ae36b6e32121b24859ae4d7182ddcb4985289bf67e232b  tests/test_rgbd_online_verification.py
- b2aace52da5386aac7310fbf59550d72a328eb40937797b649fa2b752d3c920e  tests/test_step_rgbd.py
- a801f38d15e4b340d77101d2ed5b97e0d431100b7fab48e25e2517133aa0abb6  tests/test_openai_sol_visual_migration.py
- 18083c99f0368229644a0a418ab687a1c14af06bd4bdc71362e2ff379681cfed  tests/test_model_control_rgbd_snapshot.py
- 46d32af18c6c4d68d14203920f01a8f713dd579461bf304b18d3a3f43c2a5bf8  tests/test_sol_evidence_reader.py
- 256d314e43fd71dff2d4173fc9692d1debb2dae180391815e3cf2cfa32220a19  tests/test_visual_raw_recorder_v3.py
- fd809404fd8d21f96b298c0268af52ce05f4345920bc43c30b0d1d519e0dd70a  tests/test_visual_supervision.py
- 32b6c7b4f34da6ad55f965e4912b7d875023ee20826c0d86d6d6191f67091875  tests/test_marker_association.py
- 3fcd734614d0ff6b28c18e32d222b929e0c5c9f9edc3ca63cdd49222ac4f00b6  tests/test_marker_extent_integration.py
- 3cff610cd152f4447c58a24baf70e51868c6cbce09e9af4032f0083f5573fa2e  tests/test_motion_residuals.py
