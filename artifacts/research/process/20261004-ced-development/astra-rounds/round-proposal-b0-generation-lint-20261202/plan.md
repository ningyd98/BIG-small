# B0 密封对象探针的闭包绑定

作者 GPT-6.2 Astra。

1. 原常规 Ruff 命令退出 1，仅 probe_generation.py 行 98、99、100 三条 B023。计划期只读重现相同检查（禁用 lint 缓存），将确切 argv、stdout/stderr、退出码和摘要保存在本轮 plan.json。error(operation) 同步调用，原软件试验记录了当轮 size 和预期 errno；本次修复针对闭包绑定方式。

2. 实施前核对指纹，保存修改前 runner 的完整文件或可逆补丁。唯一允许的实现编辑为 mutate 内三项 shrink、grow、map_shared_write 的 lambda: 改成 lambda size=size:；保持每轮 fstat、fd、运算、调用顺序和 error 的异常传递，不加 noqa、不调整 lint 规则、不编辑旧回执。

3. 以原常规 .venv/bin/ruff check 对前轮目录全部 *.py 执行，留存实际 argv、stdout/stderr、退出码 0。通过 AST 或统一 diff 只允许三项形参默认绑定。在全新私有输出对原 mutate 执行一次 ATTEMPT_WRITES 的真实密封 memfd 对照（可直接在新独立 fixture 中经 Pipe 发送两种尺寸的独立案例，不重用既有 A/B 硬编码目录）。要求 shrink、grow、map_shared_write 及原 write/pwrite 均 EPERM、私有 COPY 可写且源字节不变。另验证无参与参数调用对应的长度为当轮 size−1/size+1/size，单列为软件测试；核对正常退出和原件 SHA。

4. 既有 A/B、queue-A/B、两个 cold JSON 与公开报告均归属原 runner SHA，保留成功事实，前轮冷读不重新标成修复后全套实跑。新 lint 与行为验证另存本轮结果并绑定新 SHA。禁止运行物理/云/正式 B0，不更改来源与租约契约。若出现新失败原样保留并再行规划。

原始静态检查输出和输入 SHA256 见同目录 plan.json。
