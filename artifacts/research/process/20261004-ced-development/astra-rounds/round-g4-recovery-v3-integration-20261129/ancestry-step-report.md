# G4 v3 第一阶段 · 祖先与原账本

临时 CPU 目录中的 v3 沿已审 v2 连接原 v1 命名空间，六份协议输入和分配目录均来自原 v1。复核真实 v2 绑定的 24 个源档和首组 18 个既有证据文件。原账本仍只有 recovery-0001 的一次分配，原结果 PROVEN；重复 attempt 1 和后继 attempt 2 均被拒。recovery-0002 仅预检。原 1/199/200 分母保留。公开 v3 执行拒绝发生在创建分配、输出和进入设备之前。此次没有建立稳定的真实 v3 运行命名空间。

CPU 对照核对两代内容摘要和归档原字节、原成员集合及规范路径、父清单与祖先、冻结配置、当前版本、三个允许的协议摘要和唯一结果身份。拒绝重复输出、跨分配结果、跨序号空缺、未终结之后的尝试和未知协议摘要。临时账本中缺少结果的已分配 v2 组仍占用相同序号。历史源码只验证其原归档，直接运行旧协议仍须通过原运行时源码检查。

## 验证证据

初始迁移 RED 只有 v1 能当直接父本。首轮回归的 26 个用例通过，旧 CLI 用例因开发检出的 .venv/bin/python 不存在而未能启动子进程，完整错误见 ancestry-initial.log。validation-amendment.md/json 限定改用运行测试的同一项目解释器，两次 CLI 调用的参数、工作目录和断言保留。独审后的红例另外保存在 ancestry-review-red.log，涵盖旧证据成员别名、悬空链接、顶层清单软链及子头漏列旧集合。四项现在均被拒。终审确认祖先、原成员与共享账本在本阶段范围内通过。

命令使用主项目解释器、PYTHONPATH=src:.，运行 pytest -q tests/test_protocol_generation_sources.py -k 'wall_v3 or successor or execute_preserves_allocation or wrong_review_pin' --tb=short。最终 31 项通过、167 项未选，见 ancestry-green.log。随后新增未终结 v2 的消费边界及错误父本摘要测试，与原 CLI 单例单独重跑 2 项通过，见 ancestry-cli-and-pending.log；两次运行有重叠。Ruff 检查和格式检查通过。生产器的定向 mypy 仍有 5 个既有诊断；使用 --shadow-file 对比分支修改前后，诊断内容相同，涉及原定时器局部变量和教师回调类型。

独立读回见 ancestry-readback.public.json，含六份原协议、全部 v2 归档和旧证据的 SHA256。修改后生产器 SHA256 为 79eba7d2c347b8449acddfd96f2940ffcd743808e62c6821d233aaf7b39f59a9，测试文件为 c2217e99e5b64e2d6b7607cdc8d7be05b6a8144716f628c8c4d0dc7af9760ce5。下一阶段仍须单独绑定 v3 新读回器的运行源码及租约；实际分配、真实恢复、采图、硬件和正式试次均为零。
