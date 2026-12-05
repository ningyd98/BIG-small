# 发布树的 open 尝试与加载证据

arm-a 已发布 ready、active_checked、revoked_checked、replay_checked、generation_checked；最后 loaded_closure 对 modules ∪ maps ∪ AUDIT 统一查清单，对 scripts/__pycache__/__init__.cpython-312.pyc 抛 KeyError。清单登记 scripts/__init__.py（144 B，SHA256 557be7af822a10790df44189f0c1cfae161235851df43c951ece605b60df8180）。该次钩子不含系统调用结果，实际 MISS 仍须验证。既有五事件与失败完整保留。

先在 Linux 同 Python3.12、只读 sealed mount、新测试发行代内做微控：真实模块导入时保留 audit open 读尝试，独立只读系统调用跟踪按 PID/路径联接 openat ENOENT，再核 .py 成功打开、模块 origin 和内容。(-B 仍可读缓存。) 故意请求存在的未登记 pyc 和合法已登记源以对照。未观察到相应失败则不授予例外。

仅派生私有 verified_worker.loaded_closure 及必要的审计记录，modules、ELF/文件映射、audit-only 分来源比较；实际模块或映射任何登记/路径/摘要缺失仍拒。只对 audit-only、read-only 打开、已核不可变 /release 中真实 ENOENT 的 CPython 3.12 标准缓存绝对路径记 CACHE_PROBE_MISS；由已登记且现场重哈合格的普通 .py 经 importlib.util.cache_from_source 按当前 tag/optimization 正向重建必须逐字相等，拒绝路径逃逸、别名或任一祖先软链。若 __pycache__ 目录不存在，沿已锚定根验证最早缺件与其余规范组件；EACCES/ENOTDIR、dangling symlink、非标准 tag、存在未登记文件、映射或模块引用同一缺路径一律拒绝。分别保留尝试、缺失和已核实实际加载清单，不能把全部成功 opens 当作 modules。

修改使 worker_tools_sha256 变化，先冻结新工具字节与真实测试签发、公钥 pin、确切新 generation/envelope；用旧签名配新工具必须拒绝。独立新发行目录和两份新 arm，保持原只读/无网/外FD约束、当前令牌、撤销/replay/错误代、closure 及真实终态。两独立冷读逐项复算签名、输入、阳性加载与 MISS 分类，记录所有非零退出。私钥不进入 worker 或报告。本轮只写计划，没有启动沙盒、签发或业务。

## 输入 SHA256

- `4ee7ba76a7449880d4d5be5447e0f06f9cedfc629ea72fd427f551f120a9cad6`  `/tmp/bigsmall-b0-signed-release.kITU4o/arm-a/stderr`
- `5b7636e20c58c8cd2f12ab0693e768235900b2c9f24f457a803ab36ddc06eceb`  `/tmp/bigsmall-b0-signed-release.kITU4o/arm-a/stdout.jsonl`
- `d66c2b3f7a89fe4326bd51796a4cfbac6c7a6554f4f9789c5172edae22a8cd16`  `/tmp/bigsmall-b0-signed-release.kITU4o/arm-a/host.json`
- `d714f5fc71238c2438784b396e29f2d03c20fb2a6995067820098e36b8e5ac2f`  `/tmp/bigsmall-b0-signed-release.kITU4o/tools/verified_worker.py`
- `fe31bf53e4cf6c500a3f9e5af9cc7db136e05d338fa9bc4ec980a3310cfb703a`  `/tmp/bigsmall-b0-signed-release.kITU4o/cold-a/manifest.json`
- `19783d97b55677775ffc89d63ed6cc563e9ccf8a9b2c8410fb406eec4a667248`  `/tmp/bigsmall-b0-signed-release.kITU4o/public/release.envelope`
- `df37f323bc52c17f65f63212f8f9e1585e23453e9ef457652c554a7c84a6fad7`  `/tmp/bigsmall-b0-signed-release.kITU4o/public/release.signature`
- `a3a89555ab6a32544cc2d835f69e9566d295ceb3e3c5f31a61c9d6bcc281f182`  `/tmp/bigsmall-b0-signed-release.kITU4o/public/publisher.raw`
- `2429cd368110c59007f855d0f81bc3fb5a7123d22192fb0662a065fd1ff4bd98`  `/tmp/bigsmall-b0-signed-release.kITU4o/public/inputs.json`
- `d67bbbd14de46b9c38af98d9977ff23e8a02b1be2d0b314abe5437932dcfa1c8`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-immutable-role-release-admission-20261205/plan.md`
- `d00240dea86fe86957de60add65a6b17dbf7a362d3210b8c77def60763efeab3`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-immutable-role-release-admission-20261205/plan.json`
