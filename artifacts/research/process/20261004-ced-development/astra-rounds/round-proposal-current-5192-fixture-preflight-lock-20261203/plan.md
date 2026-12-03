# fixture-order 预检锁时序修订

GPT-6.2 Astra · 仅计划

1. 原01在 inside preflight 完成 isolation 与 EGL 枚举后，camera() 在 verified_egl.py:51 的首轮非阻塞独占锁操作得到 EAGAIN。worker exit1、outer exit0、wire完整，前后Git相等，无camera.json或业务stage。原 launcher 在执行预检前已占头两锁，camera 以独立 open 获取同组 inode 的三锁。冻结 run_suite.launch 对 preflight/collection 不加外锁，对 fixture-order 才加前两锁。保留原证据与失败状态。

2. 仅新私有 launch_fixture_order_v2.py。使用独占 fixture-order-development-02；pre/post namespace Git 调用改用未占用且分别唯一的本轮标签。保留 admission 与失败路径的 finally Git 取证。在同一真实三锁只读 bind、同 dev/inode 与原顺序下，先在外锁作用域外 run_stage("preflight")，由原 camera 自行获取和释放所有三把锁。预检完整成功后才进入 ExitStack，依原序对 LOCK_PATHS[:2] 取 LOCK_EX|LOCK_NB，持至业务真实 wait，随后释放。不删锁、不重试抢占、不更改worker、fixture、协议或源。

3. 先以私有临时三个普通文件和独立父子 open 做小型 flock 对照。父已持第一把时子须得到 EAGAIN；父无外锁时子独占三把后正常退出，父随后可持头两把；无关持有方占任一所需锁时相应阶段必须拒绝并释放已得锁。只在临时 inode 上运行控制。核 v1/v2 源差异仅限上述范围与新输出标识。

4. 实际执行前复核父计划 pins、冻结源代和三仓namespace HEAD/tree/index/status、相同锁身份、CPU、30GiB累计/10GiB保底/256MiB余量、无外网及付费。预检必须留下真实 worker/outer 自然0、双流 EOF、传输核验、isolation/egl/camera及三pass零步读回；有其他持锁者时原样停止。此后一次原 inside fixture-order /trial-out/fixture-order、1800秒、12项原序执行，保存其独立双层wait、JUnit、phases、collected及post-Git。任何异常按当次实际终态归档，不碰其他进程。

5. 独立双冷读验证预检与业务各自的回执，只有12项完整三阶段、唯一JUnit身份、自然0且源代不变才计本片。同代当前194；通过后206/5192。原01仅是失败预检。

## 输入 SHA256

- 79d019179a66e462c2c95d523b35ae6d5e50905da01139e10bdec3baa0d0f46e  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/fixture-order-development-01/preflight/evidence/stderr`
- ffb31f24a2d1707b26d2c512fceb0db58fc2b85f7e6633dbb3ee99e347b4cbc0  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/fixture-order-development-01/preflight/evidence/worker-wait.json`
- 9007d9815d8c3089e592d0d29cfd0eeb3f837bf3e6c24a248a8510253ba4f89a  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/fixture-order-development-01/preflight/transport-verified.json`
- 9efbf73611ab84bf2ca1c34a1aae6f60ba533964144e81d295e1dafcc7a33c7d  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/fixture-order-development-01/preflight/outer-wait.json`
- f3d05ddd9fcb3b3e51e42a5904037c4deb4d9c6d96d2ceae1850eb0b3ff1aed8  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/fixture-order-development-01/workflow-failure.json`
- ae93bdb5ab13a07e6680c1d9ebae37bff8cf77f81f170728e38a6031193af70a  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/fixture-order-development-01/pre-run-git.json`
- ae93bdb5ab13a07e6680c1d9ebae37bff8cf77f81f170728e38a6031193af70a  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/fixture-order-development-01/post-run-git.json`
- 7ea78da28c301c59dddae5a6229c9194bf580798a0342a4144d0d4dfb1064f42  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/fixture-order-development-01/preflight/evidence/egl.json`
- 982ec16d392618bdd16dc637afb0e4ae27551ee9443839de4dd6492c46994ec9  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/fixture-order-development-01/preflight/evidence/isolation.json`
- def218e08f32c2d130252b770f00ddfd3c1e0f0d987ddab19a644c95d5fe3c9a  `/tmp/bigsmall-standard10-bounded-driver-01/launch_fixture_order.py`
- 874f27e3ef5a50a6ab3f94beca53f74d5018f9cddb2f93fbf3161cc653c85ee6  `/tmp/bigsmall-standard10-bounded-driver-01/run_fixture_order_worker.py`
- 2cd8fa01b743704a2a146d94d2e69697839df7e464baa22707001f72d1145b18  `/tmp/bigsmall-standard10-bounded-driver-01/calibrate_export_v2.py`
- dad8b0bb3fa22797efc3d061971642799dc20162b914d357ef6b00a7485178c5  `/tmp/bigsmall-standard10-bounded-driver-01/verify_suffix_git_namespace.py`
- cc0f9dbfbc93dc4294f48d2ff4b7230066180383b5912afecf22c32bf387bd1d  `/tmp/bigsmall-5192-external-tools-qhee69gk/tool-closure/astra-rounds/round-proposal-rgbd-vector-mask-loopback-egl-20261203/verified_egl.py`
- d1c52e1279e15e8a4902523d7663eb1846e7862ee0c2ff401763344d2ab322fd  `/tmp/bigsmall-5192-external-tools-qhee69gk/tool-closure/astra-rounds/round-proposal-current-5192-full-regression-20261203/run_suite.py`
- ede693d4e040fd482f28954ef6f66c17b39551eff873175b32257e3cfa7003db  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-same-generation-fixture-order-20261203/plan.json`
