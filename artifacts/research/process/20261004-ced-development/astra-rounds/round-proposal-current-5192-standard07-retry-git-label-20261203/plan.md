# Standard-07 第二次启动 Git 标签修订

GPT-6.2 Astra · 仅计划

1. 02包装器第219行调用 original.run()，原入口第166行要求 sealed_git(generation,"disk07-before")，验证器第111行独占 mkdir 与保留的01目录冲突。原第198行同样传 disk07-after。只读核对两个旧标签均存在，仅有01业务根；02资格和pytest均未启动。首次失败stderr原样留存。

2. 仅在02私有包装器的 original.run() 作用域适配 original.sealed_git：先保存真函数引用，严格映射 disk07-before → disk07-02-before、disk07-after → disk07-02-after，generation原对象和返回值原样传递。未知标签拒绝；退出作用域恢复绑定，避免递归或影响其他进程。不得更改原入口、sealed verifier、旧目录或源码。

3. 先以无业务调用记录器验证两条映射、同generation、每次恰好委托一次、未知标签与异常传播，不创建真实见证目录。核01见证内容摘要不变、02目标业务目录及两个新标签均未占用。实际启动必须由原验证器独占创建新目录，碰撞则停，不能覆盖或改用随机标签。

4. 在02尚未开始的条件下，才允许依父轮原租约、预检、控制、预算与真实ext4守卫重新走启动。原sealed_git真实完成三库HEAD/tree/index/status的前后检查，与02业务回执绑定，沿原成功/失败路径保留双wait、两真实节点和六分支读回；单独这次标签修订不授予任何业务通过。

## 输入 SHA256

- 9b4c90e723587bc947213fcaae7cfe1e9a4a41f9e516cbb6bbe15807b2b3ef0e  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-retry-startup-git-collision-01.stderr`
- 4f19b5ea7c058f3871f4c0c12cdf7d15d8e590d451e701b448935ed2132a5491  `/tmp/bigsmall-standard10-bounded-driver-01/launch_standard07_disk_retry.py`
- ff684c140297c3c59bf01763d16c22c5bae0d67696bde7c0e2b27e3941431cd4  `/tmp/bigsmall-standard10-bounded-driver-01/launch_standard07_disk_retest.py`
- dad8b0bb3fa22797efc3d061971642799dc20162b914d357ef6b00a7485178c5  `/tmp/bigsmall-standard10-bounded-driver-01/verify_suffix_git_namespace.py`
- 487f3112357add9cb5fe3f2a691810d76502e3649bd1a0ba1046df964a26a01f  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-accounted-retirements-20261203/plan.json`
