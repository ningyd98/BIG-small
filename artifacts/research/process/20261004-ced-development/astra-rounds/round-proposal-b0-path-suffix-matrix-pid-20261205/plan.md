# 源路径矩阵的 PID 读回

原 old/new 分别自然退出0，18个同名 outcome 和逐操作序列相同；首次冷读在第33行比较不同沙箱中的数值 PID 失败。每次外部 writer 由本臂 subprocess.run(check=True,timeout=5) 启动，父进程验证返回 pid!=os.getpid()。跨臂 PID 可相同；原数值留在原件，只在各自运行上下文解读。

新建私有冷读器 sibling，仅移除跨臂 PID 不等要求。逐臂要求全部18个准确名称、原退出码、7个预定 hook 各恰一条真实 writer、其余无 writer，原 PID 为正整数（拒绝 bool）、is_independent 为真，action 与预定触发节点精确匹配。比较整个 outcome、next_call 与 ordered_observations；writer 比较仅忽略跨运行 pid 数值。实际汇总计数从证据计算。

按 old/new 独立保留树核实际副作用。root rename 原根不存在、.writer-old 中目标摘要吻合；目录替换的旧叶与新叶字节分别吻合，目录 alias 检查链接及指向，同长原位与叶替换校核最终 SHA。历史 inode/mtime 的跨时比较和 ABA 瞬态依靠 writer 当场断言与回执，不能从最终文件倒推；核 ABA 瞬态摘要异于初始、最终恢复以及下一读拒绝条件。拒绝缺 writer、错 action、错摘要、调换树、丢/乱序观测或引用同臂两次；PID 数值重复且同臂原验证完整应能通过。

仅在新输出根启动两个独立冷读进程，old→new 与 new→old；对源文件复核前后 SHA、比较两份正规化结论字节，保留原 cold stderr 和原数量。证据不足精确列缺项，不自动重跑矩阵；此轮无源码修改、无测试、无性能准入。

## 七个外部写入场景

- `post-resolve-content` — `in-place`
- `post-symlink-content` — `in-place`
- `pre-ancestor-alias` — `directory-alias`
- `pre-read-completed-aba` — `aba`
- `pre-read-directory-replace` — `directory-swap`
- `pre-read-leaf-replace` — `leaf-swap`
- `pre-read-root-rename` — `root-rename`

## 输入 SHA256

- `f922be4523e4deb03c33ce67514592e9d36f987d77211a166e718292b0cc56f0`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/matrix-old.json`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/matrix-old.exit`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/matrix-old.stderr`
- `f922be4523e4deb03c33ce67514592e9d36f987d77211a166e718292b0cc56f0`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/matrix-new.json`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/matrix-new.exit`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/matrix-new.stderr`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/matrix-cold-forward.json`
- `41132de95db18174b50a61c42afbc8925493f3f9cb6e79a388e073bb89f84fb8`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/matrix-cold-forward.stderr`
- `ec52a64f5878331e78ed2809c576d98fbdd6d7a8b57c34f78cf06f083ec695f5`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/check_source_boundary_matrix.py`
- `92bc518f9e7c2ff5422949cc2815c229465f2c64922a3202fc1dd30a1d6596e4`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/source_boundary_matrix.py`
- `1752db793b60a74f513bfff8fa0c4dea1f2a97bc3f23c79e3c257a1e867f1237`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/preflight.json`
- `e1d400444a56fdcdf95269fe36444da3b601403f1f5fc3cfefe2c5e84629c5cc`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/durable-inventory.json`
- `09eded10d43b923f95b1a986cd6ad53009cca058deb90ec9412a65222827313b`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-inventory-path-cost-20261205/plan.json`
