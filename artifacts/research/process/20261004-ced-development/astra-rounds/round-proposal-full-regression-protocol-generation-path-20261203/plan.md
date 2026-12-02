# 协议回归的跨临时目录原始见证

gpt-6.2-astra · 仅计划

1. 已核对启动退出回执。ROOT / relative 遇绝对路径时保留旧宿主 /tmp，而本轮 bwrap 挂载了独立 /tmp；verify_inputs 在取得渲染锁和 pytest 前即遇 FileNotFoundError。计划的五组原始见证实际是11个输入：三组各 result、execution-plan、allocation，另两组各一份 result。宿主逐字节SHA全部仍匹配旧计划，旧计划及失败原件封存。

2. 仅允许在宿主建立私有 witness 根，严格使用 JSON 映射的11项，每项原件须位于给定原 pytest 根内，逐级无链接、regular file；读取一次原始字节，核长度和原计划 SHA，独占写入对应封存文件并 fsync，重新打开核对后设只读。私有父0700；新目录排他创建。只有来源/封存路径均一一对应且全部复核后写完成清单，禁止覆盖、复制整棵 tmp、路径猜测、提取/重写 JSON 或修改原件。保留宿主核验记录。

3. 只调整该开发 runner 的 verify_inputs：旧 plan.json、其余相对路径、HEAD 和 inventory 原样核验；对以前恰为绝对的键，要求 exact keys == 本补充11项，使用固定相对 repo cache 路径读取已封存字节，核旧计划对应 SHA、长度及映射唯一。缺失、重复、越界或变更即失败，绝不 fallback。worker 运行前先在同一 bwrap 的无锁/零 pytest 模式复验完整旧清单。拒绝负控采用单独临时样本模拟遗漏/错字节，不破坏封存见证。封存副本只是来源等值见证，原源身份另行保留。

4. 使用新启动回执名 protocol-generation-pathfix.{stdout,stderr,exit,mount}，保留旧失败以及只用于证据的 witness 根。原 fixture 输出必须仍不存在再续原 plan；原 R07/外层 EGL 归属、两个测试层级和五例/193项判据不变。不得让挂载变化扩大网络、设备或凭据可见范围。遇后续独立运行异常另立计划。

11项来源、封存目的地、字节数、SHA256 和失败回执见 [plan.json](plan.json)。
