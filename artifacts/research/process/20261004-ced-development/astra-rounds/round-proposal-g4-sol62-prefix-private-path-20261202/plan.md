# 抓持前缀开发试次的路径和回执顺序修复

作者 GPT-6.2 Astra。

1. 原始启动退出 1，run_prefix.py 的 args.raw.parent == PRIVATE 拒绝了实际 PRIVATE/preflight/raw；后续付费验证却固定从该处重算原始件。启动在打开模拟器、加载模型、创建请求前终止。现有独立 96 项回归通过。只读复核同时发现 read_prefix.py 对 committed 字典迭代取序，而 write_json(sort_keys=True) 写为字母序，尚未运行到这条断言。

2. 本轮只改前轮的私有开发 runner、reader 和就近测试，锁定前轮 plan.json、持物物理门、安全门、10 秒 TTL、原回执指纹核验及独占 paid.claim；无生产代码。实施前重算本计划输入，确认首次 launcher 文件保留。旧日志保留在 preflight 内；新启动日志写新文件名；只在不存在的 raw 目录中创建本次证据。

3. 显式按调用模式选择两个固定绝对路径。免费只允许 PRIVATE/preflight/raw；携带有效双回执的付费模式只允许 PRIVATE/paid/raw。拒绝任意 <name>/raw 通配、模式互换、根/裸 raw/外部目录、额外层级、相对路径、.. 与符号链接别名；原始字符串在 Path 规范化前与期望的绝对拼写严格比较，现有父目录真实解析等于自身及固定根，raw 必须全新。专用 paid 命名空间不能重用免费目录。预检证明仍是恰好 PRIVATE/preflight-a.json、PRIVATE/preflight-b.json 两个不同普通文件，两者须各自规范无链接且字节相等。其 raw_sha256 路径仅限规范相对文件并解析于固定 preflight/raw 下，拒绝越界/链接，保留逐字节及当前 runner/原计划摘要复核。在任何 planner 加载、仿真、请求槽或联网之前完成入口检查。

4. 从真实 FAULT 事件之前的 ATTEMPT 事件依序筛选成功且 action 非空的三条，要求 step_id 序列严格等于 PREFIX。绑定内 committed 键集合和数量与 PREFIX 一致，逐键对齐实际原始 receipt 和 episode/step 的 effect；仅在比较时去掉 event 外层 stage、step 与时间等明确包装，保留全部原始 action 字段。继续校验 binding digest、窗口顺序、帧哈希、控制器闭爪归属等现有强断言。禁止以排序后的动作序列或只看集合替代时间顺序。

5. 先固定 RED 对照：正确两个模式路径、错根/别名/模式互换/预存目录/重复或换名回执；真正 sort_keys 往返的三键映射应通过；事件乱序、提前 FAULT、缺/多键、换 receipt/effect 应失败。以同一 96 项集合重跑并加定向用例，保留各 ID、stdout/JUnit、退出码。用 -I -B 原入口重启新日志的免费预检，留存真实原件，两次独立冷读到既定 a/b 文件并比字节。若原物理预检失败，记录并停止付费；若通过，按原计划在全新 paid/raw 只允许一个已授权实际请求，保持原 paid.claim、逐门审核及独立终态复算。任何新计划外故障另立 Astra 轮。路径测试通过本身仅证明启动条件，实际物理和云验证单列。

输入 SHA256 见同目录 plan.json。
